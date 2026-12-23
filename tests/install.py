# SPDX-License-Identifier: GPL-3.0-or-later
"""Use a fresh profile, never ordinary user preferences."""
import os
from pathlib import Path
import bpy
root=Path(os.environ['SY_TEST_ROOT']).resolve()
for key in ('CONFIG','SCRIPTS','DATAFILES','EXTENSIONS'):
    folder=Path(os.environ['BLENDER_USER_'+key]).resolve()
    assert folder.is_relative_to(root/'qa21')
    folder.mkdir(exist_ok=True,parents=True)
assert Path(bpy.utils.user_resource('SCRIPTS')).resolve().is_relative_to(root/'qa21')
z=Path(os.environ.get('SY_DIST',root/'dist25'))/'SY_Render_0.2.5_Blender_4.5_Windows_x64.zip'
print('INSTALL',bpy.utils.user_resource('SCRIPTS'),z,flush=True)
assert bpy.ops.preferences.addon_install(filepath=str(z),overwrite=True,enable_on_install=False)=={'FINISHED'}
assert bpy.ops.preferences.addon_enable(module='sy_render')=={'FINISHED'}
import sy_render
assert Path(sy_render.__file__).resolve().is_relative_to(root/'qa21')
assert sy_render.bl_info['version']==(0,2,5)
print('ENABLED',sy_render.__file__,flush=True)

# Stress eviction by both count and byte size, including re-insertion and LRU.
from types import SimpleNamespace
from sy_render.preview import PoseCache
cache = PoseCache()
mib = 1 << 20
for i in range(16):
    cache.put(i, {'samples':1}, SimpleNamespace(nbytes=mib))
assert cache.get(0) and cache.bytes == 16*mib
cache.put(16, {'samples':1}, SimpleNamespace(nbytes=mib))
assert cache.get(1) is None and len(cache.entries)==16 and cache.bytes==16*mib
cache.put(16, {'samples':32}, SimpleNamespace(nbytes=127*mib))
assert list(cache.entries)==[0,16] and cache.bytes==128*mib
cache.put(17, {}, SimpleNamespace(nbytes=129*mib))
assert cache.get(17) is None and cache.get(16)[0]['samples']==32
for itemsize in (2,4):
    cache = PoseCache()
    size = 1280*720*4*itemsize
    count = min(16,128*mib//size)
    for i in range(80):
        cache.put(i, {'samples':32}, SimpleNamespace(nbytes=size))
        assert cache.bytes == min(i+1,count)*size
    assert list(cache.entries) == list(range(80-count,80))
print('PASS_POSE_CACHE_EVICTION',flush=True)

bpy.context.preferences.view.language='zh_HANT'
bpy.context.preferences.view.use_translate_interface=True
bpy.context.preferences.view.use_translate_tooltips=True
tr=bpy.app.translations
prop=bpy.context.scene.sy_render.bl_rna.properties['motion_drop']
for lang in ('zh_HANT','zh_HANS'):
    bpy.context.preferences.view.language=lang
    print(lang,repr(tr.pgettext_iface(prop.name,'SY_RENDER')),repr(tr.pgettext_tip(prop.description)),flush=True)
    for msg in ('Loading scene', 'Preparing view', 'Rendering first image',
                'Submitted', 'First use can take longer while shaders compile',
                'Restart Blender after updating SY Render',
                'No visible geometry in this view layer', 'Previous image'):
        assert tr.pgettext_iface(msg,'SY_RENDER') != msg
    assert tr.pgettext_iface(prop.name,'SY_RENDER') != prop.name
    assert tr.pgettext_tip(prop.description) != prop.description
s=bpy.context.scene
s.render.engine='SY_RENDER'
p=s.sy_render
names = ('finish_reflection', 'finish_shadow', 'finish_fog', 'finish_dispersion')
assert all(getattr(p, key) == 0 for key in names)
assert p.preview_device == 'AUTO'
for device in ('OPENGL', 'VULKAN', 'AUTO'):
    p.preview_device = device
    assert p.preview_device == device
for language in ('en_US','zh_HANT','zh_HANS'):
    bpy.context.preferences.view.language=language
    bpy.context.preferences.view.use_translate_tooltips=True
    bpy.context.preferences.view.use_translate_interface=True
    for key in (*names, 'preview_device'):
        rna=p.bl_rna.properties[key]
        label=bpy.app.translations.pgettext_iface(rna.name,'SY_RENDER')
        tip=bpy.app.translations.pgettext_tip(rna.description)
        if language.startswith('zh'): assert label!=rna.name and tip!=rna.description,(label,tip)
        print(language,key,label,tip[:9])
assert bpy.ops.render.sy_render_preset(preset='CINEMATIC')=={'FINISHED'}
before=p.render_samples,p.viewport_samples,p.volume_tile_size,p.volume_tile_size_viewport
assert bpy.ops.render.sy_render_finish(original=False)=={'FINISHED'}
assert all(getattr(p,key)>0.0 for key in names)
assert all(sy_render.preview.settings(s)[k] > 0 for k in names)
job=sy_render.backend.Job(s)
assert job.request.get('lighting_core')
job.cleanup()
assert bpy.ops.render.sy_render_finish(original=True)=={'FINISHED'}
assert all(getattr(p,key)==0.0 for key in names)
assert (p.render_samples,p.viewport_samples,p.volume_tile_size,p.volume_tile_size_viewport)==before
job=sy_render.backend.Job(s)
assert not job.request.get('lighting_core')
job.cleanup()
bpy.context.preferences.view.language='en_US'
assert bpy.ops.wm.save_userpref()=={'FINISHED'}
print('SAVED_OK',flush=True)
