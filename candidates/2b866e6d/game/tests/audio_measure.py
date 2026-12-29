"""Read local PCM, never open an audio output device. Requires NumPy."""
from pathlib import Path
import json, os, wave
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np

root=Path(__file__).resolve().parents[2]/'.runs'/'verification'/'audio'
trace=json.loads((root/'events.json').read_text(encoding='utf-8'))
latest=json.loads((root/'events_recheck.json').read_text(encoding='utf-8'))
assert trace==latest,'New snapshot changed the test traces. Review separately.'
rate=48000
def db(x):
    return round(float(20*np.log10(max(1e-8,x))),3)
def peak(x):
    return float(np.abs(x).max())
def rms(x):
    return float(np.sqrt(np.mean(x*x)))
def raw(path):
    with wave.open(str(path),'rb') as f:
        assert (f.getnchannels(),f.getsampwidth(),f.getframerate())==(1,2,24000)
        return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(np.float64)/32768
def spectrum(x):
    e=abs(np.fft.rfft(x))**2
    f=np.fft.rfftfreq(len(x),1/24000)
    return dict(centroid_Hz=round(float(f@e/e.sum())),above4k_pct=round(float(e[f>=4000].sum()/e.sum()*100),2))
def base(e):
    k=e['kind']
    return [k,max(.72,min(1.25,1.21-.22*e['power'])),-14 if k in ('click','land','jump','swing') else -7]
def run(version):
    bank={p.stem:raw(p) for p in (root/version).glob('*.wav')}
    result={'bank':{},'cases':{}}
    for key,x in bank.items():
        result['bank'][key]=dict(peak_db=db(peak(x)),rms_db=db(rms(x)),first=int(x[0]*32768),last=int(x[-1]*32768),
            duration_ms=round(len(x)/24,2),dc=round(float(x.mean()),6),**spectrum(x))
    for case,events in trace['cases'].items():
        samples=np.zeros(rate*(2+events[-1]['frame']//60))
        # Reconstruct voice allocation. An interrupted stream loses its remaining tail.
        voices=[(0,np.zeros(0)) for _ in range(10)]
        cursor=stolen=used=active=longest=repeat=0
        previous=None
        impact=[]
        for e in events:
            route=base(e) if version=='base' else e['route']
            if not route: continue
            key,pitch,gain=route
            sig=(key,pitch,gain)
            t=e['frame']*(rate//60)
            x=bank[key]
            z=np.interp(np.arange(0,len(x)-1,pitch/2),np.arange(len(x)),x)*10**(gain/20)
            if e['kind'] in ('hit','guard','cue'):
                repeat=repeat+1 if previous==sig else 1
                longest=max(repeat,longest)
                previous=sig
                impact.append([e['frame'],key,pitch,gain,db(peak(z)),db(rms(z[:2400]))])
            if version!='base':
                for n in range(10):
                    a,y=voices[cursor]
                    if a+len(y)<=t: break
                    cursor=(cursor+1)%10
            a,y=voices[cursor]
            if t<a+len(y):
                stolen+=1
                samples[t:a+len(y)]-=y[t-a:]
            voices[cursor]=(t,z)
            samples[t:t+len(z)]+=z
            cursor=(cursor+1)%10
            active=max(active,sum(s+len(v)>t for s,v in voices))
            used+=1
        # 50 ms RMS, window every 5 ms, keeping quiet sections in the timeline.
        cumulative=np.cumsum(np.r_[0.,samples*samples])
        r=np.sqrt((cumulative[2400::240]-cumulative[:-2400:240])/2400)
        result['cases'][case]=dict(peak_db=db(peak(samples)),clip_samples=int((np.abs(samples)>=1).sum()),
            max_50ms_rms_db=db(r.max()),raw_events=len(events),sent=used,stolen=stolen,max_simultaneous=active,
            longest_identical_contact_or_cue=longest,contacts=impact if not case.startswith('cpu') else [])
    print(version,'peak dBFS / max 50ms RMS / clips / stolen / sent / longest repeat')
    for key,row in result['cases'].items():
        if not key.startswith('cpu'):
            print(key,*[row[k] for k in ('peak_db','max_50ms_rms_db','clip_samples','stolen','sent','longest_identical_contact_or_cue')])
    result['summary']={k:op(row[k] for row in result['cases'].values()) for k,op in (
        ('peak_db',max),('clip_samples',sum),('max_50ms_rms_db',max),('max_simultaneous',max),
        ('raw_events',sum),('sent',sum),('stolen',sum))}
    print('summary',result['summary'])
    return result
data={'base':run('base')}
if trace.get('patched'):
    data['candidate']=run('candidate')
    b=data['candidate']['bank']
    r=data['candidate']['cases']
    assert not trace['failures'] and data['candidate']['summary']['clip_samples']==0
    for case, events in trace['cases'].items():
        for e in events:
            if not e['route']:
                assert e.get('reason') and e['kind']=='cue'
    assert r['ninth_f3']['contacts'][-1][1]=='guard' and r['ninth']['contacts'][-1][1]=='ninth'
    assert b['guard']['above4k_pct']<data['base']['bank']['guard']['above4k_pct']
    assert b['jab']['duration_ms']<b['hit']['duration_ms']
    assert r['trade_ko']['peak_db']<data['base']['cases']['trade_ko']['peak_db']
    assert data['candidate']['summary']['peak_db'] < -2 and not data['candidate']['summary']['stolen']
    assert all(abs(x['first'])+abs(x['last'])==0 for x in b.values())
    assert r['ninth']['longest_identical_contact_or_cue']<3
    assert r['repeated_guard']['longest_identical_contact_or_cue']<3
    assert r['need_meter']['sent']<20 and r['menu']['sent']==15
    assert r['heavy']['max_50ms_rms_db']>r['light']['max_50ms_rms_db']
    assert r['block']['max_50ms_rms_db']<=r['heavy']['max_50ms_rms_db']
(root/'metrics.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
for version in ('base','candidate'):
    v=data[version]
    c=v['cases']
    print(version, 'summary', v['summary'], 'deny',c['need_meter']['sent'],
          'peak',c['need_meter']['peak_db'],'heavy-light RMS dB',
          round(c['heavy']['max_50ms_rms_db']-c['light']['max_50ms_rms_db'],3))
print('AUDIO_MEASURE OK')
