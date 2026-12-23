# SPDX-License-Identifier: GPL-3.0-or-later
"""Open a demo with only the installed SY files and an isolated test profile."""
import os,sys,runpy,importlib.util
from pathlib import Path
import bpy
folder=Path(os.environ['SY_INSTALLED']).resolve()
if os.getenv('SY_PROFILE')=='installed':
    assert 'sy_render' in bpy.context.preferences.addons
    assert hasattr(bpy.types.Scene,'sy_render')
    import sy_render as sy
else:
    spec=importlib.util.spec_from_file_location('sy_render',folder/'__init__.py',submodule_search_locations=[str(folder)])
    sy=importlib.util.module_from_spec(spec)
    sys.modules['sy_render']=sy
    spec.loader.exec_module(sy)
assert sy.bl_info['version']==(0,2,5)
assert Path(sy.__file__).resolve().parent==folder
if os.getenv('SY_DEMO'):
    assert bpy.context.scene.camera is not None
runpy.run_path(str(Path(__file__).parent/'display_probe.py'),run_name='__main__')
