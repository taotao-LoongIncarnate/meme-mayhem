"""Scalar swing/twist decomposition. Does not load any mesh or instantiate a DCC."""
from profile_unit import *
import json
def angle(k):
 return math.degrees(math.acos(min(1,max(-1,k))))
def xf(m,v):
 return V(sum(x*y for x,y in zip(t,v)) for t in zip(*m[:3]))
def gs(a):
 x,y,z=a
 return V([x,z,-y])
stream=json.loads(Path(str(Path(__import__("os").environ.get("FIGHTER_PROJECT_ROOT", Path(__file__).resolve().parents[2])) / ".runs/next_fighters/motion/contact_fix/live_motion.json")).read_text())
poses={**json.loads((D/'live_motion.json').read_text()),**stream,**{k:v['skin'] for k,v in json.loads((D/'contact.json').read_text()).items()}}
j=json.loads((D/'hand_C.json').read_text())
report={}
for s in ('.R','.L'):
 rows=report[s]={}
 U,A,N=[gs(p) for p in rig.axes(*B['hand'+s][:2])]
 wrist=gs(P['wrist'+s])*.001
 for k,m in poses.items():
  a,b=m['forearm'+s],m['hand'+s]
  def rot(a,b):return angle((sum(x*y for c,d in zip(a[:3],b[:3]) for x,y in zip(c,d))-1)*.5)
  theta=rot(a,b)
  swing=angle(xf(a,A).dot(xf(b,A)))
  twist=2*angle(cos(math.radians(theta)*.5)/cos(math.radians(swing)*.5))
  shift=((xf(a,wrist)+V(a[3]))-(xf(b,wrist)+V(b[3]))).length()*1000
  maybe=j[s]['poses'][k]
  def gain(w):
   return sqrt(max(0,1-4*w*(1-w)*sin(math.radians(theta)*.5)**2))
  rows[k]=dict(rotation=round(theta,3),swing=round(swing,3),twist=round(twist,3),pivot_delta_mm=round(shift,5),equal_weight_pct=round(100*gain(.5),2),nominal_wrist_pct=round(100*gain(smooth(28/52)),2),socket_delta=round(rot(b,m['prop_socket'+s]),3),pairs=maybe['self_pairs'],tablet_pairs=sum(maybe.get('collisions',{}).values()))
  if k in ['idle','guard','light','release','seal','ninth','894','hit','slide','recall','282']:
   print(s,k,*rows[k].values())
 print('max pivot gap',max(v['pivot_delta_mm'] for v in rows.values()))
(D/'wrist_angles.json').write_text(json.dumps(report,indent=2))

