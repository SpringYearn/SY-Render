# SPDX-License-Identifier: GPL-3.0-or-later
"""Original, self-contained optical study for SY Render 0.2.4 and Blender 4.5."""
import math
import os
import sys
from pathlib import Path
import bpy
from mathutils import Vector
from math import sin, cos, pi, radians

root = Path(os.environ['SY_TEST_ROOT'])
sys.path.insert(0, os.environ.get('SY_TEST_SCRIPTS', str(Path(__file__).parent)))
sys.path.insert(0, os.environ.get('SY_CANDIDATE', str(root/'qa21/zip-profile/scripts/addons')))
from scenes import node_of, aim, surface
import sy_render

if __name__ == '__main__':
    assert sy_render.bl_info['version'] == (0, 2, 4)
    sy_render.register()


def polish(name, color, roughness, metal=0, glass=0, coat=0, index=1.47):
    mat = surface(name, color, roughness, metal, glass)
    shader = node_of(mat.node_tree.nodes, 'BSDF_PRINCIPLED')
    shader.inputs['IOR'].default_value = index
    shader.inputs['Coat Weight'].default_value = coat
    shader.inputs['Coat Roughness'].default_value = .115
    if glass:
        mat.use_raytrace_refraction = True
        mat.surface_render_method = 'DITHERED'
        node_of(mat.node_tree.nodes, 'OUTPUT_MATERIAL').inputs['Thickness'].default_value = .40
    return mat


def mesh(name, verts, faces, material, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(material)
    if smooth:
        for f in data.polygons:
            f.use_smooth = True
    return obj


def sculpture(name, material, mode, phase=0, count=288, sides=40):
    # Two conjugate sweeps and a narrow inlaid band.
    def path(t):
        angle = t + phase
        radial = 1.0 + .10 * cos(3*t - .25)
        return Vector((radial*cos(angle), .43*sin(2*t + .4) - .04,
                       1.64 + 1.04*radial*sin(angle)))
    verts = []
    faces = []
    for i in range(count):
        t = i * math.tau / count
        center = path(t)
        tangent = (path(t+.0001) - path(t-.0001)).normalized()
        axis = Vector((0, 1, 0))
        outside = axis.cross(tangent).normalized()
        up = tangent.cross(outside)
        spin = 2*t - .92
        rail = (cos(spin)*outside + sin(spin)*up)
        normal = (-sin(spin)*outside + cos(spin)*up)
        center += rail * (.196 if mode == 0 else -.196)
        if mode == 2:
            center += .122 * normal
        for j in range(sides):
            theta = j*math.tau/sides
            r = (0.205+.026*sin(3*t+.3)) if mode == 0 else .137
            if mode == 2:
                r = .024
            x, y = r*cos(theta),r*sin(theta)
            if mode == 0:
                y *= 1.24
            elif mode == 1:
                x *= .74
                y *= .77
            p = center + rail*x + normal*y
            verts.append(p)
            a = i*sides+j
            b = i*sides+(j+1)%sides
            c = ((i+1)%count)*sides+(j+1)%sides
            d = ((i+1)%count)*sides+j
            faces.append((a,b,c,d))
    return mesh(name, verts, faces, material)


def cylinder(name, material, radius, z, height, bevel):
    bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=radius, depth=height, location=(0,0,z))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    mod = obj.modifiers.new('Edge radius', 'BEVEL')
    mod.width, mod.segments, mod.harden_normals = bevel, 5, True
    for f in obj.data.polygons:
        f.use_smooth = len(f.vertices)==4
    return obj


def ring(name, material, radius, z, width):
    bpy.ops.mesh.primitive_torus_add(major_segments=192, minor_segments=18,
        major_radius=radius, minor_radius=width, location=(0,0,z))
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)
    for f in obj.data.polygons:
        f.use_smooth = True
    return obj


def area(name, location, color, watts, width, height, target=(0,0,1.5)):
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.energy, lamp.color = watts, color
    lamp.shape, lamp.size, lamp.size_y = 'RECTANGLE', width, height
    obj = bpy.data.objects.new(name, lamp)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    aim(obj,target)
    return obj


def make_scene():
    s = bpy.context.scene
    for obj in list(s.objects):
        if obj != s.camera:
            bpy.data.objects.remove(obj, do_unlink=True)
    s.name = 'Nocturne'
    s.render.engine = 'SY_RENDER'
    bpy.ops.render.sy_render_preset(preset='CINEMATIC')
    bpy.ops.render.sy_render_finish(original=False)
    p = s.sy_render
    p.render_samples = 64
    p.viewport_samples = 32
    p.bloom, p.bloom_threshold, p.bloom_strength, p.bloom_decay_rate = True, 3.5, .065, .85
    p.finish_dispersion = .45
    p.finish_fog = .68
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1280, 800, 100
    s.render.image_settings.file_format = 'PNG'
    s.render.use_stamp_filename = False
    s.render.filepath = '//Nocturne_'
    s.view_settings.view_transform = 'AgX'
    s.view_settings.exposure = -.82
    s.view_settings.look = 'AgX - Medium High Contrast'
    bg = node_of(s.world.node_tree.nodes, 'BACKGROUND')
    bg.inputs[0].default_value = (.05,.115,.145,1)
    bg.inputs[1].default_value = .33
    volume = s.world.node_tree.nodes.new('ShaderNodeVolumeScatter')
    volume.location = (-60,-200)
    volume.inputs['Density'].default_value = .0037
    volume.inputs['Color'].default_value = (.33,.54,.74,1)
    volume.inputs['Anisotropy'].default_value = .35
    s.world.node_tree.links.new(volume.outputs[0],
                                node_of(s.world.node_tree.nodes, 'OUTPUT_WORLD').inputs['Volume'])
    s.camera.location = (1.52,-8.45,3.52)
    lens = s.camera.data
    lens.lens, lens.clip_end = 50, 80
    aim(s.camera,(0,0,1.48))
    lens.dof.use_dof = True
    lens.dof.focus_distance = (s.camera.location-Vector((0, -.14, 1.52))).length
    lens.dof.aperture_fstop = 1.45
    floor = polish('Ink stone', (.006,.014,.022), .235, .29, coat=.18)
    dark = polish('Midnight enamel', (.01,.018,.027), .26,.54,coat=.34)
    gold = polish('Brushed champagne', (.87,.475,.202), .20,.97,coat=.16)
    palladium = polish('Palladium', (.72,.82,.88), .14,.96,coat=.24)
    crystal = polish('Aquamarine optical glass', (.76,.971,.995), .049, glass=1, index=1.535)
    glazed = polish('Cerulean pearl', (.032,.25,.33), .19,.62,coat=.55)
    # Seamless stage, dark enough to isolate the three interleaved materials.
    profile=[(-15,0),(2.4,0)] + [(2.4+2.2*sin(i*pi/48),2.2*(1-cos(i*pi/48))) for i in range(1,25)]+[(4.6,14)]
    verts = [(x,y,z) for y,z in profile for x in (-22,22)]
    mesh('Cyclorama',verts,[(i,i+1,i+3,i+2) for i in range(0,len(verts)-2,2)],floor)
    cylinder('Plinth',dark,1.64,.096,.192,.04)
    cylinder('Champagne spacer',gold,1.52,.206,.05,.011)
    cylinder('Turntable',dark,1.59,.253,.072,.018)
    ring('Outer inlay',gold,1.48,.291,.008)
    ring('Inner inlay',palladium,1.43,.291,.004)
    sculpture('Tidal glass',crystal,0)
    sculpture('Double helix in gold',gold,1)
    sculpture('Palladium filament',palladium,2,sides=16)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=112, ring_count=64, radius=.465, location=(0,-.065,1.62))
    orb=bpy.context.object
    orb.name='Pearl'
    orb.data.materials.append(glazed)
    for f in orb.data.polygons:
        f.use_smooth = True
    obj=ring('Equator',gold,.465,1.62,.012)
    obj.location.y=-.065
    obj.rotation_euler = (radians(24),radians(-22),radians(16))
    for i in range(20):
        t = (i-9.5)*.135
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.052,
            depth=5,location=(4.33*sin(t),2.68+.56*cos(t),2.46))
        reed=bpy.context.object
        reed.name='Fluted backdrop'
        reed.data.materials.append(gold if i in (2,3,16,17) else dark)
        for f in reed.data.polygons:
            f.use_smooth = len(f.vertices)==4
    area('Softbox',(-3.8,-3,4.45),(1,.77,.51),530,1.42,4.1)
    area('Ribbon', (2.6,-1.8,2.9),(.45,.84,1),350,.38,4.1)
    area('Top card',(-.4,.6,5.7),(.88,.94,1),490,3.5,1.3)
    area('Cyan rim',(-2.9,1.85,2.7),(.07,.58,1),395,.48,4.6)
    area('Warm rim',(2.3,1.55,2.8),(1,.39,.098),332,.35,3.7)
    area('Wall wash',(0,1.92,.62),(.08,.39,.73),108,2,.56, (0,3.95,2))
    for obj in s.objects:
        obj.select_set(False)
    bpy.context.view_layer.objects.active = orb
    bpy.context.view_layer.update()
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active
            v.overlay.show_overlays=False
            v.shading.type='SOLID'
            v.region_3d.view_rotation=s.camera.matrix_world.to_quaternion()
            v.region_3d.view_location=Vector((0,0,1.48))
            v.region_3d.view_distance=5.9
            v.region_3d.view_perspective='CAMERA'
            v.region_3d.view_camera_zoom=9
    return s


if __name__ == '__main__':
    s=make_scene()
    dest = Path(os.environ['SY_DIST'])
    dest.mkdir(exist_ok=True,parents=True)
    shot='SY_Demo_Nocturne'
    if os.environ.get('SY_EXPORT','1')=='1':
        target=dest/(shot+'.blend')
        assert not target.exists() and not list(bpy.data.libraries)
        bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
        print('DEMO_OK',shot,len(s.objects),flush=True)
    if os.getenv('SY_DEMO_RENDER')=='1':
        s.render.resolution_percentage=int(os.environ.get('SY_SCALE','100'))
        s.sy_render.render_samples=int(os.environ.get('SY_FINAL','64'))
        assert bpy.ops.render.render()=={'FINISHED'}
        bpy.data.images['Render Result'].save_render(str(dest/'SY_View_Nocturne.png'),scene=s)
        print('PASS Nocturne',s.sy_render.render_samples,flush=True)
    sy_render.unregister()
