# SPDX-License-Identifier: GPL-3.0-or-later
"""Official Blender host / isolated native SY worker transport."""
from pathlib import Path
import json, os, shutil, subprocess, tempfile, time
import bpy

ROOT = Path(__file__).resolve().parent
SOURCE_COMMIT = '1d5ee7b6b8e931b98620aa7f852ae451ba32818b'
ACTIVE_JOBS=set()

def validate_installation():
    required = ('runtime/blender.exe', 'runtime/python311.dll', 'runtime/sy_preview.exe', 'worker.py', 'viewer.py', 'sy_wire.py',
                'PACKAGE.json', 'shader_seed.py', 'upload.py',
                'runtime/4.5/scripts/startup/bl_ui/properties_render_sy.py')
    missing = [name for name in required if not (ROOT/name).is_file()]
    if missing:
        raise RuntimeError(
            'SY Render runtime is missing/incomplete. Install the full '
            'SY_Render_0.2.6_Blender_4.5_Windows_x64.zip, not the corresponding '
            'source archive. / 缺少 SY 渲染核心，請安裝完整外掛 ZIP，勿安裝原始碼包。 '
            'Missing: ' + ', '.join(missing)
        )

class Job:
    def __init__(self, scene, *, viewport=None):
        validate_installation()
        self.folder = Path(tempfile.mkdtemp(prefix='SY_Render_'))
        self.process = None
        self.cancelled = False
        self.log = None
        self.started = time.monotonic()
        self.scene_file = self.folder / ((Path(bpy.data.filepath).stem or 'Untitled') + '.blend')
        request = dict(scene=scene.name, frame=scene.frame_current, subframe=scene.frame_subframe,
                       source_commit=SOURCE_COMMIT, original_file=bpy.data.filepath, viewport=viewport,
                       views=[v.name for v in scene.view_layers if v.use])
        # Library export does not change the open filename, image paths or save the user's file.
        # Unchanged projects keep the original, separately fingerprinted
        # final renderer. Only the new native controls need the new core.
        controls = ('finish_reflection', 'finish_shadow', 'finish_fog', 'finish_dispersion')
        if not viewport and any(getattr(scene.sy_render, k, 0) > 0 for k in controls):
            request['lighting_core'] = True
        self.request = request
        if viewport and 'uid' in viewport:
            request['wire_version'] = 22
        (self.folder/'request.json').write_text(json.dumps(request),encoding='utf-8')
        try:
            bpy.data.libraries.write(str(self.scene_file), {scene}, path_remap='ABSOLUTE',
                                     fake_user=False, compress=False)
        except Exception:
            self.cleanup()
            raise

    def start(self):
        validate_installation()
        live = bool(self.request['viewport'] and 'uid' in self.request['viewport'])
        exe = ROOT/'runtime/blender.exe'
        if live or self.request.get('lighting_core'):
            # The lighting worker runs in --background and always renders
            # the actual final scene with its own F12 sample target.
            exe = ROOT/'runtime/sy_preview.exe'
            if not exe.is_file():
                raise RuntimeError('Missing SY preview core. Reinstall the complete add-on ZIP.')
        env = os.environ.copy()
        for key in list(env):
            if key.startswith('SY_RENDER_') or key.startswith('BLENDER_USER_'): env.pop(key)
        for kind in ('CONFIG','SCRIPTS','EXTENSIONS','DATAFILES'):
            path=(Path(bpy.utils.user_resource('DATAFILES',create=True))/'sy_render_core_cache'/SOURCE_COMMIT[:12]) if kind=='DATAFILES' else self.folder/'profile'/kind.lower()
            path.mkdir(parents=True,exist_ok=True)
            env['BLENDER_USER_'+kind]=str(path)
        # Isolate Blender recovery and scratch files from the host.
        env['TMP'] = env['TEMP'] = str(self.folder)
        self.log=(self.folder/'worker.log').open('w',encoding='utf-8')
        if live:
            env['SY_RENDER_PREVIEW_UID'] = self.request['viewport']['uid']
            env['SY_RENDER_PREVIEW_TIMING'] = '1'
            # Instrumented GPU synchronization changes timing. QA only.
            if env.get('SY_ADDON_FOG_REFERENCE') == '1':
                env['SY_RENDER_FOG_REFERENCE']='1'
            if env.get('SY_ADDON_PHASE_REFERENCE') == '1':
                env['SY_RENDER_PHASE_REFERENCE']='1'
            if env.get('SY_ADDON_FULL_GRID') == '1':
                env['SY_RENDER_FULL_GRID']='1'
            if env.get('SY_ADDON_SEPARATE_GRIDS') == '1':
                env['SY_RENDER_SEPARATE_GRIDS']='1'
            if env.get('SY_ADDON_NO_DEPTH') == '1':
                env['SY_RENDER_DISABLE_DEPTH_LIMIT']='1'
            if env.get('SY_ADDON_PROFILE_GPU') == '1':
                env['SY_RENDER_GPU_TIMING'] = '1'
            if env.get('SY_ADDON_STATS') == '1':
                env['SY_RENDER_WORLD_TRACE_STATS'] = '1'
                env['SY_RENDER_VOLUME_MEMORY_STATS'] = '1'
            if env.get('SY_ADDON_PROFILE_BVH') == '1':
                env['SY_RENDER_WORLD_TRACE_STATS'] = '1'
                env['SY_RENDER_AUDIT_WORLD_BVH'] = '1'
        gpu_backend = 'opengl'
        if live and self.request['viewport'].get('backend') == 'VULKAN':
            gpu_backend = 'vulkan'
            if env.get('SY_ADDON_SOFTWARE_TREE') != '1':
                env['SY_RENDER_HW_QUERY'] = '1'
        if not live and self.request.get('lighting_core') and env.get('SY_ADDON_PROFILE_FINAL') == '1':
            env['SY_RENDER_PREVIEW_TIMING']='1'
        if gpu_backend == 'opengl' and (live or self.request.get('lighting_core')) and env.get('SY_ADDON_FUSED') != '1':
            env['SY_RENDER_GL_QUEUE']='1'
        flags = ['-noaudio','--no-window-focus','-p','-24000','-24000','640','480'] if live else ['--background']
        script = 'viewer.py' if live else 'worker.py'
        command = [str(exe), *flags, '--factory-startup', '--disable-autoexec',
                   '--gpu-backend', gpu_backend, '--python-exit-code', '1',
                   '--python', str(ROOT/script), '--', str(self.folder)]
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = subprocess.SW_HIDE
        self.launched = time.perf_counter()
        if live:
            env['SY_RENDER_PREVIEW_CLOCK'] = str(self.launched)
        self.process=subprocess.Popen(command,env=env,stdout=self.log,stderr=subprocess.STDOUT,
                                      startupinfo=info, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        ACTIVE_JOBS.add(self)

    def poll(self):
        if self.process is None:
            raise RuntimeError('SY render process has not started. Check the complete add-on installation.')
        return self.process.poll()

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:self.process.kill();self.process.wait(timeout=10)
        if self.log and not self.log.closed:self.log.close()
        ACTIVE_JOBS.discard(self)

    def result(self):
        if self.process is None:
            raise RuntimeError('SY render process has not started. Check the complete add-on installation.')
        self.stop()
        status=self.folder/'response.json'
        if self.process.returncode or not status.is_file():
            with (self.folder/'worker.log').open('rb') as log:
                log.seek(max(0, os.fstat(log.fileno()).st_size - 3500))
                text=log.read().decode('utf-8', errors='replace')
            raise RuntimeError('SY core failed. Log: '+str(self.folder/'worker.log')+'\n'+text)
        data=json.loads(status.read_text(encoding='utf-8'))
        valid = data.get('completed') and data.get('source_commit') == SOURCE_COMMIT
        if self.request.get('lighting_core'):
            manifest = json.loads((ROOT/'PACKAGE.json').read_bytes())
            valid = (valid and manifest['core_commit'] == SOURCE_COMMIT
                     and data.get('core_sha256') == manifest['files']['runtime/sy_preview.exe'])
        else:
            valid = valid and data.get('build_hash') == SOURCE_COMMIT[:12]
        if not valid:
            raise RuntimeError('Unexpected SY core version/result.')
        return data

    def cleanup(self):
        self.stop()
        if (not self.process or self.cancelled or self.process.returncode == 0 or
                (self.request['viewport'] and 'uid' in self.request['viewport'])) and not os.environ.get('SY_ADDON_KEEP_JOBS'):
            root=Path(tempfile.gettempdir()).resolve();target=self.folder.resolve()
            if target.parent==root and target.name.startswith('SY_Render_') and (target/'request.json').is_file():
                shutil.rmtree(target, ignore_errors=True)
