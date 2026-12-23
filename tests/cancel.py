# SPDX-License-Identifier: GPL-3.0-or-later
"""Run only in the isolated GUI test for the render break path."""
import bpy, os, traceback, time, threading
from pathlib import Path
root=Path(os.environ['SY_TEST_ROOT'])
assert Path(bpy.utils.user_resource('SCRIPTS')).resolve().is_relative_to(root/'qa21')
# This test must see actual cleanup, even in a diagnostic harness.
os.environ.pop('SY_ADDON_KEEP_JOBS', None)
if os.environ.get('SY_DEV_TEST'):
    import sys
    sys.path.insert(0,str(root/'build'))
    import sy_render
    sy_render.register()
elif not hasattr(bpy.types.Scene,'sy_render'):
    bpy.ops.preferences.addon_enable(module='sy_render')
import sy_render
from sy_render import engine, backend
assert Path(sy_render.__file__).resolve().is_relative_to(root)
c=bpy.context
s=c.scene
s.render.engine='SY_RENDER'
c.preferences.view.render_display_type='NONE'
s.render.resolution_percentage=24
s.sy_render.render_samples=160
s.sy_render.viewport_samples=2
state=0
start=time.perf_counter()
cancelled=[]
complete=[]
def cancel(*_):
    cancelled.append(True)
    print('CANCELLED',flush=True)
def success(*_):
    complete.append(True)
    print('COMPLETE',flush=True)
bpy.app.handlers.render_cancel.append(cancel)
bpy.app.handlers.render_complete.append(success)
requested=threading.Event()
def break_for_test(self):
    return requested.is_set()
# Inject only at the host polling boundary. No real system keystrokes.
engine.cancelled=break_for_test
sent=0
def tick():
    global state,sent,job_folder,first_job
    try:
        if time.perf_counter()-start>75:
            raise TimeoutError(state)
        if state==0:
            result=bpy.ops.render.render('INVOKE_DEFAULT')
            print('START',result,flush=True)
            state=1
        elif state==1 and complete:
            raise RuntimeError("UI timers were blocked; unable to inject Escape")
        elif state==1 and backend.ACTIVE_JOBS:
            job=next(iter(backend.ACTIVE_JOBS))
            if time.monotonic()-job.started<.7:
                return .05
            job_folder=job.folder
            first_job=job
            requested.set()
            sent=time.perf_counter()
            print('CANCEL REQUEST',len(backend.ACTIVE_JOBS),flush=True)
            state=2
        elif state==2 and not bpy.app.is_job_running('RENDER'):
            requested.clear()
            print('BLENDER_CALLBACKS',len(cancelled),len(complete),flush=True)
            assert job_folder and not job_folder.exists()
            assert first_job.cancelled
            assert first_job.process.returncode != 0
            complete.clear()
            assert not engine.LIVE and not backend.ACTIVE_JOBS
            print('WORKER_RELEASED',round(time.perf_counter()-sent,3),flush=True)
            s.sy_render.render_samples=7
            assert bpy.ops.render.render()=={'FINISHED'}
            assert complete and not backend.ACTIVE_JOBS
            assert s.sy_render.render_samples==7 and s.sy_render.viewport_samples==2
            print('PASS_CANCEL_AND_RENDER',flush=True)
            bpy.ops.wm.quit_blender()
            return
        return .05
    except Exception:
        traceback.print_exc()
        engine.stop_all()
        bpy.ops.wm.quit_blender()
bpy.app.timers.register(tick,first_interval=.25)
