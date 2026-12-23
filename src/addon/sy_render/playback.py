# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional exact frame inspection, independent of Blender's playback clock."""
import bpy
from . import engine

_step = None


def reviewing(region):
    return bool(_step and _step[3] == region)


def stop():
    global _step
    _step = None
    if bpy.app.timers.is_registered(advance):
        bpy.app.timers.unregister(advance)


def advance():
    global _step
    if not _step or engine.RENDERING:
        _step = None
        return None
    scene, screen, direction, region, earliest = _step
    try:
        if (screen.is_animation_playing or scene.render.engine != 'SY_RENDER'
                or not any(a.type == 'VIEW_3D' and a.spaces.active.shading.type == 'RENDERED'
                    and any(r.as_pointer() == region for r in a.regions) for a in screen.areas)):
            _step = None
            return None
        e = next((e for e in engine.ENGINES if e._region == region), None)
        if not e or e._error or not e._live or e._live.warning:
            _step = None
            return None
        shown = e._drawn
        if (engine.now() >= earliest and shown and shown is e._live.last and not e._live.reload_at
                and shown['id'] == e._live.id and shown['frame'] == scene.frame_current
                and shown['sub'] == scene.frame_subframe):
            first, last = ((scene.frame_preview_start, scene.frame_preview_end)
                           if scene.use_preview_range else (scene.frame_start, scene.frame_end))
            frame = scene.frame_current + direction
            if not first <= frame <= last:
                frame = first if direction > 0 else last
            scene.frame_set(frame)
            _step = scene, screen, direction, region, engine.now() + scene.render.fps_base / scene.render.fps
        return .008
    except (ReferenceError, RuntimeError):
        _step = None
        return None


class SY_OT_review(bpy.types.Operator):
    bl_idname = 'render.sy_frame_review'
    bl_label = 'SY Frame Review'
    bl_description = 'Wait for a fresh SY image before advancing each frame'
    bl_translation_context = 'SY_RENDER'
    direction: bpy.props.IntProperty(default=1, min=-1, max=1)

    def execute(self, context):
        global _step
        stop()
        if not self.direction:
            for area in context.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()
            return {'FINISHED'}
        if context.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        regions = {r.as_pointer() for a in context.screen.areas
                   if a.type == 'VIEW_3D' and a.spaces.active.shading.type == 'RENDERED'
                   for r in a.regions if r.type == 'WINDOW'}
        view = next((e for e in engine.ENGINES if e._live and e._region in regions), None)
        if not view or view._live.warning:
            self.report({'WARNING'}, engine.tr('Check rendered view and simulation cache'))
            return {'CANCELLED'}
        _step = (context.scene, context.screen, self.direction, view._region, engine.now())
        view.tag_redraw()
        bpy.app.timers.register(advance)
        return {'FINISHED'}


class SY_OT_resync(bpy.types.Operator):
    bl_idname = 'render.sy_resync'
    bl_label = 'Refresh SY Scene'
    bl_description = 'Synchronize complex nodes, caches and geometry again'
    bl_translation_context = 'SY_RENDER'

    def execute(self, context):
        stop()
        for e in list(engine.ENGINES):
            if e._live:
                e._live.reset(force=True)
            e._fallback = False
            e._retry = 0
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()
        return {'FINISHED'}
