# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise mixed-version startup in an isolated Blender subprocess."""
import sys, os, json, subprocess, uuid, importlib.util, tempfile
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/addon/sy_render'))
import sy_wire as w
from backend import ROOT
for size in [w.PHASE, w.PHASE+w.PAGE]:
    with tempfile.TemporaryDirectory() as d:
        uid=uuid.uuid4().hex
        with w.shared(uid,size) as shm:
            (Path(d)/'request.json').write_text(json.dumps({'viewport':{'uid':uid}}))
            p=subprocess.run([bpy.app.binary_path,'--background','--factory-startup','--disable-autoexec',
                 '--python-exit-code','1','--python',str(ROOT/'viewer.py'),'--',d],
                 creationflags=subprocess.CREATE_NO_WINDOW,timeout=65,capture_output=True)
            msg=w.get(shm,w.REPLY)
            print('LEGACY',size,msg,flush=True)
            assert msg and msg[1]['error']=='Restart Blender after updating SY Render',p.stderr[-512:]
            assert b'WinError 5' not in p.stdout+p.stderr
print('PASS_MIXED_STARTUP',flush=True)
