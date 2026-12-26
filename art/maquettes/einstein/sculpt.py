"""拍照偏要吐舌 · static portrait. Albert Einstein, Blender 4.5 LTS, background process only.
Shared mesh helpers, base paints and studio adapted from the Wang and PSY maquettes.
Place this file in an output folder. The final mode replaces the named outputs.
Usage: blender -b -t 2 --factory-startup --python-exit-code 1 -P sculpt.py -- draft
Replace draft with final to save native model, GLB and studio plates.
"""
import bpy as b, math, random, sys, os, json
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix
from pathlib import Path
D=Path(__file__).resolve().parent
(D/'.runs').mkdir(exist_ok=True)
MODE=sys.argv[-1]
final=MODE in ('final','model')
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
sc.unit_settings.system='METRIC'
sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=2
U=.002055
rng=random.Random(7637)
R=rng.uniform
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
tau=2*pi
I=Matrix.Identity(4)
xf=I
def pose(loc,*angles):
    m=Matrix.Translation(loc)
    for axis,theta in angles: m=m@Matrix.Rotation(theta,4,axis)
    return m
def color(h):
    return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))
fabrics=[]
def paint(name,h,rough=.46,metal=0,grain=0):
    m=b.data.materials.new(name); m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF'].inputs
    m.diffuse_color=p['Base Color'].default_value=(*color(h),1)
    p['Roughness'].default_value=rough
    p['Metallic'].default_value=metal
    if grain: fabrics.append((m,grain))
    return m
skin=paint('Apricot','df9c76',.51,0,.13)
warm=paint('Coral','be795b',.5)
crease=paint('Dimple','aa5e46',.55)
ear=paint('Ear','ca7659',.55)
nail=paint('Shell','efb49c',.4)
lip=paint('Upper lip','af6153',.45)
lip2=paint('Lower lip','d77868',.45)
line=paint('Lip line','632d25',.61)
ink=paint('Eyelash','361f19',.61)
brow=paint('Brows','846e5e',.59)
pupil=paint('Pupil','1c1112',.51)
iris=paint('Hazel iris','734027',.54)
amber=paint('Iris flecks','ac7240',.43)
sclera=paint('Sclera','ffede1',.47)
glint=paint('White','ffffff',.26)
hair=paint('Pearl grey','beb4aa',.53)
lock=paint('Warm silver','e2d9cc',.5)
silk=paint('Porcelain','fff6e5',.49)
dark=paint('Smoke','a5978a',.55)
high=paint('Warm highlight','eeb48b',.56)
rose=paint('Tongue','e57873',.43)
tint=paint('Groove','bd5252',.47)
gum=paint('Mouth','421c1d',.68)
gun=paint('Black steel','2d2526',.38,.56)
cloth=paint('Cashmere','948581',.72,0,.57)
rib=paint('Scarf knit','786a68',.64,0,.44)
edge=paint('Marled edge','a49289',.7,0,.41)
shirt=paint('Collar','efdfce',.66,0,.15)
plaid=paint('Herringbone','ffffff',.72)
welt=paint('Twill seams','241e24',.64)
cocoa=paint('Coat facing','40393d',.68,0,.42)
horn=paint('Horn buttons','201a1c',.36)
pants=paint('Coal wool','52484a',.66,0,.62)
cord=paint('Tonal piping','372e31',.65)
black=paint('Black calfskin','231c1e',.35,0,.16)
sole=paint('Outsole','161215',.59)
lace=paint('Lace','373032',.61)
def group(name):
    global batches
    batches=b.data.collections.new(name)
    sc.collection.children.link(batches)
def begin(name):
    global objname,verts,faces,ids,mats
    objname=name;verts=[];faces=[];ids=[];mats=[]
def end():
    if not verts: return
    mesh=b.data.meshes.new(objname)
    mesh.from_pydata(verts,[],faces)
    for m in mats: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',ids)
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    mesh.update()
    o=b.data.objects.new(objname,mesh);batches.objects.link(o)
    print('Mesh',objname,len(verts),flush=True)
    return o
def idx(m):
    if m not in mats:mats.append(m)
    return mats.index(m)
def grid(rows,m,loop=True,caps=False,reverse=False):
    n=len(rows[0]); start=len(verts); k=idx(m)
    for row in rows:
        verts.extend(tuple((xf@V(v))*U) for v in row)
    for i in range(len(rows)-1):
        for j in range(n if loop else n-1):
            a=start+i*n+j;c=start+i*n+(j+1)%n
            faces.append((a,c,c+n,a+n) if not reverse else (a,a+n,c+n,c))
            ids.append(k)
    if caps:
        faces.extend([tuple(range(start+n-1,start-1,-1)),tuple(range(len(verts)-n,len(verts)))])
        ids.extend([k,k])
def steps(n):return [i/n for i in range(n+1)]
def circle(n):return [tau*i/n for i in range(n)]
def gauss(t):return exp(-t*t)
def blend(p,t):
    i=min(len(p)-2,max(0,int(t)));f=t-i
    a,c,d,e=p[max(0,i-1)],p[i],p[i+1],p[min(len(p)-1,i+2)]
    return tuple(y+.5*f*((z-x)+f*((2*x-5*y+4*z-u)+f*(3*(y-z)+u-x))) for x,y,z,u in zip(a,c,d,e))
def curve(p,n):
    return [blend(p,t*(len(p)-1)) for t in steps(n*(len(p)-1))]
def sphere(m,pos,r,rot=None,n=20,h=12):
    rot=rot or Matrix.Identity(3)
    if type(r) in (int,float): r=(r,r,r)
    rows=[]
    for t in steps(h):
        a=(t-.5)*(pi-.002)
        rows.append([V(pos)+rot@V((r[0]*cos(a)*sin(u),-r[1]*cos(a)*cos(u),r[2]*sin(a))) for u in circle(n)])
    grid(rows,m,True,True)
def tube(m,pts,r=1,n=9,s=3,axis=None,flat=1):
    p=curve([(*x[:3],x[3] if len(x)>3 else r) for x in pts],s)
    rows=[];v=V(axis) if axis else None
    for i,c in enumerate(p):
        z=(V(p[min(len(p)-1,i+1)][:3])-V(p[max(0,i-1)][:3])).normalized()
        if v is None or abs(v.dot(z))>.998:v=Y if abs(z.y)<.96 else X
        v=(v-z*v.dot(z)).normalized();w=z.cross(v)
        rows.append([V(c[:3])+max(.018,c[3])*(v*flat*cos(a)+w*sin(a)) for a in circle(n)])
    grid(rows,m,True,True)
def lathe(m,p,n=48,s=3,warp=None):
    rows=[]
    for i,(z,x,y,w,d) in enumerate(curve(p,s)):
        rows.append([warp(z,x,y,w,d,a,i/s) if warp else (x+w*sin(a),y-d*cos(a),z) for a in circle(n)])
    grid(rows,m,True,True)
def profile(m,p,n=64,s=3):
    lathe(m,[(z,0,0,r,r) for z,r in p],n,s)
def ring(m,z,r,w,n=48):
    tube(m,[(r*sin(a),-r*cos(a),z) for a in circle(n)+[tau]],w,7,1)
def rot(axis,a):return Matrix.Rotation(a,3,axis)
def pick(p,z):
    for i in range(len(p)-1):
        if z<=p[i+1][0]:return blend(p,i+max(0,(z-p[i][0])/(p[i+1][0]-p[i][0])))
    return p[-1]

def patch(m,fn,u=28,v=9):
    grid([[fn(i,j) for i in steps(u)] for j in steps(v)],m,False)
def shell(th=.9):
    o=end()
    mod=o.modifiers.new('Backing','SOLIDIFY');mod.thickness=th*U;mod.offset=0
    mod=o.modifiers.new('Turned edge','BEVEL');mod.width=th*U*.38;mod.segments=3;mod.angle_limit=1.1
    return o


def meld(spacing,it=5):
    o=end()
    b.context.view_layer.objects.active=o
    o.data.remesh_voxel_size=spacing*U
    b.ops.object.voxel_remesh()
    sm=o.modifiers.new('Surface blend','SMOOTH');sm.factor=.84;sm.iterations=it
    b.ops.object.modifier_apply(modifier=sm.name)
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    return o
def stroke(m,fn,r=.67,N=56):
    tube(m,[fn(t) for t in steps(N)],r,s=1,n=8)


def pw(x,p=.65):return math.copysign(abs(x)**p,x)
def unit(t):return max(0,min(1,t))
def ease(t):
    t=unit(t);return t*t*(3-2*t)


def checkpatch(fn,n,h,uv,th=3.4):
    # Fabric coordinates follow each cut panel from its hem to its shoulder.
    patch(plaid,fn,n,h)
    o=shell(th)
    uvmap=o.data.uv_layers.new(name='Tweed')
    for loop in o.data.loops:
        j,i=divmod(loop.vertex_index,n+1)
        uvmap.data[loop.index].uv=uv(i/n,j/h)
    return o
def boxpatch(m,loc,w,d,h,r,corner=.4):
    x,y,z=loc
    sections=[(-1,.04),(-1,1-r),(-.94,1-r*.39),(-.73,1-r*.06),(-.4,1),(.37,1),(.74,1-r*.07),(.95,1-r*.41),(1,1-r),(1,.04)]
    grid([[(x+w*k*pw(sin(a),corner),y-d*k*pw(cos(a),corner),z+h*t) for a in circle(60)] for t,k in sections],m,True,True)
def surfrot(v):return Z.rotation_difference(V(v).normalized()).to_matrix()

group('01  /  Portrait')
head=pose((25,-84,720),('Z',-.027),('Y',-.207),('X',.016))
xf=head
begin('01 • Forehead, malar fat pads, aquiline nose and jowls')
skull=[(-77,2,-26,3),(-75,12,-24,16),(-70,21,-20,24),(-60,31,-14,32),(-51,36,-9,37),(-40,39,-8,40),(-26,43,-5,44),(-14,45,-2,49),(0,44,0,49),(16,44,1,52),(38,45,4,52),(51,42,6,48),(61,34,7,42),(69,22,6,28),(74,3,6,4)]
def relief(x,z):
    a=abs(x)
    def f(c,h,w,d):return exp(-((a-c)/w)**2-((z-h)/d)**2)
    fold=18-.40*(z+35)-.009*(z+35)**2
    return (5.42*f(24,-16,14,11)-5.22*f(18,1,11,7.51)+4.55*f(16,12,13,6)
      +11.4*f(0,-9,6.56,18)+18.71*f(0,-24,10.81,8.71)+1.96*f(4,-24,3.81,6.21)+11.18*f(10,-25.4,4.6,5.6)
      -1.74*f(0,-32,11,1.78)+4.33*f(3,-36,12,5)
      +2.9*f(8,-41,15,10)-5.33*f(0,-46,14,6)-1.79*f(0,-57,11,3.6)+6.39*f(0,-65,16,7)
      -2.34*f(fold,-37,2.44,10.8)+2.72*f(fold+4,-38,4,11)
      +1.91*f(18,-8,12,2.6)-1.17*f(17,-11,10,2)+1.84*f(30,-45,7,10)
      -1.28*f(30,-30,8,8)-1.32*f(3,15,1.3,5)
      -sum(.64*f(12,24+6*i+.0025*x*x+.68*sin(x*.22+i),21,1.02) for i in range(3)))
def fy(x,z):
    _,w,cy,d=pick(skull,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
rows=[]
for t in steps(190):
    z=-77+151*t
    _,w,cy,d=pick(skull,z)
    rows.append([(w*sin(a),cy-d*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z) for a in circle(192)])
grid(rows,skin,True,True)
end()
def trace(m,data,offset=.19,n=8,flat=.72,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r*(.76 if m in (crease,warm) else 1)) for x,z,r in curve(data,s)],n=n,s=1,axis=Y,flat=flat)
begin('02 • Helix, concha and tragus')
for s in [-1,1]:
    xf=head@pose((3.4*s,-3,-10),('Z',s*.12))
    sphere(skin,(s*40.9,-.74,-10),(6.48,6.62,14.16),rot('Y',s*.212),26,16)
    sphere(ear,(s*42.8,-5.7,-9),(4.36,2.1,9.47),rot('Y',s*.2))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(38,-6,-6,1.16),(41,-6,1.6,1.98),(46,-4,3,1.8),(48,-4,-1,1.7),(47,-4,-11,1.66),(44,-5,-19,2.1),(41,-5,-22,2.68),(38,-6,-19,1.65)]],n=10)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(40.2,-7.3,-16,1.58),(44,-7.6,-11,1.39),(43.5,-7,-5,1.12),(46,-7,-2,.14)]])
    sphere(skin,(s*39.8,-7,-11),(2.84,1.83,3.61))
end()
xf=head
begin('03 • Expression lines')
for i in range(3):
    trace(warm,[(x,24+6*i+.0025*x*x+.68*sin(x*.22+i),.032+.25*gauss(x/23)) for x in range(-32,33,3)],.072,s=1)
for s in [-1,1]:
    for m,path in [
        (warm,[(2,10,.06),(2.9,14,.49),(3.2,17,.36),(5,20,.05)]),
        (crease,[(11,-25,.032),(14,-27,.56),(18,-34,.58),(21,-42,.54),(22,-51,.06)]),
        (high,[(16,-26,.12),(20,-32,.62),(23,-41,.43),(24,-45,.04)]),
        (warm,[(37,-13,.03),(33,-20,.52),(29,-24,.31),(26,-31,.04)]),
        (warm,[(32,-30,.02),(29,-39,.39),(27,-51,.55),(23,-60,.06)]),
        (warm,[(15,-58,.06),(18,-62,.5),(18,-69,.07)]),
        (line,[(5,-29.43,.06),(6.82,-28.72,1.11),(9,-28.49,1.11),(11,-29,.1)]),
        (warm,[(11,-22,.06),(13,-25,.55),(12,-29,.55),(9,-31,.03)])]:
        trace(m,[(s*x,z,r) for x,z,r in path],.12)
end()

for s in [-1,1]:
    begin('04 • Eyes and lids '+str(s))
    # Curved white, limbal ring, iris and eyelid share a corneal profile.
    def eye(t,k,d=0):
        a=t*2-1; w=max(.0001,1-a*a)**.79
        x=s*(18.1+10.1*a)
        base=.2-.91*a+.21*s
        z=base+w*(-5.12+11.27*k)
        return V((x,fy(x,z)-.25-w*(2.41+2.54*sin(k*pi))+d*(-1),z))
    patch(sclera,lambda i,j:eye(i if s>0 else 1-i,j),44,16)
    for m,w,h,depth in [(ink,5.81,5.99,.114),(iris,5.21,5.37,.219),(pupil,3.55,3.77,.29)]:
        def disc(i,j):
            a=(i*2-1)*w
            t=.462+s*a/20.2
            top=eye(t,1).z;bot=eye(t,0).z
            height=h*sqrt(max(.0001,1-(a/w)**2))
            center=0.39+.22*s
            z=max(bot,center-height)*(1-j)+min(top,center+height)*j
            return eye(t,(z-bot)/(top-bot),depth)
        patch(m,disc,32,12)
    for a in range(11):
        t=.462+s*(a-5)*.032
        z=0.39+.22*s-sqrt(4.33**2-((a-5)*.6)**2)
        q=(z-eye(t,0).z)/(eye(t,1).z-eye(t,0).z)
        sphere(amber,eye(t,q,.31),(.14,.111,.24),n=7,h=4)
    for t,k,r in [(.462-s*.086,.672,1.29),(.462+s*.116,.294,.316)]:
        sphere(glint,eye(t,k,.49),(r,.64*r,r),n=12,h=8)
    for k,m,r,d in [(0,skin,1.21,.03),(1,skin,1.53,.09),(0,warm,.178,.53),(1,ink,.56,1.19)]:
        tube(m,[(*eye(t,k,d),.051+(r+.13*(t-.4))*sin(pi*t)**.54) for t in steps(28)],n=10,s=1)
    for lower in [False,True]:
        def lid(i,j):
            t=i if (s<0)==lower else 1-i
            p=eye(t,0 if lower else 1)
            z=p.z+(-4.7 if lower else 4.85)*j
            return (p.x,fy(p.x,z)-.03-((fy(p.x,p.z)-p.y)+.08)*(1-j)**1.8,z)
        patch(skin,lid,30,9)
    for mat,p in [
        (crease,[(6,1,.07),(10,6,.49),(16,9,.57),(23,8,.53),(28,3,.22),(31,-1,.1)]),
        (warm,[(7,-4,.05),(12,-7,.45),(19,-8,.42),(24,-7,.36),(29,-2,.05)]),
        (warm,[(10,-7,.03),(15,-11,.43),(23,-12,.59),(30,-6,.03)]),
        (high,[(10,-6,.1),(15,-9,.74),(22,-9,.77),(28,-5,.1)]),
        (warm,[(12,-12,.06),(17,-15,.36),(26,-18,.05)]),
        (warm,[(27,-4,.1),(31,-6,.51),(34,-11,.51),(38,-14,.03)]),
        (crease,[(27,-1,.4),(32,-2,.56),(37,-1,.03)]),
        (warm,[(28,0,.1),(31,1,.4),(34,5,.03)])]:
        trace(mat,[(s*x,z,r) for x,z,r in p],.13)
    end()
    begin('05 • Raised brows '+str(s))
    arch=[(6,13,.17),(10,15,2.74),(17,17.6,3.71),(24,16.7,2.94),(30,12,1.94),(33,8,.1)]
    trace(brow,[(s*x,z-s*.63,r) for x,z,r in arch],1.1,12,.64)
    for j in range(5):
        trace([hair,brow,dark,lock,dark][j],[(s*x,z-s*.63+(j-2)*r*.41+R(-.71,.71),.07+.21*r) for x,z,r in arch],2.32+.93*sin(j*.82),6)
    for j in range(7):
        x=6+j*1.31;z=11.8+j*.41-.6*s
        trace(dark if j%2 else hair,[(s*x,z,.04),(s*(x+.83),z+3.22,.38),(s*(x+4.1),z+5.63,.06)],2.59,6)
    end()

begin('06 • Lips and dark oral recess')
def lipline(u):
    return (2*u-1)*18,-45+3*(2*u-1)**2,.01+7.3*sin(pi*u)**.65
def inside(i,j):
    x,z,r=lipline(i)
    z+=r*(2*j-1)
    return (x,fy(x,z)-.38,z)
patch(gum,inside,42,12)
for j in [0,1]:
    tube(lip if j else lip2,[(*inside(t,j),.15+(1.72 if j else 2.12)*sin(pi*t)**.48) for t in steps(42)],n=12,s=1)
end()
begin('07 • Extended tongue with median sulcus')
# Curved sections go from the mouth toward camera then down across the lower lip.
path=curve([(-38,-46,6,2),(-47,-47.6,11,3.4),(-55,-48.4,13,4.4),(-61,-51,14.1,5.9),(-65,-59,13.1,6.54),(-67,-69,11.5,5.81),(-68,-75,8.41,4.26),(-68,-77.9,4.4,2.57),(-68,-78.65,.81,.61)],4)
tongue=[]
for i,(y,z,w,d) in enumerate(path):
    t=i/(len(path)-1)
    normal=V((0,path[min(i+1,len(path)-1)][1]-path[max(0,i-1)][1],path[max(0,i-1)][0]-path[min(i+1,len(path)-1)][0])).normalized()
    def flesh(a):
        return V((sin(a)*w-.83*sin(4*t),y,z))+normal*(d*cos(a)-1.12*max(0,cos(a))**2*gauss(sin(a)*5)*sin(pi*t))
    tongue.append([flesh(a) for a in circle(48)])
grid(tongue,rose,True,True)
tube(tint,[(*p[0],.05+.22*sin(pi*i/21)) for i,p in enumerate(tongue[5:27])],n=7,s=1)
end()
def tress(points,m=lock,depth=.67,axis=Y,detail=3,stepsN=4):
    p=curve(points,stepsN);rows=[];path=[];v=axis.copy()
    for i,c in enumerate(p):
        z=(V(p[min(len(p)-1,i+1)][:3])-V(p[max(i-1,0)][:3])).normalized()
        if abs(z.dot(v))>.992:v=-X
        v=(v-z*v.dot(z)).normalized();w=z.cross(v)
        t=i/(len(p)-1)
        radius=max(.096,c[3])
        def at(a):
            f=radius*(1+.043*cos(7*a+2*t)+.051*cos(5*a-3*t))
            return V(c[:3])+f*(v*cos(a)*depth+w*sin(a))
        rows.append([at(a) for a in circle(16)])
        path.append([at(pi+(j-(detail-1)/2)*.42+.17*sin(5*t)) for j in range(detail)])
    grid(rows,m,True,True)
    for j in range(detail):
        r=R(.22,.41)
        tube(rng.choice([hair,silk,dark,lock,silk]),[(*q[j],.044+r*sin(pi*k/(len(p)-1))**.66) for k,q in enumerate(path)],s=1,n=5)

begin('08 • Divided walrus moustache')
for s in [-1,1]:
    for j in range(10):
        t=j/9
        x=.36+11*t
        v=1.14+t*24
        z=-40.43-5*t*t+1.31*sin(5*t)+R(-1.2,1.2)
        data=[(x*s,fy(x,-30)-.4,-30+1.9*t,2.22),
          ((x+3*t)*s,-57+5*t,-33,4.28),
          ((v*.79+1)*s,-59.4+7*t*t,-36.44,4.54),
          (v*s,-60.33+10*t*t,z+2,2.74),
          ((v+.7)*s,-60.9+11*t*t,z-1,.17)]
        tress(data,hair if j%4==2 else lock,.8,Y,3,3)
end()

group('02  /  Silver mane')
begin('09 • Undercoat')
def scalp(a,t):
    theta=abs((a+pi)%tau-pi)
    b=.83-.96*ease((theta-.41)/.88)-1.19*ease((theta-1.31)/.79)
    p=b+(pi/2-.013-b)*t
    r=1+.025*cos(12*a+6*t)+.026*sin(8*a-3*t)-.14*(1-ease(t*6))
    return V(((60+10*ease((theta-1)/.8))*r*sin(a)*cos(p),11-70*r*cos(a)*cos(p),12+67*r*sin(p)))
grid([[scalp(a,t) for a in circle(132)] for t in steps(38)],hair,True,True)
end()
def wave(p,m,axis,fluff=2):
    tress(p,m,.91,axis,2,4)
    for j in range(fluff):
        phase=R(0,6.28)
        v=X if abs(axis.x)<.54 else Y
        strand=[]
        for i,pt in enumerate(p):
            t=i/(len(p)-1); a=phase+2.7*t
            q=V(pt[:3])+((v*cos(a)+Z*sin(a))*.77-axis*.93)*(pt[3]*1.27+7.86*t)
            strand.append((*q,.085+R(.18,.44)*sin(pi*t)**.48))
        tube(rng.choice([hair,lock,silk]),strand,n=5,s=4)
def vary(p,s):
    return [(s*x+R(-1.2,1.2),y+R(-1.4,1.4),z+R(-1.86,1.86),r*R(.91,1.08)) for x,y,z,r in p]
for s in [-1,1]:
    begin('10 • Nape cascades '+str(s))
    for j in range(11):
        a=.12+j*.148
        p=[]
        for i,(w,d,z,r) in enumerate([(19,14,64,6),(36,36,60,13),(57,59,41,14),(64,65,19,13),(72,69,-6,15),(73,64,-29,14),(63,60,-44,10),(63,58,-52,.19)]):
            t=a+sin(j*2+i*2)*.088
            p.append((sin(t)*w,15+d*cos(t),z+13*sin(t)**3,r))
        wave(vary(p,s),rng.choice([hair,lock,lock]),V((-s*sin(a),-cos(a),0)),1)
    end()
    begin('11 • Wind at the temples '+str(s))
    for j in range(9):
        t=j/8
        p=[(38,-25+t*37,27+28*t,5),(46,-27+41*t,11+35*t,10),
           (53,-22+47*t,1+38*t,12),(64,-22+51*t,-4+32*t,12),
           (75,-9+55*t,-15+31*t,11),(71+10*t,-6+57*t,-29+38*t,8),
           (77+14*t,-2+56*t,-41+40*t,3.4),(84+12*t,4+52*t,-38+42*t,.1)]
        wave(vary(p,s),[hair,lock,lock][j%3],Y,3)
    for j in range(6):
        t=j/5
        p=[(30,-34+27*t,42+13*t,4),(39,-34+27*t,37+13*t,8.3),(42,-31+21*t,27+14*t,10),
           (50,-34+18*t,17+20*t,10),(64,-27+24*t,13+27*t,8.1),(79,-14+28*t,8+34*t,4.5),(87,-9+27*t,9+37*t,.15)]
        wave(vary(p,s),[hair,lock,lock][j%3],Y,3)
    end()
    begin('12 • Swept crown '+str(s))
    for j in range(9):
        t=j/8;x=t*32
        p=[(x,-37+10*t,46-t*5,4),(1.2*x+2,-42+8*t,56-t*11,7.5),
           (1.3*x+7,-36+5*t,69-16*t,10),(1.38*x+11,-20,75-21*t,11),
           (x*1.31+22,3,76-26*t,10),(x*1.28+29,23,70-28*t,9),
           (40+32*t,38,61-24*t,6),(53+30*t,46,57-28*t,.16)]
        wave(vary(p,s),[lock,lock,hair,silk,lock][j%5],Y,3)
    end()
xf=I

if MODE!='head':
    group('03  /  Oxfords')
    enamel=paint('Burnished toe','2a2121',.31,0,.12)
    stitch=paint('Waxed thread','493932',.53)
    def shoe(s):
        return pose((19,24,0),('Z',.698)) if s>0 else pose((-127,-28,0),('Z',-.089))
    for s in [-1,1]:
        xf=shoe(s)
        # Longitudinal shoe last. q increases from heel to tip.
        last=[(-39,.3,16,22),(-37,12,16,42),(-32,20,15,57),(-22,24.6,15,61),(-9,26,14,55),(6,26,13,52),(23,25.6,10,54),(34,26.5,8,51),(49,29.7,7,42),(63,31.2,7,34),(78,30.8,7.4,30),(91,28,8.6,27),(101,21,10,26),(108,11.6,12,22),(110,.25,15,17)]
        def upper(q,a,dr=0):
            _,w,l,h=pick(last,q)
            return V(((w+dr)*pw(sin(a),.75),-q,(h+l)/2+((h-l)/2+dr)*pw(cos(a),.77)))
        begin('29 • Calfskin vamp '+str(s))
        grid([[upper(q,-a) for a in circle(44)] for q in [-39+149*t for t in steps(62)]],black,True,True)
        end()
        begin('30 • Patent toe cap and heel '+str(s))
        def border(a):return 69.5-3*cos(2*a)+2.6*cos(a)
        grid([[upper(border(a)+(110-border(a))*t,-a,1.07) for a in circle(52)] for t in steps(24)],enamel,True,True)
        grid([[upper(-39+(32-10*cos(a))*t,-a,1.03) for a in circle(52)] for t in steps(18)],enamel,True,True)
        stroke(sole,lambda t:upper(border(t*tau),t*tau,1.17),.74,56)
        stroke(enamel,lambda t:upper(-7-10*cos(t*tau),t*tau,1.04),.84,54)
        # Leather facing runs from the vamp up to the rolled topline.
        def throat(a,t):
            q=23.3*cos(a)
            _,w,l,h=pick(last,q)
            xx=21.28*sin(a)
            v=math.asin(pw(xx/w,1/.75))
            top=V((xx,-q,50.6+6.91*max(0,-cos(a))**2+3.1*cos(2*a)))
            return upper(q,v,-.54).lerp(top,t)+V((sin(a),-cos(a),0))*2.66*sin(t*pi)
        for i in range(60):
            a=tau*i/60
            patch(enamel if cos(a)<-.42 else black,lambda u,v:throat(a+u*tau/60,v),1,6)
        stroke(sole,lambda t:V((21.28*sin(t*tau),-23.3*cos(t*tau),50.6+6.91*max(0,-cos(t*tau))**2+3.1*cos(2*t*tau))),1.72,60)
        end()
        def outsole(a,k,z):
            q=35+76*k*pw(cos(a),.79)
            w=32.3+2.22*sin((q-33)*.058)-3.47*gauss((q-8)/24)
            h=7.9*(1-ease((q-6)/41))+5.21*ease((q-76)/35)
            return V(((w*k)*pw(sin(a),.72),-q,z+h))
        begin('31 • Welt and stacked heel '+str(s))
        grid([[outsole(a,k,z) for a in circle(88)] for k,z in [(.01,0),(.93,0),(.986,.35),(1,1.66),(1,6.8),(.984,8.3),(.93,9),(.01,8.9)]],sole,True,True)
        stroke(enamel,lambda t:outsole(tau*t,.994,7.3),1.28,90)
        def heel(z,x,y,w,d,a,t):
            # Monotone near ground so cubic interpolation cannot sink the heel.
            return (x+w*pw(sin(a),.58),y-d*pw(cos(a),.58),.9*t*t if t<1 else z)
        lathe(sole,[(0,0,13,22.4,24),(.9,0,13,24.8,25),(10,0,13,25.7,25.7),(14,0,13,25,25)],48,3,heel)
        end()
        begin('32 • Oxford quarters and laces '+str(s))
        for side in [-1,1]:
            stroke(stitch,lambda t:upper(6+37*t,side*(1.55-.56*t),.67),.59,24)
            stroke(stitch,lambda t:upper(22+38*t,side*(.39+.19*t),.61),.51,23)
            stroke(stitch,lambda t:upper(4+61*t,side*(1.89-.73*t),.46),.43,29)
        for i in range(4):
            q=26+7.63*i
            for side in [-1,1]:
                sphere(sole,upper(q,.41*side,1.05),2.06,n=12,h=7)
            tube(lace,[upper(q+1.22*t,(t-.5)*.84,1.59+1.36*sin(pi*t)) for t in steps(14)],1.42,n=8,s=1)
            if i<3:tube(lace,[upper(q+7.63*t,(t-.5)*.83,1.11+1.19*sin(pi*t)) for t in steps(12)],.98,n=7,s=1)
        for side in [-1,1]:
            tube(lace,[(0,-27,57),(side*8,-26,58),(side*14,-22,56),(side*7,-22,57),(0,-27,57),(side*4,-32,55),(side*8,-44,49)],1.13,n=8)
        end()
    xf=I

if MODE!='head':
    group('04  /  Worsted flannel')
    begin('13 • Waist and slacks')
    lathe(pants,[(329,-9,3,31,36),(345,-9,3,62,51),(378,-9,3,83,53),(410,-8,0,81,53),(436,-7,-3,75,45)],48,4)
    end()
    for s in [-1,1]:
        leg=[(42,18,22,35,41),(67,19,20,35,40),(82,21,20,35,36),(97,21,19,35,36),(118,25,18,36,38),(178,32,12,40,43),(221,35,6,41,46),(264,35,5,42,47),(339,34,4,44,49),(392,34,3,41,44)]
        if s<0:leg=[(z,-128+(z-42)*.286+6*gauss((z-214)/52)+2*sin(z*.023),-26+.088*(z-42)+13*gauss((z-220)/60),w,d) for z,x,y,w,d in leg]
        def trouser(z,a,r=0):
            _,x,y,w,d=pick(leg,z)
            q=z-9*cos(2*a+.86)-4*sin(3*a+.041*z+1.73*s)
            f=1.65*sin(6*a+z*.024+.29*s)+1.36*sin(3*a-z*.016)+.62*sin(9*a+.044*z)
            f+=(4.12*sin(q*.17)+1.97*cos(.32*q))*gauss((z-85)/25)
            f+=3.14*sin(q*.128+2*a)*gauss((z-205)/31)*(.48+.61*max(-cos(a),0))
            f+=1.24*sin(.111*q+3*a)*gauss((z-319)/35)
            f*=.31+.69*ease((z-42)/15)
            f+=1.92*gauss(sin(a)/.12)
            t=a+(.61 if s>0 else -.09)*(1-ease((z-53)/232))
            return V((x+(w+f+r)*sin(t),y-(d+f+r)*cos(t),z+(7+4*cos(a)-3*s*sin(a))*gauss((z-42)/24)))
        begin('14 • Trouser '+str(s))
        grid([[trouser(43+349*t,a) for a in circle(58)] for t in steps(96)],pants,True,True)
        grid([[trouser(z,a,r) for a in circle(58)] for z,r in [(43,-3),(42,0),(43,.94),(51,.59),(52,-1.04)]],pants)
        stroke(cord,lambda t:trouser(46,t*tau,.75),.48,68)
        stroke(cord,lambda t:trouser(44+261*t,s*1.55,-.14),.72,86)
        stroke(pants,lambda t:trouser(44+261*t,s*1.6,-.17),.78,86)
        end()

    group('05  /  Neck and scarf')
    begin('15 • Neck and collar')
    lathe(skin,[(595,19,-52,27,32),(626,21,-57,33,34),(650,22,-62,31,34),(676,23,-68,31,32),(703,23,-73,27,30)],48,4)
    lathe(shirt,[(529,11,-54,24,27),(580,14,-55,44,47),(608,16,-53,49,54),(629,21,-58,43,50),(642,21,-61,36,43),(649,22,-61,33,40)],48,4)
    end()
    begin('16 • Four-in-hand')
    lathe(rib,[(538,12,-88,11,7),(560,14,-98,13,8),(604,18,-109,8,7),(618,20,-109,12,7)],32,3)
    lathe(cloth,[(589,17,-110,5,5),(595,18,-113,9,8),(611,19,-114,13,9),(615,20,-113,10,7)],32,3)
    end()
    for s in [-1,1]:
        begin('17 • Collar point '+str(s))
        def collar(u,v):
            x=19+s*(.4+u*24+v*(13-3*u))
            return x,-119+u*11+v*9-1.3*sin(pi*u),615+29*u-v*(9+16*u)
        patch(shirt,collar)
        shell(2.84)
    # Herringbone. Alternate stepped over-and-under threads and reverse the diagonal.
    import numpy as np
    n=384
    a,c=np.meshgrid(np.arange(n),np.arange(n))
    sign=(a//48)%2
    step=(a//3)*(1-2*sign)+c//3
    check=(step%4<2)*.054+(np.cos((a*(1-2*sign)+c)*tau/12)*.034)
    check+=.022*np.cos((c+24*abs((a%96)/48-1))*tau/48)+.013*sign
    grain=np.random.default_rng(24).normal(1,.27,(n,n))
    rgba=np.ones((n,n,4),np.float32)
    rgba[:,:,:3]=(np.array([.172,.153,.168])+check[:,:,None])*grain[:,:,None]
    image=b.data.images.new('Charcoal herringbone',width=n,height=n,alpha=False)

    image.pixels.foreach_set(np.clip(rgba.ravel(),0,1))
    image.file_format='PNG';image.pack()
    tree=plaid.node_tree
    tex=tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.location=(-560,202)
    tree.links.new(tex.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])

    group('06  /  Double-faced overcoat')
    shape=[(209,-26,5,115,85),(235,-24,5,113,84),(306,-18,3,109,80),(382,-11,1,104,77),(438,-5,-5,98,74),(497,3,-17,96,78),(558,9,-32,103,80),(598,13,-42,112,72),(621,15,-45,108,64),(639,17,-48,87,58),(658,19,-53,48,48),(666,20,-54,39,42)]
    def coat(a,z,r=0):
        _,x,y,w,d=pick(shape,z)
        f=(1.19*sin(a*9+z*.013)+.84*cos(a*5-z*.009)+.57*sin(a*16+z*.012))
        f+=2.16*sin(z*.122+3*a)*gauss((z-440)/40)*sin(a)**2
        return V((x+(w+f+r)*sin(a),y-(d+f+r)*cos(a),z+3.5*cos(a+.5)*gauss((z-209)/42)))
    def cut(z,s):
        return -.068*s+.15*(1-ease((z-209)/148))+ .29*ease((z-511)/125)+.62*ease((z-626)/40)
    def rear(z,s):
        return pi+.034*s-.06*(1-ease((z-209)/166))
    def front(dx,z,r=0):
        _,x,y,w,d=pick(shape,z)
        return coat(math.asin(max(-.99,min(.99,dx/w))),z,r)
    begin('18 • Chest facing')
    lathe(cocoa,[(425,-6,-12,62,52),(507,5,-24,88,67),(548,11,-34,86,70),(606,12,-47,98,60),(632,16,-48,89,52),(650,18,-54,56,44)],52,4)
    end()
    for s in (-1,1):
        def panel(i,j):
            z=209+457*j
            a=cut(z,s)+(rear(z,s)-cut(z,s))*i
            r=(2.89*s*gauss(a/.21)-2.77*s*gauss((a-pi)/.2))
            return coat(s*a,z,r)
        begin('19 • Vented overcoat '+str(s))
        checkpatch(panel,53,85,lambda i,j:((i*4.28+.17)*s,j*6.91),4.78)
        begin('20 • Edge roll '+str(s))
        stroke(welt,lambda t:panel(0,t),1.94,90)
        stroke(welt,lambda t:panel(t,0),1.86,66)
        stroke(welt,lambda t:panel(1,t),1.92,80)
        end()
        begin('21 • Flap pocket '+str(s))
        def pocket(i,j):
            return coat(s*(.593+i*.77),382+28*j+6*i,3.25+3.98*(1-j))
        checkpatch(pocket,28,8,lambda i,j:(1.22*i,j*.42),4.3)
        begin('22 • Pocket lip '+str(s))
        stroke(welt,lambda t:pocket(t,1),2.13,34)
        end()
        # Grey scarf, one end crossing the other.
        def scarf(i,j,dr=0):
            z=515+140*j
            x=s*(1+29*j+32*(i-.5)*(.31+.69*ease(j/.44)))+(-5 if s>0 else 7)*(1-j)
            r=(.41+5.4*sin(pi*i)**.7+1.88*s+2.08*sin(3*pi*i+2*j)+dr-10*ease((i-.56)/.44))
            return front(x,z,r+5.4*ease((z-514)/86)-12*(1-ease((z-516)/26))+3.1*ease((z-610)/26)-22*ease((z-634)/21))
        begin('23 • Cashmere scarf '+str(s))
        patch(cloth,scarf,22,42)
        shell(5.22)
        begin('24 • Ribbed edge '+str(s))
        for i in range(15):
            stroke([edge,cloth,rib,cloth,cloth][i%5],lambda t:scarf((i+.48)/15,t,2.6),.54,39)
        end()
        def notch(i,j):
            x0=-4.2+31*j
            x1=8+64*j+13*sin(pi*j)
            dx=(x0*(1-i)+x1*i)
            return front(s*dx,511+106*j-19*i*j+4*i,4.66+3.16*sin(pi*i)+3*s*(1-j)**2+7.5*ease(j/.42)-4.22*ease((i-.58)/.42))
        begin('25 • Lapel '+str(s))
        checkpatch(notch,18,34,lambda i,j:(.56*i+1.02*j,1.78*j-.24*i),6.1)
        begin('26 • Lapel gorge '+str(s))
        stroke(welt,lambda t:notch(1,t),2.21,38)
        end()
        def fall(i,j):
            z=602+44*j+12*(1-i)
            return front(s*((26+1*j)*(1-i)+(62-20*j+5*sin(j*pi))*i),z,7.9+5.1*sin(pi*i)-3*i)
        begin('27 • Top collar '+str(s))
        checkpatch(fall,14,21,lambda i,j:(.56*i,j),7.74)
    begin('28 • Nape collar')
    checkpatch(lambda i,j:coat(1.24+(tau-2.48)*i,646+16*j+4*cos(tau*i),2+2*cos(pi*j)),52,16,lambda i,j:(i*3.63,j*.71),6.4)
    def button(p,N,r):
        a=surfrot(N)
        tube(horn,[p-a@Z*(r*.86),p],.47*r,n=14,s=1)
        sphere(horn,p,(r,r,r*.407),a,n=24,h=10)
        tube(cocoa,[p+a@V((r*.81*cos(t),r*.81*sin(t),r*.285)) for t in circle(26)+[tau]],r*.113,n=7,s=1)
        for i in [-1,1]:sphere(welt,p+a@V((i*.26*r,0,r*.392)),r*.119,n=9,h=5)
        tube(rib,[p+a@V((i*.26*r,0,r*.421)) for i in [-1,1]],r*.07,s=1,n=6)
    begin('33 • Three buttons')
    for z in [389,445,501]:
        button(front(6,z,6.32),(.05,-1,.04),7.35)
        stroke(welt,lambda t:front(11+10*t,z,5.36),1.41,6)
    end()

if MODE!='head':
    from mathutils.bvhtree import BVHTree
    def surface(o):
        return BVHTree.FromPolygons([v.co/U for v in o.data.vertices],[f.vertices[:] for f in o.data.loop_triangles],all_triangles=True)
    def sectionFrame(path,i,base=X):
        d=(V(path[min(len(path)-1,i+1)][:3])-V(path[max(i-1,0)][:3])).normalized()
        u=(base-d*base.dot(d)).normalized()
        return d,u,d.cross(u)
    group('07  /  Sleeves and hands')
    for s in [-1,1]:
        path=([(86,-41,627,16),(101,-42,612,33),(110,-42,570,34),(117,-33,518,32),(125,-25,474,33),(132,-26,448,31),(135,-32,429,30),(137,-40,400,28),(138,-47,374,27),(139,-50,362,27)] if s>0 else
              [(-61,-37,616,16),(-85,-40,598,32),(-99,-41,565,35),(-114,-38,509,34),(-132,-31,462,35),(-140,-34,438,33),(-144,-39,414,31),(-146,-46,383,29),(-148,-51,358,29),(-149,-54,343,29)])
        path=curve(path,7)
        axis=X
        basis=[];arc=[0]
        for i,c in enumerate(path):
            if i:arc.append(arc[-1]+(V(c[:3])-V(path[i-1][:3])).length)
            d,axis,cross=sectionFrame(path,i,axis)
            basis.append((axis,cross))
        def sleeve(t,h):
            i=round(h*(len(path)-1))
            c=path[i]
            a=tau*t+(-pi*.5)
            l,r=basis[i]
            q=h+.018*sin(3*a+s)+.023*cos(a*2)
            f=1.21*sin(7*a+4*h)+.62*cos(5*a+8*h)
            f+=(3.32*sin(59*q)+1.42*cos(93*q))*gauss((h-.52)/.143)
            f+=1.39*cos(73*q)*gauss((h-.77)/.15)
            return V(c[:3])+(l*cos(a)+r*sin(a))*(c[3]+f*ease((1-h)/.18))
        begin('34 • Sleeve '+str(s))
        sl=checkpatch(sleeve,48,len(path)-1,lambda i,j:(3.12*i+.32,arc[round(j*(len(arc)-1))]/66+.76),4.42)
        mod=sl.modifiers.new('Ease','SMOOTH');mod.iterations=3;sl.modifiers.move(2,0)
        wrist=V(path[-1][:3])
        begin('35 • Sleeve buttons and recessed cuff '+str(s))
        stroke(welt,lambda t:sleeve(t,1),1.46,48)
        for i in range(3):
            k=len(path)-6-4*i
            pt=sleeve(.152 if s>0 else .848,k/(len(path)-1));n=(pt-V(path[k][:3])).normalized()
            button(pt+3*n,n,4.44)
        grid([[wrist+d*t+(axis*cos(a)+cross*sin(a))*r for a in circle(44)] for t,r in [(-8,27),(-1.4,26.1),(-.96,23.9),(-2.68,18.1),(-6.2,12),(-13,10)]],welt)
        end()

        begin('36 • Relaxed hand '+str(s))
        # Fingers curl obliquely toward the thigh, thumb bent forward.
        L=V((-s*.74,-.67,0)).normalized()
        N=V((s*.67,-.74,0)).normalized()
        def at(x,y,z):return wrist+L*x+N*y-Z*z
        def digit(p):return [(*at(x,y,z),r) for x,y,z,r in p]
        grid([[at(s*w*sin(a)+x,d*cos(a)+y,z) for a in circle(34)] for z,x,y,w,d in curve([(-19,0,4,13,13),(-6,0,2,15,13),(4,0,0,16,13),(15,0,1,19,14),(28,0,2,20,12),(37,.6,2,18,9),(42,1,1,14,4)],4)],skin,True,True)
        tips=[]
        for j in range(4):
            length=[68,73,70,61][j]-(4 if s>0 else 0)
            x=15.5-10.49*j
            z=35-1.28*j
            r=5.47-.35*j
            curl=8+j*1.34+(1 if s>0 else 0)
            p=[(x*.89,2,z-8,r*1.23),(x,3.8,z,r*1.12),(x,3.4,z+6,r*.89),(x+.36,2.38,.57*z+.43*length,r*1.02),(x+.32,-.3*curl,length-7,r*.86),(x+.4,1.2-curl,length-2,r*.81),(x+.36,-curl,length,r*.73),(x+.33,-curl-2.2,length+1,r*.33)]
            tube(skin,digit(p),n=12)
            tips.append((at(x+.36,4.2-curl,length-4),(N*.83-Z*.55).normalized()))
        tube(skin,digit([(10,-2,9,9),(16,-5,18,8.3),(22,-8,26,7.1),(24,-12,35,6.33),(24,-14,43,5.77),(23,-15,47,4.89),(22,-15,50,2.3)]),n=14,s=4)
        tips.append((at(24,-14,43),(L*.81+N*.55-Z*.23).normalized()))
        fused=meld(1.13,5)
        hand=surface(fused)
        begin('37 • Fingernails '+str(s))
        for j,(p,n) in enumerate(tips):
            hit,v,_,_=hand.ray_cast(p+n*12,-n)
            if hit is None:raise ValueError((j,s,p))
            w=2.73-j*.18 if j<4 else 3.33
            sphere(nail,hit-v*.37,(w,w*1.27,.67),surfrot(v),n=15,h=7)
        end()



# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=10 if final else 3;sc.cycles.adaptive_min_samples=3;sc.cycles.adaptive_threshold=.088
sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.transparent_max_bounces=9;sc.cycles.diffuse_bounces=1
sc.render.resolution_percentage=100;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.72,.65,.68,1);nw[1].default_value=.23
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'Einstein.glb'),export_format='GLB',export_apply=True,export_yup=True,export_texcoords=True,export_cameras=False,export_lights=False,export_animations=False)
for m,g in fabrics:
    tree=m.node_tree; nodes=tree.nodes; link=tree.links.new
    p=nodes['Principled BSDF'].inputs
    v=nodes.new('ShaderNodeTexCoord').outputs['Object']
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=151 if m!=skin else 240
    noise.inputs['Detail'].default_value=3.5;link(v,noise.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB');link(noise.outputs['Fac'],mix.inputs[0])
    for k,mul in [(1,1-.44*g),(2,1+.56*g)]:mix.inputs[k].default_value=tuple(c*mul for c in m.diffuse_color[:3])+(1,)
    link(mix.outputs[0],p['Base Color'])
    grain=nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=580;grain.inputs['Detail'].default_value=2;link(v,grain.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.29*g;bump.inputs['Distance'].default_value=.00055
    link(grain.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],p['Normal'])
    v.node.location=(-1060,70)
    noise.location=(-810,330);grain.location=(-810,-240)
    bump.location=(-534,-238);mix.location=(-534,330)
studio=b.data.collections.new('90    /    Photography • excluded from GLB');sc.collection.children.link(studio)
def add(label,data,loc):
    o=b.data.objects.new(label,data);studio.objects.link(o);o.location=loc;return o
def aim(o,target):
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,loc,pow,size,c):
    data=b.data.lights.new(name,'AREA');o=add(name,data,loc)
    data.energy=pow;data.shape='DISK';data.size=size;data.color=c
    aim(o,(0,0,1.06))
lamp('Key',(2.35,-2.73,4.09),252,1.96,(1,.9,.81))
lamp('Fill',(-2,-3,1.8),53,2.34,(.82,.88,1))
lamp('Silk',(-1.63,.66,2.42),304,.94,(1,.64,.36))
lamp('Crown',(1.8,2.3,3.6),202,2.14,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-125,-125,0),(125,-125,0),(125,125,0),(-125,125,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','9f7275',.87))
ground=floor.materials[0].node_tree
gp=ground.nodes['Principled BSDF'].inputs
gp['Emission Color'].default_value=(.422,.239,.237,1)
ground.links.new(ground.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],gp['Emission Strength'])
# Local contact shading keeps the loaded heel and forefoot readable on the sweep.
ao=ground.nodes.new('ShaderNodeAmbientOcclusion');ao.inputs['Distance'].default_value=.14;ao.samples=4
ao.location=(-770,180)
shade=ground.nodes.new('ShaderNodeMath');shade.operation='MULTIPLY'
shade.location=(-520,50)
ground.links.new(ao.outputs['AO'],shade.inputs[0])
ground.links.new(ground.nodes.get('Light Path').outputs['Is Camera Ray'],shade.inputs[1])
ground.links.new(shade.outputs[0],gp['Emission Strength'])
add('Seamless',floor,(0,0,-.00001))
cam=add('Portrait',b.data.cameras.new('Lens'),(0,0,0));sc.camera=cam;cam.data.clip_end=180;cam.data.type='ORTHO'
def view(name,deg,high,center,scale,w,h,save=False):
    a=math.radians(deg);tar=V(center)*U
    cam.location=tar+V((8*sin(a),-8*cos(a),high));aim(cam,tar)
    cam.data.ortho_scale=scale*U
    sc.render.resolution_x=w;sc.render.resolution_y=h
    for o in studio.objects:
        if o.type=='LIGHT':
            if 'origin' not in o:o['origin']=tuple(o.location)
            o.location=rot('Z',a)@V(o['origin']);aim(o,(0,0,1.06))
    sc.render.image_settings.color_mode="RGB"
    sc.render.filepath=str(D/(name+'.png'))
    if save:
        for screen in b.data.screens:
            for ar in screen.areas:
                if ar.type=='VIEW_3D':
                    ar.spaces.active.region_3d.view_perspective='CAMERA'
                    ar.spaces.active.overlay.show_overlays=False
                    ar.spaces.active.shading.color_type='MATERIAL'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Einstein.blend'),compress=True)
    if MODE=='model':return
    b.ops.render.render(write_still=True)

if MODE=='collar':
    view('.runs/collar',-5,.31,(18,-105,583),162,544,580)
elif MODE=='inspect':
    view('.runs/focus',-6,.32,(19,-97,665),331,651,724)
    view('.runs/left',-73,.51,(0,-72,636),410,530,543)
elif MODE=='head':
    view('.runs/face',-6,.32,(24,-85,719),235,558,556)
    view('.runs/profile',90,.27,(0,-86,720),222,492,502)
elif MODE=='draft':
    view('.runs/main',0,.34,(-8,-34,411),891,534,876)
    view('.runs/side',90,.31,(0,-40,411),891,434,783)
    view('.runs/back',180,.31,(-7,-40,411),891,434,783)
elif MODE=='fit':
    view('.runs/hand',-60,1.16,(-127,-34,338),168,418,503)
    view('.runs/hand2',64,.34,(128,-50,338),167,411,503)
    view('.runs/lapel',-10,.39,(19,-75,569),302,541,566)
elif final:
    view('Einstein_Studio',-6,.32,(-10,-34,411),891,992,1696,True)
    if MODE=='model':sys.exit(0)
    # A sheet of three stills, all using the same sculpt and projection scale.
    import numpy as np
    from tempfile import TemporaryDirectory
    sc.cycles.samples=6
    w,h=516,1000
    panels=np.empty((h,w*3,4),np.float32)
    with TemporaryDirectory(dir=D/'.runs') as scratch:
        for i,(a,x,y) in enumerate([(0,-8,-32),(90,0,-38),(180,-8,-32)]):
            key=Path(scratch)/str(i)
            view(str(key),a,.32,(x,y,411),892,w,h)
            im=b.data.images.load(str(key)+'.png',check_existing=False)
            pixels=np.empty(w*h*4,dtype=np.float32)
            im.pixels.foreach_get(pixels)
            panels[:,w*i:w*(i+1)]=pixels.reshape((h,w,4))
            b.data.images.remove(im)
    out=b.data.images.new('Front, side and back',width=w*3,height=h,float_buffer=False)
    out.pixels.foreach_set(panels.ravel())
    out.file_format='PNG'
    out.filepath_raw=str(D/'Einstein_Views.png')
    out.save()
    sc.cycles.samples=10
    view('Einstein_Detail',-5,.31,(20,-95,669),336,1176,1300)

