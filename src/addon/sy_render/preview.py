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
    pins, signature = [], []
    for node in tree.nodes:
        signature.append((node.name, node.bl_idname, node.mute))
        if node.type != 'BSDF_PRINCIPLED':
            continue
        for i, sock in enumerate(node.inputs):
            if not sock.is_linked and sock.type in ('RGBA', 'VALUE', 'VECTOR'):
                val = sock.default_value
                pins.append((node.name, i, val if isinstance(val, float) else list(val)))
    if not pins:
        return None
    signature.extend((l.from_socket.as_pointer(), l.to_socket.as_pointer()) for l in tree.links)
    return signature, pins


def simple_world(world):
    """Handle the plain Background -> World Output graph, not arbitrary world shaders."""
    if (not world or world.library or world.animation_data or not world.use_nodes
            or not world.node_tree or world.node_tree.animation_data):
        return None
    tree = world.node_tree
    if len(tree.nodes) != 2 or len(tree.links) != 1:
        return None
    link = tree.links[0]
    bg, out = link.from_node, link.to_node
    if (bg.type != 'BACKGROUND' or out.type != 'OUTPUT_WORLD' or bg.mute or out.mute
            or link.is_muted or not link.is_valid or link.to_socket != out.inputs['Surface']):
        return None
    signature = (world.as_pointer(), world.name, tree.as_pointer(), bg.name, out.name,
                 out.target, tuple(world.color), world.use_sun_shadow if hasattr(world, 'use_sun_shadow') else None)
    return signature, dict(node=bg.name, color=list(bg.inputs['Color'].default_value),
                           strength=bg.inputs['Strength'].default_value)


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
                      if x.identifier not in ('name', 'rna_type', 'motion_drop', 'follow_final')))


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
            self.bytes -= self.entries.popitem(last=False)[1].nbytes

    def get(self, key):
        if key in self.entries:
            self.entries.move_to_end(key)
            return self.entries[key]


class Preview:
    def __init__(self, scene):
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
            self.job = Job(scene, viewport=dict(uid=self.uid, pid=os.getpid()))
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
        shading = any(isinstance(u.id, bpy.types.Material) for u in graph.updates)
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
                elif not shading:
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
            stats.update(version='0.2.3', size=self.images.size,
                         launch=round(self.job.launched-self.started, 4),
                         received=round(now()-self.started, 4))
            # Only read the small prefix for the very first actual draw. Lines
            # are flushed by the native code before the mailbox is published.
            with (self.job.folder/'worker.log').open('rb') as f:
                for line in f.read(65536).decode('utf8', 'replace').splitlines():
                    m = re.fullmatch(r'SY_TIMING (static_and_default|world_sync|draw_samples) ([0-9.]+)', line)
                    if m:
                        stats.setdefault(m[1], float(m[2]))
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
                raise RuntimeError(meta['error'])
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
            pixels = self.images.read(meta['serial'])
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
            raise RuntimeError('SY preview stopped')
        return None

    def dirty(self):
        return (self.reload_due() or self.heartbeat() or self.job.poll() is not None
                or wire.WORD.unpack_from(self.channel, wire.REPLY)[0] != self.seq)
