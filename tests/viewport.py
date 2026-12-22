# SPDX-License-Identifier: GPL-3.0-or-later
"""Official Blender GUI, test process only. POST_PIXEL counts presented poses."""
from pathlib import Path
import os, sys, time, traceback, json, subprocess, threading
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from time import perf_counter as now
import gpu


root = Path(os.environ['SY_TEST_ROOT'])
sys.path.insert(0,str(Path(__file__).parent))
from scenes import setup
mode = os.environ.get('SY_MODE', 'new')
kind = os.environ.get('SY_SCENE', 'glass')
label = os.environ.get('SY_LABEL', 'run')
dst = root/'qa21'/label
if mode=='package':
    sys.path.insert(0,str(root/'qa21'/'zip-profile'/'scripts'/'addons'))
elif mode in ('base','v020','v022','eevee'):
    sys.path.insert(0,str(Path(os.environ['SY_BASELINE']).parent))
elif mode != 'installed':
    sys.path.insert(0,str(root/'build'))
import sy_render
from sy_render import engine
if mode != 'installed':
    if mode == 'package':
        assert sy_render.bl_info['version']==(0,2,3)
        print('Testing',sy_render.__file__,flush=True)
    if mode not in ('eevee','base'):
        original_draw = engine.SYRenderEngine.view_draw
        def read_frame(self,context,graph):
            prev = self._drawn
            original_draw(self,context,graph)
            if (self._drawn and self._drawn != prev and self._drawn['final']
                    and state not in ('move','review','reverse','smooth')):
                grab(state+'_draw')
        engine.SYRenderEngine.view_draw = read_frame
    sy_render.register()
else:
    assert hasattr(bpy.types.Scene,'sy_render') and sy_render.bl_info['version']==(0,2,3)
c = bpy.context
s = setup(kind, root/'qa21')
s.render.engine = 'SY_RENDER'
bpy.ops.render.sy_render_preset(preset='CINEMATIC')
s.sy_render.viewport_samples = int(os.getenv('SY_SAMPLES','32'))
variant = os.getenv('SY_TEST_VARIANT','')
if variant:
    assert mode in ('package','v022') and kind=='glass'
    if variant=='nogi':
        s.sy_render.use_fast_gi = False
    elif variant=='norays':
        s.sy_render.use_raytracing = False
    elif variant=='plane':
        probe = bpy.data.lightprobes.new('Test Plane', 'PLANE')
        obj = bpy.data.objects.new('Test Plane', probe)
        s.collection.objects.link(obj)
        obj.location = (0, 0, .001)
        obj.scale = (6, 6, 6)
    else:
        raise ValueError(variant)
    print('VARIANT',variant,flush=True)
if mode == 'eevee':
    s.render.engine = 'BLENDER_EEVEE_NEXT'
    s.eevee.volumetric_tile_size = str(s.sy_render.volume_tile_size_viewport)
    s.eevee.taa_samples = s.sy_render.viewport_samples
elif mode != 'base':
    s.sy_render.motion_drop = int(os.getenv('SY_DROP','25'))
if os.getenv('SY_TILE'):
    s.sy_render.volume_tile_size_viewport=os.environ['SY_TILE']
    if mode=='eevee':
        s.eevee.volumetric_tile_size=os.environ['SY_TILE']
a = next(a for a in c.screen.areas if a.type=='VIEW_3D')
v = a.spaces.active
r = next(r for r in a.regions if r.type=='WINDOW')
rv = v.region_3d
v.overlay.show_overlays = False
v.shading.use_scene_lights_render = v.shading.use_scene_world_render = True
rv.view_location = Vector((0,0,1.35))
rv.view_distance = 5.6
rot = s.camera.matrix_world.to_quaternion()
rv.view_rotation = rot
state = 'warm'
eid = None
last = None
start = now()
since = start
max_seconds = int(os.environ.get('SY_TIMEOUT','680'))
poses = []
shown = []
frames = []
details = []
errors = []
memory = []
peak_stop = threading.Event()
previous_tex = None
initial = False
missing = 0
pixel_log = {}
isnew = mode not in ('eevee','base')
do_edits = bool(int(os.getenv('SY_EDITS', '0')))
duration = float(os.getenv('SY_DURATION','3.5'))
def monitor():
    # GPU total includes all desktop applications, not per-process VRAM.
    while not peak_stop.is_set():
        try:
            res=subprocess.check_output(['nvidia-smi.exe','--query-gpu=memory.used','--format=csv,noheader,nounits'],creationflags=subprocess.CREATE_NO_WINDOW)
            memory.append([now(),int(res.strip().splitlines()[0])])
        except Exception:
            return
        peak_stop.wait(.35)
threading.Thread(target=monitor,daemon=True).start()

def grab(name):
    try:
        buf=gpu.state.active_framebuffer_get().read_color(0,0,r.width,r.height,4,0,'FLOAT')
        buf.dimensions=r.width*r.height*4
        arr=np.frombuffer(buf,np.float32).reshape((r.height,r.width,4)).copy()
        pixel_log[name]=[float(arr[:,:,0:3].mean()),float(arr[:,:,:3].max())]
        np.save(str(dst)+'_'+name+'.npy',arr)
    except Exception:
        traceback.print_exc()

def post():
    global last, initial, previous_tex, eid, missing
    if bpy.context.region!=r or state=='done':
        return
    t=now()
    if mode=='eevee':
        if not initial and t-start>4:
            initial=True
        if state=='move' and poses and len(poses)!=last:
            last=len(poses)
            shown.append([last,poses[-1],t,1])
        if state=='settle' and t-since>.65 and 'final' not in pixel_log:
            grab('final')
        return
    e=next((e for e in engine.ENGINES if getattr(e,'_texture',None) is not None),None)
    if not e:return
    if mode=='base':
        if previous_tex is not e._texture:
            previous_tex=e._texture
            if not initial:
                initial=True
                details.append(dict(first=t-start))
            elif state=='move':
                shown.append([len(shown)+1,None,t,s.sy_render.viewport_samples])
            elif state=='settle':
                grab('final')
        return
    if e._drawn is None or e._drawn is last:
        return
    last=e._drawn
    initial=True
    if last['final'] and state in ('warm','settle') and last['sent']>=since and not last.get('cached'):
        raw=e._live.images.read(last['serial'])
        if raw is not None:np.save(str(dst)+'_'+state+'_raw.npy',raw)
    data={**last,'present':t,'phase':state,'pid':e._live.job.process.pid,'revision':e._live.revision}
    details.append(data)
    if state=='move' and last['id']!=eid and last['sent']>=since:
        eid=last['id']
        # Match input time to pose when possible. Render issue time separately.
        sent=next((ts for ts in reversed(poses) if ts<=last['sent']),last['sent'])
        shown.append([eid,sent,t,last['samples']])
    if state in ('review','reverse','smooth'):
        frames.append([state,last['frame'],s.frame_current,t])
    if (last['final'] and last is e._live.last and last['sent'] >= since
            and state in ('warm','settle','material','light','object','seek','camera','resync')
            and state not in pixel_log):
        grab(state)
    if state=='settle' and last['final'] and last['id']==e._live.id and last['sent']>=since:
        pixel_log['final']=pixel_log.get('settle')

handler=bpy.types.SpaceView3D.draw_handler_add(post,(), 'WINDOW','POST_PIXEL')
def goto(st):
    global state,since
    state=st
    since=now()
    print('STATE',state,round(since-start,3),len(poses),len(shown),flush=True)

def done():
    global state
    state='done'
    bpy.types.SpaceView3D.draw_handler_remove(handler,'WINDOW')
    peak_stop.set()
    v.shading.type='SOLID'
    a.tag_redraw()
    bpy.app.timers.register(finish,first_interval=.55)

def finish():
    alive=len(getattr(engine,'LIVE',()))
    print('active',[(getattr(i,'region',0),i.job.process.pid) for i in getattr(engine,'LIVE',())],
          v.shading.type,flush=True)
    if alive:errors.append('active after solid')
    times=[(t-st)*1000 for _,st,t,_ in shown if st is not None]
    info=dict(mode=mode,kind=kind,size=[r.width,r.height],seconds=duration,
        count=len(shown),input=len(poses),fps=len(shown)/duration,
        latency=np.percentile(times,[50,95]).tolist() if times else None,
        peak=max([m[1] for m in memory],default=0),alive=alive,errors=errors,pixels=pixel_log)
    print('RESULT',json.dumps(info),flush=True)
    Path(str(dst)+'.json').write_text(json.dumps(dict(**info,poses=poses,shown=shown,details=details,frames=frames,memory=memory,start=start)))
    if mode!='installed':sy_render.unregister()
    bpy.ops.wm.quit_blender()

def tick():
    global missing
    try:
        t=now()
        dt=t-since
        if t-start>max_seconds:
            raise TimeoutError(state)
        e=next((e for e in engine.ENGINES if getattr(e,'_region',None)),None)
        if isnew and e and e._error:
            raise ValueError(e._error)
        if len(details)>0 and len(details)%20==0 and missing!=len(details):
            missing=len(details)
            print('progress',state,missing,flush=True)
        if state=='warm':
            if initial and (not isnew or 'warm' in pixel_log) and dt>1.2:
                goto('move')
            elif mode=='eevee':
                a.tag_redraw()
        elif state=='move':
            if dt>=duration:
                rv.view_rotation=Quaternion((0,0,1),duration*.5) @ rot
                goto('settle')
                a.tag_redraw()
            else:
                rv.view_rotation=Quaternion((0,0,1),dt*.5) @ rot
                poses.append(now())
                a.tag_redraw()
        elif state=='settle':
            if mode=='eevee':a.tag_redraw()
            if ('final' in pixel_log and (mode!='base' or dt>12)) or (mode=='base' and dt>25):
                if not do_edits:
                    done()
                    return
                obj=s.objects['Hero']
                obj.location.x+=.65
                goto('object')
        elif state=='object' and state in pixel_log:
            s.objects['Rim'].data.energy=125
            goto('light')
        elif state=='light' and state in pixel_log:
            p=s.objects['Hero'].active_material.node_tree.nodes.get('Principled BSDF')
            p.inputs['Base Color'].default_value=(.03,.5,.05,1)
            p.inputs['Roughness'].default_value=.46
            goto('material')
        elif state=='material' and state in pixel_log:
            if s.frame_current!=1:s.frame_set(1)
            assert bpy.ops.render.sy_frame_review(direction=1)=={'FINISHED'}
            goto('review')
        elif state in ('review','reverse'):
            seen=[i[1] for i in frames if i[0]==state]
            unique=[k for j,k in enumerate(seen) if not j or seen[j-1]!=k]
            if dt>40:raise ValueError((state,unique))
            if len(unique)>=8:
                direction=1 if state=='review' else -1
                assert all((b-a)%6==direction%6 for a,b in zip(unique,unique[1:])),unique
                bpy.ops.render.sy_frame_review(direction=0)
                if direction==1:
                    bpy.ops.render.sy_frame_review(direction=-1)
                    goto('reverse')
                else:
                    bpy.ops.screen.animation_play()
                    goto('smooth')
        elif state=='smooth' and dt>3.0:
            bpy.ops.screen.animation_cancel(restore_frame=False)
            s.frame_set(2)
            s.frame_set(6)
            s.frame_set(3)
            goto('seek')
        elif state=='seek' and state in pixel_log:
            assert last['frame']==3
            rv.view_perspective='CAMERA'
            a.tag_redraw()
            goto('camera')
        elif state=='camera' and state in pixel_log:
            bpy.ops.render.sy_resync()
            goto('resync')
        elif state=='resync' and state in pixel_log:
            done()
            return
        return .008
    except Exception:
        errors.append(traceback.format_exc())
        print(errors[-1],flush=True)
        done()
print('START',kind,mode,r.width,r.height,flush=True)
v.shading.type='RENDERED'
bpy.app.timers.register(tick,first_interval=.01)
