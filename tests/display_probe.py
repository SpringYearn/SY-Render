# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender GUI test only. Compare scene pixels, view_draw and final window."""
import bpy, os, sys, json, time, traceback
import gpu
import numpy as np
from pathlib import Path
from time import perf_counter as now

base=Path(os.environ['SY_TEST_ROOT'])
qa=base/'qa21'
name=os.environ['SY_LABEL']
mode=os.getenv('SY_MODE','base')
profile=os.getenv('SY_PROFILE','factory')
sys.path.insert(0,str(Path(__file__).parent))
if profile!='installed':
    sys.path.insert(0, str(Path(os.environ['SY_BASELINE']).parent if mode=='base' else base/'build'))
import sy_render as sy
from sy_render import engine
print('VERSION',bpy.app.version,sy.bl_info['version'],sy.__file__,flush=True)
c=bpy.context
c.preferences.view.show_splash=False
s=c.scene
if not hasattr(bpy.types.Scene,'sy_render'):
    sy.register()
if os.getenv('SY_DEMO'):
    assert s.render.engine=='SY_RENDER' and s.sy_render.viewport_samples==32
    assert s.sy_render.render_samples==64 and s.camera
    print('REOPEN_DEMO',len(s.objects),s.name,len(bpy.data.libraries),flush=True)
    assert not list(bpy.data.libraries)
s.render.engine='SY_RENDER'
if os.getenv('SY_LANG'):
    c.preferences.view.language=os.environ['SY_LANG']
if os.getenv('SY_SCENE'):
    from scenes import setup
    s=setup(os.environ['SY_SCENE'],qa)
    s.render.engine='SY_RENDER'
    bpy.ops.render.sy_render_preset(preset='CINEMATIC')
a=next(a for a in c.screen.areas if a.type=='VIEW_3D')
v=a.spaces.active
r=next(r for r in a.regions if r.type=='WINDOW')
rv=v.region_3d
win=c.window
if os.getenv('SY_SCENE') or os.getenv('SY_DEMO'):rv.view_perspective='CAMERA'
if os.getenv('SY_MESH'):
    bpy.ops.mesh.primitive_cube_add(size=2)
    bpy.ops.object.light_add(type='AREA',location=(2,-1,4))
    c.object.data.energy=350
    c.object.data.shape='DISK'
    c.object.data.size=3
if os.getenv('SY_FORCE_NAMES'):
    s.name='場景中文_測試'
    c.view_layer.name='視圖層'
print('CONFIG',len(s.objects),len(s.view_layers),v.shading.type, c.preferences.view.language,flush=True)
print('SCREEN',win.width,win.height,'region',r.x,r.y,r.width,r.height,'GPU',gpu.platform.renderer_get(),gpu.platform.backend_type_get(),flush=True)
start=now()
step=0
last=-1
since=start
previous=None
seen=[]
tagged=0
tags=float(os.environ.get('SY_TAGS','0'))
def screenshot(stage):
    file=str(qa/(name+'_'+stage+'.png'))
    with c.temp_override(window=win,area=a,region=r):
        bpy.ops.screen.screenshot(filepath=file)
    print('SCREENSHOT',stage,Path(file).stat().st_size,flush=True)

def finish():
    print('FINISH',round(now()-start,3),flush=True)
    engine.stop_all()
    bpy.ops.wm.quit_blender()

def check():
    global step,last,since,previous,tagged
    try:
        t=now()
        if t-start>int(os.getenv('SY_TIMEOUT','220')):
            raise TimeoutError(step)
        e=next((e for e in engine.ENGINES if getattr(e,'_region',None)==r.as_pointer()),None)
        live=e._live if e else None
        frame=e._drawn if e else None
        if int(t-start)//4>last:
            last=int(t-start)//4
            print('CLOCK',round(t-start,3),step,live.job.folder if live and live.job else None,e._error if e else '-', len(engine.LIVE),flush=True)
        if step>=1 and t-start<tags and t-tagged>.29:
            tagged=t
            s.world.node_tree.update_tag()
            a.tag_redraw()
        if step==2 and t-start>4 and not os.path.exists(str(qa/(name+'_phase.png'))):
            screenshot('phase')
        if e and e._error:raise RuntimeError(e._error)
        if frame and previous is not frame:
            print('IMAGE',round(t-start,3),frame['id'],frame['samples'],frame['final'],live.job.process.pid,flush=True)
            previous=frame
            if frame['final']:
                pixels=live.images.read(frame['serial']) if not frame.get('cached') else None
                if pixels is not None:
                    ar=pixels.reshape(-1,4)
                    print('PIXELS',ar[:,:3].min(),ar[:,:3].max(),ar[:,:3].std(),ar[:,3].mean(),flush=True)
                    if os.getenv('SY_DEMO'): assert np.isfinite(ar).all() and ar[:,:3].std()>.01
                    seen.append(frame['id'])
        if step==0 and t-since>.7:
            screenshot('solid')
            v.shading.type='RENDERED'
            step=1
            since=t
        elif step==1 and t-since>1:
            screenshot('loading')
            step=2
        elif step==2 and frame and frame['final'] and t-start>tags and live.last is frame and not live.reload_at:
            step=3
            since=t
        elif step==3 and t-since>.45:
            screenshot('ready')
            v.overlay.show_overlays=False
            a.tag_redraw()
            step=4
            since=t
        elif step==4 and t-since>.45:
            screenshot('clean')
            if rv.view_perspective=='CAMERA':
                rv.view_camera_zoom+=8
            else:
                rv.view_location.x+=1
            a.tag_redraw()
            step=5
            since=t
        elif step==5 and t-since>.65 and frame and frame['final'] and len(seen)>1 and live.last is frame and frame['id']==live.id:
            screenshot('pan')
            if os.getenv('SY_WORLD_TEST'):
                seen.clear()
                next(n for n in s.world.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value=(.38,.016,.02,1)
                step=6
                since=t
                a.tag_redraw()
            else:
                print('PASS_DISPLAY_CALLBACKS',flush=True)
                finish()
                return
        elif step==6 and frame and frame['final'] and live.last is frame and not live.reload_at and frame['sent']>=since:
            px=live.images.read(frame['serial']).reshape(-1,4)
            assert px[:,0].mean()>px[:,1].mean()*1.3
            screenshot('change')
            print('PASS_DISPLAY_CALLBACKS_AND_WORLD',flush=True)
            finish()
            return
        return .03
    except Exception:
        traceback.print_exc()
        finish()
bpy.app.timers.register(check,first_interval=.3)
