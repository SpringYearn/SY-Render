# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs only inside the bundled native SY application, never the official host."""
import json, sys, time, traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector

print('SY_WORKER_PYTHON_STARTED',flush=True)
folder=Path(sys.argv[sys.argv.index('--')+1]);request=json.loads((folder/'request.json').read_text())
response=dict(completed=False,source_commit=request['source_commit'],build_hash=bpy.app.build_hash.decode())
try:
    if request.get('lighting_core'):
        root = Path(__file__).resolve().parent
        binary = Path(bpy.app.binary_path).resolve()
        manifest = json.loads((root/'PACKAGE.json').read_bytes())
        sys.path.insert(0, str(root))
        try:
            from shader_seed import binary_sha256
        finally:
            sys.path.pop(0)
        digest = binary_sha256(binary)
        if (binary != (root/'runtime/sy_preview.exe').resolve()
                or bpy.app.version[:3] != (4,5,5)
                or manifest.get('version') != '0.2.4'
                or manifest.get('core_commit') != request['source_commit']
                or manifest['files'].get('runtime/sy_preview.exe') != digest):
            raise RuntimeError('Unexpected SY lighting core')
        response['core_sha256'] = digest
    elif response['build_hash'] != request['source_commit'][:12]:
        raise RuntimeError('Unexpected SY final core')
    scene_path=next(folder.glob('*.blend'))
    print('SY_WORKER_LOADING',str(scene_path),flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(scene_path),load_ui=False)
    print('SY_WORKER_SCENE_LOADED',flush=True)
    scene=bpy.data.scenes[request['scene']];bpy.context.window.scene=scene
    scene.render.engine='SY_RENDER';scene.frame_set(request['frame'],subframe=request['subframe'])
    viewport=request.get('viewport')
    if viewport:
        camera_data=bpy.data.cameras.new('SY Bridge View');camera=bpy.data.objects.new('SY Bridge View',camera_data)
        scene.collection.objects.link(camera);camera.matrix_world=Matrix(viewport['view_matrix']).inverted();scene.camera=camera
        w,h=viewport['size'];projection=Matrix(viewport['projection']);aspect=w/h
        camera_data.sensor_fit='HORIZONTAL';camera_data.sensor_width=32
        camera_data.clip_start=viewport['clip_start'];camera_data.clip_end=viewport['clip_end']
        if abs(projection[3][3])<.5:
            camera_data.type='PERSP';camera_data.lens=projection[0][0]*16
            camera_data.shift_x=projection[0][2]/2;camera_data.shift_y=projection[1][2]/(2*aspect)
        else:
            camera_data.type='ORTHO';camera_data.ortho_scale=2/projection[0][0]
            camera_data.shift_x=-projection[0][3]/2;camera_data.shift_y=-projection[1][3]/(2*aspect)
            # A free orthographic view can include geometry behind its virtual eye.
            # Move the camera back and shift both clip planes by the same distance.
            near=(projection[2][3]+1)/projection[2][2];far=(projection[2][3]-1)/projection[2][2]
            offset=max(0,.01-near)
            camera.matrix_world.translation+=camera.matrix_world.to_3x3()@Vector((0,0,offset))
            camera_data.clip_start=max(.001,near+offset);camera_data.clip_end=far+offset
        scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.resolution_percentage=100
        scene.render.use_border=False;scene.render.use_crop_to_border=False
        scene.sy_render.render_samples=scene.sy_render.viewport_samples
        scene.sy_render.volume_tile_size=scene.sy_render.volume_tile_size_viewport
    # The official host runs its compositor after receiving the native passes.
    scene.render.use_compositing=False;scene.render.use_sequencer=False
    scene.render.image_settings.file_format='OPEN_EXR_MULTILAYER';scene.render.image_settings.color_depth='32'
    scene.render.filepath=str(folder/'result.exr')
    print('SY_WORKER_RENDER_START',flush=True)
    started=time.monotonic();bpy.ops.render.render(write_still=True)
    print('SY_WORKER_RENDER_DONE',flush=True)
    response['native_seconds']=time.monotonic()-started
    import OpenImageIO as oiio
    image=oiio.ImageInput.open(str(folder/'result.exr'));response['channels']=list(image.spec().channelnames)
    response['size']=[image.spec().width,image.spec().height]
    response['cryptomatte']={v.name:str(v.value) for v in image.spec().extra_attribs if v.name.startswith('cryptomatte/')}
    image.close()
    response['settings']={p.identifier:getattr(scene.sy_render,p.identifier) for p in scene.sy_render.bl_rna.properties if p.identifier not in ('rna_type','name')}
    scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_depth='32'
    bpy.data.images['Render Result'].save_render(str(folder/'combined.exr'),scene=scene)
    if viewport:
        scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_depth='8'
        bpy.data.images['Render Result'].save_render(str(folder/'preview.png'),scene=scene)
        import numpy as np
        image=bpy.data.images.load(str(folder/'preview.png'),check_existing=False)
        pixels=np.empty(len(image.pixels),np.float32);image.pixels.foreach_get(pixels)
        np.save(folder/'preview.npy',pixels);bpy.data.images.remove(image)
    response['completed']=True
except Exception:
    response['error']=traceback.format_exc();raise
finally:(folder/'response.json').write_text(json.dumps(response,indent=2),encoding='utf-8')
