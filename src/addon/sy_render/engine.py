# SPDX-License-Identifier: GPL-3.0-or-later
import time,weakref
from .preview import Preview, WorkerError, choose_backend, LIVE, now
import bpy
from .backend import Job,ACTIVE_JOBS

ENGINES=weakref.WeakSet()
RENDERING=False
def cancelled(engine):
    """Ask Blender for the current host render job's cancellation state."""
    return engine.test_break()


PASS_SPECS=[
 ('use_pass_z','Depth',1,'Z','VALUE'),('use_pass_mist','Mist',1,'Z','VALUE'),
 ('use_pass_normal','Normal',3,'XYZ','VECTOR'),('use_pass_position','Position',3,'XYZ','VECTOR'),
 ('use_pass_vector','Vector',4,'XYZW','VECTOR'),('use_pass_diffuse_direct','DiffDir',3,'RGB','COLOR'),
 ('use_pass_diffuse_color','DiffCol',3,'RGB','COLOR'),('use_pass_glossy_direct','GlossDir',3,'RGB','COLOR'),
 ('use_pass_glossy_color','GlossCol',3,'RGB','COLOR'),('use_pass_emit','Emit',3,'RGB','COLOR'),
 ('use_pass_environment','Env',3,'RGB','COLOR'),('use_pass_shadow','Shadow',3,'RGB','COLOR'),
 ('use_pass_ambient_occlusion','AO',3,'RGB','COLOR')]
class SYRenderEngine(bpy.types.RenderEngine):
    bl_idname='SY_RENDER'
    bl_label='SY Render'
    # Material thumbnails keep Blender's standard preview; rendered 3D views use view_draw.
    bl_use_preview=False
    bl_use_shading_nodes_custom=False
    # F12 runs in a child process. Holding the host GPU context during that
    # wait can stall redraws and prevent Blender from delivering cancellation.
    bl_use_gpu_context=False

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._live = self._texture = self._region = None
        self._error = ''
        self._retry = 0
        self._device = None
        self._upload = None
        self._compat = False
        self._fallback = False
        self._drawn = None
        ENGINES.add(self)

    def __del__(self):
        try:
            if self._live:self._live.close()
        except (ReferenceError,AttributeError):pass

    def render(self,depsgraph):
        global RENDERING
        RENDERING=True
        job=None
        try:
            stop_all()
            scene=depsgraph.scene_eval.original
            self.update_stats('SY Render','Exporting scene to native SY core')
            job=Job(scene);job.start()
            while job.poll() is None:
                if cancelled(self):
                    job.cancelled = True
                    job.stop()
                    self.update_stats('SY Render','Cancelled')
                    return
                if int((time.monotonic()-job.started)*10)%10==0:
                    self.update_stats('SY Render','Rendering with native SY core - '+str(round(time.monotonic()-job.started,1))+'s')
                time.sleep(.1)
            if cancelled(self):
                job.cancelled = True
                return
            data=job.result();width,height=data['size']
            passes={}
            for channel in data['channels']:
                for layer in sorted(job.request['views'],key=len,reverse=True):
                    if channel.startswith(layer+'.'):
                        name,component=channel[len(layer)+1:].rsplit('.',1)
                        passes.setdefault((layer,name),[]).append(component)
                        break
            for (layer,name),components in passes.items():
                self.add_pass(name,len(components),''.join(components),layer=layer)
            result=self.begin_result(0,0,width,height)
            result.load_from_file(str(job.folder/'result.exr'))
            metadata_result=self.get_result()
            for name,value in data.get('cryptomatte',{}).items():metadata_result.stamp_data_add_field(name,value)
            self.end_result(result)
            self.update_stats('SY Render','Native render complete')
        except Exception as exc:
            self.report({'ERROR'},str(exc))
            raise
        finally:
            if job:job.cleanup()
            RENDERING=False

    def update_render_passes(self,scene,view_layer):
        self.register_pass(scene,view_layer,'Combined',4,'RGBA','COLOR')
        for prop,name,channels,ids,kind in PASS_SPECS:
            if getattr(view_layer,prop,False):self.register_pass(scene,view_layer,name,channels,ids,kind)
        for aov in view_layer.aovs:
            if not aov.is_valid:continue
            color=aov.type=='COLOR';self.register_pass(scene,view_layer,aov.name,4 if color else 1,'RGBA' if color else 'X','COLOR' if color else 'VALUE')
        for flag,prefix in [('use_pass_cryptomatte_object','CryptoObject'),('use_pass_cryptomatte_material','CryptoMaterial'),('use_pass_cryptomatte_asset','CryptoAsset')]:
            if getattr(view_layer,flag,False):
                for i in range((view_layer.pass_cryptomatte_depth+1)//2):self.register_pass(scene,view_layer,f'{prefix}{i:02}',4,'rgba','COLOR')

    def view_update(self, context, depsgraph):
        if self._live and self._live in LIVE:
            try:
                self._live.update(depsgraph)
            except (ReferenceError, AttributeError, KeyError):
                self._live.reset()

    def release(self):
        if self._live:
            self._live.close()
        self._live = self._drawn = self._texture = self._upload = None

    def view_draw(self, context, depsgraph):
        import gpu
        from gpu_extras.presets import draw_texture_2d
        region = context.region
        if not context.region_data or min(region.width, region.height) < 4 or RENDERING:
            return
        self._region = region.as_pointer()
        self._screen = context.screen.as_pointer()
        scene = depsgraph.scene_eval.original
        device = (scene.as_pointer(), scene.sy_render.preview_device)
        if device != self._device:
            self.release()
            self._device = device
            self._fallback = False
            self._retry = 0
        if self._live and (self._live not in LIVE or self._live.scene_id != scene.as_pointer()):
            self.release()
        elif self._live and self._live.reload_due():
            # Keep only a same-frame image while its replacement starts.
            # The new session's last is still None, so this is never final.
            if self._live.key and self._live.key['layer'] != context.view_layer.name:
                self._texture = self._drawn = None
            self._live.close()
            self._live = None
        meta = None
        try:
            if not self._live and now() >= self._retry:
                backend = 'OPENGL' if self._fallback else choose_backend(device[1])
                self._live = Preview(scene, backend)
                self._live.region = self._region
                self._error = ''
            if self._live:
                self._live.request(context, depsgraph, [region.width, region.height])
                result = self._live.receive(context.screen.is_animation_playing)
                if result:
                    meta, pixels = result
                    if pixels.dtype.itemsize == 2 and not self._compat:
                        try:
                            from . import upload
                            self._upload = upload.update(self._upload, region.width, region.height, pixels)
                            self._texture = self._upload.texture_color
                        except Exception as error:
                            self._compat = True
                            print('SY OpenGL upload fallback:', error, flush=True)
                    if pixels.dtype.itemsize != 2 or self._compat:
                        if pixels.dtype.itemsize == 2:
                            pixels = pixels.astype('float32')
                        self._texture = gpu.types.GPUTexture(
                            (region.width, region.height), format='RGBA16F',
                            data=gpu.types.Buffer('FLOAT', pixels.size, pixels))
                    meta['uploaded'] = now()
        except Exception as exc:
            reason = 'Not enough space for preview' if getattr(exc, 'errno', None) == 28 else str(exc)
            save_error(self._live, exc)
            retry = (isinstance(exc, WorkerError) and self._live is not None and
                     self._live.backend == 'VULKAN' and not self._fallback)
            self.release()
            if retry:
                # Only the live worker changes. Keep the scene preference and
                # never loop between devices after a driver or startup failure.
                self._fallback = True
                self._error = ''
                self._retry = now()
                self.tag_redraw()
            else:
                self._error = reason
                self._retry = now() + 5
            print('SY viewport:', exc, flush=True)
        if (self._texture and self._drawn and self._live and not meta and
                (self._drawn['frame'], self._drawn['sub']) != (scene.frame_current, scene.frame_subframe)
                and not context.screen.is_animation_playing):
            self._texture = self._drawn = None
        if self._texture:
            old = gpu.state.blend_get()
            gpu.state.blend_set('ALPHA_PREMULT')
            self.bind_display_space_shader(depsgraph.scene_eval)
            try:
                from mathutils import Matrix
                with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
                    gpu.matrix.load_matrix(Matrix.Identity(4))
                    gpu.matrix.load_projection_matrix(Matrix(((2/region.width,0,0,-1),
                        (0,2/region.height,0,-1),(0,0,-1,0),(0,0,0,1))))
                    draw_texture_2d(self._texture, (0, 0), region.width, region.height)
            finally:
                self.unbind_display_space_shader()
                gpu.state.blend_set(old)
            if meta:
                meta['display'] = now()
                self._live.last = self._drawn = meta
        show_status(self, region)


def save_error(state, exc):
    """Keep one small diagnostic. Do not persist file names or scene content."""
    import json
    from pathlib import Path
    try:
        root = Path(bpy.utils.user_resource('DATAFILES', create=True))
        payload = dict(addon='0.2.6', blender=bpy.app.version_string,
                       backend=getattr(state, 'backend', ''),
                       type=type(exc).__name__, errno=getattr(exc, 'errno', None),
                       phase=state.phase if state else 'Starting SY preview',
                       seconds=round(now() - state.started, 2) if state else 0,
                       status=state.job.poll() if state and state.job else None,
                       time=time.strftime('%Y-%m-%d %H:%M:%S'))
        (root/'sy_render_last_preview_error.json').write_text(json.dumps(payload), encoding='utf8')
    except Exception:
        pass


def tr(text):
    return bpy.app.translations.pgettext_iface(text, 'SY_RENDER')


def show_status(engine, region):
    import blf
    state = engine._live
    shown = engine._drawn
    if engine._error:
        text = tr('Preview error') + '  ' + tr(engine._error.strip().splitlines()[-1][:80])
    elif state and not state.last:
        text = tr(state.phase) + '   %ds' % int(now() - state.started)
        if now()-state.started > 15 and state.phase == 'Rendering first image':
            text += '    ' + tr('First use can take longer while shaders compile')
        if shown:
            text += '    ' + tr('Previous image')
    elif state and state.reload_at:
        text = tr('Syncing scene')
    elif not shown or not state:
        text = tr('Starting SY preview')
    else:
        text = f"{tr('Frame')} {shown['frame']}   {shown['samples']}/{shown['target']} {tr('Samples')}"
        if shown['id'] != state.id:
            text += '   ' + tr('Updating')
        elif not shown['final'] and state.key:
            submitted = state.submitting()
            if submitted > shown['samples']:
                text += '   ' + tr('Submitted') + ' %d' % submitted
    if engine._fallback:
        text += '   ' + tr('OpenGL fallback')
    elif state:
        text += '   ' + ('Vulkan RT' if state.hardware_query else
                         'Vulkan' if state.backend == 'VULKAN' else 'OpenGL')
    if state and state.has_geometry is False and not state.reload_at:
        text += '    ' + tr('No visible geometry in this view layer')
    if state and state.warning:
        text += '    ' + tr(state.warning[0]) + '  ' + state.warning[1]
    blf.size(0, 13)
    blf.position(0, 15, 36, 0)
    blf.color(0, 1, .72 if engine._error or (state and state.warning) else 1, .65, 1)
    blf.enable(0, blf.SHADOW)
    blf.shadow(0, 3, 0, 0, 0, 1)
    blf.draw(0, 'SY   ' + text)
    blf.disable(0, blf.SHADOW)


def tick():
    if RENDERING:
        return .1
    active = False
    regions = {r.as_pointer() for window in bpy.context.window_manager.windows
               if window.scene.render.engine == 'SY_RENDER'
               for area in window.screen.areas if area.type == 'VIEW_3D'
               and area.spaces.active.shading.type == 'RENDERED'
               for r in area.regions if r.type == 'WINDOW'} if LIVE else set()
    from .playback import reviewing
    playing = {win.screen.as_pointer() for win in bpy.context.window_manager.windows
               if win.screen.is_animation_playing} if LIVE else set()
    for session in list(LIVE):
        if getattr(session, 'region', None) not in regions:
            session.close()
    for engine in list(ENGINES):
        try:
            live = engine._live
            if live and live in LIVE:
                if engine._region not in regions:
                    engine.release()
                    continue
                active = True
                mode = engine._screen in playing or reviewing(engine._region)
                if live.dirty() or (live.key and live.key['playing'] != mode):
                    engine.tag_redraw()
            elif engine._retry and engine._region and now() > engine._retry:
                engine._retry = 0
                engine.tag_redraw()
        except ReferenceError:
            # The engine can disappear before the Python wrapper is collected.
            continue
    return .008 if active else .06


def stop_all():
    for live in list(LIVE):
        live.close()
    for job in list(ACTIVE_JOBS):
        job.stop()
    for engine in list(ENGINES):
        try:
            engine.release()
        except ReferenceError:
            pass
