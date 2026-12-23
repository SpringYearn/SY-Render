# SPDX-License-Identifier: GPL-3.0-or-later
"""State per RenderEngine / viewport. Only the Blender main thread touches RNA."""
from collections import OrderedDict
import os
import re
from pathlib import Path
from time import perf_counter as now
from uuid import uuid4

import bpy

from .backend import Job
from . import sy_wire as wire

LIVE = set()
LIGHT_ATTRS = ('energy', 'color', 'shadow_soft_size', 'size', 'size_y', 'spot_size',
               'spot_blend', 'angle', 'use_shadow', 'shape', 'diffuse_factor',
               'specular_factor', 'volume_factor', 'spread')


def matrix(m):
    return [list(r) for r in m]


def values(item, fields):
    out = {}
    for name in fields:
        if hasattr(item, name):
            val = getattr(item, name)
            out[name] = val if isinstance(val, (bool, int, float, str)) else list(val)
    return out


def inputs(mat):
    """Fast path only for numeric, unlinked sockets with unchanged topology."""
    if not mat.use_nodes or not mat.node_tree or mat.library:
        return None
    tree = mat.node_tree
    volume = any(n.type in ('PRINCIPLED_VOLUME', 'VOLUME_SCATTER', 'VOLUME_ABSORPTION')
                 for n in tree.nodes)
    if volume and (mat.animation_data or tree.animation_data):
        return None
    pins, signature = [], [(tree.as_pointer(), mat.as_pointer())]
    for node in tree.nodes:
        signature.append((node.name, node.bl_idname, node.mute, node.as_pointer()))
        if volume:
            # A volume edit can also tag its geometry. Only accept graphs whose
            # non-streamed state is small enough to compare without evaluating it.
            if node.type not in {'OUTPUT_MATERIAL', 'BSDF_PRINCIPLED', 'PRINCIPLED_VOLUME',
                                  'VOLUME_SCATTER', 'VOLUME_ABSORPTION', 'VOLUME_INFO',
                                  'MATH', 'VALUE', 'RGB'}:
                return None
            signature.append(tuple(getattr(node, k, None) for k in (
                'phase', 'is_active_output', 'target', 'distribution', 'subsurface_method',
                'operation', 'use_clamp')))
            for sock in (*node.inputs, *node.outputs):
                if not hasattr(sock, 'default_value'):
                    continue
                if (not sock.is_output and not sock.is_linked
                        and node.type in {'BSDF_PRINCIPLED', 'PRINCIPLED_VOLUME',
                                          'VOLUME_SCATTER', 'VOLUME_ABSORPTION'}
                        and sock.type in {'RGBA', 'VALUE', 'VECTOR'}):
                    continue
                val = sock.default_value
                signature.append((sock.identifier, val if isinstance(val, (str, int, float))
                                  else tuple(val)))
        if node.type not in ('BSDF_PRINCIPLED', 'PRINCIPLED_VOLUME',
                             'VOLUME_SCATTER', 'VOLUME_ABSORPTION'):
            continue
        for i, sock in enumerate(node.inputs):
            if not sock.is_linked and sock.type in ('RGBA', 'VALUE', 'VECTOR'):
                val = sock.default_value
                pins.append((node.name, i, val if isinstance(val, float) else list(val)))
    if not pins:
        return None
    signature.extend((l.from_socket.as_pointer(), l.to_socket.as_pointer(), l.is_muted, l.is_valid)
                     for l in tree.links)
    return signature, pins


def simple_world(world):
    """Fast numeric edits only for a direct background and optional constant fog."""
    if (not world or world.library or world.animation_data or not world.use_nodes
            or not world.node_tree or world.node_tree.animation_data):
        return None
    tree = world.node_tree
    if len(tree.nodes) not in (2, 3) or len(tree.links) != len(tree.nodes) - 1:
        return None
    out = next((n for n in tree.nodes if n.type == 'OUTPUT_WORLD'), None)
    if not out or out.mute or not out.is_active_output:
        return None
    if any(l.to_node != out or l.from_node.mute or l.is_muted or not l.is_valid
           for l in tree.links):
        return None
    surf = out.inputs['Surface']
    if len(surf.links) != 1 or surf.links[0].from_node.type != 'BACKGROUND':
        return None
    bg = surf.links[0].from_node
    signature = (world.as_pointer(), world.name, tree.as_pointer(), bg.name, out.name,
                 out.target, tuple(world.color),
                 tuple(getattr(world, k, None) for k in (
                     'use_eevee_finite_volume', 'probe_resolution', 'sun_threshold', 'sun_angle',
                     'use_sun_shadow', 'sun_shadow_maximum_resolution', 'sun_shadow_filter_radius',
                     'use_sun_shadow_jitter', 'sun_shadow_jitter_overblur')),
                 tuple((l.from_socket.as_pointer(), l.to_socket.as_pointer()) for l in tree.links))
    data = dict(node=bg.name, color=list(bg.inputs['Color'].default_value),
                strength=bg.inputs['Strength'].default_value)
    if len(tree.nodes) == 3:
        links = out.inputs['Volume'].links
        if len(links) != 1 or links[0].from_node.type != 'VOLUME_SCATTER':
            return None
        fog = links[0].from_node
        signature += (fog.name, getattr(fog, 'phase', None))
        data['fog'] = (fog.name, [(i, sock.default_value if sock.type == 'VALUE'
                                  else list(sock.default_value))
                                 for i, sock in enumerate(fog.inputs)
                                 if not sock.is_linked and sock.type in ('RGBA', 'VALUE')])
    return signature, data


def volume_key(obj):
    """Geometry tags accompany numeric VDB material edits. Reject actual data changes."""
    v = obj.data
    if (obj.library or v.library or v.animation_data or obj.animation_data or obj.modifiers
            or obj.constraints or not v.filepath or not v.materials):
        return None
    return (v.as_pointer(), v.name, v.filepath, v.is_sequence, v.sequence_mode,
            v.frame_start, v.frame_offset, v.frame_duration, obj.hide_render, obj.hide_viewport,
            tuple((slot.link, slot.material.as_pointer() if slot.material else 0)
                  for slot in obj.material_slots),
            tuple(tuple(row) for row in obj.matrix_basis),
            tuple((key, getattr(v.render, key, None)) for key in
                  ('space', 'step_size', 'clipping', 'precision')))


def volume_path(volume, current):
    path = Path(bpy.path.abspath(volume.filepath, library=volume.library))
    digits = re.search(r'(\d+)$', path.stem)
    if volume.is_sequence and digits:
        frame = current - volume.frame_start + 1
        count = volume.frame_duration
        mode = volume.sequence_mode
        if count < 1 or (mode == 'CLIP' and not 1 <= frame <= count):
            return None
        if mode == 'EXTEND':
            frame = max(1, min(frame, count))
        elif mode == 'REPEAT':
            frame = (frame-1) % count + 1
        elif mode == 'PING_PONG':
            frame = (frame-1) % max(1, (count-1)*2) + 1
            if frame > count:
                frame = 2*count-frame
        number = str(frame + volume.frame_offset).zfill(len(digits.group()))
        path = path.with_name(path.stem[:digits.start()] + number + path.suffix)
    return path


def cache_warning(scene, sources=None):
    """Do not bake, mutate or delete user caches from the host or preview."""
    for name in sources if sources is not None else scene.objects.keys():
        obj = scene.objects.get(name)
        if not obj:
            continue
        if obj.type == 'VOLUME' and obj.data.filepath:
            path = volume_path(obj.data, scene.frame_current)
            if path is not None and not path.is_file():
                return 'Volume file missing', obj.name + ' / ' + path.name
        for mod in obj.modifiers:
            if mod.type == 'FLUID' and mod.fluid_type == 'DOMAIN' and mod.domain_settings:
                ds = mod.domain_settings
                root = Path(bpy.path.abspath(ds.cache_directory, library=obj.library))
                if not root.is_dir() or not (root / 'data').is_dir():
                    return 'Simulation cache unavailable', obj.name
                if ds.cache_type == 'REPLAY':
                    return 'Unbaked simulation', obj.name
                if ds.cache_frame_start <= scene.frame_current <= ds.cache_frame_end:
                    if not next((root/'data').glob('*%04d.*' % scene.frame_current), None):
                        return 'Simulation cache unavailable', obj.name + ' / ' + str(scene.frame_current)
    return None


def settings(scene):
    p = scene.sy_render
    return values(p, (x.identifier for x in p.bl_rna.properties
                      if x.identifier not in ('name', 'rna_type', 'motion_drop', 'follow_final', 'preview_device')))


def has_geometry(layer, space):
    for obj in layer.objects:
        if obj.type in {'CAMERA', 'LIGHT', 'EMPTY', 'SPEAKER', 'LIGHT_PROBE', 'ARMATURE', 'LATTICE'} and not obj.is_instancer:
            continue
        if obj.visible_get(view_layer=layer, viewport=space):
            return True
    return False


class PoseCache:
    """Same snapshot and exact matrices only. No warping, blending or downscaling."""
    def __init__(self):
        self.entries = OrderedDict()
        self.bytes = 0

    def put(self, key, meta, data):
        if key is None or data.nbytes > 128 * 1024**2:
            return
        old = self.entries.pop(key, None)
        if old:
            self.bytes -= old[1].nbytes
        self.entries[key] = (meta.copy(), data)
        self.bytes += data.nbytes
        while len(self.entries) > 16 or self.bytes > 128 * 1024**2:
            # OrderedDict returns (pose, (metadata, image)). Only the image
            # contributes to the byte cap. Drop its reference after eviction.
            _pose, (_metadata, pixels) = self.entries.popitem(last=False)
            self.bytes -= pixels.nbytes

    def get(self, key):
        if key in self.entries:
            self.entries.move_to_end(key)
            return self.entries[key]


class WorkerError(RuntimeError):
    """A failure in the isolated preview process, after host export."""


def choose_backend(preference):
    if preference != 'AUTO':
        return preference
    # Conservative default. A user can explicitly test another Vulkan
    # implementation. The worker still checks each required device feature.
    try:
        import gpu
        adapter = gpu.platform.renderer_get().upper()
        if 'NVIDIA' in gpu.platform.vendor_get().upper() and 'RTX' in adapter:
            return 'VULKAN'
    except (AttributeError, RuntimeError):
        pass
    return 'OPENGL'


class Preview:
    def __init__(self, scene, backend=None):
        self.backend = backend or choose_backend(scene.sy_render.preview_device)
        import gpu
        self.packed = (self.backend == 'VULKAN' and gpu.platform.backend_type_get() == 'OPENGL'
                       and os.getenv('SY_ADDON_NO_HALF') != '1')
        self.reuse_upload = os.getenv('SY_ADDON_OWNED_UPLOAD') != '1'
        self.hardware_query = False
        self.uid = uuid4().hex
        self.job = self.channel = self.images = self.progress = None
        self.last = self.key = None
        self.id = self.seq = self.revision = 0
        self.sent = 0.0
        self.started = self.redrawn = now()
        self.phase = 'Starting SY preview'
        self.has_geometry = None
        self.forced = False
        self.scene_id = scene.as_pointer()
        self.cache = PoseCache()
        self.replay = self.pose = self.epoch = None
        self.changes = {}
        self.reload_at = 0
        self.scene = scene.name
        self.frame = (scene.frame_current, scene.frame_subframe)
        self.count = len(scene.objects)
        self.sources = [o.name for o in scene.objects if o.type == 'VOLUME'
                        or any(m.type == 'FLUID' for m in o.modifiers)]
        self.volumes = {name: volume_key(scene.objects[name]) for name in self.sources
                        if scene.objects[name].type == 'VOLUME'}
        self.warning = cache_warning(scene, self.sources)
        self.cache_frame = scene.frame_current
        self.materials = {m.name: inputs(m) for m in bpy.data.materials if m.users and not m.library}
        self.trees = {m.node_tree.as_pointer(): m.name for m in bpy.data.materials
                      if m.use_nodes and m.node_tree and not m.library}
        self.world_id = scene.world.as_pointer() if scene.world else 0
        self.world = simple_world(scene.world)
        self.objects = {o.name: o.as_pointer() for o in scene.objects}
        self.lights = {l.name: l.type for l in bpy.data.lights}
        try:
            self.channel = wire.control(self.uid)
            self.progress = wire.progress(self.uid)
            self.job = Job(scene, viewport=dict(uid=self.uid, pid=os.getpid(), backend=self.backend, half=self.packed))
            self.job.start()
            LIVE.add(self)
        except Exception:
            self.close()
            raise

    def close(self):
        LIVE.discard(self)
        if self.channel is not None:
            wire.send(self.channel, dict(stop=True))
        if self.job:
            self.job.cleanup()
            self.job = None
        if self.images:
            self.images.close()
            self.images = None
        if self.channel is not None:
            self.channel.close()
            self.channel = None
        if self.progress is not None:
            self.progress.close()
            self.progress = None

    def reset(self, force=False):
        # Repeated dependency graph tags must not kill the first render forever.
        self.cache = PoseCache()
        self.replay = self.pose = None
        t = now()
        if force:
            self.forced = True
            self.reload_at = t
        elif not self.forced:
            if not self.reload_at:
                self.deadline = t + 1.0
            self.reload_at = min(self.deadline, t + .26)

    def reload_due(self):
        return self.forced or (self.last is not None and 0 < self.reload_at <= now())

    def heartbeat(self):
        if (self.last is None or not self.last['final'] or self.last['id'] != self.id) and now() - self.redrawn > .45:
            self.redrawn = now()
            return True
        return False

    def update(self, graph):
        scene = graph.scene_eval.original
        frame = (scene.frame_current, scene.frame_subframe)
        if scene.name != self.scene or scene.as_pointer() != self.scene_id:
            self.reset(force=True)
            return
        if len(scene.objects) != self.count:
            self.reset(force=self.has_geometry is False and len(scene.objects) > self.count)
            return
        if frame != self.frame:
            self.cache = PoseCache()
            self.pose = self.replay = None
            # The worker evaluates the animation and its own disk caches.
            self.frame = frame
            return
        edits, mats = {}, set()
        # A pure node tree tag on the stock world can repeat indefinitely.
        # Recheck topology and numeric inputs before suppressing that tag.
        world = scene.world
        if (world.as_pointer() if world else 0) != self.world_id:
            self.reset()
            return
        node_world = bool(self.world and world and any(u.id.original == world.node_tree for u in graph.updates))
        tagged = {u.id.original.as_pointer() for u in graph.updates if isinstance(u.id, bpy.types.Material)}
        shading = bool(tagged)
        # VDB objects get a geometry tag as well as the separate shading-only
        # data tag. Only suppress this pair when the material delta below is
        # supported. Unknown edits and topology changes still trigger export.
        unchanged = {u.id.original.as_pointer() for u in graph.updates
                     if isinstance(u.id, bpy.types.Volume) and u.is_updated_shading
                     and not u.is_updated_geometry and not u.is_updated_transform} if tagged else set()
        valid_volumes = set()
        if unchanged:
            for obj_name, prior in self.volumes.items():
                obj = scene.objects.get(obj_name)
                if (prior and obj and obj.type == 'VOLUME' and obj.data.as_pointer() in unchanged
                        and volume_key(obj) == prior
                        and any(slot.material and slot.material.as_pointer() in tagged
                                for slot in obj.material_slots)):
                    valid_volumes.add(obj.data.as_pointer())
        if os.getenv('SY_ADDON_TRACE'):
            print('GRAPH', [(type(u.id).__name__,u.id.name,u.is_updated_geometry,
                         u.is_updated_transform,u.is_updated_shading) for u in graph.updates][:14], flush=True)
        for update in graph.updates:
            item = update.id.original
            name = item.name
            if isinstance(item, bpy.types.World) and world == item and node_world:
                continue
            if isinstance(item, bpy.types.Object):
                if item.library or self.objects.get(name) != item.as_pointer():
                    self.reset()
                elif (item.type == 'VOLUME' and update.is_updated_shading
                      and not update.is_updated_transform and item.data.as_pointer() in valid_volumes
                      and self.volumes.get(name) is not None and volume_key(item) == self.volumes[name]):
                    continue
                elif update.is_updated_geometry and item.type not in ('LIGHT', 'CAMERA'):
                    self.reset()
                elif update.is_updated_transform:
                    edits['objects', name] = dict(matrix=matrix(item.matrix_basis), hidden=item.hide_viewport)
            elif isinstance(item, bpy.types.Light):
                if item.library or self.lights.get(name) != item.type or item.use_nodes:
                    self.reset()
                else:
                    edits['lights', name] = values(item, LIGHT_ATTRS)
            elif isinstance(item, bpy.types.Mesh) and shading and not update.is_updated_geometry:
                # Editing a shared material also tags every mesh using it.
                continue
            elif isinstance(item, bpy.types.Volume) and item.as_pointer() in valid_volumes:
                continue
            elif isinstance(item, bpy.types.Material):
                mats.add(name)
            elif isinstance(item, bpy.types.NodeTree) and self.world and item == world.node_tree:
                current = simple_world(world)
                if current is None or current[0] != self.world[0]:
                    self.reset()
                elif current[1] != self.world[1]:
                    self.world = current
                    edits['world', world.name] = current[1]
            elif isinstance(item, bpy.types.NodeTree):
                owner = self.trees.get(item.as_pointer())
                if owner:
                    mats.add(owner)
                else:
                    self.reset()
            elif not isinstance(item, (bpy.types.Scene, bpy.types.Screen, bpy.types.WindowManager,
                                       bpy.types.WorkSpace, bpy.types.Camera)):
                self.reset()
        for name in mats:
            mat = bpy.data.materials.get(name)
            old = self.materials.get(name)
            new = inputs(mat) if mat else None
            if not new or not old or new[0] != old[0] or new[1] == old[1]:
                self.reset()
            else:
                self.materials[name] = new
                edits['materials', name] = new[1]
        # Deltas remain cumulative across skipped commands.
        if any(self.changes.get(k) != v for k, v in edits.items()):
            self.changes.update(edits)
            self.revision += 1

    def request(self, context, graph, size):
        scene = graph.scene_eval.original
        p = scene.sy_render
        rv, sv = context.region_data, context.space_data
        if self.cache_frame != scene.frame_current:
            self.cache_frame = scene.frame_current
            self.warning = cache_warning(scene, self.sources)
        config = settings(scene)
        samples = p.render_samples if p.follow_final else p.viewport_samples
        if p.follow_final:
            config['volume_tile_size_viewport'] = p.volume_tile_size
        camera = sv.camera if rv.view_perspective == 'CAMERA' else None
        optics = {}
        if camera and camera.type == 'CAMERA' and camera.data.dof.use_dof:
            data = camera.data
            optics = dict(name=camera.name, lens=data.lens, type=data.type,
                          clip=[data.clip_start, data.clip_end],
                          focus=data.dof.focus_object.name if data.dof.focus_object else None,
                          dof=values(data.dof, ('focus_distance','aperture_fstop','aperture_blades',
                                      'aperture_rotation','aperture_ratio','focus_subtarget')))
        from .playback import reviewing
        playing = bool(context.screen.is_animation_playing or reviewing(self.region))
        view = dict(playing=playing, frame=scene.frame_current, sub=scene.frame_subframe, layer=context.view_layer.name,
                    optics=optics, view=matrix(rv.view_matrix), proj=matrix(rv.window_matrix), size=size,
                    lens=sv.lens, clip=[sv.clip_start, sv.clip_end], revision=self.revision,
                    samples=samples, drop=p.motion_drop, settings=config)
        if self.has_geometry is None or (self.key and self.key['layer'] != view['layer']):
            self.has_geometry = has_geometry(context.view_layer, sv)
        if view == self.key or (self.reload_at and self.key is not None):
            return
        if not self.images or size != self.images.size:
            if self.images:
                self.images.close()
            self.images = wire.Images(uuid4().hex, size)
        # Invalidate on changes to the scene, settings, optics, layer, time or
        # region. Only a camera move *within* this epoch can reuse pixels.
        epoch = {k: v for k, v in view.items() if k not in ('view', 'proj')}
        if epoch != self.epoch:
            self.epoch = epoch
            self.cache = PoseCache()
        self.pose = None if (playing or self.reload_at or self.warning) else (
            tuple(map(tuple, view['view'])), tuple(map(tuple, view['proj'])))
        self.key = view
        self.id += 1
        self.frame = view['frame'], view['sub']
        start = now()
        cadence = min(.2, start - self.sent)
        self.sent = start
        self.replay = None
        hit = self.cache.get(self.pose)
        if hit:
            meta, pixels = hit
            self.replay = (dict(meta, id=self.id, sent=start, ready=start, cached=True,
                                gpu=0, read=0, transfer=0, serial=None), pixels)
        try:
            wire.WORD.pack_into(self.progress, wire.REQUESTED, self.id)
            wire.send(self.channel, dict(**view, id=self.id, buffer=self.images.uid, sent=start,
                      cadence=cadence, reuse=hit[0]['samples'] if hit else 0,
                      complete=bool(hit and hit[0]['final']), changes=[(kind, name, val) for (kind, name), val in self.changes.items()]))
        except OverflowError:
            self.reset(force=True)

    def submitting(self):
        if self.progress is None or wire.WORD.unpack_from(self.progress, wire.ACTIVE)[0] != self.id:
            return 0
        return wire.WORD.unpack_from(self.progress, wire.SUBMITTED)[0]

    def save_startup(self, meta):
        """One anonymous performance record. No project path, object or user names."""
        import json
        try:
            stats = dict(meta['startup'])
            stats.update(version='0.2.6', size=self.images.size,
                         launch=round(self.job.launched-self.started, 4),
                         received=round(now()-self.started, 4))
            # Only read the small prefix for the very first actual draw. Lines
            # are flushed by the native code before the mailbox is published.
            with (self.job.folder/'worker.log').open('rb') as f:
                for line in f.read(65536).decode('utf8', 'replace').splitlines():
                    m = re.fullmatch(r'SY_TIMING (static_and_default|world_sync|draw_samples) ([0-9.]+)', line)
                    if line.startswith('SY_QUERY_BUILD '):
                        stats['hardware_query'] = 'active=1' in line
                    if m:
                        stats.setdefault(m[1], float(m[2]))
            self.backend = stats.get('backend', self.backend)
            self.hardware_query = bool(stats.get('hardware_query'))
            text = json.dumps(stats, allow_nan=False)
            print('SY_PREVIEW_STARTUP', text, flush=True)
            folder = Path(bpy.utils.user_resource('DATAFILES',create=True))
            (folder/'sy_render_last_startup.json').write_text(text,encoding='utf8')
        except (ValueError, OSError, TypeError, AttributeError):
            pass

    def receive(self, playing=False):
        phase = wire.get(self.channel, wire.PHASE)
        if phase:
            self.phase = phase[1]['phase']
        if self.replay and self.job.poll() is None:
            result, self.replay = self.replay, None
            return result
        result = wire.get(self.channel, wire.REPLY, self.seq)
        if result:
            self.seq, meta = result
            if 'error' in meta:
                raise WorkerError(meta['error'])
            if meta.get('startup'):
                self.save_startup(meta)
            late = meta['id'] != self.id
            # Presentation can lag while moving. Once still, wait for the
            # exact current token, even after a seek back to the same frame.
            if late and (meta['samples'] != 1 or (not playing and
                         (meta['frame'] != self.frame[0] or meta['sub'] != self.frame[1]
                          or now()-self.sent > .065))):
                return None
            if (self.reload_at and not playing and
                    (meta['frame'], meta['sub']) != self.frame):
                self.forced = True
                return None
            if meta['buffer'] != self.images.uid:
                return None
            if self.last and self.last['id'] > meta['id']:
                return None
            # Only the immediate host upload consumes a late image. Never
            # let a transient buffer escape into a pose or animation cache.
            meta['received'] = now()
            pixels = self.images.read(meta['serial'], packed=self.packed,
                                      transient=late and self.reuse_upload)
            meta['copied'] = now()
            if pixels is not None:
                # A lagging image can be displayed during navigation but must
                # never be stored under the current pose.
                if not late and not self.reload_at and (meta['samples'] == 1 or meta['final']):
                    self.cache.put(self.pose, meta, pixels)
                return meta, pixels
        if self.job.poll() is not None:
            with (self.job.folder / 'worker.log').open('rb') as f:
                f.seek(max(0, os.fstat(f.fileno()).st_size-1200))
                log = f.read().decode('utf8', errors='replace')
            print(log, flush=True)
            raise WorkerError('SY preview stopped')
        return None

    def dirty(self):
        return (self.reload_due() or self.heartbeat() or self.job.poll() is not None
                or wire.WORD.unpack_from(self.channel, wire.REPLY)[0] != self.seq)
