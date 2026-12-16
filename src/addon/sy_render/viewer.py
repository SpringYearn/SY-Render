# SPDX-License-Identifier: GPL-3.0-or-later
"""Entry point of the bundled, isolated SY viewport. All bpy calls on main thread."""
import ctypes
import json
import os
from pathlib import Path
import sys
import time
import traceback

import bpy
import gpu
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sy_wire as wire

folder = Path(sys.argv[sys.argv.index('--') + 1])
request = json.loads((folder/'request.json').read_text(encoding='utf8'))
channel = wire.control(request['viewport']['uid'])
now = time.perf_counter


def watch_parent():
    # On Windows getppid() may still identify an already exited parent.
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x00100000, 0, request['viewport']['pid'])
    if not handle:
        raise RuntimeError('SY preview host is no longer available')
    return kernel, ctypes.c_void_p(handle)


def hide():
    # GPUOffScreen needs a window context. Never hide a window of another PID.
    ui = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def check(hwnd, _):
        pid = ctypes.c_ulong()
        ui.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
        if pid.value == os.getpid():
            ui.ShowWindow(ctypes.c_void_p(hwnd), 0)
        return True
    ui.EnumWindows(check, 0)


def apply_delta(change):
    kind, name, values = change
    if kind == 'objects':
        obj = bpy.data.objects[name]
        obj.matrix_basis = Matrix(values['matrix'])
        obj.hide_viewport = values['hidden']
    elif kind == 'lights':
        light = bpy.data.lights[name]
        for attr, val in values.items():
            if attr not in ('energy', 'color', 'shadow_soft_size', 'size', 'size_y',
                            'spot_size', 'spot_blend', 'angle', 'use_shadow', 'shape',
                            'diffuse_factor', 'specular_factor', 'volume_factor', 'spread'):
                raise ValueError('Unexpected light property')
            setattr(light, attr, val)
    elif kind == 'materials':
        tree = bpy.data.materials[name].node_tree
        for node, index, value in values:
            socket = tree.nodes[node].inputs[index]
            if socket.is_linked:
                raise ValueError('Material connections changed')
            socket.default_value = value
    else:
        raise ValueError('Invalid update type')


def serve():
    if bpy.app.build_hash.decode() != request['source_commit'][:12]:
        raise RuntimeError('Unexpected SY runtime build')
    print("SY loaded", flush=True)
    hide()
    window = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=window):
        draw_loop()


def camera_frame(scene, layer, cmd, view, proj, samples):
    """Full, stationary camera DOF. GPUOffScreen clears the active camera.

    Preserve physical focal length and f-stop. Adapt film size, principal point
    and aspect ratio to the exact viewport (including camera zoom and shift).
    Work only on temporary objects in the isolated snapshot.
    """
    import OpenImageIO as oiio
    optics = cmd['optics']
    width, height = cmd['size']
    aspect = width / height
    r = scene.render
    fields = ('resolution_x','resolution_y','resolution_percentage','pixel_aspect_x',
              'pixel_aspect_y','use_border','use_crop_to_border','use_sequencer',
              'use_compositing','use_motion_blur','use_multiview')
    backup = {p: getattr(r,p) for p in fields}
    fmt, depth = r.image_settings.file_format, r.image_settings.color_depth
    original = scene.camera
    p = scene.sy_render
    full = p.render_samples, p.volume_tile_size
    lens = bpy.data.cameras.new('SY Preview Lens')
    temp = bpy.data.objects.new('SY Preview Lens', lens)
    scene.collection.objects.link(temp)
    try:
        temp.matrix_world = view.inverted()
        lens.type = optics['type']
        lens.clip_start, lens.clip_end = optics['clip']
        lens.sensor_fit = 'HORIZONTAL'
        if lens.type == 'PERSP':
            lens.lens = optics['lens']
            lens.sensor_width = 2 * lens.lens / proj[0][0]
            lens.shift_x, lens.shift_y = proj[0][2]/2, proj[1][2]/(2*aspect)
        else:
            lens.ortho_scale = 2 / proj[0][0]
            lens.shift_x, lens.shift_y = -proj[0][3]/2, -proj[1][3]/(2*aspect)
        lens.dof.use_dof = True
        if optics['focus']:
            lens.dof.focus_object = bpy.data.objects.get(optics['focus'])
        for prop,value in optics['dof'].items():
            setattr(lens.dof, prop, value)
        scene.camera = temp
        r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
        r.pixel_aspect_x = r.pixel_aspect_y = 1
        r.use_border = r.use_crop_to_border = r.use_motion_blur = False
        r.use_sequencer = r.use_compositing = r.use_multiview = False
        p.render_samples, p.volume_tile_size = samples, p.volume_tile_size_viewport
        r.image_settings.file_format = 'OPEN_EXR'
        r.image_settings.color_depth = '32'
        path = str(folder/'focus.exr')
        bpy.ops.render.render(layer=layer.name, scene=scene.name)
        bpy.data.images['Render Result'].save_render(path, scene=scene)
        image = oiio.ImageInput.open(path)
        try:
            a = image.read_image()
            if a.shape[:2] != (height, width):
                raise RuntimeError('Unexpected lens image size')
            if a.shape[2] == 3:
                a = np.concatenate((a,np.ones((height,width,1), np.float32)),axis=2)
            return np.ascontiguousarray(a[::-1,:,:4],dtype=np.float32).reshape(-1)
        finally:
            image.close()
    finally:
        scene.camera = original
        bpy.data.objects.remove(temp, do_unlink=True)
        bpy.data.cameras.remove(lens)
        p.render_samples, p.volume_tile_size = full
        for prop,value in backup.items():
            setattr(r,prop,value)
        r.image_settings.file_format = fmt
        r.image_settings.color_depth = depth


def draw_loop():
    c = bpy.context
    scene = bpy.data.scenes[request['scene']]
    c.window.scene = scene
    scene.render.engine = 'SY_RENDER'
    area = next(a for a in c.screen.areas if a.type == 'VIEW_3D')
    space = area.spaces.active
    region = next(r for r in area.regions if r.type == 'WINDOW')
    space.overlay.show_overlays = False
    space.shading.type = 'RENDERED'
    space.shading.use_scene_world_render = True
    space.shading.use_scene_lights_render = True
    if hasattr(space.shading, 'use_compositor'):
        space.shading.use_compositor = 'DISABLED'
    off = images = None
    seq = serial = 0
    previous = {}
    latency = .025
    kernel, parent = watch_parent()
    try:
        while kernel.WaitForSingleObject(parent, 0) == 258:
            packet = wire.get(channel, previous=seq)
            if not packet:
                time.sleep(.002)
                continue
            seq, cmd = packet
            if cmd.get('stop'):
                break
            since = now()
            if not images or images.uid != cmd['buffer']:
                if off:
                    off.free()
                    off = None
                    images.close()
                images = wire.Images(cmd['buffer'], cmd['size'])
                w, h = images.size
                off = gpu.types.GPUOffScreen(w, h, format='RGBA16F')
            if c.view_layer.name != cmd['layer']:
                c.window.view_layer = scene.view_layers[cmd['layer']]
            if (scene.frame_current, scene.frame_subframe) != (cmd['frame'], cmd['sub']):
                scene.frame_set(cmd['frame'], subframe=cmd['sub'])
            if cmd['revision'] != previous.get('revision'):
                for delta in cmd['changes']:
                    apply_delta(delta)
            for key, value in cmd['settings'].items():
                if key != 'viewport_samples' and getattr(scene.sy_render, key) != value:
                    setattr(scene.sy_render, key, value)
            view, proj = Matrix(cmd['view']), Matrix(cmd['proj'])
            space.clip_start, space.clip_end = cmd['clip']
            space.lens = cmd['lens']
            previous = cmd
            stages = wire.stages(cmd['samples'], cmd['drop'], latency, cmd['cadence'])
            for idx, (samples, target, delay) in enumerate(stages):
                # Do not start a long refinement immediately after an expensive
                # first image. Give the host a chance to display it and seek.
                if idx == 1:
                    since = max(since, ready - .005)
                if idx and cmd.get('playing'):
                    delay = max(delay, .22)
                while now() - since < delay and wire.WORD.unpack_from(channel)[0] == seq:
                    time.sleep(.002)
                if wire.WORD.unpack_from(channel)[0] != seq:
                    break
                # If the moving pass would already extend beyond the settling
                # interval, use that time for the final native pass instead.
                if 1 < samples == target < cmd['samples'] and now()-since + samples*latency > .22:
                    continue
                if scene.sy_render.viewport_samples != samples:
                    scene.sy_render.viewport_samples = samples
                c.view_layer.update()
                start = now()
                if serial == 0:
                    print("SY first draw", w,h,samples, flush=True)
                serial += 1
                lens = bool(cmd.get('optics') and idx == len(stages)-1
                            and cmd['optics']['type'] in ('PERSP','ORTHO'))
                if lens:
                    data = camera_frame(scene, c.view_layer, cmd, view, proj, samples)
                    drawn = read = now()
                    images.put(serial, data)
                else:
                    off.draw_view3d(scene, c.view_layer, space, region, view, proj,
                                    do_color_management=False, draw_background=True)
                    drawn = now()
                    with off.bind():
                        data = gpu.state.active_framebuffer_get().read_color(0, 0, w,h,4,0,'FLOAT')
                        data.dimensions = images.count
                        read = now()
                        images.put(serial, np.frombuffer(data, np.float32))
                ready = now()
                if idx == 0:
                    latency = min(.25, ready - start)
                # Only first-sample responses can remain useful during rapid
                # motion. Never let an obsolete refinement overtake a new pose.
                if idx and wire.WORD.unpack_from(channel)[0] != seq:
                    break
                wire.send(channel, dict(id=cmd['id'], frame=cmd['frame'], sub=cmd['sub'],
                          serial=serial, buffer=images.uid, samples=samples, target=target,
                          final=idx == len(stages)-1, sent=cmd['sent'], ready=ready,
                          lens=lens, gpu=drawn-start, read=read-drawn, transfer=ready-read), wire.REPLY)
    finally:
        kernel.CloseHandle(parent)
        if off:
            off.free()
        if images:
            images.close()
        space.shading.type = 'SOLID'


def main():
    try:
        serve()
    except BaseException:
        error = traceback.format_exc()
        print(error, flush=True)
        wire.send(channel, {'error': error[-1550:]}, wire.REPLY)
    finally:
        channel.close()
        bpy.ops.wm.quit_blender()


hide()
bpy.ops.wm.open_mainfile(filepath=str(next(folder.glob('*.blend'))),
                         load_ui=False, use_scripts=False)
bpy.app.timers.register(main, first_interval=.02)
