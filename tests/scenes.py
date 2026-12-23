# SPDX-License-Identifier: GPL-3.0-or-later
"""Small original regression scenes. Run with Blender 4.5 --factory-startup."""
import math
from pathlib import Path
import bpy
from mathutils import Vector


def node_of(nodes, kind):
    """Fixture nodes can have localized names when created with a saved profile."""
    return next(n for n in nodes if n.type == kind)


def surface(name, color, rough=.3, metal=0, transmission=0, sss=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    p = node_of(mat.node_tree.nodes, 'BSDF_PRINCIPLED')
    for k, v in {'Base Color': (*color, 1), 'Roughness': rough, 'Metallic': metal,
                 'Transmission Weight': transmission, 'Subsurface Weight': sss}.items():
        p.inputs[k].default_value = v
    if transmission:
        p.inputs['IOR'].default_value = 1.56
    return mat


def form(name, pos, size, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=pos)
    obj = bpy.context.object
    obj.name, obj.scale = name, size
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def aim(o, point):
    o.rotation_euler = (Vector(point) - o.location).to_track_quat('-Z', 'Y').to_euler()


def area(name, pos, rgb, power, size):
    light = bpy.data.lights.new(name, 'AREA')
    light.energy = power
    light.color = rgb
    light.shape = 'RECTANGLE'
    light.size = size
    light.size_y = size * .45
    obj = bpy.data.objects.new(name, light)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = pos
    aim(obj, (0, 0, 1.2))
    return obj


def bake(path):
    import numpy as np
    import openvdb as vdb
    path.mkdir(exist_ok=True, parents=True)
    x,y,z = np.indices((40,40,52), dtype=np.float32)
    for f in range(1, 7):
        u = f/6
        rad = (x-20-4*np.sin(z*.24+3*u))**2 + (y-20-4*np.cos(x*.31))**2
        den = np.exp(-rad/(25+z*2))*np.exp(-((z-10-24*u)/17)**2)
        flame = np.exp(-rad/(12+14*u))*np.exp(-((z-8-16*u)/11)**2)
        grids = []
        for name, values in [('density', den), ('flame', flame)]:
            g = vdb.FloatGrid()
            g.name = name
            g.transform = vdb.createLinearTransform(voxelSize=.075)
            g.copyFromArray(np.ascontiguousarray(values, dtype=np.float32))
            grids.append(g)
        vdb.write(str(path / ('plume_%04d.vdb'%f)), grids=grids)


def linked_rows(scene, source, count):
    for i in range(count):
        item = source.copy()
        scene.collection.objects.link(item)
        item.location = (((i % 64)-31.5)*.63, 1.6 + (i//64)*.68, .1)
        item.scale = (.25,.25, .45+.36*math.sin(i*2.03))


def setup(kind, directory):
    s = bpy.context.scene
    for obj in list(s.objects):
        if obj.name in ('Light', 'Cube'):
            bpy.data.objects.remove(obj, do_unlink=True)
    node_of(s.world.node_tree.nodes, 'BACKGROUND').inputs[0].default_value = (.012,.02,.05,1)
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 480, 270, 100
    s.frame_start, s.frame_end = 1, 6
    s.camera.location = (.45, -7.8, 2.7)
    s.camera.data.lens = 60
    aim(s.camera, (0,0,1.38))
    floor = surface('Graphite', (.055,.074,.1), .29, .36)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0,0,0))
    bpy.context.object.data.materials.append(floor)
    key = area('Key', (-3,-3,5), (1,.65,.46), 540, 3)
    area('Rim', (1.8,2,3), (.24,.62,1), 870, 2.75)
    area('Strip', (3,-3,1.6), (1,.88,.62), 155, 1.5)
    if kind == 'portrait':
        mat = surface('Skin', (.62,.25,.15), .37, sss=.34)
        main = form('Hero', (0,0,1.54), (.79,.76,1.04), mat)
        form('Shoulders', (0,.15,.18), (1.54,.72,.53), mat)
        form('Neck', (0,.1,.62), (.41,.46,.56), mat)
        iris = surface('Eye', (.014,.021,.03), .09)
        for sign in [-1,1]:
            form('ThinEar', (.79*sign,0,1.46), (.145,.075,.26), mat)
            form('Lid', (.31*sign,-.65,1.64), (.17,.074,.09), mat)
            form('Eye', (.31*sign,-.71,1.64), (.078,.06,.078), iris)
        form('Nose', (0,-.74,1.39), (.105,.14,.184), mat)
        form('Lips', (0,-.704,1.12), (.2,.048,.042), surface('Lips',(.31,.055,.04)))
        s.camera.data.dof.use_dof = True
        s.camera.data.dof.focus_distance = 7.25
        s.camera.data.dof.aperture_fstop = 2.8
    elif kind in ('glass', 'prism'):
        mat = surface('Crystal', (.68,.92,1), .08, 0, 1)
        main = form('Hero', (-.47,0,1.12), (1,1,1.12), mat)
        form('Lens', (.61,-.35,.79), (.75,.48,.78), surface('Tint', (1,.73,.29),.13,0,1))
        form('Gold', (.45,1.1,.91), (.85,.85,.85), surface('Gold',(.8,.42,.09),.2,.98))
        if kind == 'prism':
            for name, width in (('Hero', 1.98), ('Lens', .96)):
                mat = s.objects[name].active_material
                mat.use_raytrace_refraction = True
                mat.surface_render_method = 'DITHERED'
                node_of(mat.node_tree.nodes, 'OUTPUT_MATERIAL').inputs['Thickness'].default_value = width
            # Narrow high-contrast receivers are visible through the front interface.
            for i in range(17):
                bpy.ops.mesh.primitive_cube_add(location=((i-8)*.34,2.57,1.43))
                obj = bpy.context.object
                obj.name = 'Receiver'
                obj.scale=(.13, .06, 1.43)
                obj.data.materials.append(surface('Line', (.82,.82,.82) if i%2 else (.02,.02,.02)))
    elif kind in ('mist','cloud','haze'):
        # Constant fog, heterogeneous fog and a camera behind a fog boundary.
        main = form('Hero', (-.6,.3,1.09), (1,1,1.09), surface('Glaze',(.06,.30,.25),.21,.68))
        form('Bronze', (.77,1,.93), (.83,.83,.93), surface('Copper',(.58,.14,.042),.23,.8))
        nodes=s.world.node_tree.nodes
        links=s.world.node_tree.links
        fog=nodes.new('ShaderNodeVolumeScatter')
        fog.inputs['Density'].default_value=.044
        fog.inputs['Anisotropy'].default_value=.46
        links.new(fog.outputs[0],node_of(nodes, 'OUTPUT_WORLD').inputs['Volume'])
        if kind=='cloud':
            noise=nodes.new('ShaderNodeTexNoise')
            noise.inputs['Scale'].default_value=1.25
            coord=nodes.new('ShaderNodeTexCoord')
            links.new(coord.outputs['Generated'],noise.inputs['Vector'])
            scale=nodes.new('ShaderNodeMath')
            scale.operation='MULTIPLY'
            scale.inputs[1].default_value=.075
            links.new(noise.outputs[0],scale.inputs[0])
            links.new(scale.outputs[0],fog.inputs['Density'])
        if kind=='haze':
            for i in range(2):
                bpy.ops.mesh.primitive_cube_add(location=(1-i,.1+i,1+i*.6))
                obj=bpy.context.object
                obj.scale=(.8,1,.9)
                m=bpy.data.materials.new('Additional medium')
                m.use_nodes=True
                tree=m.node_tree
                tree.nodes.remove(node_of(tree.nodes, 'BSDF_PRINCIPLED'))
                v=tree.nodes.new('ShaderNodeVolumeScatter')
                v.inputs['Density'].default_value=.25
                v.inputs['Color'].default_value=(.4,.75,1,1) if i else (.8,.32,.17,1)
                tree.links.new(v.outputs[0],node_of(tree.nodes, 'OUTPUT_MATERIAL').inputs['Volume'])
                obj.data.materials.append(m)
    elif kind in ('large', 'mixed', 'textured'):
        main = form('Hero', (0,0,1.2), (1,1,1.2), surface('Bronze',(.63,.29,.08),.26,.83))
        if kind != 'large':
            import numpy as np
            yy, xx = np.indices((73, 129), dtype=np.float32)
            pattern = np.stack([xx/128, yy/72, ((xx//7 + yy//7) % 2), np.ones_like(xx)], axis=2)
            pixels = bpy.data.images.new('UV checker', width=129, height=73, alpha=False)
            pixels.pixels.foreach_set(pattern.ravel())
            pixels.update()
            pixels.pack()
            mat = main.active_material if kind == 'textured' else floor
            graph = mat.node_tree
            tex = graph.nodes.new('ShaderNodeTexImage')
            tex.image = pixels
            tex.interpolation = 'Cubic' if kind == 'mixed' else 'Linear'
            graph.links.new(tex.outputs['Color'], node_of(graph.nodes, 'BSDF_PRINCIPLED').inputs['Base Color'])
        # 2,048 linked copies of a 1,840-triangle mesh, independent transforms.
        linked_rows(s, main, 176 if kind == 'textured' else 2048)
    else:
        main = form('Hero', (-1.32,.3,.52), (.47,.47,.52), floor)
        path = Path(directory) / 'vdb'
        if not (path/'plume_0006.vdb').exists():
            bake(path)
        volume = bpy.data.volumes.new('Baked')
        volume.filepath = str(path/'plume_0001.vdb')
        volume.is_sequence, volume.frame_duration, volume.frame_start = True, 6, 1
        obj = bpy.data.objects.new('Plume', volume)
        s.collection.objects.link(obj)
        obj.location = (-1.5,-1.5,.02)
        mat = bpy.data.materials.new('Smoke')
        mat.use_nodes = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        pv = nodes.new('ShaderNodeVolumePrincipled')
        info = nodes.new('ShaderNodeVolumeInfo')
        pv.inputs['Density'].default_value = 2.7
        pv.inputs['Emission Color'].default_value = (1,.14,.009,1)
        f = nodes.new('ShaderNodeMath')
        f.operation = 'MULTIPLY'
        f.inputs[1].default_value = 12
        links.new(info.outputs['Flame'], f.inputs[0])
        links.new(f.outputs[0], pv.inputs['Emission Strength'])
        links.new(pv.outputs[0], node_of(nodes, 'OUTPUT_MATERIAL').inputs['Volume'])
        volume.materials.append(mat)
        if kind == 'arena':
            # Sustained rotation test. Geometry and material match the large case.
            hero = form('Brass', (0,0,1.2), (1,1,1.2), surface('Bronze',(.63,.29,.08),.26,.83))
            linked_rows(s, hero, 2048)
            # Put the plume in front of the metal so there is a depth boundary.
            obj.location = (-1.05, -2.5, .02)
        if kind == 'fog':
            for j in range(110):
                copy = main.copy()
                s.collection.objects.link(copy)
                copy.location = (-9+(j%11)*1.8, 2+(j//11)*2, .5)
                copy.scale.z = 1 + .75*math.sin(j*.33)
        if kind in ('fog', 'arena'):
            fog = s.world.node_tree.nodes.new('ShaderNodeVolumeScatter')
            fog.inputs['Density'].default_value = .021
            s.world.node_tree.links.new(fog.outputs[0], node_of(s.world.node_tree.nodes, 'OUTPUT_WORLD').inputs['Volume'])
    key.keyframe_insert('location',frame=1)
    key.location.x += 3
    key.keyframe_insert('location',frame=6)
    s.frame_set(1)
    return s
