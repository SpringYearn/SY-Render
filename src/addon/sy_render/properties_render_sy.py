# SPDX-FileCopyrightText: 2026 SY Render contributors
# SPDX-License-Identifier: GPL-2.0-or-later

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty
from bpy.types import Operator, Panel, PropertyGroup
from .properties_render_sy_i18n import register_translations, unregister_translations

SY_I18N_CONTEXT = "SY_RENDER"


def refresh(self, context):
    self.id_data.update_tag()
    if context.screen:
        for area in context.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def bloom_mode_get(self):
    # Existing files with an explicitly stored length keep their old mode.
    return int(self.get('bloom_falloff_mode', 0 if 'bloom_decay' in self else 1))


def bloom_mode_set(self, value):
    self['bloom_falloff_mode'] = value


class SY_RenderSettings(PropertyGroup):
    finish_reflection: FloatProperty(
        name="Layered GGX Response", default=0.0, min=0.0, max=1.0, precision=3, update=refresh,
        description="Blend the original world-hit Fresnel with the integrated GGX response for rough reflections and glass receivers. Zero preserves the previous look",
        translation_context=SY_I18N_CONTEXT)
    finish_shadow: FloatProperty(
        name="Penumbra Bounce", default=0.0, min=0.0, max=1.0, precision=3, update=refresh,
        description="Add a bounded amount of colored bounce to partially shaded diffuse and skin surfaces. Fully blocked and fully lit endpoints stay fixed",
        translation_context=SY_I18N_CONTEXT)
    finish_fog: FloatProperty(
        name="Volumetric Rim", default=0.0, min=0.0, max=1.0, precision=3, update=refresh,
        description="Concentrate direct fog scattering toward backlights while preserving the total phase energy and average direction. Zero keeps the original phase",
        translation_context=SY_I18N_CONTEXT)
    finish_dispersion: FloatProperty(
        name="Glass Dispersion", default=0.0, min=0.0, max=1.0, precision=3, update=refresh,
        description="Separate red and blue refraction on visible receivers through smooth glass with thickness. Zero keeps the original sample",
        translation_context=SY_I18N_CONTEXT)
    preview_device: EnumProperty(
        name="Preview Backend", default='AUTO', update=refresh,
        translation_context=SY_I18N_CONTEXT,
        description="Select the isolated SY viewport backend. Final renders always use the full OpenGL path",
        items=[
            ('AUTO', "Automatic", "Prefer Vulkan on NVIDIA RTX and retry with OpenGL if the preview worker fails"),
            ('VULKAN', "Vulkan", "Use Vulkan ray queries when supported and the complete software tree otherwise"),
            ('OPENGL', "OpenGL", "Use the OpenGL compatibility path in the preview worker"),
        ])
    motion_drop: IntProperty(name="Max Sample Reduction", min=0, max=90, default=25, subtype='PERCENTAGE',
        update=refresh, translation_context=SY_I18N_CONTEXT,
        description="Limit the moving sample target reduction. First samples appear immediately even at zero")
    follow_final: BoolProperty(name="Match Final Samples and Volume", default=False, update=refresh,
        translation_context=SY_I18N_CONTEXT, description="Use final sample count and volume cell size in the preview only")
    render_samples: IntProperty(name='Render Samples', default=64, min=1, max=4096, update=refresh, description='SY Render: Samples used for the final image', translation_context='SY_RENDER')
    viewport_samples: IntProperty(name='Viewport Samples', default=16, min=1, max=4096, update=refresh, description='SY Render: Samples used for the rendered viewport', translation_context='SY_RENDER')
    use_raytracing: BoolProperty(name='Reflection & Transmission Rays', default=True, update=refresh, description='SY Render: Enable reflection and transmission rays with screen tracing, optional world emission hits and probe fallback', translation_context='SY_RENDER')
    use_fast_gi: BoolProperty(name='Fast Indirect Lighting', default=True, update=refresh, description='SY Render: Use the fast indirect lighting approximation', translation_context='SY_RENDER')
    ray_resolution: EnumProperty(name='Reflection Resolution', items=[('1', 'Full', 'SY Render: One ray per pixel', 1), ('2', 'Half', 'SY Render: Lower memory and render cost', 2), ('4', 'Quarter', 'SY Render: Fast preview', 4)], default='2', update=refresh, description='SY Render: Resolution of traced surface rays', translation_context='SY_RENDER')
    trace_precision: FloatProperty(name='Trace Precision', default=0.5, min=0, max=1, update=refresh, description='SY Render: Precision of screen-space ray intersections', translation_context='SY_RENDER')
    trace_max_roughness: FloatProperty(name='Traced Roughness', default=0.5, min=0, max=1, update=refresh, description='SY Render: Roughness threshold for traced rays and fast indirect lighting', translation_context='SY_RENDER')
    use_denoise: BoolProperty(name='Reflection Denoise', default=True, update=refresh, description='SY Render: Reduce noise in traced reflections and transmission', translation_context='SY_RENDER')
    reflection_detail: FloatProperty(name="Reflection Detail Preservation", default=.65, min=0, max=1, update=refresh,
        description="SY Render: Preserve fine glossy reflections by narrowing spatial denoising; zero uses the previous filter, higher values may reveal more noise", translation_context=SY_I18N_CONTEXT)
    world_surface_transport: BoolProperty(name="World Surface Transport", default=True, update=refresh,
        description="SY Render: Trace supported opaque PBR and UV image materials outside the screen for reflections, transmission and diffuse bounce; unsupported hit materials retain probe fallback", translation_context=SY_I18N_CONTEXT)
    world_emission_reflections: BoolProperty(name="World Emission Reflections", default=True, update=refresh,
        description="SY Render: Trace constant emissive mesh reflections and transmission outside the screen, with supported opaque mesh occlusion", translation_context=SY_I18N_CONTEXT)
    glossy_detail: BoolProperty(name='Glossy Detail', default=True, update=refresh, description='SY Render: Preserve fine glossy reflections; moving surfaces may reveal more noise', translation_context='SY_RENDER')
    cinematic_lighting: BoolProperty(name='Cinematic Lighting', default=True, update=refresh, description='SY Render: Recover diffuse bounce light and retain skin shaping; enabled by default', translation_context='SY_RENDER')
    thin_transmission: BoolProperty(name='Thin Skin Transmission', default=True, update=refresh, description='SY Render: Enhance backlighting in thin SSS surfaces while keeping thick areas opaque', translation_context='SY_RENDER')
    sss_auto_thickness: BoolProperty(name="Auto SSS Thickness", default=True, update=refresh,
        description="SY Render: Estimate unlinked subsurface thickness from geometry shadows; linked thickness keeps priority", translation_context=SY_I18N_CONTEXT)
    glass_recovery: BoolProperty(name='Glass Recovery', default=True, update=refresh, description='SY Render: Recover glass rays using their actual direction and validated background depth', translation_context='SY_RENDER')
    internal_glass: BoolProperty(name='Internal Glass Transport', default=True, update=refresh, description='SY Render: Trace up to four internal reflections in clear spherical thickness with Fresnel weights', translation_context='SY_RENDER')
    shadow_color: BoolProperty(name='Shadow Color', default=True, update=refresh, description='SY Render: Retain a small light-colored bounce response in diffuse shadows', translation_context='SY_RENDER')
    shadow_rays: IntProperty(name='Shadow Rays', default=1, min=1, max=16, update=refresh, description='SY Render: Number of rays used for shadow sampling', translation_context='SY_RENDER')
    shadow_steps: IntProperty(name='Shadow Steps', default=6, min=1, max=16, update=refresh, description='SY Render: Number of steps used when tracing shadows', translation_context='SY_RENDER')
    shadow_pool_size: EnumProperty(name="Shadow Storage (MB)", items=[
        (str(v),str(v),"SY Render: Explicit shadow storage capacity in megabytes; larger pools hold more shadow pages without changing ray or map quality",v)
        for v in (128,256,512,1024,1536,2048)], default='512', update=refresh,
        description="SY Render: Shadow atlas capacity; selected size is used directly without automatic memory protection", translation_context=SY_I18N_CONTEXT)
    shadow_jitter: BoolProperty(name='Viewport Soft Shadows', default=False, update=refresh, description='SY Render: Jitter shadows in the rendered viewport', translation_context='SY_RENDER')
    mesh_emitters: BoolProperty(name="Emissive Mesh Lighting", default=True, update=refresh,
        description="SY Render: Illuminate surfaces and fog from constant emission rectangles, triangles and closed convex meshes", translation_context=SY_I18N_CONTEXT)
    mesh_light_detail: EnumProperty(name="Curved Mesh Light Detail", items=[
        (str(v), str(v), "SY Render: Maximum directional light patches per closed convex emitter", v)
        for v in (4,8,16)], default='8', update=refresh, translation_context=SY_I18N_CONTEXT,
        description="SY Render: More patches improve curved emission at higher render cost; rectangles are unchanged")
    mesh_light_budget: EnumProperty(name="Mesh Light Budget", items=[
        (str(v), str(v), "SY Render: Maximum extra light patches for nonrectangular emitters", v)
        for v in (32,64,128,256,512,1024,2048,4096)] + [
        ('0', 'Unlimited', 'SY Render: No scene mesh patch budget; all supported emitters retain the selected detail and may cost substantially more', 0)], default='128', update=refresh, translation_context=SY_I18N_CONTEXT,
        description="SY Render: Scene limit for triangle and convex emission lights; zero is unlimited, finite limits skip and report excess whole emitters")
    fire_lighting: BoolProperty(name="Fire Volume Lighting", default=True, update=refresh,
        description="SY Render: Illuminate surfaces and fog from evaluated gas flames with constant Principled Volume blackbody inputs", translation_context=SY_I18N_CONTEXT)
    fire_surface_lighting: BoolProperty(name="Fire Surface Lighting", default=True, update=refresh,
        description="SY Render: Approximate glossy highlights and thin-surface lighting from flames", translation_context=SY_I18N_CONTEXT)
    fire_light_detail: EnumProperty(name="Fire Light Detail", items=[
        (str(v), str(v), "SY Render: Maximum light regions per gas domain", v) for v in (1,8,27)],
        default='8', update=refresh, translation_context=SY_I18N_CONTEXT,
        description="SY Render: World-space regions for base simulation flame lighting; more regions cost more and improve distribution")
    bloom: BoolProperty(name="Bloom", default=False, update=refresh,
        description="SY Render: Enable an HDR glow with an exponential radial falloff", translation_context=SY_I18N_CONTEXT)
    bloom_strength: FloatProperty(name="Bloom Amplitude (a)", default=.2, min=0, max=2, update=refresh,
        description="SY Render: Amount of glow added around bright surfaces", translation_context=SY_I18N_CONTEXT)
    bloom_threshold: FloatProperty(name="Bloom Threshold", default=1, min=0, max=100, update=refresh,
        description="SY Render: Scene-linear brightness above which surfaces produce glow", translation_context=SY_I18N_CONTEXT)
    bloom_falloff_mode: EnumProperty(name="Bloom Falloff", items=[
        ('0', 'Decay Length', 'SY Render: Use exp(-r/L) with an adjustable decay length', 0),
        ('1', 'Exponential Coefficient', 'SY Render: Use g(r)=a*exp(-k*r) with adjustable amplitude and decay rate', 1)],
        default='1', get=bloom_mode_get, set=bloom_mode_set, update=refresh, description="SY Render: Choose the exponential falloff control", translation_context=SY_I18N_CONTEXT)
    bloom_decay_rate: FloatProperty(name="Bloom Decay Rate (k)", default=.5, min=.125, max=2, update=refresh,
        description="SY Render: Exponential decay rate per percentage point of image height; larger values make a tighter glow", translation_context=SY_I18N_CONTEXT)
    bloom_decay: FloatProperty(name="Bloom Decay Length", default=2, min=.5, max=8, subtype='PERCENTAGE', update=refresh,
        description="SY Render: Distance where the radial glow falls to one over e, as a percentage of image height", translation_context=SY_I18N_CONTEXT)
    volume_backscatter: FloatProperty(name="Volume Backscatter", default=.15, min=0, max=1, update=refresh,
        description="SY Render: Mix a broader reverse scattering lobe into anisotropic fog; zero keeps the material phase, this does not add light bounces", translation_context=SY_I18N_CONTEXT)
    volume_multiscatter: FloatProperty(name="Volume Multiple Scattering", default=.6, min=0, max=1, update=refresh,
        description="SY Render: Approximate light spreading through self-shadowed fog while respecting opaque blockers; zero restores single scattering", translation_context=SY_I18N_CONTEXT)
    volume_precision: BoolProperty(name="Precise Volume Transport", default=True, update=refresh,
        description='SY Render: Preserve faint emission and accurately reconstruct partial volume segments', translation_context=SY_I18N_CONTEXT)
    volume_tile_size: EnumProperty(name="Render Volume Resolution", items=[
        (str(v), str(v), 'SY Render: '+tip, v) for v, tip in [(1,"One pixel per cell"),(2,"Two pixels per cell"),
        (4,"Four pixels per cell"),(8,"Eight pixels per cell"),(16,"Sixteen pixels per cell")]], default='8', update=refresh,
        description='SY Render: Pixel width of a volume cell; smaller values require more memory', translation_context=SY_I18N_CONTEXT)
    volume_tile_size_viewport: EnumProperty(name="Viewport Volume Resolution", items=[
        (str(v), str(v), 'SY Render: '+tip, v) for v, tip in [(1,"One pixel per cell"),(2,"Two pixels per cell"),
        (4,"Four pixels per cell"),(8,"Eight pixels per cell"),(16,"Sixteen pixels per cell")]], default='8', update=refresh,
        description="SY Render: Pixel width of a viewport volume cell; independent of final rendering", translation_context=SY_I18N_CONTEXT)
    volume_steps: IntProperty(name="Volume Steps", default=64, min=8, max=256, update=refresh,
        description='SY Render: Number of depth slices used for volume integration', translation_context=SY_I18N_CONTEXT)
    volume_shadows: BoolProperty(name="Volume Shadows", default=True, update=refresh,
        description='SY Render: Account for attenuation of light inside the volume', translation_context=SY_I18N_CONTEXT)
    volume_shadow_steps: IntProperty(name="Volume Shadow Steps", default=16, min=1, max=64, update=refresh,
        description='SY Render: Steps used to sample self-shadowing inside volumes', translation_context=SY_I18N_CONTEXT)
    volume_custom_range: BoolProperty(name="Custom Volume Range", default=False, update=refresh,
        description='SY Render: Use manual near and far distances instead of camera clipping', translation_context=SY_I18N_CONTEXT)
    volume_start: FloatProperty(name="Volume Start", default=.1, min=.001, max=10000, update=refresh,
        description='SY Render: Near distance of the volume grid', translation_context=SY_I18N_CONTEXT)
    volume_end: FloatProperty(name="Volume End", default=100, min=.01, max=100000, update=refresh,
        description='SY Render: Far distance of the volume grid', translation_context=SY_I18N_CONTEXT)
    volume_distribution: FloatProperty(name="Volume Distribution", default=.8, min=0, max=1, update=refresh,
        description='SY Render: Distribute perspective volume slices between near and far distances', translation_context=SY_I18N_CONTEXT)



class SY_RENDER_OT_finish(Operator):
    bl_idname = "render.sy_render_finish"
    bl_label = "Cinematic Response"
    bl_description = "Adjust only the four cinematic response sliders. Samples and volume resolution stay unchanged"
    bl_translation_context = SY_I18N_CONTEXT
    bl_options = {'UNDO'}

    original: BoolProperty(name="Use the original lighting response", default=False,
                           description="Restore the four lighting controls to zero",
                           translation_context=SY_I18N_CONTEXT)

    def execute(self, context):
        p = context.scene.sy_render
        p.finish_reflection, p.finish_shadow, p.finish_fog, p.finish_dispersion = (
            (0, 0, 0, 0) if self.original else (.8, .45, .55, .27))
        return {'FINISHED'}


class SY_RENDER_OT_preset(Operator):
    bl_idname = "render.sy_render_preset"
    bl_label = "SY Render Quality"
    bl_description = "SY Render: Apply the selected SY quality budget"
    bl_translation_context = SY_I18N_CONTEXT
    bl_options = {'UNDO'}
    preset: EnumProperty(name="Quality Preset", description='SY Render: Choose the sample and ray resolution budget', translation_context=SY_I18N_CONTEXT, items=[('FAST', "Fast", ""), ('BALANCED', "Balanced", ""),
                               ('CINEMATIC', "Cinematic", "")])

    def execute(self, context):
        p = context.scene.sy_render
        p.render_samples, p.viewport_samples, p.ray_resolution, p.shadow_rays = {
            'FAST': (32, 16, '4', 1),
            'BALANCED': (64, 16, '2', 1),
            'CINEMATIC': (64, 32, '1', 2),
        }[self.preset]
        p.use_raytracing = p.use_fast_gi = p.use_denoise = p.glossy_detail = True
        p.cinematic_lighting = True
        p.thin_transmission = p.glass_recovery = p.shadow_color = p.internal_glass = True
        p.shadow_jitter = self.preset == 'CINEMATIC'
        p.volume_tile_size, p.volume_steps, p.volume_shadow_steps = {
            'FAST': ('16', 48, 8), 'BALANCED': ('8', 64, 16), 'CINEMATIC': ('4', 128, 32)
        }[self.preset]
        p.volume_tile_size_viewport = '16' if self.preset == 'FAST' else '8'
        p.volume_precision = p.volume_shadows = True
        return {'FINISHED'}


class SYRenderPanel:
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"
    bl_parent_id = 'RENDER_PT_sy_render'
    bl_translation_context = SY_I18N_CONTEXT

    @classmethod
    def poll(cls, context):
        return context.engine == 'SY_RENDER'

    def settings_layout(self, context):
        self.layout.use_property_split = True
        self.layout.use_property_decorate = False
        return context.scene.sy_render, self.layout


class RENDER_PT_sy_render(Panel):
    bl_label = "SY Render"
    bl_space_type = 'PROPERTIES'
    bl_region_type = 'WINDOW'
    bl_context = "render"

    @classmethod
    def poll(cls, context):
        return context.engine == 'SY_RENDER'

    def draw(self, context):
        p = context.scene.sy_render
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        row = layout.row(align=True)
        for ident, label in [('FAST', "Fast"), ('BALANCED', "Balanced"), ('CINEMATIC', "Cinematic")]:
            row.operator('render.sy_render_preset', text=label, text_ctxt=SY_I18N_CONTEXT).preset = ident
        layout.prop(p, 'render_samples')
        row = layout.row()
        row.enabled = not p.follow_final
        row.prop(p, 'viewport_samples')
        layout.prop(p, 'preview_device')
        layout.prop(p, 'follow_final')
        layout.prop(p, 'motion_drop', slider=True)
        row = layout.row(align=True)
        row.label(text="SY Frame Review", text_ctxt=SY_I18N_CONTEXT)
        for direction, icon in ((-1, 'PLAY_REVERSE'), (0, 'PAUSE'), (1, 'PLAY')):
            row.operator("render.sy_frame_review", text="", icon=icon).direction = direction
        layout.operator("render.sy_resync", icon="FILE_REFRESH")


class RENDER_PT_sy_lighting(SYRenderPanel, Panel):
    bl_label = "Lighting and Surfaces"

    def draw(self, context):
        p, layout = self.settings_layout(context)
        for name in ('cinematic_lighting', 'shadow_color', 'use_fast_gi',
                     'thin_transmission', 'sss_auto_thickness', 'mesh_emitters'):
            layout.prop(p, name)
        box = layout.box()
        box.label(text="Cinematic Response", text_ctxt=SY_I18N_CONTEXT)
        row = box.row(align=True)
        row.operator('render.sy_render_finish', text="Apply Cinematic Response",
                     text_ctxt=SY_I18N_CONTEXT).original = False
        row.operator('render.sy_render_finish', text="Original Response",
                     text_ctxt=SY_I18N_CONTEXT).original = True
        row = box.row()
        row.enabled = p.use_raytracing and p.world_surface_transport
        row.prop(p, 'finish_reflection', slider=True)
        row = box.row()
        row.enabled = p.shadow_color
        row.prop(p, 'finish_shadow', slider=True)
        row = box.row()
        row.enabled = p.use_raytracing
        row.prop(p, 'finish_dispersion', slider=True)
        box.prop(p, 'finish_fog', slider=True)
        emit = layout.column()
        emit.enabled = p.mesh_emitters
        for name in ('mesh_light_detail', 'mesh_light_budget'):
            emit.prop(p, name)


class RENDER_PT_sy_reflections(SYRenderPanel, Panel):
    bl_label = "Reflections and Glass"

    def draw(self, context):
        p, layout = self.settings_layout(context)
        layout.prop(p, 'use_raytracing')
        col = layout.column()
        col.enabled = p.use_raytracing
        for name in ('world_emission_reflections', 'world_surface_transport', 'glass_recovery',
                     'internal_glass', 'ray_resolution', 'trace_precision',
                     'trace_max_roughness', 'use_denoise'):
            col.prop(p, name)
        detail = col.column()
        detail.enabled = p.use_denoise
        detail.prop(p, 'glossy_detail')
        preserve = detail.column()
        preserve.enabled = p.glossy_detail
        preserve.prop(p, 'reflection_detail')


class RENDER_PT_sy_shadows(SYRenderPanel, Panel):
    bl_label = "Shadows"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        p, layout = self.settings_layout(context)
        for name in ('shadow_rays', 'shadow_steps', 'shadow_jitter', 'shadow_pool_size'):
            layout.prop(p, name)


class RENDER_PT_sy_volumes(SYRenderPanel, Panel):
    bl_label = "Volumes and Effects"

    def draw(self, context):
        p, layout = self.settings_layout(context)
        row = layout.row()
        row.enabled = not p.follow_final
        row.prop(p, 'volume_tile_size_viewport')
        for name in ('volume_tile_size', 'volume_steps',
                     'volume_backscatter', 'volume_multiscatter', 'volume_precision', 'volume_shadows'):
            layout.prop(p, name)
        col = layout.column()
        col.enabled = p.volume_shadows
        col.prop(p, 'volume_shadow_steps')
        layout.prop(p, 'volume_custom_range')
        col = layout.column()
        col.enabled = p.volume_custom_range
        for name in ('volume_start', 'volume_end'):
            col.prop(p, name)
        layout.prop(p, 'volume_distribution')


class RENDER_PT_sy_fire(SYRenderPanel, Panel):
    bl_label = "Fire Lighting"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        p, layout = self.settings_layout(context)
        layout.prop(p, 'fire_lighting')
        col = layout.column()
        col.enabled = p.fire_lighting
        for name in ('fire_light_detail', 'fire_surface_lighting'):
            col.prop(p, name)


class RENDER_PT_sy_bloom(SYRenderPanel, Panel):
    bl_label = "Bloom"
    bl_options = {'DEFAULT_CLOSED'}

    def draw_header(self, context):
        self.layout.prop(context.scene.sy_render, 'bloom', text="")

    def draw(self, context):
        p, layout = self.settings_layout(context)
        layout.enabled = p.bloom
        for name in ('bloom_strength', 'bloom_threshold', 'bloom_falloff_mode'):
            layout.prop(p, name)
        layout.prop(p, 'bloom_decay_rate' if p.bloom_falloff_mode == '1' else 'bloom_decay')


def register_props():
    register_translations()
    bpy.types.Scene.sy_render = PointerProperty(type=SY_RenderSettings)


def unregister_props():
    unregister_translations()
    del bpy.types.Scene.sy_render


classes = (
    SY_RenderSettings, SY_RENDER_OT_finish, SY_RENDER_OT_preset, RENDER_PT_sy_render,
    RENDER_PT_sy_lighting, RENDER_PT_sy_reflections, RENDER_PT_sy_shadows,
    RENDER_PT_sy_volumes, RENDER_PT_sy_fire, RENDER_PT_sy_bloom,
)
