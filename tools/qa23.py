# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare full resolution linear pixel buffers, including alpha, and F12 EXR depth."""
from pathlib import Path
import json, sys, re
from statistics import median
import numpy as np

lab=Path(sys.argv[1])
qa=lab/'qa21'
result={'platform':'Windows 11 / official Blender 4.5.5 / OpenGL / NVIDIA RTX 3050 Laptop 4GB',
        'note':'First observation with the release preview binary, using existing driver caches. No cache was cleared. All paired baselines used the previous 0.2.2 package.'}
out=Path(__file__).resolve().parents[1]/'docs'/'evidence'/'0.2.3'
out.mkdir(exist_ok=True,parents=True)
def load(name):
    return json.loads((qa/(name+'.json')).read_text('utf8'))
def delta(a,b):
    x,y=(np.load(qa/(k+'.npy')) for k in [a,b])
    assert np.isfinite(x).all() and np.isfinite(y).all() and x.shape==y.shape
    d=np.abs(x.astype(np.float64)-y)
    return dict(values=d.size,changed=int(np.count_nonzero(d)),mean=d.mean(),
                max=d.max(),p999=float(np.percentile(d,99.9)))
def log(label):
    return (qa/(label+'.log')).read_text(encoding='utf8',errors='replace')
def run(key):
    data=load(key)
    assert not data['errors'] and not data['alive'] and data['count']>0,key
    times=data['details']
    info={k:data[k] for k in ('count','input','seconds','size','fps','latency','peak')}
    if times:
        a,b=times[0],times[-1]
        assert a['samples']==1 and b['final'] and b['samples']==32 and b['phase']=='settle',key
        assert not a.get('cached') and not b.get('cached')
        moves=[x for x in times if x['phase']=='move' and not x.get('cached')]
        assert moves and all(1 <= x['samples'] <= 32 for x in moves)
        assert not any(x.get('cached') for x in times if x['phase']=='move')
        if a.get('startup'):info['startup']=a['startup']
        info.update(first=a['present']-data['start'],settle=b['present']-b['sent'],
                    move_draw=median(i['gpu'] for i in moves),move_read=median(i['read'] for i in moves),
                    move_copy=median(i['transfer'] for i in moves),moved=len(moves),
                    cancelled=b.get('interrupted',0))
    return info

for name in ('portrait','glass','fire','fog'):
    entry=delta(name+'_64_base',name+'_64_new')
    assert entry['changed']==0 and entry['values']==648000,entry
    result.setdefault('final',{})[name]=entry
for name in ('fog','large','glass'):
    scenes={}
    for suffix in ('a','b','c','max'):
        baseline='v022_'+name+'_'+suffix
        candidate='package_'+name+'_'+suffix
        ref='eevee_'+name+'_'+suffix
        if not (qa/(baseline+'.json')).is_file():continue
        runs={k:run(k) for k in (baseline,candidate,ref) if (qa/(k+'.json')).is_file()}
        assert baseline in runs and candidate in runs
        assert len(set(tuple(x['size']) for x in runs.values()))==1
        print(name,suffix,[(k,round(v['fps'],2),round(v.get('first',0),2),round(v.get('settle',0),2)) for k,v in runs.items()])
        comparisons={stage:delta(baseline+'_'+stage+'_raw',candidate+'_'+stage+'_raw') for stage in ('warm','settle')}
        print(comparisons)
        scenes[suffix]=dict(runs=runs,delta=comparisons)
    if scenes:
        result[name]=scenes
        if 'a' in scenes and 'b' in scenes:
            result.setdefault('sameVersionDelta',{})[name]={v:delta(v+'_'+name+'_a_settle_raw',v+'_'+name+'_b_settle_raw') for v in ('v022','package')}
for scene in ('fog','large'):
    for mode in ('v022','package'):
        label=mode+'_'+scene+'_interrupt'
        if (qa/(label+'.json')).is_file():
            d=load(label)
            assert d['pass'] and not d['errors']
            result.setdefault('interrupt',{})[label]=d
            if (qa/(mode+'_'+scene+'_a_settle_raw.npy')).exists():
                d['converged_delta']=delta(label+'_settle_raw',mode+'_'+scene+'_a_settle_raw')
for label in ('new_empty_cold','new_empty_warm','base_empty_warm','package_empty_warm','installed_empty_check','package_empty_repeat','package_empty_repeat2','package_empty_studio','installed_empty_repeat','installed_empty_studio'):
    if not (qa/(label+'.log')).is_file():continue
    text=log(label)
    assert 'PASS_DISPLAY_CALLBACKS' in text,label
    record=dict(images=[dict(seconds=float(t),pose=int(p),samples=int(n),final=f=='True')
                     for t,p,n,f in re.findall(r'(?m)^IMAGE ([0-9.]+) (\d+) (\d+) (True|False)',text)])
    timing=re.search(r'(?m)^SY_PREVIEW_STARTUP (\{.*\})',text)
    assert record['images'] and record['images'][-1]['samples']==32 and record['images'][-1]['final'],label
    if label.startswith('installed_'):
        assert 'VERSION (4, 5, 5) (0, 2, 3)' in text and 'REOPEN_DEMO' in text,label
        record['verifiedInstalled']=True
    if timing:record['timing']=json.loads(timing[1])
    result.setdefault('startupDemo',{})[label]=record
for title in ('fog','large'):
    key='package_'+title+'_gpu'
    if not (qa/(key+'.json')).exists():continue
    data=load(key)
    assert not data['errors']
    logs=[]
    for worker in (lab/'tmp').glob('SY_*/worker.log'):
        request=worker.parent/'request.json'
        if not request.exists():continue
        output=worker.read_text(encoding='utf8',errors='replace')
        if 'SY_GPU ' not in output:continue
        if ('nodes=2097151' if title=='large' else 'nodes=131071') not in output:continue
        logs.append(worker)
    assert logs
    text=max(logs,key=lambda item:item.stat().st_mtime).read_text(encoding='utf8',errors='replace')
    rows={}
    for name,time in re.findall(r'(?m)^SY_GPU (\w+) ([0-9.]+)',text):
        rows.setdefault(name,[]).append(float(time)*1000)
    assert rows, title
    result.setdefault('gpu_ms_diagnostic',{})[title]={k:dict(median=median(v[1:]),n=len(v)-1) for k,v in rows.items() if len(v)>1}
for title in ('fog','glass'):
    label='package_'+title+'_bvh'
    if not (qa/(label+'.json')).is_file():continue
    assert not load(label)['errors']
    runs=[]
    for worker in (lab/'tmp').glob('SY_*/worker.log'):
        text=worker.read_text(encoding='utf8',errors='replace')
        if 'SY_WORLD_BVH_AUDIT rays=' not in text:continue
        if ('nodes=131071' if title=='fog' else 'nodes=1023') not in text:continue
        runs.append(worker)
    assert runs, title
    w=max(runs,key=lambda p:p.stat().st_mtime)
    audits=[dict((k,int(v)) for k,v in re.findall(r'(\w+)=(\d+)',line)) for line in w.read_text(encoding='utf8',errors='replace').splitlines() if line.startswith('SY_WORLD_BVH_AUDIT rays=')]
    stats={name:sum(a[name] for a in audits) for name in ('rays','index','distance','bary','any_hit','reflection','transmission','diffuse')}
    stats.update(draws=len(audits),reference_nodes=audits[0]['reference_nodes'])
    assert stats['rays']>0 and not any(stats[k] for k in ('index','distance','bary')),stats
    if title=='glass':assert stats['transmission']>0
    result.setdefault('bvh_audit',{})[title]=stats
for label in ('package_fog_revisit','package_large_revisit'):
    if (qa/(label+'.json')).exists():
        row=load(label)
        assert row['full'] and not row['errors'] and 'PASS_REVISIT_AND_EDIT' in log(label)
        result.setdefault('revisit',{})[label]=row
for tag,token in [('translations','SAVED_OK'),('legacy','PASS_MIXED_STARTUP'),('install','SAVED_OK'),('installed_empty_restart','PASS_RESTART_F12_STOP_REOPEN_DISABLE')]:
    if (qa/(tag+'.log')).exists():
        assert token in log(tag),tag
        result.setdefault('checks',{})[tag]=token
        if tag=='installed_empty_restart':
            report=log(tag)
            assert 'SAME SESSION COMPARISON 0.0 0 0.0' in report
            result['interactiveFinal']={'sameSessionChanged':0, 'comparedToEarlierBackgroundRun':
                [dict(max=float(mx),count=int(n),mean=float(mean)) for mx,n,mean in
                 re.findall(r'F12 \[480, 270\] 64 4 ([\d.e+-]+)\s+DIFF (\d+) ([\d.e+-]+)',report)]}
            assert len(result['interactiveFinal']['comparedToEarlierBackgroundRun'])==2

for variant in ('nogi','norays','plane'):
    keys=[v+'_glass_'+variant for v in ('v022','package')]
    if not (qa/(keys[1]+'.json')).exists():continue
    entry={}
    for key in keys:
        data=load(key)
        assert ('VARIANT '+variant) in log(key) and not data['errors'] and not data['alive']
        last=data['details'][-1]
        assert last['phase']=='settle' and last['final'] and last['samples']==8
        rgb=np.load(qa/(key+'_settle_raw.npy')).reshape(-1,4)[:,:3].astype(np.float32)
        assert np.isfinite(rgb).all() and rgb.std()>.01
        entry[key]=dict(size=data['size'],samples=last['samples'],meanLinearRGB=float(rgb.mean()))
    assert entry[keys[0]]['size']==entry[keys[1]]['size']
    for stage in ('warm','settle'):
        entry[stage]=delta(*(key+'_'+stage+'_raw' for key in keys))
    result.setdefault('variant',{})[variant]=entry
if (qa/'package_fire_edits.json').exists():
    data=load('package_fire_edits')
    assert not data['errors'] and not data['alive']
    result['edits']={}
    for phase in ('object','light','material','review','reverse','smooth','seek','camera','resync'):
        frames=[n['frame'] for n in data['details'] if n['phase']==phase]
        assert frames,phase
        result['edits'][phase]=[v for i,v in enumerate(frames) if i==0 or v!=frames[i-1]]
    assert result['edits']['seek'][-1]==3
if '--release' in sys.argv:
    assert len(result['variant'])==3
    for name in ('fog','large','glass'):
        for suffix, pair in result[name].items():
            for mode,version in [('v022','0.2.2'),('package','0.2.3')]:
                label=mode+'_'+name+'_'+suffix
                started=re.search(r'(?m)^SY_PREVIEW_STARTUP (\{.*\})',log(label))
                assert started and json.loads(started[1])['version']==version,label
            for d in pair['delta'].values():
                assert d['mean'] < 1.e-5 and d['p999'] < 1.e-3, (name,suffix,d)
    assert 'eevee_fog_max' in result['fog']['max']['runs']
    assert 'edits' in result and 'max' in result['fog']
    for name in ('fog','large'):
        for suffix in ('a','b'):
            group=result[name][suffix]['runs']
            assert all(x['size']==[1280,720] and x['seconds']==4 for x in group.values())
            assert 'eevee_'+name+'_'+suffix in group
        d=result['interrupt']['package_'+name+'_interrupt']
        assert d['interrupted']>0 and d['samples_final']==32
        assert len([e for e in result['revisit']['package_'+name+'_revisit']['results'] if e['cached']])>=2
        assert result['gpu_ms_diagnostic'][name]['deferred']['n']>0
    for key in ('installed_empty_check','installed_empty_repeat','installed_empty_studio'):
        assert result['startupDemo'][key]['verifiedInstalled']
    assert len(result['checks'])==4 and len(result['bvh_audit'])==2
    assert len(result['final'])==4 and 'glass' in result
(out/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
print('PASS',list(result))
