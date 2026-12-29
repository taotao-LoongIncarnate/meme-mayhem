"""Peak elbow travel while remaining in the same attack and facing."""
import sys,json,math,csv
prev={};peaks={}
for line in open(sys.argv[1],encoding='utf8'):
    r=json.loads(line)
    if not r['move'] or r['slot']!=r['actor']:continue
    k=(r['role'],r['id'],r['move'],r['actor']);p=prev.get(k);prev[k]=r
    if not p or r['tick']!=p['tick']+1 or p['face']!=r['face']: continue
    for a in ['forearm.R','forearm.L']:
        aa=[u['pts'][a].copy() for u in (p,r)]
        for u,pt in zip((p,r),aa):pt[0]-=u['x'];pt[1]-=u['y']
        d=math.dist(*aa);tag=r['role'],r['move'],a,r['actor']
        if d>peaks.get(tag,[0])[0]:peaks[tag]=[d,r['role'],r['id'],r['move'],r['actor']+1,r['face'],a,p['tick'],r['tick'],p['frame'],r['frame'],*aa[0],*aa[1]]
with open(sys.argv[2],'x',encoding='utf8',newline='') as f:
    out=csv.writer(f,delimiter='\t',lineterminator='\n')
    out.writerow("delta_m role case attack seat face joint tick0 tick1 frame0 frame1 x0 y0 z0 x1 y1 z1".split())
    out.writerows(sorted(peaks.values(),reverse=True))
