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
now = time.perf_counter
script_time = now()
uid = request['viewport']['uid']
if request.get('wire_version') != 22:
    # A running host may still have its 0.2.0 or 0.2.1 modules loaded after
    # an on-disk upgrade. Both have a reply page. Never extend their map.
    with wire.shared(uid, wire.REPLY + wire.PAGE) as old:
        wire.send(old, {'error': 'Restart Blender after updating SY Render'}, wire.REPLY)
    raise SystemExit(0)
channel = wire.control(uid)
progress = wire.progress(uid)
interrupted = 0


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
    elif kind == 'world':
        bg = bpy.data.worlds[name].node_tree.nodes[values['node']]
        bg.inputs['Color'].default_value = values['color']
        bg.inputs['Strength'].default_value = values['strength']
        if 'fog' in values:
            node, pins = values['fog']
            fog = bpy.data.worlds[name].node_tree.nodes[node]
            if fog.type != 'VOLUME_SCATTER':
                raise ValueError('World volume changed')
            for index, value in pins:
                socket = fog.inputs[index]
                if socket.is_linked:
                    raise ValueError('World volume connection changed')
                socket.default_value = value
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
    binary = Path(bpy.app.binary_path).resolve()
    parent = Path(__file__).resolve().parent
    if (binary != (parent/'runtime'/'sy_preview.exe').resolve() or
            bpy.app.version[:3] != (4,5,5) or
            os.environ.get('SY_RENDER_PREVIEW_UID') != uid):
        raise RuntimeError('Unexpected SY preview build')
    seeded = 0
    manifest_path = parent/'PACKAGE.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf8'))
    import shader_seed
    digest = shader_seed.binary_sha256(binary)
    if (manifest.get('version') != '0.2.6' or digest != manifest['files'].get('runtime/sy_preview.exe')
            or manifest.get('core_commit') != request['source_commit']):
        raise RuntimeError('Unexpected SY preview package. Reinstall the complete ZIP.')
    if (gpu.platform.backend_type_get() == 'VULKAN'
            and 'NVIDIA' in gpu.platform.vendor_get().upper()
            and os.environ.get('BLENDER_USER_DATAFILES')):
        cache = Path(os.environ['BLENDER_USER_DATAFILES']) / 'sy-vk24'
        wire.send(channel, {"phase": "Preparing shaders"}, wire.PHASE)
        seeded = shader_seed.seed_modules(parent, cache, manifest['files'])
        print("SY_STATIC_SEED", seeded, flush=True)
    print("SY loaded", gpu.platform.backend_type_get(), flush=True)
    if (request['viewport'].get('backend') == 'VULKAN' and
            gpu.platform.backend_type_get() != 'VULKAN'):
        raise RuntimeError("Vulkan unavailable")
    hide()
    window = bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=window):
        draw_loop(seeded)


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


def same_epoch(previous, latest):
    """Supersede only camera poses of the very same render state."""
    return all(previous.get(k) == latest.get(k) for k in (
        'layer', 'frame', 'sub', 'buffer', 'optics', 'revision', 'playing',
        'lens', 'clip', 'size', 'samples', 'drop', 'settings', 'changes'))


def draw_loop(seeded):
    global interrupted
    startup = None
    wire.send(channel, {"phase": "Preparing view"}, wire.PHASE)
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
    superseded = False
    # Changes may be applied just as a newer request pre-empts the draw.
    # Keep the pending graph update until a real pass consumes it.
    update = True
    latency = .025
    can_pack = (gpu.platform.backend_type_get() == 'VULKAN' and
                request['viewport'].get('half') and hasattr(gpu.types.GPUOffScreen, '_sy_read_half'))
    test_half = can_pack and os.getenv('SY_ADDON_AUDIT_HALF') == '1'
    checked_half = 0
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
            since = picked = now()
            if not images or images.uid != cmd['buffer']:
                if off:
                    off.free()
                    off = None
                    images.close()
                images = wire.Images(cmd['buffer'], cmd['size'])
                w, h = images.size
                off = gpu.types.GPUOffScreen(w, h, format='RGBA16F')
            if cmd.get('complete'):
                # Exact host hit. Keep the previous worker state until a real
                # draw needs it. Revisions and snapshots are still checked.
                continue
            if c.view_layer.name != cmd['layer']:
                update = True
                c.window.view_layer = scene.view_layers[cmd['layer']]
            if (scene.frame_current, scene.frame_subframe) != (cmd['frame'], cmd['sub']):
                update = True
                scene.frame_set(cmd['frame'], subframe=cmd['sub'])
            if cmd['revision'] != previous.get('revision'):
                old = {(k, n): v for k, n, v in previous.get('changes', ())}
                for kind, name, change in cmd['changes']:
                    if old.get((kind, name)) != change:
                        apply_delta((kind, name, change))
                        update = True
            # Camera-only messages have the same complete settings snapshot.
            # A frame/layer/edit update still validates all evaluated values.
            if update or cmd['settings'] != previous.get('settings'):
                for key, value in cmd['settings'].items():
                    # The bundled RNA panel predates the extra ID properties.
                    # The SY core reads their numeric values directly on sync.
                    if key in ('finish_reflection', 'finish_shadow', 'finish_fog', 'finish_dispersion'):
                        if scene.sy_render.get(key, 0.0) != value:
                            scene.sy_render[key] = float(value)
                            scene.update_tag()
                            update = True
                        continue
                    if key != 'viewport_samples' and getattr(scene.sy_render, key) != value:
                        setattr(scene.sy_render, key, value)
                        update = True
            view, proj = Matrix(cmd['view']), Matrix(cmd['proj'])
            if cmd['clip'] != previous.get('clip'):
                space.clip_start, space.clip_end = cmd['clip']
            if cmd['lens'] != previous.get('lens'):
                space.lens = cmd['lens']
            previous = cmd
            stages = wire.stages(cmd['samples'], cmd['drop'], latency, cmd['cadence'])
            ready = since
            for idx, (samples, target, delay) in enumerate(stages):
                if samples <= cmd.get('reuse', 0) and idx < len(stages)-1:
                    continue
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
                # Checkpoints are rendered from scratch. When even the small
                # checkpoint would finish after the settle threshold, spend
                # the time on the original full pass. Never change the first
                # image's shading, output size or final number of samples.
                if 0 < idx < len(stages)-1 and samples*latency > .22:
                    continue
                override = not update and not cmd.get('optics')
                if not override and (scene.sy_render.viewport_samples != samples or
                                   (idx and samples == cmd['samples'])):
                    scene.sy_render.viewport_samples = samples
                    update = True
                if update:
                    c.view_layer.update()
                    update = False
                # If graph evaluation just spanned another command, consume
                # it before beginning an expensive pass. Always submit the
                # first image and do not starve playback or animated scenes.
                if (serial and not superseded and not idx and not cmd.get('playing') and not cmd.get('optics')
                        and wire.WORD.unpack_from(channel)[0] != seq):
                    newer = wire.get(channel, previous=seq)
                    if newer and (newer[1].get('stop') or same_epoch(cmd, newer[1])):
                        superseded = True
                        break
                superseded = False
                start = now()
                if serial == 0:
                    wire.send(channel, {"phase": "Rendering first image"}, wire.PHASE)
                    print("SY first draw", w,h,samples, flush=True)
                serial += 1
                lens = bool(cmd.get('optics') and idx == len(stages)-1
                            and cmd['optics']['type'] in ('PERSP','ORTHO'))
                wire.WORD.pack_into(progress, wire.SUBMITTED, 0)
                wire.WORD.pack_into(progress, wire.CANCELLED, 0)
                wire.WORD.pack_into(progress, wire.ACTIVE, cmd['id'])
                if lens:
                    data = camera_frame(scene, c.view_layer, cmd, view, proj, samples)
                    update = True
                    drawn = read = now()
                    images.put(serial, data)
                else:
                    # Isolated runtime only. The native viewport reads the
                    # evaluated scene's ID property. A normal RNA setter tags
                    # every object, refitting the BVH even for a camera move.
                    group = c.evaluated_depsgraph_get().scene_eval.get('sy_render') if override else None
                    if group is not None and 'viewport_samples' in group:
                        prior = group['viewport_samples']
                        group['viewport_samples'] = samples
                    else:
                        group = None
                        if override and scene.sy_render.viewport_samples != samples:
                            scene.sy_render.viewport_samples = samples
                            c.view_layer.update()
                    # A refinement changes only the sample target. The native
                    # worker resets history without rebuilding unchanged meshes.
                    if idx and group is not None:
                        os.environ['SY_RENDER_REFINING'] = '1'
                    try:
                        off.draw_view3d(scene, c.view_layer, space, region, view, proj,
                                        do_color_management=False, draw_background=True)
                    finally:
                        if idx:
                            os.environ.pop('SY_RENDER_REFINING', None)
                        if group is not None:
                            group['viewport_samples'] = prior
                    drawn = now()
                    if (wire.WORD.unpack_from(progress, wire.CANCELLED)[0] or
                            (idx and wire.WORD.unpack_from(channel)[0] != seq)):
                        # Never present or cache an incomplete batch. The next
                        # draw must reset the sample history before refining.
                        interrupted += 1
                        break
                    with off.bind():
                        if can_pack:
                            dest = images.begin_write(serial, half=True)
                            try:
                                can_pack = off._sy_read_half(dest)
                                if can_pack and test_half:
                                    ref = np.empty(images.count, dtype=np.float32)
                                    gpu.state.active_framebuffer_get().read_color(
                                        0, 0, w, h, 4, 0, 'FLOAT', data=gpu.types.Buffer('FLOAT', images.count, ref))
                                    if not np.array_equal(ref, dest.astype(np.float32), equal_nan=True):
                                        raise RuntimeError('RGBA16F mismatch')
                                    checked_half += 1
                                    if checked_half == 1 or checked_half % 50 == 0 or idx == len(stages)-1:
                                        print('SY_HALF_MATCH', checked_half, flush=True)
                            finally:
                                del dest
                        if not can_pack:
                            # A GPU Buffer wraps an existing contiguous float array
                            # in Blender 4.5. Write directly into this serial's
                            # invalidated slot, then publish after the full read.
                            dest = images.begin_write(serial)
                            try:
                                buf = gpu.types.Buffer('FLOAT', images.count, dest)
                                try:
                                    gpu.state.active_framebuffer_get().read_color(
                                        0, 0, w, h, 4, 0, 'FLOAT', data=buf)
                                finally:
                                    del buf
                            finally:
                                del dest
                        read = now()
                        images.publish(serial)
                ready = now()
                if serial == 1:
                    startup = dict(backend=gpu.platform.backend_type_get(), seeded_modules=seeded, packed=bool(can_pack),
                                   worker_to_script=round(script_time-float(os.environ['SY_RENDER_PREVIEW_CLOCK']),4),
                                   scene_open=round(loaded_time-open_time,4),
                                   prepare=round(start-loaded_time,4),
                                   draw=round(drawn-start,4), readback=round(read-drawn,4),
                                   transfer=round(ready-read,4))
                    # The first draw includes shader setup. Never let a long
                    # startup force repeated speculative full refinements.
                    os.environ.pop('SY_RENDER_PREVIEW_TIMING', None)
                if idx == 0:
                    latency = min(.25, ready - start)
                # Only first-sample responses can remain useful during rapid
                # motion. Never let an obsolete refinement overtake a new pose.
                if idx and wire.WORD.unpack_from(channel)[0] != seq:
                    break
                wire.send(channel, dict(id=cmd['id'], frame=cmd['frame'], sub=cmd['sub'],
                          serial=serial, buffer=images.uid, samples=samples, target=target,
                          final=idx == len(stages)-1, sent=cmd['sent'], ready=ready,
                          picked=picked, submitted=start, lens=lens, gpu=drawn-start,
                          read=read-drawn, transfer=ready-read,
                          startup=startup, interrupted=interrupted), wire.REPLY)
                startup = None
    finally:
        if test_half:
            print('SY_HALF_MATCH',checked_half,flush=True)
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
        progress.close()
        channel.close()
        bpy.ops.wm.quit_blender()


try:
    wire.send(channel, {"phase": "Loading scene"}, wire.PHASE)
    hide()
    open_time = now()
    bpy.ops.wm.open_mainfile(filepath=str(next(folder.glob('*.blend'))),
                             load_ui=False, use_scripts=False)
    loaded_time = now()
    bpy.app.timers.register(main, first_interval=.01)
except Exception:
    wire.send(channel, {'error': traceback.format_exc()[-1400:]}, wire.REPLY)
    progress.close()
    channel.close()
    raise
