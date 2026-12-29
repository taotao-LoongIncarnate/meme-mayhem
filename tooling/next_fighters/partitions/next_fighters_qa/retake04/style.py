"""Full two-actor transition review. Diagnostic, never weakens continuous-action gate."""
import csv,json,math,sys
from pathlib import Path
from collections import Counter
root=Path(sys.argv[1])
old={}
counts=Counter()
def pose(r,j):
    x,y,z=r['pts'][j]
    return [x-r['x'],y-r['y'],z]
with (root/'style.tsv').open('x',encoding='utf8',newline='') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n')
    w.writerow('category case role slot actor face arm step0 step1 state0 state1 move0 move1 f0 f1 freeze0 freeze1 combo0 combo1 mm x0 y0 z0 x1 y1 z1 root0 root1 input0 input1'.split())
    for line in (root/'frames.jsonl').open('rb'):
        r=json.loads(line)
        key=(r['id'],r['role'],r['slot'],r['actor'])
        p=old.get(key)
        old[key]=r
        if not p or p['tick']+1!=r['tick']:continue
        for j in ['forearm.L','forearm.R']:
            a,b=pose(p,j),pose(r,j)
            d=math.dist(a,b)*1000
            if d<=400:continue
            kind='turn' if r['face']!=p['face'] else ('state' if r['state']!=p['state'] or r['move']!=p['move'] else ('restart' if r['frame']==0 else 'repeat' if p['frame']==r['frame'] else 'advance' if r['frame']==p['frame']+1 else 'skip'))
            counts[kind]+=1
            w.writerow([kind,r['id'],r['role'],r['slot']+1,r['actor']+1,r['face'],j,p['tick'],r['tick'],p['state'],r['state'],p['move'],r['move'],p['frame'],r['frame'],p['freeze'],r['freeze'],p['combo'],r['combo'],d,*a,*b,p['x'],r['x'],*['/'.join(map(str,v['input'])) for v in [p,r]]])
print(counts)
