# SPDX-License-Identifier: GPL-3.0-or-later
"""Extract current results without usernames, temp paths or absolute timestamps."""
import json, csv, sys
from pathlib import Path
import numpy as np
root = Path(sys.argv[1])
qa = root/'qa'
out = Path(__file__).resolve().parents[1]/'docs'/'evidence'
out.mkdir(exist_ok=True,parents=True)
summary=[]
for file in sorted(qa.glob('matrix_*.json')):
    d=json.loads(file.read_text())
    assert not d['errors'],file
    seq=d['shown']
    phase=d['poses'][0]
    results=[i for i in d['details'] if i.get('phase')=='settle' and i['final']]
    movement=[i for i in d['details'] if i.get('phase')=='move']
    slow=min(sum(1 for x in seq if phase+j<=x[2]<phase+j+1) for j in range(4))
    row=dict(name=file.stem,resolution='x'.join(map(str,d['size'])),input=d['input'],frames=d['count'],
        fps=d['fps'],slow=slow,peak_mib=d['peak'],p50_ms=None,p95_ms=None,first_s=None,settle_s=None,
        gpu_submit_ms=None,read_wait_ms=None,transfer_ms=None)
    if d['latency']:
        row.update(p50_ms=round(d['latency'][0],1),p95_ms=round(d['latency'][1],1))
    if results:
        row.update(first_s=round(d['details'][0]['present']-d['start'],2),
            settle_s=round(results[-1]['present']-d['poses'][-1],2))
        for k,name in [('gpu','gpu_submit_ms'),('read','read_wait_ms'),('transfer','transfer_ms')]:
            row[name]=round(1000*np.median([i[k] for i in movement]),2)
        assert results[-1]['samples']==32 and results[-1]['target']==32
    trace=dict(row=row,shown_ms=[[idx,round((stamp-phase)*1000,2) if stamp else None,
          round((end-phase)*1000,2),samples] for idx,stamp,end,samples in seq],
          frames=[[mode,actual,requested,round(t-d['start'],3)] for mode,actual,requested,t in d['frames']])
    if d['frames']:
        for mode,step in [('review',1),('reverse',-1)]:
            pairs=[(a,b) for m,a,b,t in d['frames'] if m==mode]
            assert all(a==b for a,b in pairs)
            unique=[x[0] for j,x in enumerate(pairs) if not j or x!=pairs[j-1]]
            assert len(unique)>=8 and all((b-a)%6==step%6 for a,b in zip(unique,unique[1:]))
        a=np.load(qa/(file.stem+'_camera_draw.npy'))
        b=np.load(qa/(file.stem+'_resync_draw.npy'))
        trace['resync_max']=float(np.abs(a-b).max())
        trace['resync_mean']=float(np.abs(a-b).mean())
        trace['smooth_updates']=len([1 for m,*_ in d['frames'] if m=='smooth'])
        print('review',file.name,trace['resync_max'],trace['resync_mean'],trace['smooth_updates'])
    (out/file.name).write_text(json.dumps(trace,indent=1))
    summary.append(row)
with (out/'viewport.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=summary[0].keys())
    w.writeheader()
    w.writerows(summary)
final=[]
for path in sorted(qa.glob('*_64_new.json')):
    a=json.loads(path.read_text())
    b=json.loads((qa/(a['scene']+'_base.json')).read_text())
    assert a['hash']==b['hash'] and a['channels']==b['channels'] and a['size']==b['size']
    old=np.load(qa/(a['scene']+'_base.npy'))
    new=np.load(qa/(a['scene']+'_new.npy'))
    assert np.array_equal(old,new) and old.size==648000
    final.append(dict(scene=a['scene'],size=a['size'],passes=a['channels'],sha256=a['hash'],
        base_s=b['total'],new_s=a['total'],core_s=a['native'],host_return_s=a['read']))
assert len(final)==4
(out/'final.json').write_text(json.dumps(final,indent=2))
print((out/'viewport.csv').read_text())
