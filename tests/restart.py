# SPDX-License-Identifier: GPL-3.0-or-later
"""Clean restart, F12 pre-emption and real installed worker lifecycle."""
from pathlib import Path
import os, sys, traceback, json, time
import numpy as np
import bpy, OpenImageIO as oiio
import sy_render as sy
from sy_render import engine, backend, preview
root=Path(os.environ['SY_TEST_ROOT'])
sys.path.insert(0,str(Path(__file__).parent))
from scenes import setup
assert Path(sy.__file__).resolve().is_relative_to(root/'qa21')
assert sy.bl_info['version']==(0,2,4)
print('RESTARTED',sy.__file__,flush=True)
c=bpy.context
s=setup('fire',root/'qa21')
s.render.engine='SY_RENDER'
bpy.ops.render.sy_render_preset(preset='CINEMATIC')
s.view_layers[0].use_pass_z=True
s.frame_set(3)
s.sy_render.viewport_samples=8
s.sy_render.motion_drop=0
s.render.image_settings.file_format='OPEN_EXR'
s.render.image_settings.color_depth='32'
s.view_settings.view_transform='AgX'
volume=s.objects['Plume'].data
orig=volume.filepath
assert not preview.cache_warning(s)
assert preview.volume_path(volume,3).name=='plume_0003.vdb'
volume.filepath=str(root/'qa21'/'vdb'/'nonexistent_0001.vdb')
warn=preview.cache_warning(s)
assert warn and '0003' in warn[1],warn
volume.filepath=orig
print('MISSING OK',warn,flush=True)
area=next(a for a in c.screen.areas if a.type=='VIEW_3D')
v=area.spaces.active
rv=v.region_3d
v.overlay.show_overlays=False
v.shading.type='RENDERED'
rv.view_perspective='CAMERA'
started=time.perf_counter()
begin=started
state=0
reports=[]
outputs=[]
old=backend.Job.result
def capture(job):
    data=old(job)
    img=oiio.ImageInput.open(str(job.folder/'result.exr'))
    array=img.read_image()
    img.close()
    base=np.load(root/'qa21'/'fire_64_base.npy')
    print('F12',data['size'],data['settings']['render_samples'],data['settings']['volume_tile_size'],np.max(abs(array-base)),flush=True)
    outputs.append(array.copy())
    print('DIFF',np.count_nonzero(array!=base),float(np.mean(np.abs(array-base))),flush=True)
    reports.append((data['settings']['render_samples'],float(np.max(abs(array-base)))))
    return data
backend.Job.result=capture
def go(i):
    global state,begin
    state=i
    begin=time.perf_counter()
    print('STAGE',i,round(begin-started,2),'live',len(engine.LIVE),flush=True)
def finish():
    engine.stop_all()
    bpy.ops.wm.quit_blender()
def tick():
    try:
        t=time.perf_counter()
        dt=t-begin
        if dt>145:
            raise TimeoutError(state)
        e=next((e for e in engine.ENGINES if e._region),None)
        if e and e._error and state not in (4.5,5):
            raise ValueError(e._error)
        shown=e._drawn if e else None
        if state==0 and shown:
            assert shown['frame']==3 and shown['target']==8
            print('PREVIEW',shown['samples'],shown['target'],flush=True)
            rv.view_camera_zoom+=5
            area.tag_redraw()
            go(1)
        elif state==1 and shown and shown['id']>1:
            # F12 path while a freshly changed view is still refining.
            assert bpy.ops.render.render()=={'FINISHED'}
            assert reports[-1][0]==64
            v.shading.type='SOLID'
            assert bpy.ops.render.render()=={'FINISHED'}
            diff=np.abs(outputs[0]-outputs[1])
            print('SAME SESSION COMPARISON',float(np.max(diff)),np.count_nonzero(diff),float(np.mean(diff)),flush=True)
            v.shading.type='RENDERED'
            assert s.sy_render.viewport_samples==8 and s.sy_render.render_samples==64
            assert s.sy_render.volume_tile_size=='4' and s.sy_render.volume_tile_size_viewport=='8'
            assert np.array_equal(outputs[0], outputs[1]), 'F12 output changed after closing preview'
            assert not engine.LIVE and not backend.ACTIVE_JOBS
            print('POST_F12',len(engine.LIVE),len(backend.ACTIVE_JOBS),flush=True)
            area.tag_redraw()
            go(2)
        elif state==2 and shown and shown['final']:
            s.sy_render.render_samples=7
            s.sy_render.follow_final=True
            go(3)
        elif state==3 and shown and shown['final'] and shown['samples']==7:
            assert e._live.key['settings']['volume_tile_size_viewport']=='4'
            print('FOLLOW',e._live.key['samples'],flush=True)
            # Simulate a lost isolated process. On Vulkan the first failure
            # must recover automatically with no change to scene preferences.
            next_step = 4 if e._live.backend == 'VULKAN' else 4.5
            e._live.job.process.terminate()
            go(next_step)
        elif state==4 and e and shown and e._live and e._fallback:
            assert e._live.backend == 'OPENGL' and e._live.last is shown
            assert s.sy_render.preview_device == 'AUTO'
            assert shown['target'] == 7
            print('PASS_AUTOMATIC_OPENGL_RETRY', flush=True)
            e._live.job.process.terminate()
            go(4.5)
        elif state==4.5 and e and e._error:
            print('CRASH RECOVERY',e._error.splitlines()[0],flush=True)
            bpy.ops.render.sy_resync()
            area.tag_redraw()
            go(5)
        elif state==5 and shown:
            v.shading.type='SOLID'
            s.render.engine='BLENDER_EEVEE_NEXT'
            go(6)
        elif state==6 and dt>.45:
            assert not engine.LIVE
            s.render.engine='CYCLES'
            assert s.render.engine=='CYCLES'
            s.render.engine='SY_RENDER'
            s.sy_render.follow_final=False
            v.shading.type='RENDERED'
            go(7)
        elif state==7 and shown:
            assert engine.LIVE
            print('LOAD_PRE',flush=True)
            bpy.app.timers.register(check_reload,first_interval=.5,persistent=True)
            bpy.ops.wm.read_homefile(use_empty=True)
            return
        return .01
    except Exception:
        traceback.print_exc()
        finish()
def check_reload():
    try:
        assert not engine.LIVE and not backend.ACTIVE_JOBS
        assert bpy.ops.preferences.addon_disable(module='sy_render')=={'FINISHED'}
        assert not hasattr(bpy.types.Scene,'sy_render')
        assert not bpy.app.timers.is_registered(engine.tick)
        print('PASS_RESTART_F12_STOP_REOPEN_DISABLE',flush=True)
    except Exception:
        traceback.print_exc()
    finish()
bpy.app.timers.register(tick,first_interval=.1)
