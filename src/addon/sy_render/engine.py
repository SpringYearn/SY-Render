# SPDX-License-Identifier: GPL-3.0-or-later
import json,time,weakref
from pathlib import Path
import bpy
from .backend import Job,ACTIVE_JOBS

ENGINES=weakref.WeakSet()
RENDERING=False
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
    bl_use_gpu_context=True

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self._job=None;self._dirty=True;self._view_key=None;self._texture=None;self._last_error='';self._last_start=0;self._dead=False
        ENGINES.add(self)

    def __del__(self):
        try:
            if self._job:self._job.stop()
        except (ReferenceError,AttributeError):pass

    def render(self,depsgraph):
        global RENDERING
        stop_all();RENDERING=True
        scene=depsgraph.scene_eval.original
        job=None
        try:
            self.update_stats('SY Render','Exporting scene to native SY core')
            job=Job(scene);job.start()
            while job.poll() is None:
                if self.test_break():job.stop();return
                if int((time.monotonic()-job.started)*10)%10==0:
                    self.update_stats('SY Render','Rendering with native SY core - '+str(round(time.monotonic()-job.started,1))+'s')
                time.sleep(.1)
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

    def view_update(self,context,depsgraph):self._dirty=True

    def view_draw(self,context,depsgraph):
        import gpu
        import numpy as np
        from gpu_extras.batch import batch_for_shader
        region=context.region;rv3d=context.region_data
        if not rv3d or region.width<4 or region.height<4:return
        view=dict(view_matrix=[list(row) for row in rv3d.view_matrix],projection=[list(row) for row in rv3d.window_matrix],
                  size=[region.width,region.height],clip_start=context.space_data.clip_start,clip_end=context.space_data.clip_end)
        key=json.dumps(view,sort_keys=True)
        if self._view_key!=key:self._dirty=True
        if self._job:
            try:
                if self._job.poll() is not None:
                    data=self._job.result()
                    width,height=data['size'];pixels=np.load(self._job.folder/'preview.npy',allow_pickle=False)
                    self._texture=gpu.types.GPUTexture((width,height),format='RGBA32F',data=gpu.types.Buffer('FLOAT',pixels.size,pixels))
                    self._last_error=''
                    self._job.cleanup();self._job=None
            except Exception as exc:
                self._last_error=str(exc);print('SY viewport:',exc)
                self._job.cleanup();self._job=None
        if self._dirty and not self._job and not RENDERING and time.monotonic()-self._last_start>.5:
            job=None
            try:
                job=Job(depsgraph.scene_eval.original,viewport=view);job.start()
                self._job=job;self._last_error=''
                self._dirty=False;self._view_key=key;self._last_start=time.monotonic()
            except Exception as exc:
                if job:job.cleanup()
                self._job=None;self._last_error=str(exc);print('SY viewport:',exc)
                self._dirty=False;self._view_key=key;self._last_start=time.monotonic()
        if self._texture:
            shader=gpu.shader.from_builtin('IMAGE')
            batch=batch_for_shader(shader,'TRI_FAN',{'pos':[(0,0),(region.width,0),(region.width,region.height),(0,region.height)],'texCoord':[(0,0),(1,0),(1,1),(0,1)]})
            from mathutils import Matrix
            with gpu.matrix.push_pop(),gpu.matrix.push_pop_projection():
                gpu.matrix.load_matrix(Matrix.Identity(4));gpu.matrix.load_projection_matrix(Matrix(((2/region.width,0,0,-1),(0,2/region.height,0,-1),(0,0,-1,0),(0,0,0,1))))
                shader.bind();shader.uniform_sampler('image',self._texture);batch.draw(shader)
        if self._job:self.tag_redraw()

def tick():
    for engine in list(ENGINES):
        try:
            if engine._job and not engine._dead:engine.tag_redraw()
        except ReferenceError:pass
    return .2

def stop_all():
    for job in list(ACTIVE_JOBS):job.stop()
    for engine in list(ENGINES):
        try:
            if engine._job:engine._job.stop();engine._job=None;engine._dirty=True
        except ReferenceError:pass
