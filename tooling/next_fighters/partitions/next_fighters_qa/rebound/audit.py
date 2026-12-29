"""Independent matrix reconstruction. Use --reference for already archived 2b samples only."""
import math,sys,json
from pathlib import Path
from prepare import E
def req(ok,s):
    if not ok:raise RuntimeError(s)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def unit(a):return [v/math.sqrt(dot(a,a)) for v in a]
def inv(m,v):
    a,b,c=[m[i::4] for i in range(3)]
    return [dot(v,u)/dot(a,cross(b,c)) for u in (cross(b,c),cross(c,a),cross(a,b))]
def coords(m,pt):return inv(m,sub(pt[3::4],m[3::4]))
def measure(d):
    actor=d['oath'];world=actor['world'];rest=actor['rest'];view=d['world_to_camera']
    rec={'down_mm':[],'head':{},'world':{},'camera':{}}
    for sx in ['.L','.R']:
        lid='lid'+sx
        r=coords(rest['head'],rest[lid])
        s=coords(world['head'],world[lid])
        rec['down_mm'].append(1000*(r[1]-s[1]))
        w=unit(world['eye'+sx][1::4])
        rec['world'][sx]=w
        rec['head'][sx]=unit(inv(world['head'],w))
        rec['camera'][sx]=unit([dot(view[i:i+3],w) for i in (0,4,8)])
    return rec
def rank(r,k):
    a,b=r['down_mm'];u=min(v[1] for v in r[k].values())
    gap=max(0,12-min(a,b),max(a,b)-20)
    return (int(gap>0 or u<=0),int(gap>0),gap,max(0,-u),max(abs(a-16),abs(b-16)),-u)
def audit(p):
    rows=[json.loads(l) for l in (p/'rebound.jsonl').open('rb')]
    req(rows and all(r['frame']>=1 for r in rows),'no hit recovery')
    for tag in ['head','world']:
        for side in range(2):
            trials=[r for r in rows if r['slot']==side]
            expected=min(trials,key=lambda r:rank(r,tag))
            doc=json.loads((p/f"rebound.{tag}{side}.{expected['tick']}.json").read_bytes())
            req(doc['expression']==expected and doc['oath']['state']=='hit' and doc['oath']['frame']==expected['frame'],'wrong hit')
            req(len(doc['key_masks'])==doc['step'] and doc['key_masks'][-1]==expected['input'],'keys')
            req(all(len(doc[k]['m'])==len(doc[k]['j'])==len(doc[k]['world'])==45 for k in ['oath','echo']),'incomplete matrices')
            rec=measure(doc)
            req(math.dist(rec['down_mm'],expected['down_mm'])<.002,'lid transform')
            for k in ['head','world','camera']:
                for s in ['.L','.R']:req(math.dist(rec[k][s],expected[k][s])<.00001,'gaze transform')
            print(tag,side,'exact',sum(rank(r,tag)[0]==0 for r in trials),'of',len(trials),'best',expected)
if __name__=='__main__':
    if sys.argv[1]=='--reference':
        files=list((E/'hero-bones').glob('trajectory.tsv.*.json'))
        req(len(files)==20,'old clips')
        for f in files:
            doc=json.loads(f.read_bytes())
            mm=measure(doc)['down_mm']
            target=32 if doc['step']>=236 else (8.2963 if doc['step']==235 else 0)
            req(max(abs(a-target) for a in mm)<.001,'reference lid')
        print('REFERENCE ONLY: both lids x 20 old matrices verified')
    else:audit(Path(sys.argv[1]))
