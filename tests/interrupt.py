# SPDX-License-Identifier: GPL-3.0-or-later
"""Move while SY is submitting an expensive batch. Compare with a fresh final pose."""
import os, sys, json, time, traceback
from pathlib import Path
from time import perf_counter as now
import bpy
import numpy as np
from mathutils import Quaternion, Vector
root=Path(os.environ['SY_TEST_ROOT'])
qa=root/'qa21'
label=os.environ['SY_LABEL']
mode=os.environ['SY_MODE']
sys.path.insert(0,str(Path(__file__).parent))
from scenes import setup
if mode=='package':
    sys.path.insert(0,str(qa/'zip-profile'/'scripts'/'addons'))
elif mode in ('v022','v023','v024','v025'):
    sys.path.insert(0,str(Path(os.environ['SY_BASELINE']).parent))
else:
    sys.path.insert(0,str(root/'build'))
import sy_render
from sy_render import engine
sy_render.register()
c=bpy.context
scene=setup(os.environ['SY_SCENE'],qa)
scene.render.engine='SY_RENDER'
bpy.ops.render.sy_render_preset(preset='CINEMATIC')
p=scene.sy_render
p.viewport_samples=32
if os.getenv('SY_TILE'):
    p.volume_tile_size_viewport = os.environ['SY_TILE']
a=next(a for a in c.screen.areas if a.type=='VIEW_3D')
v=a.spaces.active
r=next(r for r in a.regions if r.type=='WINDOW')
v.overlay.show_overlays=False
v.shading.use_scene_lights_render=v.shading.use_scene_world_render=True
rv=v.region_3d
rv.view_location=Vector((0,0,1.35))
rv.view_distance=5.6
rot=scene.camera.matrix_world.to_quaternion()
rv.view_rotation=rot
v.shading.type='RENDERED'
started=now()
step=0
times=[]
info=dict(errors=[],size=[r.width,r.height])
last=None
def finish():
    v.shading.type='SOLID'
    (qa/(label+'.json')).write_text(json.dumps(info))
    print('INTERRUPT_RESULT',json.dumps(info),flush=True)
    sy_render.unregister()
    bpy.ops.wm.quit_blender()
def tick():
    global step,begin,old,last
    try:
        t=now()
        if t-started>295: raise TimeoutError(step)
        e=next((e for e in engine.ENGINES if getattr(e,'_region',0)==r.as_pointer()),None)
        if e and e._error:raise RuntimeError(e._error)
        if not e or not e._live or not e._drawn:return .008
        live=e._live
        d=e._drawn
        if d is not last:
            print('SHOWN',step,d['id'],d['samples'],d['final'],d.get('interrupted'),round(t-started,3),flush=True)
            last=d
        if step==0 and d['final'] and d['id']==live.id:
            rv.view_rotation=Quaternion((0,0,1),.3) @ rot
            a.tag_redraw()
            old=d['id']
            step=1
        elif step==1 and d['id']>old and d['samples']==1:
            begin=t
            old=d['id']
            step=2
        elif step==2:
            assert d['id']==old and not d['final']
            # Do not wait a fixed second on faster devices. Interrupt a live native
            # batch after it started, before it can submit every refinement sample.
            submitted = live.submitting() if hasattr(live, 'submitting') else None
            if submitted is not None:
                if not 2 <= submitted < p.viewport_samples - 1:
                    return .003
            elif t-begin < 1.15:
                return .005
            info['submitted_before']=submitted
            info['first_pose']=old
            begin=t
            rv.view_rotation=Quaternion((0,0,1),2) @ rot
            a.tag_redraw()
            step=3
        elif step==3 and d['id']>old and d['id']==live.id:
            info['next_seconds']=t-begin
            info['interrupted']=d.get('interrupted',0)
            info['samples_first']=d['samples']
            if mode!='v022':assert info['interrupted']>=1,info
            assert not d.get('cached')
            step=4
        elif step==4 and d['id']==live.id and d['final']:
            assert d['samples']==32 and not d.get('cached')
            assert p.viewport_samples==32 and p.render_samples==64
            info['settled']=t-begin
            raw=live.images.read(d['serial'])
            assert raw is not None and np.isfinite(raw).all()
            np.save(str(qa/label)+'_settle_raw.npy',raw)
            info['samples_final']=d['samples']
            assert all(not (m['id']==old and m['final']) for m,_ in live.cache.entries.values())
            info['pass']=True
            finish()
            return
        return .005
    except Exception:
        info['errors'].append(traceback.format_exc())
        finish()
bpy.app.timers.register(tick,first_interval=.02)
