# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure the exact same camera poses with real presentation, including invalidation."""
import sys, os, traceback, time, json, hashlib
from pathlib import Path
import bpy
from mathutils import Vector, Quaternion
now = time.perf_counter
root = Path(os.environ['SY_TEST_ROOT'])
qa = root / 'qa21'
label = os.environ['SY_LABEL']
mode = os.environ['SY_MODE']
scene = os.environ['SY_SCENE']
sys.path.insert(0, str(Path(__file__).parent))
from scenes import setup
if mode=='package':
    sys.path.insert(0,str(root/'qa21'/'zip-profile'/'scripts'/'addons'))
elif mode != 'installed':
    sys.path.insert(0,str(Path(os.environ['SY_BASELINE']).parent if mode in ('v020','v022','v023','v024','v025') else root/'build'))
import sy_render
from sy_render import engine
if mode != 'installed':
    sy_render.register()
if mode=='package':
    assert sy_render.bl_info['version']==(0,2,6)
    print('SOURCE',sy_render.__file__,flush=True)
s=setup(scene,qa)
s.render.engine='SY_RENDER'
bpy.ops.render.sy_render_preset(preset='CINEMATIC')
s.sy_render.viewport_samples=32
a=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
v=a.spaces.active
r=next(r for r in a.regions if r.type=='WINDOW')
rv=v.region_3d
v.overlay.show_overlays=False
rv.view_location=Vector((0,0,1.35))
rv.view_distance=5.6
rot=s.camera.matrix_world.to_quaternion()
rv.view_rotation=rot
v.shading.type='RENDERED'
n=int(os.getenv('SY_STOPS','6'))
start=since=now()
j=-1
results=[]
sent=False
current=None
fail=[]
complete=bool(int(os.getenv('SY_FULL','0')))
def post():
    global current
    if bpy.context.region!=r or current is not None:
        return
    e=next((e for e in engine.ENGINES if getattr(e,'_region',None)==r.as_pointer()),None)
    if e and e._drawn and e._live and e._drawn is e._live.last and e._drawn['id']==e._live.id:
        d=e._drawn
        if d['sent']>=since and (d['final'] or (j>=0 and j<2*n and not complete)):
            current=(now(),d)
handler=bpy.types.SpaceView3D.draw_handler_add(post,(),'WINDOW','POST_PIXEL')
def finish():
    bpy.types.SpaceView3D.draw_handler_remove(handler,'WINDOW')
    v.shading.type='SOLID'
    rec=dict(kind=scene,version=sy_render.bl_info['version'],mode=mode,full=complete,
             size=[r.width,r.height],results=results,errors=fail)
    (qa/(label+'.json')).write_text(json.dumps(rec))
    if mode!='installed':
        sy_render.unregister()
    bpy.ops.wm.quit_blender()
def tick():
    global j, since, current
    try:
        if now()-start>260: raise TimeoutError(j)
        if not current:return .005
        t,d=current
        current=None
        record=dict(step=j,seconds=t-since,cached=d.get('cached',False),samples=d['samples'],final=d['final'])
        if mode!='v020' and j>=0:
            e=next(e for e in engine.ENGINES if getattr(e,'_region',None)==r.as_pointer())
            pair=e._live.cache.get(e._live.pose)
            if pair and (record['cached'] or complete):
                record['sha256']=hashlib.sha256(pair[1]).hexdigest()
        results.append(record)
        print('SHOWN',record,flush=True)
        if 0<=j<n: assert not record['cached']
        if n<=j<2*n and mode!='v020':
            assert record['cached'] and record['samples']==results[j-n+1]['samples']
            if complete:
                assert record['sha256']==results[j-n+1]['sha256']
        if j==2*n:
            assert not record['cached'] and d['final']
            print('PASS_REVISIT_AND_EDIT',flush=True)
            finish()
            return
        j+=1
        since=now()
        if j==2*n:
            s.objects['Hero'].location.x+=.55
        rv.view_rotation=Quaternion((0,0,1),.14*(1+j%n)) @ rot
        a.tag_redraw()
        return .005
    except Exception:
        fail.append(traceback.format_exc())
        print(fail[-1],flush=True)
        finish()
bpy.app.timers.register(tick,first_interval=.03)
