"""Four frame, wrist-pad control-point study in model millimetres. Does not load GLB."""
from profile_unit import *
import json
def gs(p):
 x,y,z=p
 return V((x,z,-y))
U,A,N=[gs(p) for p in rig.axes(*B['hand.L'][:2])]
W=gs(P['wrist.L'])
z0=(gs(P['prop_socket.L'])-W).dot(N)-11
def pose(m,v):
 return V(sum(t*y for t,y in zip(column,[*v,1000])) for column in zip(*m))
def point(m,v):
 return V(V(row).dot(v-V(m[3])*1000) for row in m[:3])
def feature(x,y,z):
 return smooth((-x+4)/24)*smooth((z-2)/14)*smooth((y-2)/18)*smooth((86-y)/32)
stuff=json.loads((D/'live_motion.json').read_text())
stuff['894']=json.loads((D/'contact.json').read_text())['894']['skin']
def study(pts,wt):
 rows={}
 # Only palm control points in the affected thenar wedge. No script writes geometry.
 for label in ['seal','ninth','release','894']:
  m=stuff[label];q=m['prop_socket.L']
  result=[]
  for p,w in zip(pts[:649],wt[:649]):
   x,y,z=p
   if not -53<x<0 or not 8<y<78 or z<=4:continue
   base=W+x*U+y*A+z*N
   weights=w if isinstance(w,dict) else {w:1}
   world=sum((pose(m[k],base)*f for k,f in weights.items()),V((0,0,0)))
   coords=point(q,world)-W
   now=V(v.dot(coords) for v in [U,A,N])
   if now.x>0 or now.y<6:continue
   gain=feature(x,y,z) if set(weights)<={'hand.L','prop_socket.L'} and y>=23 else 0.0
   result.append(dict(xyz=cm(p),source=cm(now),restGap=z0-z,gap=z0-now.z,amount=gain,dMove=(now-p).length()))
  def gap(row,t):return row['gap']+(row['restGap']-row['gap'])*t*row['amount']
  stats={}
  for f in [0,.25,.35,.45,.55,.65,.75]:
   worst=min(result,key=lambda r:gap(r,f))
   stats[str(f)]=dict(minGap=round(gap(worst,f),3),restLocation=worst['xyz'],affected=sum(gap(r,f)<0 for r in result),maxMove=round(max(r['dMove']*f*r['amount'] for r in result),2))
  rows[label]={'stats':stats,'samples':result}
  print(label,'count',len(result),[(k,r['minGap'],r['affected']) for k,r in stats.items()],stats['0'])
 (D/'heel_math.json').write_text(json.dumps(rows,indent=2))
exec((D/'palm.py').read_text(encoding='utf8').split(' # The thumb hole')[0]+' study(pts,wt)\n')
hand(1)


