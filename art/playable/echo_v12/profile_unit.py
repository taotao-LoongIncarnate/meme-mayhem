"""Tiny arithmetic unit tests for palm.py control curves. No DCC, assets, arrays or rendering."""
import math,sys
from pathlib import Path
from math import pi,sin,cos,exp,sqrt
D=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(__import__("os").environ.get("FIGHTER_PROJECT_ROOT", Path(__file__).resolve().parents[2])) / "tooling/next_fighters/rig"))
import fighter_rig as rig
class V(list):
 def __add__(s,b):return V(x+y for x,y in zip(s,b))
 def __sub__(s,b):return V(x-y for x,y in zip(s,b))
 def __mul__(s,k):return V(x*k for x in s)
 __rmul__=__mul__
 def __truediv__(s,k):return s*(1/k)
 def __neg__(s):return s*(-1)
 def dot(s,b):return sum(x*y for x,y in zip(s,b))
 def length(s):return s.dot(s)**.5
 def normalized(s):return s/s.length()
 def cross(s,b):return V(s[(i+1)%3]*b[(i+2)%3]-s[(i+2)%3]*b[(i+1)%3] for i in range(3))
 def lerp(s,b,k):return s+(b-s)*k
 x=property(lambda self:self[0],lambda self,v:self.__setitem__(0,v))
 y=property(lambda self:self[1],lambda self,v:self.__setitem__(1,v))
 z=property(lambda self:self[2],lambda self,v:self.__setitem__(2,v))
def mesh(*args):pass
def grid(*args):pass
def tablet(*args):pass
peach='ffab76'
code=(D/'echo.py').read_text(encoding='utf8')
exec(code[code.index('P={k:'):code.index('def mats():')])
exec(code[code.index('def two('):code.index('def samples(')])
def cm(v):return tuple(round(q,1) for q in v)
def profile_test(pts,fs,side):
 # Examine only the parametric Jacobians for our own newly generated curves.
 group=[0]*6;count=[0]*6;least=[];edges={};dihed=[]
 for f in fs:
  if len(f)!=4:continue
  p,q,r,s=[pts[i] for i in f]
  tangents=[q-p,r-q,s-r,p-s]
  crosses=[tangents[i-1].cross(tangents[i]) for i in range(4)]
  mean=sum(crosses,V([0]*3)).normalized()
  v=min(m.normalized().dot(mean) for m in crosses)
  for i,j in zip(f,f[1:]+f[:1]):
   if (j,i) in edges:dihed.append((mean.dot(edges[(j,i)]),i,j,cm((pts[i]+pts[j])*.5)))
   edges[(i,j)]=mean
  k=max(0,min(5,1+(max(f)-649)//(401 if side>0 else 337)))
  group[k]+=1
  if v<-.1:
   count[k]+=1
   least.append((v,min(f),cm((p+q+r+s)/4)))
 print('side',side,'jacobian',group,count,[(round(v,2),i,p) for v,i,p in sorted(least)[:12]])
 print('worst angular transition',[(round(m,2),i,j,u) for m,i,j,u in sorted(dihed)[:6]])
 if side>0:
  Z0=(P["prop_socket.L"]-P["wrist.L"]).dot(V(rig.axes(*B["hand.L"][:2])[2]))
  for i in range(5):
   part=pts[649+401*i:649+401*(i+1)]
   h=Z0+11 if i!=4 else Z0-11
   print(i,'min',min((round((p.z-h)*(-1 if i==4 else 1),3),cm(p)) for p in part if p.x<4))
  print('spine (inner)',[cm(pts[40*k+8]) for k in range(4,16)])
if __name__=='__main__':
 exec((D/'palm.py').read_text(encoding='utf8').split(' # The thumb hole')[0]+' profile_test(pts,fs,s)\n')
 hand(-1);hand(1)





