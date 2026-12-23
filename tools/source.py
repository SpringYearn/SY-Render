# SPDX-License-Identifier: GPL-3.0-or-later
"""Create an inspectable source snapshot with test code, excluding profiles and caches."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from hashlib import sha256
import json, sys, shutil
root=Path(__file__).resolve().parents[1]
dist=Path(sys.argv[1])
source=dist/'SOURCE_ONLY_SY_Render_0.2.6.zip'
addon=dist/'SY_Render_0.2.6_Blender_4.5_Windows_x64.zip'
core=dist/'SOURCE_ONLY_SY_Render_0.1.2.zip'
def digest(path):
    h=sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):
            h.update(block)
    return h.hexdigest()
assert digest(core)=='424d428ef259c045672587f1bfbcc734a47663e12829ba2c8f011bd49361e43c'
with ZipFile(source,'w',compression=ZIP_DEFLATED,compresslevel=7) as z:
    for group in ['src','tests','tools','docs']:
        for path in sorted((root/group).rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix in (
                    '.md','.txt','.py','.ps1','.patch','.json','.csv','.png','.cmake'):
                z.write(path,'SY-Render/'+path.relative_to(root).as_posix())
    for name in ['COPYING','README.md','INSTALL_zh-TW.md','.gitattributes','BUILD.md']:
        z.write(root/name,'SY-Render/'+name)
with ZipFile(source) as z, ZipFile(addon) as a:
    assert z.testzip() is None
    for name in a.namelist():
        if name == 'sy_render/sy_static.zip' or name.startswith('sy_render/runtime/') or name.endswith('PACKAGE.json'):
            continue
        assert a.read(name)==z.read('SY-Render/src/addon/'+name),name
for path in [root/'docs/INSTALL_0.2.6_zh-TW.md',root/'docs/QA_0.2.6_zh-TW.md',root/'COPYING']:
    shutil.copyfile(path,dist/path.name)
with (dist/'SHA256SUMS.txt').open('w',encoding='utf8',newline='\n') as f:
    for p in [addon,source,core,dist/'INSTALL_0.2.6_zh-TW.md',dist/'QA_0.2.6_zh-TW.md',dist/'COPYING',*sorted(dist.glob('SY_Demo_*.blend')),*sorted(dist.glob('SY_View_*.png'))]:
        f.write(digest(p)+'  '+p.name+'\n')
shutil.copyfile(dist/'SHA256SUMS.txt',root/'SHA256SUMS.txt')
print('PASS packages, sources, installer contents and SHA256SUMS')
