"""ECHO / recoil workshop. Dimensions here are millimetres, exported in m."""
import os,sys,math,bpy,bmesh
from math import pi,cos,sin,sqrt,atan2,exp,radians
from pathlib import Path
from mathutils import Vector as V, Matrix,Quaternion
D=Path(__file__).resolve().parent
shared=Path(str(Path(__import__("os").environ.get("FIGHTER_PROJECT_ROOT", Path(__file__).resolve().parents[2])) / "tooling/next_fighters/rig"))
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
 for key,r,metal,alpha in [('Satin',.51,.02,1),('Skin',.55,0,1),('Enamel',.24,.08,1),('Alloy',.29,.71,1),('Canvas',.64,0,1),('Citrine',.42,.0,.138),('Signal',.33,.04,1)]:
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
hair_counts={}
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
 if name in ['sweep','wisp','bowed filament','coiffure','gather']:
  data.calc_loop_triangles()
  rec=hair_counts.setdefault(name,[0,0,0])
  for tri in data.loop_triangles:
   i,j,k=tri.vertices
   a,b,d=[data.vertices[h] for h in [i,j,k]]
   v=(b.co-a.co).cross(d.co-a.co)
   rec[0]+=1
   rec[1]+=int(v.dot(a.normal+b.normal+d.normal)<0)
   rec[2]+=int(v.length/(max((a.co-b.co).length,(b.co-d.co).length,(d.co-a.co).length)+1.e-12)<.004)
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
profile=[(1520,12,108,72),(1524,39,125,54),(1536,68,144,9),(1556,91,148,-51),(1584,113,150,-92),(1613,134,149,-115),(1641,151,145,-127),(1665,155,148,-132),(1692,155,151,-135),(1715,156,155,-135),(1740,153,153,-128),(1770,143,144,-116),(1803,118,122,-87),(1828,78,84,-50),(1841,10,25,5)]
def section(z):
 for i,e in enumerate(profile[1:]):
  if z<=e[0]:break
 t=(z-profile[i][0])/(e[0]-profile[i][0])
 return interp([V(e) for e in profile],(i+t)/(len(profile)-1))[1:]
def foundation(p,i):
 x,y,z=p;x=abs(x)
 b=mix(peach,rose,.38*(x/155)**2+.6*g((z-1530)/19))
 b=mix(b,'fa5c57',(.77*g((x-107)/40)*g((z-1640)/20)+.8*g(x/25)*g((z-1641)/12))*sat(-y/100))
 b=mix(b,'b04851',.8*g((x-66)/56)*g((z-1703)/24)*sat(-y/86))
 return mix(b,'c84a51',g((z-1589-.0025*x*x)/25)*g(x/82)*sat(-y/80))
def features(s):
 suffix=tags(s)
 def eye(x,z,depth=0):
  # Recess cornea under the top lid. A small physical return also protects the
  # painted catchlights during the combined forced blink + down/in stress pose.
  t=sat((x-24.6)/86.1)
  return eyeco(s,x,z,depth-2.4*smooth((z-1675)/19)*smooth(min(t,1-t)*5))
 def line(t,up=1,d=0):return lash(s,t,up,d)
 rows=[[eye(24.6+86.1*t,line(t).z*(1-j/9)+line(t,0).z*j/9,-.93-3.8*smooth((.26-min(t,1-t))/.18)) for t in [(.001+.998*i/24) for i in range(25)]] for j in range(10)]
 # Explicit fans at the inner and outer corners. Zero-area quads would split into coincident triangles.
 pts=[line(0,1,-4.7),line(1,1,-4.7)]+[p for r in rows for p in r[1:-1]]
 faces=[]
 for j in range(9):
  i=j*23+2
  faces.extend([(0,i,i+23),(1,i+45,i+22)])
  faces.extend([(l,l+1,l+24,l+23) for l in range(i,i+22)])
 def gazew(p,i):
  # One moving corneal patch, taper only out at the fixed corners.
  t=sat((abs(p.x)-24.6)/86.1)
  return two('head','eye'+suffix,.30*smooth((min(t,1-t)-.125)/.12))
 mesh('sclera',(pts,faces),lambda p,i:mix('fff1c5','d77e68',.54*g(((i-2)//23)/1.6)+.4*g((abs(p.x)-26)/13)),gazew,'Enamel')
 def iris(x,z,rad,rz,d,c):
  rows=[[eye(x+cos(a*tau/24)*rad*t,z+sin(a*tau/24)*rz*t,d+.35*(1-t*t)) for a in range(24)] for t in [.012,.44,.78,1]]
  mesh('topaz',grid(rows),c,gazew,'Enamel',s<0)
 x,z=62-s*7,1692 if s>0 else 1691
 iris(x,z,14.3,15.2,.23,ink)
 iris(x,z,12,13.5,.63,lambda p,i:mix('321322','a44a16',(z+10-p.z)/23))
 iris(x,z+2,8.6,11.3,1.13,'120817')
 iris(x-4*s,z+7,3.7,3.7,1.75,'fff9d5')
 iris(x+6*s,z-5,1.5,1.5,1.6,'fff4be')
 def lidweight(p,i):
  t=sat((abs(p.x)-24.6)/86.1)
  u,b=orbit(s,t)
  return two('head','lid'+suffix,sat((u-b)/32))
 tube('wing liner',[line(i/21,1,7.4*sin(i*pi/21)**.54+1.4) for i in range(22)]+[eye(117,1706,3),eye(122,1711,1)],[.6,3.6,4,4.5,4.5,2.3,.09],ink,lidweight,'Satin',8,1,Y,1)
 tube('waterline',[line(i/21,0,2.78) for i in range(22)],[.1,.8,1,1.7,1.1],wine,m='Skin',sub=1)
 b=[(19,1700),(28,1704),(48,1721),(74,1738),(93,1742),(113,1733)] if s>0 else [(17,1699),(27,1702),(49,1717),(72,1725),(91,1723),(109,1715)]
 tube('brow • arch',[(s*x,facey(s*x,z)-5,z+6) for x,z in b],[2,6.6,8.4,7.8,4,.1],'281525','brow'+suffix,'Satin',9,4,Y,1.16)
 # optical centre slightly below eye
 def lens(a,k=1,offset=0):
  x=69+61*k*cos(a)
  return V((s*x,-186+.29*(x-69)+5*k*k-offset,1667+53*k*sin(a)+5*k*cos(a)))
 mesh('lemon filter',grid([[lens(a*tau/48,k) for a in range(48)] for k in [.001,.5,1]]),lambda p,i:mix('ffb716','ff9d04',sat((1685-p.z)/56)),m='Citrine',flip=s<0)
 tube('rounds',[lens(a*tau/60) for a in range(60)],3.06,'ffbf28',m='Alloy',n=8,sub=1,loop=True)
 tube('honey bevel',[lens(a*tau/40,.941,-.34) for a in range(40)],1.4,'ffbd15',m='Enamel',n=4,sub=1,loop=True)
 tube('wire shadow',[lens(a*tau/48,1.034,-.5) for a in range(48)],1.7,'813407',m='Alloy',n=5,sub=1,loop=True)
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
 mask();smile()
 for s in [-1,1]:features(s)
 tube('bridge',[(-10,-198,1672),(-6,-202,1678),(0,-203,1680),(6,-202,1678),(10,-198,1672)],2.5,gold,m='Alloy')

for module in ['portrait','cut','hair','tailor','kit','palm','stance']:
 if (D/(module+'.py')).exists():exec((D/(module+'.py')).read_text(encoding='utf8'))
exec((D/'studio.py').read_text(encoding='utf8'))

print('HAIR',hair_counts,flush=True)
if 'quick' in args:
 sys.argv=sys.argv[:sys.argv.index('--')+1]+['clay','C','front','left','side','front-blink']
 exec((D/'review.py').read_text(encoding='utf8'),{'__file__':str(D/'review.py')})


if 'knees' in args:exec((D/'knees.py').read_text(encoding='utf8'),{'__file__':str(D/'knees.py')})

if 'knees' in args:exec((D/'fiber.py').read_text(encoding='utf8'),{'__file__':str(D/'fiber.py')})


if 'lidcheck' in args:
 sys.argv=['model','--','lit','C','front-close','left-hit','front-idle']
 exec((D/'review.py').read_text(encoding='utf8'),{'__file__':str(D/'review.py')})

if 'handcheck' in args:
 sys.argv=['model','--','detail','C','open','grip','reverse']
 exec((D/'review.py').read_text(encoding='utf8'),{'__file__':str(D/'review.py')})
if 'handsqa' in args or 'handcheck' in args:
 exec((D/'hand_audit.py').read_text(encoding='utf8'),{'__file__':str(D/'hand_audit.py')})

