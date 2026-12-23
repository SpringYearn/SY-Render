# SPDX-License-Identifier: GPL-3.0-or-later
"""F12 regression for the optional native lighting response, in official Blender."""
import json
import os
import sys
from pathlib import Path
from time import perf_counter

import bpy
import numpy as np
import OpenImageIO as oiio

root = Path(os.environ['SY_TEST_ROOT'])
target = root / 'qa21'
sys.path.insert(0, os.environ.get('SY_CANDIDATE',str(root / 'build')))
sys.path.insert(0, os.environ.get('SY_TEST_SCRIPTS',str(Path(__file__).parent)))
import sy_render
from scenes import setup

sy_render.register()
scene = setup(os.environ.get('SY_SCENE','fog'), target)
scene.render.engine = 'SY_RENDER'
assert bpy.ops.render.sy_render_preset(preset='CINEMATIC') == {'FINISHED'}
props = scene.sy_render
fields = ('finish_reflection', 'finish_shadow', 'finish_fog', 'finish_dispersion')
assert not any(getattr(props, f) for f in fields)
scene.frame_set(3)
scene.render.image_settings.file_format = 'OPEN_EXR'
scene.render.image_settings.color_depth = '32'
scene.render.resolution_percentage = int(os.environ.get('SY_SCALE', 100))
props.render_samples = int(os.environ.get('SY_FINAL', 64))
scene.view_settings.view_transform = 'AgX'
props.viewport_samples = 31
scene.view_layers[0].use_pass_z = True
jobs = []
original_result = sy_render.backend.Job.result
def collect(job):
    result = original_result(job)
    jobs.append((job,result))
    return result
sy_render.backend.Job.result = collect
saved = (props.render_samples, props.viewport_samples, props.volume_tile_size,
         props.volume_tile_size_viewport, scene.frame_current)
label = os.environ['SY_LABEL']
report = {}
for mode in os.getenv('SY_VARIANTS','off reflection shadow fog on restored').split():
    assert bpy.ops.render.sy_render_finish(original=(mode!='on')) == {'FINISHED'}
    if mode not in ('off','on','restored'):
        prop = 'finish_' + mode
        assert prop in fields
        setattr(props, prop, 1.0)
    gains = [getattr(props, f) for f in fields]
    start = perf_counter()
    print('RUN',mode,gains,flush=True)
    assert bpy.ops.render.render() == {'FINISHED'}
    elapsed = perf_counter() - start
    assert saved == (props.render_samples, props.viewport_samples, props.volume_tile_size,
                     props.volume_tile_size_viewport, scene.frame_current)
    job, result = jobs[-1]
    assert bool(job.request.get('lighting_core')) == any(gains)
    assert int(result['settings']['render_samples']) == saved[0]
    assert result['settings']['volume_tile_size'] == saved[2]
    img = oiio.ImageInput.open(str(job.folder/'result.exr'))
    if not img:
        raise RuntimeError(oiio.geterror())
    channels = list(img.spec().channelnames)
    image = np.array(img.read_image(),copy=True)
    img.close()
    assert np.isfinite(image).all() and image.shape[:2] == tuple(reversed(result['size']))
    indices = [next(i for i,c in enumerate(channels) if c.endswith('Combined.'+x))
               for x in 'RGB']
    rgb = image[:,:,indices]
    if mode=='off':
        ref = image
        ref_rgb = rgb
        assert rgb.max()>.1
    diff = np.abs(rgb-ref_rgb)
    if mode=='restored':
        assert np.array_equal(ref,image)
    if mode == 'on' or (mode == 'dispersion' and os.environ.get('SY_SCENE') == 'prism'):
        assert np.any(diff > 1e-5), 'The selected lighting path did not affect its test fixture'
    out = target/(label+'_'+mode)
    np.save(str(out)+'.npy',image)
    scene.render.image_settings.file_format='PNG'
    bpy.data.images['Render Result'].save_render(str(out)+'.png',scene=scene)
    scene.render.image_settings.file_format='OPEN_EXR'
    report[mode] = dict(gains=gains, samples=saved[0], image_size=result['size'],
                        mean_abs=float(diff.mean()), max_abs=float(diff.max()),
                        changed=int(np.any(diff>1e-6,axis=2).sum()),
                        mean_rgb=[float(x) for x in rgb.mean(axis=(0,1))],
                        native_s=result['native_seconds'], wall_s=elapsed)
    print('DONE',mode,report[mode],flush=True)
    (target/(label+'.json')).write_text(json.dumps(report,indent=2))
sy_render.unregister()
print('PASS lighting', label, flush=True)
