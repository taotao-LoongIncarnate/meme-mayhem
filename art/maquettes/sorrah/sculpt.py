"""数学女士 · static portrait. Renata Sorrah, Blender 4.5 LTS, background process only.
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
skin=paint('Apricot','df9c75',.51,0,.13)
warm=paint('Coral','be795b',.5)
crease=paint('Dimple','aa5e46',.55)
ear=paint('Ear','ca7659',.55)
nail=paint('Shell','efb49c',.4)
lip=paint('Upper lip','9c3f3a',.45)
lip2=paint('Lower lip','cb6158',.45)
line=paint('Lip line','632d25',.61)
ink=paint('Eyelash','361f19',.61)
brow=paint('Brows','643820',.59)
pupil=paint('Pupil','1c1112',.51)
iris=paint('Hazel iris','66412b',.54)
amber=paint('Iris flecks','ac7240',.43)
sclera=paint('Sclera','ffede1',.47)
glint=paint('White','ffffff',.26)
hair=paint('Cinnamon','774022',.48)
lock=paint('Honey gold','ad7038',.48)
silk=paint('Champagne highlight','d79d5b',.46)
dark=paint('Toffee lowlight','90542d',.51)
wheat=paint('Golden strand','cb8e4e',.47)
high=paint('Warm highlight','edb58d',.57)
teeth=paint('Ivory','efc8ab',.47)
gum=paint('Mouth','421c1d',.68)
cloth=paint('Cream knit','efdbc4',.68,0,.43)
rib=paint('Bound edge','f6e3cf',.64,0,.36)
hem=paint('Biscuit','c79e84',.7)
pants=paint('Cacao wool','47302a',.64,0,.48)
welt=paint('Piping','2d1d1a',.62)
pleat=paint('Twill','543830',.67)
leather=paint('Chestnut hide','9c5527',.51,0,.23)
tan=paint('Belt edge','60351d',.49)
black=paint('Coffee patent','42271d',.33,0,.13)
sole=paint('Outsole','21171a',.56)
lace=paint('Waxed stitching','6d4535',.55)
gold=paint('Gold','deb05a',.26,.81)
brass=paint('Satin brass','c8a769',.46,.83)
warmgold=paint('Bright brass','ffd27d',.26,.78)
felt=paint('Clamp pads','312933',.59)
diagram=paint('Petrol enamel','123b3e',.39,.27)
def tint(name,h,alpha):
    m=paint(name,h,.26)
    m.diffuse_color[3]=alpha
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=alpha
    m.surface_render_method='DITHERED'
    return m
pane=tint('Clear acrylic','9acace',.058)
bevel=tint('Polished bevel','95d3cf',.49)
stripe=tint('Glancing reflection','f6fff8',.78)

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


def boxpatch(m,loc,w,d,h,r,corner=.4):
    x,y,z=loc
    sections=[(-1,.04),(-1,1-r),(-.94,1-r*.39),(-.73,1-r*.06),(-.4,1),(.37,1),(.74,1-r*.07),(.95,1-r*.41),(1,1-r),(1,.04)]
    grid([[(x+w*k*pw(sin(a),corner),y-d*k*pw(cos(a),corner),z+h*t) for a in circle(60)] for t,k in sections],m,True,True)
def surfrot(v):return Z.rotation_difference(V(v).normalized()).to_matrix()

group('01  /  Portrait')
head=pose((-23,-11,733),('Y',-.255),('Z',.19),('X',-.038))
xf=head
begin('01 • Forehead, glabella, cheekbones and jaw')
skull=[(-64,2,-25,3),(-62,12,-23,15),(-58,19,-20,23),(-51,26,-15,30),(-41,32,-9,36),(-32,34,-6,40),(-23,36,-3,43),(-12,40,0,47),(0,40,.5,46),(14,40,1,48),(33,39,4,46),(45,36,5,43),(55,28,6,36),(61,18,5,23),(64,3,4,4)]
def relief(x,z):
    a=abs(x)
    def f(c,h,w,d):return exp(-((a-c)/w)**2-((z-h)/d)**2)
    def side(c,h,w,d):return exp(-((x-c)/w)**2-((z-h)/d)**2)
    fold=15-.32*(z+31)-.009*(z+31)**2
    return (5.01*f(22,-11,13,11)-4.66*f(17,1,11,6.72)+4.48*f(14,10,13,5.31)
      +8.09*f(0,-7,5.37,17)+10.49*f(0,-19,6.66,6.42)+6.96*f(6.17,-20,3.75,4.3)
      -1.79*f(0,-24.73,8.29,1.61)+1.13*f(2,-27.11,1.4,3.5)
      +3.91*f(5,-32,13,9)-1.44*f(0,-36,12,3)-1.65*f(0,-43,11,3)+5.21*f(0,-54,14,7.75)
      -1.38*f(fold,-32,2.22,10.34)+2.24*f(fold+4,-33,4,10)
      +1.14*f(17,-7.74,10,2.18)-.77*f(17,-10,10,2.19)+1.53*f(24,-41,7,9)
      -1.92*f(29,-27,8,8)-1.88*f(3+.18*(z-13),13,1.25,7)+2.18*f(6,14,2.36,6)
      +2.06*side(17,14,10,5)+1.13*side(-13,-35,4,6)
      -sum(.38*f(11,22+5*i-.0023*x*x+.48*sin(x*.24+i),19,1.21) for i in range(2)))
def fy(x,z):
    _,w,cy,d=pick(skull,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
rows=[]
for t in steps(155):
    z=-64+128*t
    _,w,cy,d=pick(skull,z)
    rows.append([(w*sin(a),cy-d*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z) for a in circle(192)])
grid(rows,skin,True,True)
end()
def trace(m,data,offset=.19,n=8,flat=.72,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(data,s)],n=n,s=1,axis=Y,flat=flat)
begin('02 • Helix, concha and earring studs')
for s in [-1,1]:
    xf=head@pose((-1*s,-1,-8),('Z',s*.1))
    sphere(skin,(s*40.9,-.74,-10),(6.48,6.62,14.16),rot('Y',s*.212),26,16)
    sphere(ear,(s*42.8,-5.7,-9),(4.36,2.1,9.47),rot('Y',s*.2))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(38,-6,-6,1.16),(41,-6,1.6,1.98),(46,-4,3,1.8),(48,-4,-1,1.7),(47,-4,-11,1.66),(44,-5,-19,2.1),(41,-5,-22,2.68),(38,-6,-19,1.65)]],n=10)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(40.2,-7.3,-16,1.58),(44,-7.6,-11,1.39),(43.5,-7,-5,1.12),(46,-7,-2,.14)]])
    sphere(skin,(s*39.8,-7,-11),(2.84,1.83,3.61))
    sphere(gold,(s*40.61,-7.72,-21.83),3.35)
    sphere(warmgold,(s*40.61,-8.8,-21.83),2.68)
end()

xf=head
begin('03 • Asymmetric brow furrows and nasolabial folds')
for i in range(2):
    trace(warm,[(x,22+5*i-.0023*x*x+.48*sin(x*.24+i),.02+.206*gauss(x/22)) for x in range(-27,28,2)],.05,s=1)
for s in [-1,1]:
    for m,path in [
        (crease,[(1,6,.04),(2.46,10,.42),(3,14,.49),(4,18,.26),(5,22,.04)]),
        (warm,[(5,9,.03),(6.81,14,.33),(8.63,19,.04)]),
        (high,[(4,9,.06),(5.25,14,.53),(6,18,.1)]),
        (warm,[(11,-22,.03),(13,-26,.38),(16,-31,.44),(18,-38,.34),(18,-45,.06)]),
        (high,[(13,-24,.12),(16,-28,.37),(19,-36,.28),(20,-39,.04)]),
        (warm,[(20,-33,.07),(21,-41,.22),(20,-47,.04)]),
        (line,[(2.71,-23.46,.06),(4.21,-22.77,.96),(6.14,-22.44,.99),(8,-22.97,.09)]),
        (warm,[(8,-17,.06),(10,-20,.38),(9.1,-22.75,.36),(7.21,-23.57,.03)])]:
        trace(m,[(s*x,z+s*.42,r) for x,z,r in path],.114)
end()

for s in [-1,1]:
    begin('04 • Eyes and lids '+str(s))
    # Curved white, limbal ring, iris and eyelid share a corneal profile.
    def eye(t,k,d=0):
        a=t*2-1; w=max(.0001,1-a*a)**.79
        x=s*(16.83+10.31*a)
        base=.07+.58*a+.39*s
        z=base+w*(-3.9+9.16*k)
        return V((x,fy(x,z)-.25-w*(1.84+2.01*sin(k*pi))+d*(-1),z))
    patch(sclera,lambda i,j:eye(i if s>0 else 1-i,j),44,16)
    for m,w,h,depth in [(ink,4.88,5.13,.114),(iris,4.33,4.62,.219),(pupil,3.04,3.31,.29)]:
        def disc(i,j):
            a=(i*2-1)*w
            t=(.491+s*.156)+s*a/20.62
            top=eye(t,1).z;bot=eye(t,0).z
            height=h*sqrt(max(.0001,1-(a/w)**2))
            center=1.05+.32*s
            z=max(bot,center-height)*(1-j)+min(top,center+height)*j
            return eye(t,(z-bot)/(top-bot),depth)
        patch(m,disc,32,12)
    for a in range(11):
        t=(.491+s*.156)+s*(a-5)*.032
        z=1.05+.32*s-sqrt(3.79**2-((a-5)*.6)**2)
        q=(z-eye(t,0).z)/(eye(t,1).z-eye(t,0).z)
        if .09<q<.9:sphere(amber,eye(t,q,.31),(.14,.111,.24),n=7,h=4)
    for t,k,r in [((.491+s*.156)-s*.086,.709,.91),((.491+s*.156)+s*.116,.294,.316)]:
        sphere(glint,eye(t,k,.49),(r,.64*r,r),n=12,h=8)
    for k,m,r,d in [(0,skin,.76,.03),(1,skin,1.07,.09),(0,warm,.178,.53),(1,ink,.79,.94)]:
        tube(m,[(*eye(t,k,d),.051+(r+.13*(t-.4))*sin(pi*t)**.54) for t in steps(28)],n=10,s=1)
    for lower in [False,True]:
        def lid(i,j):
            t=i if (s<0)==lower else 1-i
            p=eye(t,0 if lower else 1)
            z=p.z+(-4.7 if lower else 4.85)*j
            return (p.x,fy(p.x,z)-.03-((fy(p.x,p.z)-p.y)+.08)*(1-j)**1.8,z)
        patch(skin,lid,30,9)
    for mat,p in [
        (crease,[(6,0,.07),(10,4,.38),(16,6.53,.48),(22,6.38,.36),(27,3,.1)]),
        (warm,[(8,-4,.05),(13,-6,.34),(19,-6,.28),(24,-5,.21),(28,-2,.05)]),
        (warm,[(10,-7,.03),(16,-9,.28),(23,-9,.26),(28,-6,.03)]),
        (high,[(12,-5,.08),(16,-7,.44),(22,-6,.53),(26,-4,.1)]),
        (warm,[(25,-3,.1),(29,-4,.33),(33,-7,.22),(35,-10,.03)]),
        (warm,[(26,0,.29),(31,-1,.3),(35,1,.03)])]:
        trace(mat,[(s*x,z+.39*s,r) for x,z,r in p],.114)
    for j in range(5):
        p=eye(.737+.048*j,1,1.26)
        tube(ink,[(*p,.44),(*(p+V((s*1.05,-.63,.54))),.34),(*(p+V((s*(2.13+j*.12),-.74,1.4))),.04)],n=6)
    end()
    begin('05 • Raised outer arch '+str(s))
    arch=[(5.7,8.15,.23),(8,8.79,2.19),(14,10.86,2.02),(21,12.81,1.83),(25,12.22,1.42),(30,8.74,.08)]
    def adjust(x,z):return z+(1.31*s+.58)*gauss((x-20)/8)-s*.39
    trace(brow,[(s*x,adjust(x,z),r) for x,z,r in arch],.63,10,.53)
    for j in range(4):
        trace([dark,brow,brow,hair][j],[(s*x,adjust(x,z)+(j-1.5)*r*.37+R(-.23,.23),.053+.17*r) for x,z,r in arch],.92+.61*sin(j*.82),6)
    for j in range(7):
        x=6+j*.78;z=6.91+j*.25
        trace(brow,[(s*x,z,.04),(s*(x+.64),z+1.31,.31),(s*(x+2.1),z+2.93,.06)],1.27,6)
    end()

begin('06 • Parted lips')
def lips(u):
    t=2*u-1
    return t*14.54+.36,-35.36-1.31*t*t+.46*t-.46*sin(3.31*t),.015+1.61*sin(pi*u)**.81
def inside(i,j):
    x,z,r=lips(i)
    z+=r*(2*j-1)
    return x,fy(x,z)-.32,z
patch(gum,inside,45,13)
for j,m in [(1,lip),(0,lip2)]:
    def rim(i,k):
        t=i if j else 1-i
        x,y,z=inside(t,j)
        d=.018+.982*sin(pi*t)**.68
        z+=k*d*(2.52+.86*gauss((abs(x)-3)/2.2) if j else -3.26)
        return x,fy(x,z)-.23-d*((1-k)*1.63+sin(k*pi)*1.41),z
    patch(m,rim,40,9)
    tube(m,[(*rim(t,0),.04+.63*sin(t*pi)) for t in steps(42)],s=1,n=7)
trace(teeth,[(-6,-34.55,.04),(-3,-34.51,.56),(0,-34.38,.68),(3,-34.65,.55),(6,-34.77,.04)],.76)
trace(warm,[(-10,-43.76,.05),(-4,-44,.41),(2,-44.5,.32),(11,-43,.04)],.13)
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
        path.append([at(pi+(j-(detail-1)/2)*.39+.177*sin(6*t)) for j in range(detail)])
    grid(rows,m,True,True)
    for j in range(detail):
        r=R(.185,.39)
        tube(rng.choice([lock,silk,dark,wheat,silk]),[(*q[j],.044+r*sin(pi*k/(len(p)-1))**.66) for k,q in enumerate(path)],s=1,n=5)

group('02  /  Brushed curls')
begin('07 • Shadow under the part')
def scalp(a,t):
    A=abs((a+pi)%tau-pi)
    b=.78-1.25*ease((A-.62)/.78)-1.03*ease((A-1.49)/.86)
    p=b+(pi/2-.012-b)*t
    r=1+.022*cos(12*a-4*t)+.013*sin(19*a+3*t)-.13*(1-ease(t*7))
    return V((53*r*sin(a)*cos(p),5-57*r*cos(a)*cos(p),6+59*r*sin(p)))
grid([[scalp(a,t) for a in circle(120)] for t in steps(36)],hair,True,True)
end()
def curl(p,m,axis=Y,depth=.78,strands=3):
    pts=[]
    for x,y,z,w in p:
        # Gravity takes over from the tilt at temple level.
        f=ease((-z-10)/81)
        q=V((x+R(-1.28,1.28),y+R(-1,1),z+R(-1.75,1.75)))
        q=q.lerp(rot('Y',.264)@q+V((12,0,0)),f)
        pts.append((*q,w*R(.94,1.07)))
    tress(pts,m,depth,axis,strands,4)
for s in [-1,1]:
    begin('08 • Low layers '+str(s))
    for j in range(10):
        a=.06+j*.167
        p=[]
        for k,(d,y,z,w) in enumerate([(12,12,57,4),(27,31,52,10),(42,49,32,12),(47,56,13,12),(55,56,-16,13),(51,54,-40,14),(46,49,-66,15),(49,46,-81,11),(51,48,-87,7),(47,45,-85,.16)]):
            u=a+.064*sin(k*1.3+j*.8)
            p.append((s*d*sin(u),8+y*cos(u),z+6*cos(j*1.45)*ease((k-5)/4),w))
        curl(p,[hair,dark,lock,dark][j%4],V((-s*sin(a),-cos(a),0)),.91,2)
    end()
    begin('09 • Full length waves '+str(s))
    for j in range(16):
        a=-.52+2.067*(j/15)**1.13
        t=(sin(a)+.5)/1.5
        lift=R(-6,3)
        turn=R(-.2,.19)
        roll=R(-6,5)
        p=[(9,-36+74*t,45+11*sin(pi*t),3),
           (5+s*11,-40+74*t,56+4*sin(pi*t),6),
           (s*20*cos(a*.61),-36+76*t,60+1*sin(pi*t),8)]
        for k,(r,z,w) in enumerate([(35,52,10),(44,32,10),(48,14,11),(54,-6,10),(60,-26,11),(57,-46,11),(48,-63,11),(45,-80,11),(53,-92,9),(65,-95,7),(74,-87,4.32),(77,-78,.13)]):
            v=a+.059*sin(k*1.09+.62*j)+turn*ease((k-5)/5)
            z+=lift*ease((k-3)/8)+2.71*sin(.82*j+k*.64)
            x=s*(r+2.9*cos(.91*j+1.17*k)+roll*ease((k-6)/6))*cos(v)
            y=4+(r+7.8)*sin(v)+2*sin(k*.89+j)
            y+=(-5 if s<0 else -4)*(1-ease((a+.51)/1.26))
            if k<4 and s<0:x-=3
            if k==3 and s>0 and j==0:x+=4
            y+=gauss((z+19)/27)*(1-ease(j/4))*16
            if k>=9:
                tail=ease((k-9)/3)*ease((j-1)/4)
                x*=1-.319*tail
                y-=tail*(13+6*cos(.54*j))
                z-=12*tail
            if k>=9 and a>.13:
                y+=4.35*sin(j*.77+k)+6.16*cos(j*.99)*ease((k-8)/3)
                z+=8*ease((a-.13)/1.2)
            p.append((x,y,z,w*(.85+.12*cos(j))))
        curl(p,[dark,lock,wheat,lock,dark,lock,hair,wheat][j%8],V((-s*cos(a),-sin(a),-.31)),.89,4)
    end()
    begin('10 • Combed back layers '+str(s))
    for j in range(10):
        a=.094+.163*j
        p=[]
        for k,(d,h,z,r) in enumerate([(4,7,57,3),(20,26,62,7),(32,47,49,8),(44,63,27,9),(54,70,1,10),(61,71,-23,10),(57,72,-45,10),(51,70,-65,10),(50,69,-78,9),(59,72,-90,7),(65,74,-87,.14)]):
            t=a+.077*cos(k*1.11+j)
            p.append((s*d*sin(t),6+h*cos(t),z+5.26*cos(j*1.55)*ease(k/10),r))
        curl(p,[lock,dark,wheat,lock,dark][j%5],V((-s*sin(a),-cos(a),0)),.78,4)
    end()
    begin('22 • Tapered temple waves '+str(s))
    for j in range(4):
        a=j/4
        p=[(s*32,-25+23*a,28,3),(s*41,-27+14*a,17,6),
           (s*51,-21+14*a,4,7),(s*58,-15+16*a,-9,7.7),
           (s*62,-19+22*a,-23,6.6),(s*62,-13+28*a,-32,4.6),(s*56,1+25*a,-42,.12)]
        curl(p,[lock,wheat,dark,lock][j],V((-.74*s,.66,0)),.77,3)
    end()
begin('11 • Swooping fringe')
for j in range(6):
    t=j/5
    p=[(9,-35+16*t,44,2.2),(-3,-43+13*t,56,6),(-14,-43+8*t,59,7.4),
       (-28,-42+6*t,48+3*t,7),(-35,-42+7*t,29+5*t,7.2),(-44,-40+9*t,17+5*t,8.3),
       (-57,-37+10*t,10+3*t,6.91),(-69,-30+12*t,12,4.76),(-73,-24+15*t,19,.18)]
    curl(p,[lock,wheat,lock,dark,wheat,lock][j],Y,.82,5)
end()
begin('12 • Part and flyaways')
for j in range(4):
    t=j/3
    curl([(7,-32+3*t,42,1),(15,-35+4*t,52,4.21),(24,-31+4*t,52,6.24),(36,-28+6*t,39,6.34),(40,-23+7*t,28,4.1),(41,-19+5*t,17,.23)],[lock,dark,wheat,lock][j],Y,.81,3)
end()
xf=I

if MODE!='head':
    group('03  /  Low heels')
    def shoe(s):
        return pose((123,-1,0),('Z',.529)) if s>0 else pose((-24,-1,0),('Z',-.156))
    for s in [-1,1]:
        xf=shoe(s)
        begin('13 • Stacked heel '+str(s))
        def heel(z,x,y,w,d,a,k):
            return (x+w*pw(sin(a),.63),y-d*pw(cos(a),.61),k*k*.58 if k<1 else z)
        lathe(sole,[(0,0,9,13.86,15.42),(.58,0,9,14.53,16.39),(2,0,9,14.63,16.43),(3,0,9,14.67,16.49)],38,3,heel)
        lathe(black,[(2.7,0,9,14.61,16.32),(4,0,9,14.88,16.53),(14,0,9,15.94,17.31),(19,0,8,17.29,18.04),(22,0,7,18,18.5)],38,3)
        end()
        # Last from heel to almond-shaped toe. A short flat section carries the forefoot.
        last=[(-28,.74,20,27),(-26,11,19,42),(-22,17.3,18,49),(-12,19.27,18,53),(0,18.95,18,55),(14,17.2,15,48),(29,17.53,9,38),(45,20.82,2,29),(55,22.41,0,24),(71,22.29,0,20),(82,19.44,1.31,17.3),(92,12.61,3.21,14.74),(97,5,5.5,12.7),(98,.62,7,9)]
        def lastpoint(q,a,r=0):
            _,w,l,h=pick(last,q)
            return V(((w+r)*pw(sin(a),.77),-q,(h+4+l)/2+((h-4-l)/2+r)*pw(cos(a),.79)))
        begin('14 • Arched sole '+str(s))
        def outline(a,dr,z):
            q=35-63*cos(a)
            _,w,l,h=pick(last,q)
            return V(((w+dr)*pw(sin(a),.24),-q,max(0,l)+z))
        def solepoint(q,a):
            _,w,l,h=pick(last,q)
            return ((w+1.51)*pw(sin(a),.41),-q,max(0,l)+2.52+2.52*pw(cos(a),.35))
        grid([[solepoint(q,-a) for a in circle(44)] for q in [-28+126*t for t in steps(72)]],sole,True,True)
        for side in [-1,1]:stroke(lace,lambda t:solepoint(-27+124*t,side*1.54),.61,75)
        end()
        begin('15 • Instep '+str(s))
        grid([[lastpoint(q,-a,-.24) for a in circle(44)] for q in [-26+114*t for t in steps(56)]],skin,True,True)
        lathe(skin,[(28,0,0,14,14),(45,0,0,16,18),(55,0,-1,15,17),(84,-s*3,-1,17,19)],32,3)
        end()
        begin('16 • Pump '+str(s))
        def leatherpoint(q,a):
            return lastpoint(q,a,1.48)
        def openangle(q):
            return .009+1.22*ease((q+24)/24)*(1-ease((q-18)/31))
        grid([[leatherpoint(q,-(openangle(q)+(tau-2*openangle(q))*t)) for t in steps(48)] for q in [-28+126*u for u in steps(72)]],black,False)
        shell(1.16)
        begin('17 • Topline '+str(s))
        for side in [-1,1]:
            stroke(black,lambda t:leatherpoint(-28+126*t,side*openangle(-28+126*t)),1.12,75)
            stroke(lace,lambda t:leatherpoint(-22+78*t,side*(openangle(-22+78*t)+.12)),.41,51)
        end()
    xf=I

if MODE!='head':
    from mathutils.bvhtree import BVHTree
    def surface(o):
        return BVHTree.FromPolygons([v.co/U for v in o.data.vertices],[f.vertices[:] for f in o.data.loop_triangles],all_triangles=True)
    def sectionFrame(path,i,base=X):
        d=(V(path[min(len(path)-1,i+1)][:3])-V(path[max(i-1,0)][:3])).normalized()
        u=(base-d*base.dot(d)).normalized()
        return d,u,d.cross(u)
    group('04  /  Pleats and leather')
    begin('18 • High waist trousers')
    lathe(pants,[(366,-5,-2,14,24),(376,-5,1,48,46),(397,-4,3,77,59),(430,-3,4,78,55),(456,-1,3,70,49),(471,0,2,64,44),(488,0,1,61,43)],60,5)
    hems={}
    def legpoint(s,z,a,r=0):
        leg=[(42,121,1,28,29),(81,114,1,29,30),(129,104,3,31,33),(183,92,3,32,36),(215,83,1,33,36),(242,76,-3,33,35),(293,64,-2,36,38),(344,49,0,41,45),(383,41,1,43,49),(418,38,3,41,51),(447,34,3,39,46),(472,30,2,32,39)]
        _,x,y,w,d=pick(leg,z)
        if s<0:x=-23-19*ease((z-38)/362)+12*ease((z-411)/68)
        q=z-8*cos(2*a+.86)-4*sin(3*a+.041*z+1.73*s)
        f=.63*sin(6*a+z*.015+.29*s)+.57*sin(3*a-z*.016)+.31*sin(9*a+.022*z)
        f+=1.47*sin(q*.144+1.7*a)*gauss((z-217)/32)*(.53+.71*max(-cos(a),0))
        f+=1.71*sin(.141*q+3*a)*gauss((z-388)/33)*(.91+.22*sin(a))
        f+=1.75*gauss(sin(a)/.102)
        t=a+(.38 if s>0 else -.11)*(1-ease((z-45)/308))
        return V((x+(w+f+r)*sin(t),y-(d+f+r)*cos(t),z+(1+2*cos(a)+.71*s*sin(a))*gauss((z-42)/27)))
    for s in [-1,1]:
        grid([[legpoint(s,42+430*t,a) for a in circle(56)] for t in steps(89)],pants,True,True)
    slacks=meld(2.58,5)
    for vertex in slacks.data.vertices:
        p=vertex.co/U
        if p.z>420:
            radius=math.hypot(p.x/63,(p.y-1)/44)
            m=1+(min(1,.974/max(.00001,radius))-1)*ease((p.z-420)/51)
            p.x*=m;p.y=1+(p.y-1)*m
        creaseMask=gauss((p.z-398)/32)*gauss((p.x-60)/36)*ease((-p.y-5)/31)
        p.y+=2.37*sin(.203*p.z+.107*p.x+.54*cos(.143*p.x))*creaseMask
        vertex.co=p*U
    slacks.data.update()
    cut=surface(slacks)
    begin('19 • Cuffs, front crease and welt pockets')
    for s in [-1,1]:
        grid([[legpoint(s,z,a,r) for a in circle(58)] for z,r in [(43,-2),(41.8,.02),(42.5,.91),(51,.58),(52,-1.11)]],pants)
        for angle,m,r in [(0,pleat,.61),(s*1.56,welt,.52),(pi,pleat,.55)]:
            points=[]
            for z in range(45,464,4):
                pt=legpoint(s,z,angle)
                q,n,_,_=cut.find_nearest(pt)
                points.append(q+n*.12)
            tube(m,points,r,n=6,s=1)
        for delta,m in [(0,welt),(2.11,pants)]:
            path=[]
            for t in steps(18):
                p,_,_,_=cut.ray_cast(V((s*(19+39*t),167,435+3*t+delta)),-Y)
                path.append(p+.42*Y)
            tube(m,path,1.08,n=7,s=1)
    for dx,m in [(0,welt),(1.46,pleat)]:
        points=[]
        for t in steps(38):
            v=V((dx-5+8*ease((t-.9)/.10),-128,470-71*t))
            p,n,_,_=cut.ray_cast(v,Y)
            points.append(p+.29*n)
        tube(m,points,.69,n=7,s=1)
    end()
    begin('20 • Saddle belt')
    def waist(z,x,y,w,d,a,t):
        return w*sin(a),1-d*cos(a),z+2.26*sin(a-.51)
    lathe(leather,[(472,0,1,62.5,45),(473,0,1,65.62,47.3),(476,0,1,66.17,47.61),(483,0,1,65.98,47.55),(485,0,1,64.9,47.08),(485.8,0,1,62,44.6)],72,3,waist)
    for z in [473.6,484.45]:
        stroke(tan,lambda t:waist(z,0,1,65.87,47.54,t*tau,0),.78,77)
    for a in [-2.55,-1.54,-.72,.74,1.52,2.53]:
        tube(pants,[(*waist(z,0,1,w,d,a,0),r) for z,w,d,r in [(467,58.9,41.6,2.2),(471,66.42,48.71,2.8),(483,67,49,2.9),(488,65,47,2.71),(490,61,43,1.77)]],n=10)
    end()
    begin('21 • Buckle and prong')
    tube(gold,[(x,-48.63,z) for x,z in [(-8,469.6),(-11,470.5),(-12,474),(-12,483),(-10,486.2),(-7,486.8),(7,486.8),(10,486),(11.6,483),(11.6,474),(10,470.6),(7,469.6),(-8,469.6)]],1.44,n=10)
    tube(warmgold,[(1,-49.17,478),(6,-49.86,478),(12,-49.73,478),(14,-48.11,479)],1.09,n=9)
    boxpatch(tan,(16,-46,478),2.57,2.41,7.7,.17)
    for x in [22,32,42]:
        sphere(welt,(x,1-47.59*sqrt(1-(x/66.12)**2),478),1.14,n=12,h=8)
    end()

    group('05  /  Ivory jersey')
    bodice=[(481,0,0,58,42),(488,0,0,60.62,42.8),(494,0,0,69,50.1),(502,-1,-1,68,51),(514,-1,-1,64,49),(535,-1,-3,65,48),(560,-2,-5,68,50),(577,-3,-6,72,54),(595,-4,-6,75,52),(611,-6,-4,79,46),(627,-7,-2,83,41),(634,-8,-1,74,38),(639,-10,-2,54,35),(641,-10,-3,40,33)]
    def blouse(a,t,r=0):
        z,x,y,w,d=blend(bodice,t*(len(bodice)-1))
        front=max(0,cos(a))
        h=gauss((z-501)/17)
        f=1.03*cos(7*a+z*.014)+1.22*cos(5*a-t*4)+.48*sin(13*a+2*t)
        f+=h*(2.18*sin(a*14+3*t)+2.32*sin(a*9+3*t)+1.42*sin(a*18+6*t))
        f+=gauss((z-535)/46)*2.25*sin(6*a-9*t)*sin(a)**2
        f+=gauss((z-564)/31)*1.49*sin(3*a+14*t)*front
        f*=ease(t/.2)*(1-.95*ease((t-.72)/.26))
        f+=5.02*gauss((z-571)/26)*front**2
        tilt=(2+6.4*ease((z-498)/135))*sin(a-.39)
        z+=tilt-14.4*front**2*ease((t-.657)/.25)+4.8*ease((t-.939)/.061)
        z+=gauss((z-493)/11)*1.63*cos(10*a-.86)
        return V((x+(w+f+r)*sin(a),y-(d+f+r)*cos(a),z))
    begin('25 • Bloused waist')
    grid([[blouse(a,t) for a in circle(92)] for t in steps(91)],cloth)
    shell(2.32)
    # Continuous skin loft. Follow the asymmetric binding, then converge
    # on horizontal sections under the chin without a second skin patch.
    begin('24 • Relaxed neckline')
    def section(a):
        points=[blouse(a,1,-1.1)-Z*6,blouse(a,1,-1.67)-Z*.84]
        for i,(z,x,y,w,d) in enumerate([(651,-12,-4,29.9,27.7),(661,-14,-5,26,25),(676,-17,-7,24,25),(695,-20,-9,26,28),(715,-22,-9,24,27)]):
            f=.85*cos(6*a+.61*(i+3))+1.06*gauss(i/.69)*cos(a)
            f+=1.08*(gauss((abs(sin(a))-.41)/.12)-.64*gauss(sin(a)/.27))*max(cos(a),0)*gauss((z-657)/23)
            p=V((x+(w+f)*sin(a),y-(d+f)*cos(a),z+1.84*sin(a-.52)))
            if not i:
                p=points[-1].lerp(p,.70)+Z*.4
                p.z=max(points[-1].z+2.8,p.z)
                points.append(points[-1].lerp(p,.40)+Z*.89)
            points.append(p)
        return curve(points,5)
    grid(list(zip(*(section(a) for a in circle(58)))),skin,True,True)
    end()
    begin('29 • Inner binding')
    grid([[blouse(a,1,-2.41+2.04*cos(t*tau))+Z*(-1.08+1.23*sin(t*tau)) for a in circle(72)] for t in steps(8)],rib)
    end()
    begin('26 • Ribbed neckline')
    grid([[blouse(a,t,r) for a in circle(88)] for t,r in [(.952,-1),(.952,1.35),(.97,1.92),(.993,2.03),(1,1.64),(1,-5.14)]],rib)
    stroke(hem,lambda t:blouse(t*tau,.959,1.91),.61,89)
    stroke(rib,lambda t:blouse(t*tau,1,.23),1.69,89)
    end()

    group('07  /  Demonstration panel')
    xf=pose((-233,-65,0),('Z',-.046))
    begin('38 • Weighted base')
    profile(brass,[(0,64),(.66,69),(2,70),(28,70),(31,68),(33,64),(36,34),(37,9)],84,1)
    ring(warmgold,30,68.56,.76,88)
    ring(gold,3,69.77,.52,88)
    end()
    begin('39 • Upright and ferrules')
    profile(brass,[(35,17.71),(37,18),(40,16),(45,14),(47,12.5),(48,8.1),(50,7.73),(252,7.74),(254,9.32),(263,9.61),(267,12),(270,13.62)],60,1)
    ring(warmgold,47,12.31,.88,56)
    ring(gold,253,8.43,.73,53)
    end()
    begin('40 • Padded shoe clamp')
    boxpatch(brass,(0,0,270),19,13,4,.27,.18)
    for s in [-1,1]:
        boxpatch(brass,(0,s*9.34,278),18.61,4.16,10,.14,.16)
        boxpatch(felt,(0,s*4.38,280),16.67,1.16,6.34,.18,.23)
        for x in [-13,13]:
            sphere(gold,(x,s*13.42,277),(1.98,.39,1.98),n=16,h=9)
    end()
    def outline(d,y):
        pts=[]
        for k in range(4):
            a=k*pi/2
            cx,cz=72*(1 if k in (0,3) else -1),162*(1 if k in (0,1) else -1)
            for t in steps(9):
                u=a+t*pi/2
                pts.append(V((cx+(13-d)*cos(u),y,450+cz+(13-d)*sin(u))))
        return pts
    begin('41 • Rounded acrylic sheet')
    # Clear central sheet has two planar faces, front and back.
    grid([outline(1.63,3.33),outline(1.63,-3.33)],pane,True,True)
    end()
    begin('42 • Folded glancing edges')
    grid([outline(d,y) for d,y in [(1.63,3.33),(.78,3.13),(0,2.38),(0,-2.38),(.78,-3.13),(1.63,-3.33)]],bevel)
    for s in [-1,1]:
        path=outline(.84,s*3.14)
        tube(stripe,path+[path[0]],.39,n=7,s=1)
    end()
    def flat_inlay():
        o=end()
        for poly in o.data.polygons:
            if abs(poly.normal.y)>.94:poly.use_smooth=False
        return o
    # The figures are solid enamel inlays. No alpha texture, curves or text are required.
    def enamel(outer,inner):
        def path(vertices,y):return [(x,y,z) for x,z in vertices]
        grid([path(outer,-3.18),path(outer,-4.66),path(inner,-4.66),path(inner,-3.18),path(outer,-3.18)],diagram)
    begin('43 • Right triangle and square angle marker')
    enamel([(-56,485),(59,485),(-56,600)],[(-50.5,490.5),(45.72,490.5),(-50.5,586.72)])
    boxpatch(diagram,(-40.81,-3.92,509),10.56,.74,2.65,.21,.15)
    boxpatch(diagram,(-32.76,-3.92,499.99),2.61,.74,10.22,.22,.15)
    flat_inlay()
    begin('44 • Radius and centre')
    def circleline(r):
        return [(cos(a)*r,381+sin(a)*r) for a in circle(92)]
    enamel(circleline(65.13),circleline(59.23))
    boxpatch(diagram,(31,-3.92,381),30.43,.74,2.83,.21,.2)
    grid([[(9.16*cos(a),y,381+9.16*sin(a)) for a in circle(46)] for y in [-3.15,-4.88]],diagram,True,True)
    flat_inlay()
    xf=I

    group('06  /  Bracelet sleeves and hands')
    for s in [-1,1]:
        path=([(-65,1,623,15),(-78,1,610,24),(-84,0,581,23),(-88,-1,548,22),(-94,-4,521,22),(-97,-7,497,22),(-99,-9,475,21.3)] if s<0 else
              [(55,1,633,15),(72,0,617,23.7),(77,-1,584,23.1),(82,-1,548,22),(88,-4,525,21),(94,-7,507,22),(96,-9,492,21)])
        p=curve(path,11)
        axis=X
        basis=[]
        for i,c in enumerate(p):
            d,axis,cross=sectionFrame(p,i,axis)
            basis.append((axis,cross))
        def sleeve(a,i,dr=0):
            t=i/(len(p)-1)
            c=p[i]
            q=t+.042*sin(3*a+s)+.08*cos(a-.6*s)
            f=.89*sin(6*a+2*t)+.69*cos(5*a-4*t)
            f+=(2.17*sin(46*q)+1.34*sin(31*q))*gauss((t-.75)/.133)
            f*=ease(t/.18)*(1-.86*ease((t-.866)/.116))
            u,v=basis[i]
            return V(c[:3])+(u*cos(a)+v*sin(a))*(c[3]+f+dr)
        begin('27 • Gathered sleeve '+str(s))
        grid([[sleeve(a,i) for a in circle(50)] for i in range(len(p))],cloth)
        shell(2.39)
        begin('28 • Turned cuff '+str(s))
        grid([[sleeve(a,i,r) for a in circle(50)] for i,r in [(55,.21),(55,1.55),(56,2.22),(60,2.32),(65,2.26),(66,1.83),(66,-1.11)]],cloth)
        for i in [56,65]:stroke(hem,lambda t:sleeve(t*tau,i,2.26),.45,53)
        end()
        begin('23 • Recessed sleeve lining '+str(s))
        grid([[sleeve(a,i,r) for a in circle(40)] for i,r in [(49,-.12),(52,-1.89),(54,-7),(54,-16),(53,-18)]],hem)
        end()
        arm=([(-95,-8,500,12.47),(-99,-10,481,16.11),(-104,-16,452,15.35),(-110,-23,419,12.42),(-111,-24,401,12.8),(-111,-25,391,12)] if s<0 else
             [(93,-7,519,11.21),(96,-9,494,15.91),(99,-16,469,15.34),(103,-26,435,12.76),(105,-35,412,11.84),(107,-39,402,11.67)])
        wrist=V(arm[-1][:3])
        p=curve(arm,6)
        armrows=[]
        for i,c in enumerate(p):
            d,u,v=sectionFrame(p,i)
            armrows.append([V(c[:3])+(u*cos(a)+v*sin(a))*(c[3]+.52*cos(4*a+i*.11)) for a in circle(32)])

        begin('36 • Relaxed hand '+str(s))
        grid(armrows,skin,True,True)
        # Fingers curl obliquely toward the thigh, thumb bent forward.
        L=V((-s*.74,-.67,0)).normalized()
        N=V((s*.67,-.74,0)).normalized()
        def at(x,y,z):return wrist+L*x*.89+N*y*.86-Z*z+s*X*(6 if s>0 else 3)*sin(.032*z)
        def digit(p):return [(*at(x,y,z),r) for x,y,z,r in p]
        grid([[at(s*w*sin(a)+x,d*cos(a)+y,z) for a in circle(34)] for z,x,y,w,d in curve([(-11,0,0,12,11),(-4,0,1,14,12),(4,0,0,16,13),(15,0,1,19,14),(28,0,2,20,12),(37,.6,2,18,9),(42,1,1,14,4)],4)],skin,True,True)
        tips=[]
        for j in range(4):
            length=[71,77,74,66][j]-(4 if s>0 else 0)
            x=16.86-11.52*j
            z=35-1.28*j
            r=4.72-.28*j
            curl=8+j*1.34+(1 if s>0 else 0)
            p=[(x*.89,2,z-8,r*1.23),(x,3.8,z,r*1.12),(x,3.4,z+6,r*.89),(x*1.074+.36,2.38,.57*z+.43*length,r*1.02),(x*1.06+.32,-.3*curl,length-7,r*.86),(x+.4,1.2-curl,length-2,r*.81),(x+.36,-curl,length,r*.73),(x+.33,-curl-2.2,length+1,r*.33)]
            tube(skin,digit(p),n=12)
            tips.append((at(x+.36,4.2-curl,length-4),(N*.83-Z*.55).normalized()))
        tube(skin,digit([(10,-2,9,9),(16,-5,18,8.3),(22,-9,26,6.61),(24,-13,35,5.89),(25,-15,43,5.49),(24,-16,47,4.61),(23,-16,50,2.3)]),n=14,s=4)
        tips.append((at(25,-15,43),(L*.81+N*.55-Z*.23).normalized()))
        fused=meld(1.09,6)
        # Discard only tiny sealed internal cavities left by voxel fusion.
        import bmesh
        mesh=bmesh.new()
        mesh.from_mesh(fused.data)
        pending=set(mesh.verts)
        regions=[]
        while pending:
            stack=[pending.pop()]
            region=set(stack)
            while stack:
                v=stack.pop()
                for ed in v.link_edges:
                    q=ed.other_vert(v)
                    if q in pending:
                        pending.remove(q)
                        region.add(q)
                        stack.append(q)
            regions.append(region)
        regions.sort(key=len,reverse=True)
        if len(regions)>1:
            print('Fusion',s,[len(section) for section in regions])
            assert sum(map(len,regions[1:]))<75
            bmesh.ops.delete(mesh,geom=list(set().union(*regions[1:])),context='VERTS')
            mesh.to_mesh(fused.data)
            fused.data.update()
        mesh.free()
        hand=surface(fused)
        begin('37 • Fingernails '+str(s))
        for j,(p,n) in enumerate(tips):
            hit,v,_,_=hand.ray_cast(p+n*12,-n)
            if hit is None:raise ValueError((j,s,p))
            w=2.58-j*.15 if j<4 else 3.03
            sphere(nail,hit-v*.37,(w,w*1.27,.67),surfrot(v),n=15,h=7)
        end()



import struct, gzip, re
sc.render.use_stamp=False
for prop in sc.render.bl_rna.properties:
    if prop.identifier.startswith('use_stamp_') and prop.type=='BOOLEAN' and not prop.is_readonly:
        setattr(sc.render,prop.identifier,False)
def clear_png(path):
    # No descriptive metadata. The pixel data, colour tags and checksums are unchanged.
    src=path.read_bytes()
    out=bytearray(src[:8]);k=8
    while k<len(src):
        size=struct.unpack_from('>I',src,k)[0]+12
        if src[k+4:k+8] not in (b'tEXt',b'zTXt',b'iTXt',b'eXIf',b'tIME'):
            out.extend(src[k:k+size])
        k+=size
    path.write_bytes(out)
def save_portable():
    import tempfile
    path=D/'Sorrah.blend'
    sc.render.filepath='//Sorrah_Studio.png'
    with tempfile.TemporaryDirectory(dir=D/'.runs') as tmp:
        raw=Path(tmp)/'Sorrah.blend'
        b.ops.wm.save_as_mainfile(filepath=str(raw),compress=False,relative_remap=False,copy=True)
        data=raw.read_bytes()
        # The factory startup file browser can retain the OS documents folder.
        # Clear only the literal local directory fields, without changing offsets.
        for prefix in [str(Path.home()),Path.home().as_posix(),str(D),D.as_posix(),str(Path.home())[3:],Path.home().as_posix()[3:]]:
            if len(prefix)<5:continue
            rx=re.compile(re.escape(prefix.encode())+rb'[^\x00]{0,1024}(?=\x00)',re.I)
            data=rx.sub(lambda m:b'//'.ljust(len(m[0]),b'\x00'),data)
        for k in ('USERNAME','COMPUTERNAME'):
            token=os.environ.get(k,'')
            if len(token)>4:assert token.lower().encode() not in data.lower(),k
        assert data.startswith(b'BLENDER')
        path.write_bytes(gzip.compress(data,compresslevel=4,mtime=0))
# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=9 if final else 3;sc.cycles.adaptive_min_samples=3;sc.cycles.adaptive_threshold=.088
sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.transparent_max_bounces=9;sc.cycles.diffuse_bounces=1
sc.render.resolution_percentage=100;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.72,.65,.68,1);nw[1].default_value=.23
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'Sorrah.glb'),export_format='GLB',export_apply=True,export_yup=True,export_texcoords=True,export_cameras=False,export_lights=False,export_animations=False)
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
lamp('Key',(2.35,-2.73,4.09),222,2.27,(1,.9,.81))
lamp('Fill',(-2,-3,1.8),53,2.34,(.82,.88,1))
lamp('Silk',(-1.63,.66,2.42),332,1.08,(1,.64,.36))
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
        save_portable()
        sc.render.filepath=str(D/(name+'.png'))
    if MODE=='model':return
    b.ops.render.render(write_still=True)
    clear_png(Path(sc.render.filepath))

if MODE=='detail':
    view('.runs/detail',6,.44,(-19,-31,692),285,570,657)
    view('.runs/plate',16,.53,(-233,-65,453),413,421,632)
elif MODE=='head':
    view('.runs/face',5,.36,(-22,-12,718),211,555,570)
    view('.runs/profile',90,.32,(-22,-9,716),228,503,529)
elif MODE=='test':
    view('.runs/main',5,.39,(-59,-7,404),878,627,899)
    view('.runs/back',180,.45,(-14,0,716),248,524,541)
    view('.runs/left',36,.5,(85,-27,412),238,425,550)
elif MODE=='draft':
    view('.runs/main',5,.39,(-59,-7,404),878,627,899)
    view('.runs/side',90,.32,(0,-43,404),875,355,807)
    view('.runs/back',180,.36,(-60,-19,404),875,545,815)
elif MODE=='fit':
    view('.runs/grip',-31,.49,(-129,-20,368),197,532,566)
    view('.runs/seam',25,.79,(0,-35,494),266,542,501)
    view('.runs/shoe',-45,.58,(34,-35,70),369,613,347)
elif final:
    view('Sorrah_Studio',5,.39,(-57,-10,404),881,1224,1696,True)
    if MODE=='model':sys.exit(0)
    # A sheet of three stills, all using the same sculpt and projection scale.
    import numpy as np
    from tempfile import TemporaryDirectory
    sc.cycles.samples=6
    w,h=652,1000
    panels=np.empty((h,w*3,4),np.float32)
    with TemporaryDirectory(dir=D/'.runs') as scratch:
        for i,(a,x,y) in enumerate([(0,-62,-14),(90,0,-22),(180,-62,-14)]):
            key=Path(scratch)/str(i)
            view(str(key),a,.36,(x,y,404),892,w,h)
            im=b.data.images.load(str(key)+'.png',check_existing=False)
            pixels=np.empty(w*h*4,dtype=np.float32)
            im.pixels.foreach_get(pixels)
            panels[:,w*i:w*(i+1)]=pixels.reshape((h,w,4))
            b.data.images.remove(im)
    out=b.data.images.new('Front, side and back',width=w*3,height=h,float_buffer=False)
    out.pixels.foreach_set(panels.ravel())
    out.file_format='PNG'
    out.filepath_raw=str(D/'Sorrah_Views.png')
    out.save()
    clear_png(Path(out.filepath_raw))
    sc.cycles.samples=10
    view('Sorrah_Detail',6,.44,(-19,-31,692),285,1144,1280)

