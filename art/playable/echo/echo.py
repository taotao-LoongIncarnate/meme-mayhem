"""ECHO / recoil workshop. Dimensions here are millimetres, exported in m."""
import os,sys,math,bpy,bmesh
from math import pi,cos,sin,sqrt,atan2,exp,radians
from pathlib import Path
from mathutils import Vector as V, Matrix,Quaternion
D=Path(__file__).resolve().parent
shared=Path(os.environ.get('NEXT_FIGHTERS_PROJECT',D.parents[2]))/'tooling/next_fighters/rig'
sys.path.insert(0,str(shared))
sys.dont_write_bytecode=True
import fighter_rig as rig
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
sc.cycles.denoising_use_gpu=False
sc.render.threads_mode='FIXED'
sc.render.threads=3
bpy.context.preferences.filepaths.save_version=0
arm=rig.create_armature('echo')
P={k:V(v)*1000 for k,v in rig.anchors('echo').items()}
B=rig.bones('echo')
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
tau=pi*2
def sat(t):return min(1.,max(0.,t))
def smooth(t):
 t=sat(t)
 return t*t*(3-2*t)
def sp(x,n):return math.copysign(abs(x)**n,x)
def g(x):return exp(-x*x)
def col(h):
 if not isinstance(h,str):return V(h)
 return V([((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4]])
def mix(a,b,f):return col(a).lerp(col(b),sat(f))
def mats():
 m={}
 for key,r,metal,alpha in [('Satin',.51,.02,1),('Skin',.55,0,1),('Enamel',.24,.08,1),('Alloy',.29,.71,1),('Canvas',.64,0,1),('Citrine',.35,.0,.119),('Signal',.33,.04,1)]:
  a=m[key]=bpy.data.materials.new('echo.'+key)
  a.use_nodes=True
  bs=a.node_tree.nodes.get('Principled BSDF')
  bs.inputs['Roughness'].default_value=r
  bs.inputs['Metallic'].default_value=metal
  bs.inputs['Alpha'].default_value=alpha
  if alpha<1:a.surface_render_method='BLENDED'
  if key=='Skin':bs.inputs['Specular IOR Level'].default_value=.27
  v=a.node_tree.nodes.new('ShaderNodeVertexColor')
  v.layer_name="Pigment"
  v.location=(-380,310)
  a.node_tree.links.new(v.outputs[0],bs.inputs['Base Color'])
  if key=='Signal':
   bs.inputs['Emission Color'].default_value=(.005,.64,.92,1)
   bs.inputs['Emission Strength'].default_value=2
 return m
M=mats()
def two(a,b,f):
 if f<=0:return {a:1}
 if f>=1:return {b:1}
 return {a:1-f,b:f}
def tags(s):return '.L' if s==1 else '.R'
def interp(path,t):
 n=len(path)
 t=sat(t)*(n-1)
 i=min(int(t),n-2)
 t-=i
 a,b,c,d=[path[max(0,min(n-1,k))] for k in [i-1,i,i+1,i+2]]
 return b+(c-a+(a*2-b*5+c*4-d+(b*3-c*3+d-a)*t)*t)*(.5*t)
def samples(path,sub):
 path=[V(p) for p in path]
 n=(len(path)-1)*sub
 return [interp(path,i/n) for i in range(n+1)]
def grid(rows,closed=True,caps=False,wrap=False):
 n=len(rows[0]);l=len(rows)
 f=[]
 for i in range(l if wrap else l-1):
  j=(i+1)%l
  for a in range(n if closed else n-1):
   b=(a+1)%n
   f.append((i*n+a,i*n+b,j*n+b,j*n+a))
 if caps:
  f.extend([tuple(reversed(range(n))),tuple(range(n*l-n,n*l))])
 return [V(p) for r in rows for p in r],f
def mesh(name,geom,c,w='head',m='Satin',flip=False):
 pts,faces=geom
 data=bpy.data.meshes.new(name)
 data.from_pydata([p*.001 for p in pts],[],faces)
 bm=bmesh.new();bm.from_mesh(data)
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
 if flip:bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
 bm.to_mesh(data);bm.free()
 data.update()
 data.polygons.foreach_set('use_smooth',[True]*len(data.polygons))
 data.materials.append(M[m])
 paint=data.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='POINT')
 paint.data.foreach_set('color',[x for i,p in enumerate(pts) for x in (*col(c(p,i) if callable(c) else c),1)])
 obj=bpy.data.objects.new(name,data)
 sc.collection.objects.link(obj)
 rig.bind(obj,arm,[w(p,i) for i,p in enumerate(pts)] if callable(w) else w)
 return obj
def tube(name,path,r,c,w='head',m='Satin',n=7,sub=2,axis=None,flat=1,loop=False):
 p=samples(path,sub) if sub>1 else list(map(V,path))
 rows=[]
 for i,v in enumerate(p):
  t=i/(len(p)-1)
  d=(p[(i+1)%len(p) if loop else min(i+1,len(p)-1)]-p[i-1 if i or loop else 0]).normalized()
  if axis is not None:u=V(axis(t) if callable(axis) else axis)
  elif i==0:u=Z if abs(d.z)<.91 else X
  b=d.cross(u).normalized();u=b.cross(d)
  a=max(.025,r(t) if callable(r) else interp(r,t) if isinstance(r,list) else r)
  rows.append([v+a*(u*cos(tau*j/n)+b*flat*sin(tau*j/n)) for j in range(n)])
 return mesh(name,grid(rows,True,not loop,loop),c,w,m)
def ball(name,o,r,c,w='head',m='Satin',n=12,l=8,basis=(X,Y,Z),power=1):
 u,v,h=basis
 rows=[]
 for j in range(l+1):
  a=(j/l-.5)*(pi-.03)
  rows.append([V(o)+sp(cos(a),power)*(u*sp(cos(tau*i/n),power)*r[0]+v*sp(sin(tau*i/n),power)*r[1])+h*sp(sin(a),power)*r[2] for i in range(n)])
 return mesh(name,grid(rows,True,True),c,w,m)
def lathe(name,path,c,w='head',m='Satin',n=32,sub=2,fn=None,power=1):
 rows=[]
 for i,(z,rx,ry,y) in enumerate(samples(path,sub)):
  row=[]
  for a in range(n):
   v=a*tau/n
   p=V((rx*sp(sin(v),power),y-ry*sp(cos(v),power),z))
   row.append(fn(p,v,i) if fn else p)
  rows.append(row)
 return mesh(name,grid(rows,True,True),c,w,m)
peach='ffab76';rose='df7664';wine='712240';ink='261425';gold='ffb837';champ='ffe596';black='1d132a'
# Jowl, zygoma, temple and vault. The eyes and grin share the same underlying face surface.
profile=[(1520,9,98,68),(1524,34,115,53),(1536,61,131,15),(1556,88,141,-51),(1584,113,144,-92),(1613,134,144,-115),(1641,151,145,-127),(1665,155,148,-132),(1692,155,151,-135),(1715,156,155,-135),(1740,153,153,-128),(1770,143,144,-116),(1803,118,122,-87),(1828,78,84,-50),(1841,10,25,5)]
def section(z):
 for i,e in enumerate(profile[1:]):
  if z<=e[0]:break
 t=(z-profile[i][0])/(e[0]-profile[i][0])
 return interp([V(e) for e in profile],(i+t)/(len(profile)-1))[1:]
def facey(x,z):
 x=abs(x)
 rx,f,b=section(z)
 ca=sqrt(max(0,1-(x/rx)**2))
 y=-(f+b)*.5-(f-b)*.5*ca**.72
 y+=ca*(9*g((x-67)/42)*g((z-1695)/22)-11*g((x-93)/42)*g((z-1648)/22)-7*g((x-54)/59)*g((z-1720)/17)-14*g(x/16)*g((z-1671)/47)-31*g(x/20)*g((z-1644)/14)-9*g((x-17)/10)*g((z-1639)/8)-6*g(x/48)*g((z-1550)/14)+5*g((x-86)/12)*g((z-1608)/13))
 return y
def foundation(p,i):
 x,y,z=p;x=abs(x)
 b=mix(peach,rose,.38*(x/155)**2+.6*g((z-1530)/19))
 b=mix(b,'fa5c57',(.77*g((x-107)/40)*g((z-1640)/20)+.8*g(x/25)*g((z-1641)/12))*sat(-y/100))
 b=mix(b,'b04851',.8*g((x-66)/56)*g((z-1703)/24)*sat(-y/86))
 return mix(b,'c84a51',g((z-1589-.0025*x*x)/25)*g(x/82)*sat(-y/80))
def headw(p,i):return two('head','jaw',.9*smooth((1603-p.z)/42)*smooth((-p.y+30)/85))
def skull():
 rows=[]
 for j in range(52):
  z=1520+j*321/51;rx,f,b=section(z)
  r=[]
  for a in range(88):
   v=(a-32)*pi/64 if a<=64 else pi/2+pi*(a-64)/24
   x=rx*sin(v)
   y=facey(x,z) if a<=64 else -(f+b)*.5-(f-b)*.5*cos(v)
   r.append((x,y,z))
  rows.append(r)
 mesh('01 • craniofacial planes',grid(rows,True,True),foundation,headw,'Skin')
 for s in [-1,1]:
  tube('nostril',[(s*x,facey(x,z)-1,z) for x,z in [(8,1634),(12,1635),(16,1635),(19,1633)]],[.3,1.75,1.35,.1],'9d4543',m='Skin')
  for x,z,a in [(92,1640,1.5),(101,1644,1.8),(109,1639,1.3),(96,1633,1.1),(114,1645,.8),(80,1638,1.1)]:
   ball('freckle',(s*x,facey(x,z)-.5,z),(a,a,a),'b85449',m='Skin',n=6,l=4)
def grin():
 # Curved dental arcade. Separate gums, tongue, lip rolls and pressure dimples.
 def lip(t):
  a=abs(t)
  return 1615+12*t+5*a**3-15*(1-t*t),1615+12*t+5*a**3-51*(1-t*t)**.88
 def at(t,f,depth=0):
  x=t*82
  u,b=lip(t);z=u*(1-f)+b*f
  return V((x,facey(x,z)-4-5*(1-t*t)-depth,z))
 mesh('velvet mouth',[*grid([[at(i/20*.998,j/7) for i in range(-20,21)] for j in range(8)],False)],lambda p,i:mix('31142a','811d35',(i//41/7)**3),lambda p,i:two('head','jaw',i//41/7),'Skin')
 for side in [0,1]:
  def edge(t,k):
   v=at(t,side,.5)
   v.z+=(1-2*side)*(10 if not side else 13)*k
   v.x*=1+.057*k
   v.y+=(facey(v.x,v.z)+1.7-v.y)*k
   return v
  mesh('labial transition',grid([[edge(i/20,j/4) for i in range(-20,21)] for j in range(5)],False),lambda p,i:mix('e57263',foundation(p,i),i//41/4),'jaw' if side else 'head','Skin')
  def rim(t):return at(t,side,.9)
  tube('cupid' if not side else 'pout',[rim(i/18) for i in range(-18,19)],lambda t:(2.5 if not side else 4.9)*sin(pi*t)**.55,lambda p,i:mix('a12c42' if not side else 'f36a67','881538',abs(p.x/85)**3),'jaw' if side else 'head','Skin',8,1,Y,1)
  slots=[-1,-.74,-.55,-.38,-.20,0,.20,.38,.55,.74,1]
  for i,(a,b) in enumerate(zip(slots,slots[1:])):
   rows=[]
   for j in range(6):
    f=j/5
    row=[]
    for h in range(5):
     k=h/4
     t=(a+(b-a)*(.004+.992*k))*(.945 if not side else .88)
     rnd=abs(k*2-1)**4
     offset=(.405 if not side else .23)+.17*abs(t)-.04*rnd
     row.append(at(t,1.02-f*offset if side else -.026+f*offset,2.8-1.1*rnd-.86*f**6))
    rows.append(row)
   mesh('incisor',grid(rows,False),lambda p,i:mix('fff7df','ac6964',.45*abs(p.x/80)**3+.12*abs(i%5/2-1)**4+.22*(i//5==0)),'jaw' if side else 'head','Enamel')
 for s in [-1,1]:
  c=at(s,0)
  tube('dimple',[c+V((s*x,y,z)) for x,y,z in [(-3,-1,-7),(0,0,0),(2,1,5),(1,2,10)]],[.4,2.3,1,.1],wine,m='Skin')
 tube('lip shine',[at(t,1,4.6)+Z*(-1.5) for t in [-.34,-.26,-.12,.02]],[.1,1,.7,.05],'ffb693',w='jaw')

def features(s):
 suffix=tags(s)
 def eye(x,z,depth=0):
  y=-163+(x-64)*.31+.008*(x-64)**2+.016*(z-1690)**2
  return V((s*x,y-depth,z))
 def line(t,up=1,d=0):
  f=sin(pi*t)**.79
  return eye(25+86*t,1676+25*t+f*((22 if s>0 else 17) if up else -11),d)
 rows=[[line(.001+.998*i/24,1-j//9) if j in [0,9] else eye(25+86*i/24,line(i/24).z*(1-j/9)+line(i/24,0).z*j/9) for i in range(25)] for j in range(10)]
 mesh('sclera',grid(rows,False),lambda p,i:mix('fff7e6','d77e68',.54*g(i//25/1.6)+.4*g((abs(p.x)-26)/13)),'head','Enamel')
 def iris(x,z,rad,rz,d,c):
  rows=[[eye(x+cos(a*tau/24)*rad*t,z+sin(a*tau/24)*rz*t,d+2*(1-t*t)) for a in range(24)] for t in [.012,.44,.78,1]]
  mesh('topaz',grid(rows),c,'eye'+suffix,'Enamel',s<0)
 x,z=62-s*7,1692 if s>0 else 1691
 iris(x,z,14.3,16.2,1,ink)
 iris(x,z,12,14,1.8,lambda p,i:mix('321322','a44a16',(z+10-p.z)/23))
 iris(x,z+2,8.6,11.3,3.5,'180f1e')
 iris(x-4*s,z+7,3.7,3.7,5.6,'fff9d5')
 iris(x+6*s,z-5,1.5,1.5,5.5,'fff4be')
 tube('wing liner',[line(i/20,1,3) for i in range(21)]+[eye(117,1706,4),eye(122,1711,4)],[1,3.9,4.6,4.8,5.2,3,.1],ink,lambda p,i:two('head','lid'+suffix,sin(pi*(.015+.97*min(1,i//8/20)))**.6),'Satin',8,1,Y,1.1)
 tube('waterline',[line(i/20,0,1) for i in range(21)],[.1,.9,1.2,2.4,2.2],wine,m='Skin',sub=1)
 tube('fold',[line(i/20,1,-3)+Z*8 for i in range(3,20)],[.2,1.6,1.5,.02],'883f3a','lid'+suffix,'Skin')
 tube('cheek ridge',[line(i/20,0,-1)-Z*4 for i in range(4,21)],[.4,3.4,3.7,.02],'fc9d7b',m='Skin',axis=Y,flat=.83)
 b=[(19,1700),(28,1704),(48,1721),(74,1738),(93,1742),(113,1733)] if s>0 else [(17,1699),(27,1702),(49,1717),(72,1725),(91,1723),(109,1715)]
 tube('brow • arch',[(s*x,facey(x,z)-5,z+5) for x,z in b],[2,7,8.4,7.8,4,.1],'281525','brow'+suffix,'Satin',9,4,Y,1.22)
 for up in (1,0):
  def eyelid(t,k):
   v=line(t,up,0)
   v.z+=(1 if up else -1)*k*(12 if up else 10)
   v.x+=s*(t-.5)*12*k
   v.y+=(facey(v.x,v.z)+2-v.y)*k-2*sin(k*pi)
   return v
  mesh('orbital rim',grid([[eyelid(i/24,j/5) for i in range(25)] for j in range(6)],False),lambda p,i:mix('aa523e' if up else 'e98064',foundation(p,i),i//25/5),'head','Skin')
 # The moving upper lid stretches to close. Its top edge stays tucked under the brow.
 rows=[]
 for j in range(5):
  row=[]
  for i in range(25):
   t=i/24
   v=line(t,1,3.9)
   v.z+=j*2.3
   if j in (1,2):v.y-=5.6*sin(pi*t)
   if j==3:v.y-=2*sin(pi*t)
   if j==4:v.y=facey(v.x,v.z)+1
   row.append(v)
  rows.append(row)
 mesh('sliding eyelid',grid(rows,False),lambda p,i:mix('b2614e','f3a07a',i//25/4),lambda p,i:two('head','lid'+suffix,[1,.79,.51,.29,0][i//25]*sin(pi*(.01+.98*(i%25/24)))**.6),'Skin')
 # optical centre slightly below eye
 def lens(a,k=1,offset=0):
  x=69+61*k*cos(a)
  return V((s*x,-186+.29*(x-69)+5*k*k-offset,1678+55*k*sin(a)+5*k*cos(a)))
 mesh('lemon filter',grid([[lens(a*tau/48,k) for a in range(48)] for k in [.001,.5,1]]),lambda p,i:mix('e98307','ff7701',sat((1685-p.z)/56)),m='Citrine',flip=s<0)
 tube('rounds',[lens(a*tau/60) for a in range(60)],2.85,gold,m='Alloy',n=8,sub=1,loop=True)
 tube('wire shadow',[lens(a*tau/48,1.034,-.5) for a in range(48)],1.83,'361a20',m='Alloy',n=5,sub=1,loop=True)
 tube('lens glint',[lens(a,.91,1) for a in [1.85,2.06,2.26,2.44]],[.02,1.15,1.48,.05],'fff0b0',m='Enamel',n=5)
 tube('temple',[lens(.19),(s*139,-149,1694),(s*151,-85,1692),(s*154,-24,1681),(s*165,1,1646)],3.5,gold,m='Alloy')
 ball('hinge',lens(.19,1,2),(5,4,5),champ,m='Alloy',n=8,l=5)
 # ear shell with raised helix, concha, antihelix, tragus
 def ear(x,y,z):return V((s*(160+.78*x+.62*y),-29+.62*x-.78*y,1643+z))
 outer=[(0,-38),(-16,-27),(-20,-11),(-22,12),(-17,32),(1,44),(20,40),(29,21),(26,2),(18,-17),(12,-32)]
 ring=samples([outer[-1]]+outer+outer[:2],3)[3:-4]
 rows=[[ear(x*k,y,z*k) for x,z in ring] for k,y in [(.1,-17),(.74,-12),(1,0),(.95,9),(.78,12),(.65,6),(.45,1),(.05,1)]]
 mesh('auricle',grid(rows,True,True),lambda p,i:mix('ffab7f','b03f42',smooth((i/len(ring)-4)/2)),'head','Skin')
 tube('antihelix',[ear(x,7,z) for x,z in [(-11,19),(3,25),(13,20),(13,5),(5,-6),(3,-21)]],[.1,4,4,6,3,.1],rose,m='Skin')
 ball('tragus',ear(-13,8,-6),(7,6,9),peach,m='Skin')
 for x,z in [(4,-27),(14,-19)]:ball('stud',ear(x,13,z),(5,5,5),champ,m='Alloy',n=9,l=5)
 o=ear(6,8,-42)
 tube('hoop',[o+V((s*7*cos(i*tau/22),10*cos(i*tau/22),17*sin(i*tau/22))) for i in range(22)],2.7,gold,m='Alloy',sub=1,loop=True)
 tube('handle',[o+V((s*x,-6,z)) for x,z in [(0,-13),(2,-24),(3,-37)]],[3,2.5,3.5],gold,m='Alloy',n=6,sub=1)
 tube('wrench',[o+V((s*(3+6*cos(a*.31-.68)),-6,-42+6*sin(a*.31-.68))) for a in range(16)],2.2,gold,m='Alloy',n=5,sub=1)
def face():
 skull();grin()
 for s in [-1,1]:features(s)
 tube('bridge',[(-10,-198,1683),(-6,-202,1689),(0,-203,1691),(6,-202,1689),(10,-198,1683)],2.5,gold,m='Alloy')

for module in ['hair','tailor','kit','stance']:
 if (D/(module+'.py')).exists():exec((D/(module+'.py')).read_text(encoding='utf8'))
exec((D/'studio.py').read_text(encoding='utf8'))







