"""Pair the previous and current independent keyboard streams, not animation team telemetry."""
from pathlib import Path
from collections import defaultdict,Counter
import sys,json,math,hashlib,gzip,itertools,csv
from cache import digest,QA,need,FINAL
def main():
    out=Path(sys.argv[1])
    old=QA/'evidence/retake03'
    need(digest(out/'manifest.json')==FINAL,'wrong target')
    proof={s[66:]:s[:64] for s in (old/'evidence.sha256').read_text(encoding='utf8').splitlines()}
    need(digest(old/'frames.jsonl.gz')==proof['frames.jsonl.gz'],'prior input bytes')
    fields='id role slot actor tick x y target_x target_y state move frame face freeze held combo hp meter stock timer ex lights oath input phase'.split()
    peaks=defaultdict(lambda:[0]*4)
    previous={}
    count=Counter()
    hashes=[hashlib.sha256(),hashlib.sha256()]
    oldraw=hashlib.sha256()
    newraw=hashlib.sha256()
    with gzip.open(old/'frames.jsonl.gz','rb') as a,(out/'frames.jsonl').open('rb') as b,(out/'paired.tsv').open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('id role seat move arm phase tick0 tick1 frame0 frame1 old_mm new_mm old_x old_y old_z new_x new_y new_z'.split())
        for o,n in itertools.zip_longest(a,b):
            need(o and n,'row count drift')
            oldraw.update(o);newraw.update(n)
            pair=(json.loads(o),json.loads(n))
            p,r=pair
            for ix,entry in enumerate(pair):
                encoded=json.dumps([entry[v] for v in fields],separators=(',',':')).encode()
                hashes[ix].update(encoded+b'\n')
            need(all(p[k]==r[k] for k in fields),'simulation drift '+r['id']+' '+str(r['tick']))
            count['records']+=1
            if r['held']:
                count['freeze']+=1
                need(r['drift']==p['drift']==0,'freeze drift')
            if r['slot']!=r['actor'] or not r['move']:continue
            key=r['id'],r['role'],r['actor']
            before=previous.get(key)
            previous[key]=pair
            if not before:continue
            x=before[1]
            if x['tick']+1!=r['tick'] or x['face']!=r['face'] or x['move']!=r['move']:continue
            if r['held']:phase='freeze'
            elif r['frame']==x['frame']+1:phase='advance'
            elif r['frame']==0:phase='cancel'
            else:phase='other'
            for arm in ['forearm.L','forearm.R']:
                def point(v):
                    q=v['pts'][arm]
                    return [q[0]-v['x'],q[1]-v['y'],q[2]]
                delta=[1000*math.dist(point(u),point(v)) for u,v in zip(before,pair)]
                ident=(r['id'],r['role'],r['actor']+1,r['move'],arm,phase)
                rec=peaks[ident]
                for i,d in enumerate(delta):
                    if d>rec[2*i]:rec[2*i:2*i+2]=[d,r['tick']]
                    if d>400:count[('old_' if not i else 'new_')+phase]+=1
                if max(delta)>400 or (r['id'] in ['shared.throw','miss:light','tip:light','echo.combo-five','echo.combo-upper'] and phase!='freeze'):
                    w.writerow([*ident,x['tick'],r['tick'],x['frame'],r['frame'],*delta,*point(x),*point(r)])
    need(oldraw.hexdigest()=='1f34514c4f179ec4f23dd9d9e6b969afba70b0eea614790d370448d70db1f954','wrong old stream')
    need(hashes[0].digest()==hashes[1].digest() and count['freeze']==3616,'input drift')
    with (out/'paired-peaks.tsv').open('x',encoding='utf8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('id role seat move arm phase old_peak_mm old_end_tick new_peak_mm new_end_tick'.split())
        for ident,rec in sorted(peaks.items()):w.writerow([*ident,*rec])
    result=dict(counts=count,fields=fields,common=hashes[0].hexdigest(),prior=oldraw.hexdigest(),current=newraw.hexdigest())
    (out/'paired.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print('PAIRED',result)
    if count['new_advance']:print('FAIL continuous over 400 mm');sys.exit(1)
if __name__=='__main__':main()
