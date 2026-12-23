# SPDX-License-Identifier: GPL-3.0-or-later
"""Build from a verified v0.1.2 runtime. Never repack the user's add-on folder."""
from pathlib import Path
import argparse
import hashlib
import json
from zipfile import ZipFile, ZIP_DEFLATED
import ast, runpy, tempfile

repo = Path(__file__).resolve().parents[1]
addon = repo / 'src/addon/sy_render'
parser = argparse.ArgumentParser()
parser.add_argument('runtime_parent',type=Path)
parser.add_argument('original_manifest',type=Path)
parser.add_argument('out',type=Path)
parser.add_argument('preview_exe',type=Path)
parser.add_argument('--shaders', type=Path, help='Optional validated static SPIR-V bundle')
args = parser.parse_args()
args.out.mkdir(exist_ok=True,parents=True)
manifest = json.loads(args.original_manifest.read_text(encoding='utf8'))
assert manifest['core_commit']=='1d5ee7b6b8e931b98620aa7f852ae451ba32818b'
assert manifest['version'] in ('0.1.2','0.2.0','0.2.1','0.2.2','0.2.3','0.2.4','0.2.5')
files = {k:v for k,v in manifest['files'].items() if k.startswith('runtime/') and k!='runtime/sy_preview.exe'}
assert len(files)==5446
assert files['runtime/blender.exe']=='f96ad11c9171f192e1ee2f00a2f7ec259caab17ab752cc7d574cf60c6a51bd17'
manifest.update(version='0.2.6',source_companion='SOURCE_ONLY_SY_Render_0.2.6.zip + SOURCE_ONLY_SY_Render_0.1.2.zip',files=files)
for p in addon.glob('*.py'):
    compile(p.read_bytes(),str(p),'exec')
assert ast.literal_eval(ast.parse((addon/'__init__.py').read_text('utf8')).body[0].value)['version']==(0,2,6)
target = args.out/'SY_Render_0.2.6_Blender_4.5_Windows_x64.zip'
def sha(data):
    return hashlib.sha256(data).hexdigest()
total=0
with ZipFile(target,'w',compression=ZIP_DEFLATED,compresslevel=3) as z:
    for name,digest in sorted(files.items()):
        path=(args.runtime_parent/name).resolve()
        assert path.is_relative_to((args.runtime_parent/'runtime').resolve())
        data=path.read_bytes()
        assert sha(data)==digest,name
        total+=len(data)
        z.writestr('sy_render/'+name,data)
    data = args.preview_exe.read_bytes()
    assert data[:2]==b'MZ' and len(data)>1024**2 and sha(data)!=files['runtime/blender.exe']
    preview='runtime/sy_preview.exe'
    manifest['preview_patch_sha256']=sha((repo/'src/native/SY-Render-0.2.6-preview.patch').read_bytes())
    files[preview]=sha(data)
    total+=len(data)
    z.writestr('sy_render/'+preview,data)
    if args.shaders:
        key='sy_static.zip'
        data=args.shaders.read_bytes()
        files[key]=sha(data)
        with tempfile.TemporaryDirectory() as tmp:
            test=Path(tmp)
            (test/key).write_bytes(data)
            seed=runpy.run_path(str(addon/'shader_seed.py'))['seed_modules']
            count=seed(test, test/'cache', files)
            if not count:
                raise ValueError('Invalid optional SY shader seed')
            print('Verified',count,'static modules')
        z.writestr('sy_render/'+key,data)
        total+=len(data)
    for p in sorted(addon.iterdir()):
        if not p.is_file() or p.suffix not in ('.py','.txt','.md'):
            continue
        data=p.read_bytes()
        total+=len(data)
        files[p.name]=sha(data)
        z.writestr('sy_render/'+p.name,data)
    manifest['installed_bytes']=total
    z.writestr('sy_render/PACKAGE.json',json.dumps(manifest,indent=2))
print('archive',target,target.stat().st_size,flush=True)
with ZipFile(target) as z:
    assert len(z.namelist())==len(files)+1
    for k,v in files.items():
        assert sha(z.read('sy_render/'+k))==v,k
print('verified',len(files),'files',total,'bytes',sha(target.read_bytes()))
