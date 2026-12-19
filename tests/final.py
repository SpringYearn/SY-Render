# SPDX-License-Identifier: GPL-3.0-or-later
"""Run inside clean factory-startup official Blender in background."""
import importlib.util
import bpy, json, os, sys, time, hashlib
from pathlib import Path
import numpy as np
import OpenImageIO as oiio
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from scenes import setup
root = Path(os.environ['SY_TEST_ROOT'])
sys.path.insert(0, str(Path(os.environ.get('SY_CANDIDATE',root/'build'))))
import sy_render
from sy_render import backend
sy_render.register()
s = setup(os.environ['SY_SCENE'],root/'qa21')
s.render.engine = 'SY_RENDER'
bpy.ops.render.sy_render_preset(preset='CINEMATIC')
s.sy_render.viewport_samples = 8
s.view_layers[0].use_pass_z=True
s.frame_set(3)
s.render.image_settings.file_format='OPEN_EXR'
s.render.image_settings.color_depth='32'
s.render.resolution_percentage = int(os.environ.get('SY_SCALE', 100))
s.sy_render.render_samples=int(os.environ.get('SY_FINAL',64))
s.view_settings.view_transform='AgX'
target=root/'qa21'
label=os.environ['SY_SCENE']+'_'+str(s.sy_render.render_samples)
jobs=[]
spec=importlib.util.spec_from_file_location('base_backend',Path(os.environ['SY_BASELINE'])/'backend.py')
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
original={base.Job:base.Job.result,backend.Job:backend.Job.result}
os.environ['SY_ADDON_KEEP_JOBS']='1'
def capture(job):
    result=original[type(job)](job)
    jobs.append((job,result,time.perf_counter()))
    return result
base.Job.result=backend.Job.result=capture
addon=backend.ROOT
current={}
for tag in os.environ.get('SY_VARIANTS','base new').split():
    # Same host. Original unmodified 0.2.0 core/worker vs candidate core/worker.
    sy_render.engine.Job=base.Job if tag=='base' else backend.Job
    s.sy_render.viewport_samples=8 if tag=='base' else 19
    s.sy_render.motion_drop=0 if tag=='base' else 25
    old=(s.sy_render.render_samples,s.sy_render.volume_tile_size,s.frame_current)
    start=time.perf_counter()
    print('RUN',label,tag,flush=True)
    bpy.ops.render.render()
    finish=time.perf_counter()
    job,data,returned=jobs[-1]
    assert old==(s.sy_render.render_samples,s.sy_render.volume_tile_size,s.frame_current)
    assert data['settings']['render_samples']==old[0] and data['settings']['volume_tile_size']==old[1]
    path=target/(label+'_'+tag)
    img=oiio.ImageInput.open(str(job.folder/'result.exr'))
    array=np.array(img.read_image(),copy=True)
    img.close()
    assert np.all(np.isfinite(array)) and array.shape[:2]==tuple(reversed(data['size']))
    np.save(str(path)+'.npy',array)
    s.render.image_settings.file_format='PNG'
    bpy.data.images['Render Result'].save_render(str(path)+'.png',scene=s)
    s.render.image_settings.file_format='OPEN_EXR'
    report=dict(tag=tag,scene=label,size=data['size'],channels=data['channels'],native=data['native_seconds'],
            total=finish-start,read=finish-returned,job=str(job.folder),hash=hashlib.sha256(array).hexdigest())
    Path(str(path)+'.json').write_text(json.dumps(report,indent=2))
    print('DONE',report,flush=True)
    current[tag]=array
if set(current)=={'base','new'}:
    delta=np.abs(current['new']-current['base'])
    print('DELTA',float(np.max(delta)),int(np.count_nonzero(delta)),array.size,flush=True)
backend.ROOT=addon
sy_render.unregister()
