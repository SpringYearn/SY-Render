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
z=Path(os.environ.get('SY_DIST',root/'dist23'))/'SY_Render_0.2.3_Blender_4.5_Windows_x64.zip'
print('INSTALL',bpy.utils.user_resource('SCRIPTS'),z,flush=True)
assert bpy.ops.preferences.addon_install(filepath=str(z),overwrite=True,enable_on_install=False)=={'FINISHED'}
assert bpy.ops.preferences.addon_enable(module='sy_render')=={'FINISHED'}
import sy_render
assert Path(sy_render.__file__).resolve().is_relative_to(root/'qa21')
assert sy_render.bl_info['version']==(0,2,3)
print('ENABLED',sy_render.__file__,flush=True)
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
bpy.context.preferences.view.language='en_US'
assert bpy.ops.wm.save_userpref()=={'FINISHED'}
print('SAVED_OK',flush=True)
