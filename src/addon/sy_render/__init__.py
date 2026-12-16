# SPDX-License-Identifier: GPL-3.0-or-later
bl_info = {
    'name': 'SY Render', 'author': 'SY Render contributors',
    'version': (0, 2, 0), 'blender': (4, 5, 0),
    'location': 'Properties > Render > Render Engine',
    'description': 'Native SY rendering through an included isolated core',
    'category': 'Render',
}
import sys
import bpy
from . import properties_render_sy as ui, playback
from .backend import validate_installation
from .engine import SYRenderEngine, tick, stop_all

_panels = []
_registered = []
_props_registered = False
# SY owns its samples, rays, shadows and volumes. Only expose shared controls
# used by the exported scene; never opt Cycles or third-party panels into SY.
_SHARED_RENDER_PANELS = frozenset({
    'RENDER_PT_color_management',
    'RENDER_PT_color_management_display_settings',
    'RENDER_PT_color_management_curves',
    'RENDER_PT_color_management_white_balance',
    'RENDER_PT_eevee_next_motion_blur',
    'RENDER_PT_eevee_next_motion_blur_curve',
    'RENDER_PT_eevee_next_depth_of_field',
    'RENDER_PT_eevee_next_film',
    'RENDER_PT_eevee_hair',
    'RENDER_PT_simplify',
    'RENDER_PT_simplify_viewport',
    'RENDER_PT_simplify_render',
    'RENDER_PT_simplify_greasepencil',
})


def _stock_panels():
    pending = list(bpy.types.Panel.__subclasses__())
    seen = set()
    while pending:
        panel = pending.pop()
        if panel in seen:
            continue
        seen.add(panel)
        pending.extend(panel.__subclasses__())
        if not panel.__module__.startswith('bl_ui.'):
            continue
        if (panel.__module__ == 'bl_ui.properties_render'
                and panel.__name__ not in _SHARED_RENDER_PANELS):
            continue
        engines = getattr(panel, 'COMPAT_ENGINES', None)
        if engines and 'BLENDER_EEVEE_NEXT' in engines and 'SY_RENDER' not in engines:
            yield panel, engines


@bpy.app.handlers.persistent
def _stop_workers(*_args):
    playback.stop()
    stop_all()


def register():
    global _props_registered
    if sys.platform != 'win32':
        raise RuntimeError('This SY package contains a Windows x64 core.')
    if bpy.app.version[:2] != (4, 5):
        raise RuntimeError('This SY package requires Blender 4.5.x.')
    validate_installation()
    if hasattr(bpy.types.Scene, 'sy_render'):
        raise RuntimeError(
            'Another SY Render copy is already active. Disable/remove the old '
            'SY Render (especially distribution-source), restart Blender, then '
            'enable this add-on. / 請先停用舊 SY Render（distribution-source）並重開 Blender。'
        )
    try:
        for cls in (SYRenderEngine, playback.SY_OT_review, playback.SY_OT_resync, *ui.classes):
            bpy.utils.register_class(cls)
            _registered.append(cls)
        ui.register_props()
        _props_registered = True
        for panel, engines in _stock_panels():
            local = 'COMPAT_ENGINES' in panel.__dict__
            _panels.append((panel, local, panel.__dict__.get('COMPAT_ENGINES')))
            panel.COMPAT_ENGINES = set(engines) | {'SY_RENDER'}
        bpy.app.timers.register(tick, persistent=True)
        for name in ('load_pre', 'render_init', 'render_cancel', 'quit_pre'):
            handlers = getattr(bpy.app.handlers, name, None)
            if handlers is not None and _stop_workers not in handlers:
                handlers.append(_stop_workers)
    except Exception:
        unregister()
        raise


def unregister():
    global _props_registered
    playback.stop()
    stop_all()
    for name in ('load_pre', 'render_init', 'render_cancel', 'quit_pre'):
        handlers = getattr(bpy.app.handlers, name, None)
        if handlers is not None and _stop_workers in handlers:
            handlers.remove(_stop_workers)
    if bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
    for panel, local, original in reversed(_panels):
        if local:
            panel.COMPAT_ENGINES = original
        else:
            del panel.COMPAT_ENGINES
    _panels.clear()
    if _props_registered:
        ui.unregister_props()
        _props_registered = False
    for cls in reversed(_registered):
        bpy.utils.unregister_class(cls)
    _registered.clear()
