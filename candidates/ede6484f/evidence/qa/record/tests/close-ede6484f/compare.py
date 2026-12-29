"""Postprocess the retained logs without writing to the source or existing result trees."""
import sys,json,re,csv,hashlib,shutil,math,gzip,collections,itertools
from pathlib import Path
HERE=Path(__file__).resolve().parent
T=HERE.parent/'retake04'
sys.path.insert(0,str(T))
import cache,run
from cache import need,prior,listing,scan,FINAL,FINAL_LIST,digest
out=HERE/'record'
def keep(p,to):
    to=out/to
    to.parent.mkdir(exist_ok=True,parents=True)
    if to.exists():need(digest(to)==digest(p),'retained '+str(to))
    else:shutil.copyfile(p,to)
def read(p):return json.loads(p.read_bytes())
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig'),delimiter='\t'))
def emit(name,data):
    p=out/name
    b=json.dumps(data,ensure_ascii=False,indent=2,sort_keys=True).encode()
    if p.exists():need(p.read_bytes()==b,'stale '+name)
    else:p.write_bytes(b)
def check_job(p,files,receipts):
    need(digest(p/'manifest.json')==FINAL and digest(p/'engine/Godot_v4.8-stable_win64.exe')==cache.ENGINE,'input')
    need(read(p/'receipts.json')['hashes']==receipts and scan(p/'stage')==files and read(p/'sealed.json')==files,'files')
    need(read(p/'failures.json')==[],'failure')
def logs(p,dest):
    result={}
    for t in sorted(p.glob('*.txt')):
        s=t.read_text('utf8',errors='replace')
        if '[serial] start pid=' not in s:continue
        if t.name in ['external.txt','rival.txt']:continue
        need('[serial] exit=0 ' in s,'queue '+t.name)
        l=p/'opponent.log' if t.stem=='candidate' else t.with_suffix('.log')
        text=l.read_text('utf8')
        need(not any(x in text for x in ('ERROR:','WARNING:','FAIL ','SCRIPT ERROR','FAIL|')),'log '+l.name)
        result[l.name]={'exit':0,'queue_sha256':digest(t),'log_sha256':digest(l)}
        keep(l,dest/l.name)
    return result
def main():
    ready,p=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    _,files,receipts,_=cache.verify_delta(ready)
    check_job(p,files,receipts)
    info=read(p/'summary.json')
    base=read(T.parent/'evidence/f0d3fa29.json')
    need(all(info[k]==base[k] for k in ['event_order','trajectory','case_bytes','cases','manual','contacts','freeze_actor_samples']),'legacy')
    need(info['matches_f0d3fa29'] and info['mirrors']==21470 and info['unmatched']==0 and not info['missing'] and not any(k.startswith('error/') for k in info['flags']),'coverage')
    for k,v in run.GOLD.items():need(digest(p/k)==v,k)
    for k,v in [('external.txt','REGRESSION 385 PASS'),('external.txt','EXTRA_DONE|cases=26 failures=0'),('probe.log','TRACE COMPLETE'),('gate.txt','VIOLATIONS 0'),('independent.log','Independent checks=85 lessons=11 errors=0'),('boundary.log','BOUNDARY samples=6 errors=0 above_400mm=0'),('data-check.txt','PASSED'),('rival.txt','OPPONENT pass')]:
        need(v in (p/k).read_text('utf8'),k)
    for name in ['source/manifest.json','imported/imported.sha256','identity.json','handoff.sha256','from-2b866e6d.tsv','unchanged-generated.sha256']:keep(ready/name,'version/'+Path(name).name)
    for name in ['receipts.json','summary.json','hero.json','cases.tsv','contacts.tsv','conditions.tsv','inputs.tsv','transitions.tsv','counter-window.tsv','cover.tsv','opponent/cover.tsv','upper.tsv','steps.tsv','clip.tsv','vows.tsv','plume.tsv','coverage.tsv','ending.tsv','gate.txt','data-check.txt','rebound-check.txt','failures.json']:
        keep(p/name,'main/'+name)
    for f in p.glob('rebound*.json'):keep(f,'face/'+f.name)
    q=logs(p,Path('main'))
    q.update({'opponent/'+k:v for k,v in logs(p/'opponent',Path('main/opponent')).items()})
    need(len(q)==30,'main serial coverage '+str(len(q)))
    for k in ['counter.tsv','frames.jsonl','rebound.jsonl']:
        dest=out/'main'/(k+'.gz')
        if not dest.exists():
            with (p/k).open('rb') as a,gzip.GzipFile(str(dest),'xb',compresslevel=2,mtime=0) as b:shutil.copyfileobj(a,b,262144)
    old=prior('frames.jsonl.gz')
    fields='id role slot actor tick x y target_x target_y state move frame face freeze held combo hp meter stock timer ex lights oath input phase'.split()
    last={};peak={};count=collections.Counter()
    h=[hashlib.sha256(),hashlib.sha256()]
    with gzip.open(old,'rb') as a,gzip.open(out/'main/frames.jsonl.gz','rb') as b:
        for a1,b1 in itertools.zip_longest(a,b):
            need(a1 and b1,'row count')
            h[0].update(a1);h[1].update(b1)
            prev,r=json.loads(a1),json.loads(b1)
            need(all(prev[k]==r[k] for k in fields),'legacy row drift')
            count['records']+=1
            if r['held']:
                count['held']+=1
                need(r['drift']==prev['drift']==0,'hold')
            key=r['id'],r['slot'],r['actor'],r['role']
            pair=(prev,r);before=last.get(key);last[key]=pair
            if not before:continue
            x=before[1]
            if x['tick']+1!=r['tick']:continue
            mode='turn' if x['face']!=r['face'] else 'state' if x['state']!=r['state'] or x['move']!=r['move'] else 'restart' if r['frame']==0 else 'repeat' if r['frame']==x['frame'] else 'advance' if r['frame']==x['frame']+1 else 'skip'
            for arm in ['forearm.L','forearm.R']:
                def point(v):
                    q=v['pts'][arm]
                    return [q[0]-v['x'],q[1]-v['y'],q[2]]
                ds=[1000*math.dist(point(a),point(b)) for a,b in zip(before,pair)]
                for k,val in zip(['2b','ede'],ds):
                    if val>400:count[k+'_'+mode]+=1
                if r['slot']==r['actor'] and mode=='advance' and r['move']:
                    for k,val in zip(['2b','ede'],ds):
                        peak[k]=max(peak.get(k,(0,)),(val,r['id'],r['tick'],arm))
                if max(ds)>400 or (r['id'] in ['oath.combo-rush','oath.combo-pledge','oath.combo-palm','oath.super'] and max(ds)>175):
                    yield [r['id'],r['role'],r['slot']+1,r['actor']+1,arm,mode,x['tick'],r['tick'],x['state'],r['state'],x['frame'],r['frame'],*ds,*point(x),*point(r)]
    need(h[0].hexdigest()==read(prior('proof.json'))['frames'] and h[1].hexdigest()==digest(p/'frames.jsonl'),'raw streams')
    need(count['held']==3616 and count['records']==42940,'paired rows')
    summary=dict(verified_inputs=FINAL,imported_list=FINAL_LIST,raw_sha256=h[1].hexdigest(),previous_raw_sha256=h[0].hexdigest(),fields=fields,counts=count,advance_peak=peak,serial=q,contacts=collections.Counter(x['kind'] for x in rows(p/'contacts.tsv')),moves=sorted(set(x['action'] for x in rows(p/'coverage.tsv'))))
    emit('audit.json',summary)
    print(count,peak,summary['contacts'])
    need(peak['ede'][0]<=400,'continuous attack failure')
if __name__=='__main__':
    data=list(main())
    with (out/'jumps.tsv').open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('case role seat actor arm phase t0 t1 state0 state1 frame0 frame1 prev_mm current_mm x0 y0 z0 x1 y1 z1'.split());w.writerows(data)
