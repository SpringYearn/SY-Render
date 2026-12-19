# SPDX-License-Identifier: GPL-3.0-or-later
"""Exact fixed-pose and per-channel checks, plus transparent short-run timing data."""
import json, sys
from pathlib import Path
from statistics import median
import numpy as np

qa=Path(sys.argv[1])/'qa21'
out=Path(__file__).resolve().parents[1]/'docs'/'evidence'/'0.2.1'
out.mkdir(parents=True,exist_ok=True)
def read(name):
    return json.loads((qa/(name+'.json')).read_text(encoding='utf8'))
def save(name,data):
    (out/(name+'.json')).write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
def diff(one,two):
    x,y=[np.load(qa/(n+'.npy')) for n in (one,two)]
    assert np.isfinite(x).all() and np.isfinite(y).all() and x.shape==y.shape
    z=np.abs(x-y)
    return dict(values=int(z.size),changed=int(np.count_nonzero(z)),
                mean=float(z.mean()),max=float(z.max()))
def summary(key):
    d=read(key)
    assert not d['errors'] and not d['alive'] and d['size']==[1280,720],(key,d['errors'])
    result={k:d[k] for k in ('fps','count','seconds','input','latency','peak')}
    if d['details']:
        a=d['details'][0]
        b=d['details'][-1]
        assert b['phase']=='settle' and b['samples']==32 and b['final']
        result.update(first=a['present']-d['start'],settle=b['present']-b['sent'])
    save(key,d)
    return result
table={}
for kind in ('large','fog'):
    rows={}
    for code in ('v020','package','eevee'):
        for run in ('b','c'):
            if code=='package' and run=='b': continue
            key=code+'_'+kind+'_'+run
            rows[key]=summary(key)
    poses={view:diff('v020_'+kind+'_c_'+view+'_raw','package_'+kind+'_c_'+view+'_raw')
           for view in ('warm','settle')}
    repeat=read('package_'+kind+'_repeat')
    assert not repeat['errors']
    save(kind+'_revisit',repeat)
    loops=repeat['results'][1:-1]
    assert all(x['cached']==(x['step']>=6) for x in loops) and len(loops)==12
    assert repeat['results'][-1]['final'] and not repeat['results'][-1]['cached']
    table[kind]=dict(runs=rows,comparison=poses,first_ms=1000*median(i['seconds'] for i in loops[:6]),
                      repeat_ms=1000*median(i['seconds'] for i in loops[6:]))
    print(kind,[(k,r['fps'],round(r.get('first',0),2),round(r.get('settle',0),2),r['peak']) for k,r in rows.items()])
    print(poses,table[kind]['first_ms'],table[kind]['repeat_ms'])
for key in ('package_glass_full','package_fire_edits','package_portrait_edits'):
    r=read(key)
    assert not r['errors']
    if key.endswith('edits'):
        assert r['alive']==0
        assert {'light','object','material','review','reverse','smooth','seek','camera','resync'} <= {x['phase'] for x in r['details']}
    else:
        assert r['full'] and all(x['samples']==32 for x in r['results'])
        assert [x['sha256'] for x in r['results'][1:4]]==[x['sha256'] for x in r['results'][4:7]]
    save(key,r)
final={}
for scene in ('glass','portrait','fire','fog'):
    old,new=[scene+'_64_'+k for k in ('base','new')]
    test=diff(old,new)
    assert test['changed']==0 and test['values']==648000
    final[scene]=dict(compare=test)
    for p in (old,new):
        data=read(p)
        data.pop('job')
        final[scene][p]=data
save('summary',dict(timings=table,final=final))
