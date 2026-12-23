# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate original, asset-free demo scenes using a disposable Blender profile."""
from pathlib import Path
import sys, os, bpy
from mathutils import Vector
root=Path(os.environ['SY_TEST_ROOT'])
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(root/'qa21'/'zip-profile'/'scripts'/'addons'))
from scenes import node_of, setup, aim
import sy_render
assert sy_render.bl_info['version']==(0,2,4)
sy_render.register()
kind=os.environ['SY_SCENE']
assert kind in ('glass','studio')
s=setup('glass',root/'qa21')
s.render.engine='SY_RENDER'
bpy.ops.render.sy_render_preset(preset='CINEMATIC')
s.render.resolution_x,s.render.resolution_y=960,540
s.render.use_stamp_filename = False
s.camera.data.lens=54
aim(s.camera, (0,0,1.12))
bpy.context.view_layer.update()
s.sy_render.viewport_samples,s.sy_render.render_samples=32,64
if kind=='studio':
    fog=s.world.node_tree.nodes.new('ShaderNodeVolumeScatter')
    fog.inputs['Density'].default_value=.024
    fog.inputs['Anisotropy'].default_value=.22
    s.world.node_tree.links.new(fog.outputs[0],node_of(s.world.node_tree.nodes, 'OUTPUT_WORLD').inputs['Volume'])
    ref=s.objects['Gold']
    for i in range(24):
        obj=ref.copy()
        s.collection.objects.link(obj)
        obj.location=(-6.6+1.2*(i%12),4.5+2*(i//12),.3)
        obj.scale=(.44,.44,.88+(i%4)*.45)
for obj in s.objects:
    obj.select_set(False)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        v=a.spaces.active
        v.overlay.show_overlays=False
        v.shading.type='SOLID'
        v.region_3d.view_rotation=s.camera.matrix_world.to_quaternion()
        v.region_3d.view_location=Vector((0,0,1.15))
        v.region_3d.view_distance=5.6
        v.region_3d.view_perspective='CAMERA'
        v.region_3d.view_camera_zoom=9
path=Path(os.environ.get('SY_DIST',root/'dist24'))/('SY_Demo_'+kind.title()+'.blend')
assert not path.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
print('DEMO_OK',kind,len(s.objects),s.render.engine,s.sy_render.viewport_samples,s.sy_render.render_samples,flush=True)
sy_render.unregister()
