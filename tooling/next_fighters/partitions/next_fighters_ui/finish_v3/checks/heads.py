from pathlib import Path
import math,re,json
root=Path(__file__).resolve().parents[1]/"evidence"
recs={r['name']:r for r in map(json.loads,(root/'records.jsonl').read_text().splitlines())}
log=(root/'verify.log').read_text()
c=math.cos(math.atan(.137))
s=.137*c
lines=[]
for name,role,world in re.findall(r'POSE (\w+) (\w+) binds=45 head=\(([^)]+)\)',log):
    rec=recs[name]
    x,y,z=[float(a)-b for a,b in zip(world.split(','),rec['camera'])]
    k=360/math.tan(math.pi/10)/(-s*y-c*z)
    xy=[640+x*k,360-(c*y-s*z)*k]
    ref=rec['sockets_px'][role]['head']
    err=math.dist(xy,ref)
    lines.append(f'{name} {role} reprojection={[round(i,2) for i in xy]} recorded={ref} error={err:.3f}px')
assert len(lines)==4
print(*lines,sep='\n')
