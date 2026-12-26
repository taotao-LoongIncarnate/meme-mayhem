"""葛优躺 · static portrait. Ge You, Blender 4.5 LTS, background process only.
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
U=.00221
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
skin=paint('Apricot','da9972',.51,0,.13)
warm=paint('Coral','be795b',.5)
crease=paint('Dimple','aa5e46',.55)
ear=paint('Ear','ca7659',.55)
nail=paint('Shell','efb49c',.4)
lip=paint('Upper lip','af6153',.45)
lip2=paint('Lower lip','d77868',.45)
line=paint('Lip line','632d25',.61)
ink=paint('Eyelash','361f19',.61)
brow=paint('Brows','573b2b',.59)
pupil=paint('Pupil','191010',.63)
iris=paint('Hazel iris','63391e',.63)
amber=paint('Iris flecks','ac7240',.43)
sclera=paint('Sclera','ffede1',.47)
glint=paint('White','ffffff',.26)
hair=paint('Soot','271b16',.52)
lock=paint('Bistre','382722',.51)
silk=paint('Burnt umber','594034',.53)
dark=paint('Chestnut','422d22',.55)
high=paint('Warm highlight','eeb48b',.56)
beard=paint('Stubble','855b49',.55)
shade=paint('Shadow','ac7257',.56)
gum=paint('Mouth','361c1b',.68)
teeth=paint('Ivory','c9937a',.56)
plaid=paint('Wild rose','ffffff',.72)
cloth=paint('Cotton','e7d6c7',.7,0,.49)
rib=paint('Neck binding','f5e3d6',.65,0,.41)
hem=paint('Thread','cbb2a2',.7)
pants=paint('Washed grey','64585a',.68,0,.48)
cord=paint('Piping','493f40',.65)
crease2=paint('Faded edge','786968',.66)
canvas=paint('Charcoal','282125',.57,0,.39)
lace=paint('Shoe thread','483b39',.62)
sole=paint('Crepe','c39c79',.61,0,.28)
trim=paint('Foxing','eee1c6',.57)
suede=paint('Boucle','caa386',.79,0,.93)
piping=paint('Corded welt','ba9073',.73,0,.6)
velvet=paint('Base upholstery','b88f74',.77,0,.85)
wood=paint('Walnut','593526',.46,0,.34)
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
head=pose((-89,104,490),('Z',-.096),('Y',-.348),('X',-.363))@Matrix.Diagonal((1.18,1.18,1.18,1))
xf=head
begin('01 • Receding hairline, cheek hollows and narrow jaw')
skull=[(-62,2,-24,3),(-60,12,-23,15),(-56,20,-18,23),(-49,26,-13,30),(-40,31,-7,36),(-32,33.5,-5,40),(-22,36,-3,43),(-12,39.4,-1,47),(0,39,1,46),(14,39.3,1,47),(28,38,3,46),(39,33,5,40),(48,25,6,33),(53,16,6,22),(55.15,9,6,12),(56,1.8,6,2)]
def relief(x,z):
    a=abs(x)
    def f(c,h,w,d):return exp(-((a-c)/w)**2-((z-h)/d)**2)
    fold=15-.38*(z+28)-.009*(z+28)**2
    return (4.41*f(22,-11,13,10.6)-4.45*f(17,1,11,6.1)+3*f(17,10,13,6)
      +8.37*f(0,-6,5.61,16)+11.26*f(0,-17,6.7,7.16)+3.3*f(2.44,-18.5,4.83,4.77)
      +8.32*f(7.34,-18.27,3.61,4.3)-1.73*f(0,-23.26,8.5,1.99)
      +3.83*f(5,-29,11,8)+1.16*f(2,-26,1.13,4)-2.4*f(0,-35,13,4.32)
      -1.81*f(1,-44,10,2.95)+6.47*f(0,-53,14,7.8)-.71*f(1,-53,1.5,4)
      -1.22*f(fold,-31,2.09,9.1)+1.69*f(fold+3.56,-32,4.22,11)
      +1.36*f(17,-7.1,11,2.43)-.99*f(17,-9,10,1.94)+1.13*f(24,-41,7,10)
      -2.61*f(27,-25,10.65,8)-.68*f(3,14,1.49,4)
      -sum(.46*f(10,19+5*i-.0022*x*x+.48*sin(x*.21+i),21,1.39) for i in range(3)))
def fy(x,z):
    _,w,cy,d=pick(skull,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
rows=[]
for t in steps(148):
    z=-62+118*t
    _,w,cy,d=pick(skull,z)
    rows.append([(w*sin(a),cy-d*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z) for a in circle(192)])
grid(rows,skin,True,True)
end()
def trace(m,data,offset=.19,n=8,flat=.72,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r*(.76 if m in (crease,warm) else 1)) for x,z,r in curve(data,s)],n=n,s=1,axis=Y,flat=flat)
begin('02 • Helix, concha and tragus')
for s in [-1,1]:
    xf=head@pose((-1.42*s,-1,-9),('Z',s*.12))
    sphere(skin,(s*40.9,-.74,-10),(6.48,6.62,14.16),rot('Y',s*.212),26,16)
    sphere(ear,(s*42.8,-5.7,-9),(4.36,2.1,9.47),rot('Y',s*.2))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(38,-6,-6,1.16),(41,-6,1.6,1.98),(46,-4,3,1.8),(48,-4,-1,1.7),(47,-4,-11,1.66),(44,-5,-19,2.1),(41,-5,-22,2.68),(38,-6,-19,1.65)]],n=10)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(40.2,-7.3,-16,1.58),(44,-7.6,-11,1.39),(43.5,-7,-5,1.12),(46,-7,-2,.14)]])
    sphere(skin,(s*39.8,-7,-11),(2.84,1.83,3.61))
end()
xf=head

begin('03 • Lines at the eyes and nose')
for i in range(3):
    trace(warm,[(x,19+5*i-.0022*x*x+.48*sin(x*.21+i),.03+.17*gauss(x/21)) for x in range(-29,30,2)],.05,s=1)
for s in [-1,1]:
    for m,path in [
        (warm,[(1,8,.06),(2.4,12,.27),(3.4,16,.06)]),
        (warm,[(11,-21,.03),(13,-24,.44),(16,-31,.38),(18,-38,.31),(18,-45,.06)]),
        (high,[(13,-21,.1),(16,-25,.39),(19,-36,.34),(20,-39,.04)]),
        (warm,[(31,-27,.04),(26,-34,.26),(24,-40,.24),(21,-47,.04)]),
        (gum,[(2.34,-21.84,.06),(3.77,-20.99,1.29),(5.6,-20.35,1.45),(7.55,-21,.13)]),
        (crease,[(8,-15.41,.06),(10.64,-18,.46),(10,-21,.51),(7.21,-22.18,.03)])]:
        trace(m,[(s*x,z,r) for x,z,r in path],.12)
end()

for s in [-1,1]:
    begin('04 • Eyes and lids '+str(s))
    # Curved white, limbal ring, iris and eyelid share a corneal profile.
    def eye(t,k,d=0):
        a=t*2-1; w=max(.0001,1-a*a)**.79
        x=s*(16.36+9.75*a)
        base=-.16-1.13*a+.22*s
        z=base+w*(-2.66+(5.56+.24*s)*k)
        return V((x,fy(x,z)-.25-w*(1.81+1.06*sin(k*pi))+d*(-1),z))
    patch(sclera,lambda i,j:eye(i if s>0 else 1-i,j),44,16)
    for m,w,h,depth in [(ink,4.28,4.56,.114),(iris,3.89,4.09,.219),(pupil,3.21,3.21,.29)]:
        def disc(i,j):
            a=(i*2-1)*w
            t=.473+s*a/19.5
            top=eye(t,1).z;bot=eye(t,0).z
            height=h*sqrt(max(.0001,1-(a/w)**2))
            center=-.62+.22*s
            z=max(bot,center-height)*(1-j)+min(top,center+height)*j
            return eye(t,(z-bot)/(top-bot),depth)
        patch(m,disc,32,12)
    for t,k,r in [(.462-s*.086,.653,.86),(.462+s*.116,.294,.19)]:
        sphere(glint,eye(t,k,.49),(r,.64*r,r),n=12,h=8)
    for k,m,r,d in [(0,skin,.86,.03),(1,skin,1.29,.09),(0,warm,.178,.53),(1,ink,.51,.98)]:
        tube(m,[(*eye(t,k,d),.051+(r+.13*(t-.4))*sin(pi*t)**.54) for t in steps(28)],n=10,s=1)
    for lower in [False,True]:
        def lid(i,j):
            t=i if (s<0)==lower else 1-i
            p=eye(t,0 if lower else 1)
            z=p.z+(-4.7 if lower else 4.85)*j
            return (p.x,fy(p.x,z)-.03-((fy(p.x,p.z)-p.y)+.08)*(1-j)**1.8,z)
        patch(skin,lid,30,9)
    for mat,p in [
        (crease,[(6,1,.07),(10,3.89,.33),(16,5.16,.49),(22,4.21,.33),(26,1,.13),(28,-1,.04)]),
        (warm,[(7,-3,.05),(11,-5,.35),(18,-6,.42),(24,-5,.33),(28,-4,.05)]),
        (warm,[(10,-6,.03),(15,-9,.32),(21,-9,.49),(28,-6,.03)]),
        (high,[(10,-5,.1),(15,-7,.69),(21,-7,.64),(25,-6,.1)]),
        (warm,[(24,-3,.1),(28,-4,.39),(33,-8,.32),(35,-11,.03)]),
        (warm,[(25,-1,.33),(29,-2,.41),(33,-1,.03)])]:
        trace(mat,[(s*x,z,r) for x,z,r in p],.105)
    end()
    begin('05 • Receding brow '+str(s))
    arch=[(6,12,.12),(9,13,1.56),(16,14.1,2.04),(21,13.5,1.67),(25,11.7,1.27),(29,9,.1)]
    trace(beard,[(s*x,z-s*.73,r) for x,z,r in arch],.23,12,.57)
    for j in range(6):
        trace([shade,brow,brow,dark,beard,shade][j],[(s*x,z-s*.73+(j-2)*r*.33+R(-.39,.39),.037+.17*r) for x,z,r in arch],.69+.61*sin(j*.82),6)
    end()

begin('06 • Parted lips')
def lips(u):
    t=2*u-1
    return t*15.26,-35.55-1.82*t*t+.27*t,.01+3.24*sin(pi*u)**.72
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
        z+=k*d*(3.04+.88*gauss((abs(x)-3)/2.2) if j else -4.14)
        return x,fy(x,z)-.23-d*((1-k)*1.63+sin(k*pi)*1.21),z
    patch(m,rim,40,9)
    tube(m,[(*rim(t,0),.04+.63*sin(t*pi)) for t in steps(42)],s=1,n=7)
trace(teeth,[(-6,-32.7,.04),(-3,-32.64,.56),(0,-32.71,.76),(3,-32.61,.55),(6,-32.84,.04)],.76)
trace(warm,[(-10,-43.76,.05),(-4,-44,.41),(2,-44.5,.32),(11,-43,.04)],.13)
end()
begin('07 • Short moustache and broken beard')
for s in [-1,1]:
    for j in range(8):
        p=[(1.2+j*.27,-25.21-.64*j,.066),(6+j*.4,-25.72-.54*j,.71),(12+j*.29,-29.32-.61*j,.62),(15.8+j*.16,-35.9-.31*j,.06)]
        trace([shade,beard,beard,beard][j%4],[(s*x,z,r) for x,z,r in p],.22,n=6,s=3)
    for j in range(155):
        x=R(.01,19)
        z=R(-57.21,-47.17)-.25*cos(x*.6)+.011*x*x
        if x>11 and z<-56+.64*(x-11):continue
        r=R(.18,.51)*(1-.4*x/19)
        trace(rng.choice([beard,shade,beard,beard]),[(x*s,z,r*.57),((x+.41)*s,z-.92,r),((x+.76)*s,z-R(.87,1.68),.04)],.14,n=5,s=1)
    for j in range(51):
        x=R(3,14)
        z=-25-.034*x*x+R(-1.61,1.16)
        trace(rng.choice([dark,beard,brow]),[(x*s,z,.04),((x+.42)*s,z-1.2,.32),((x+1.26)*s,z-2.1,.06)],.5,n=5,s=1)
end()

group('02  /  Wisps')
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
        r=R(.16,.31)
        tube(rng.choice([hair,silk,dark,lock,silk]),[(*q[j],.044+r*sin(pi*k/(len(p)-1))**.66) for k,q in enumerate(path)],s=1,n=5)

def scalp(s,a,t,offset=0):
    b=14-25*ease((a-1.18)/.51)-30*ease((a-1.68)/.57)
    h=17+30*ease((a-1)/.67)+7*ease((a-1.77)/.99)
    z=b+t*(h-b)
    _,w,y,d=pick(skull,z)
    r=(2.34+2.38*sin(pi*t)+.56*cos(18*a+4*t)+.59*sin(9*a-3*t))*ease((a-1)/.26)+offset
    return V((s*(w+r)*sin(a),y-(d+r)*cos(a),z))
for s in [-1,1]:
    begin('08 • Dark temples '+str(s))
    patch(hair,lambda i,j:scalp(s,1.006+2.14*(i if s>0 else 1-i),j),35,28)
    shell(1.64)
    begin('09 • Behind the ears '+str(s))
    for j in range(14):
        a=1.069+j*.152
        p=[]
        for k,t in enumerate([.94,.81,.59,.36,.18,.044,0]):
            point=scalp(s,a+(.52-.32*ease((a-2)/.8))*(1-t)+.078*sin(k*2+j),t,R(.32,2.25))
            if k==6:point+=V((s*R(-2,3),R(1,6),R(-6,1)))
            p.append((*point,[1.34,4.05,5.51,5.43,4.76,2.81,.11][k]))
        tress(p,[hair,lock,dark,lock][j%4],.67,V((-s*sin(a),cos(a),0)),2,4)
        for k in range(2):
            tube([lock,silk][k],[(*((V((x,y,z))+V((s*sin(a)*w, -cos(a)*w,R(-3,3))))),.13+.193*sin(pi*i/6)) for i,(x,y,z,w) in enumerate(p)],s=3,n=5)
    for j in range(6):
        t=j/5
        p=[(29,-14+19*t,32+8*t,1),(34,-20+16*t,24+8*t,3.35),(36,-21+9*t,15+9*t,3.93),(39,-17+11*t,4+7*t,3.4),(40,-14+7*t,-7+t*8,1.72),(38,-13+7*t,-12+t*8,.08)]
        tress([(s*x,y,z,r) for x,y,z,r in p],lock,.59,V((-s,.28,0)),2,3)
    end()
    begin('10 • Fine crown '+str(s))
    for j in range(29):
        t=R(-1,1)
        start=scalp(s,1.65+.3*t,.62,-3.15)
        p=[(*start,.39),(s*31,3+15*t,37+1.5*t,.43),(s*24,5+14*t,48.9+R(-1,2),.38),(s*15,7+12*t,54.8+R(-1,3),.28),(s*6,7+9*t,56.58+R(0,3),.16),(s*R(-7,2),7+8*t,54.31,.05)]
        tube(rng.choice([lock,dark,silk]),p,n=5,s=5)
    for j in range(11):
        y=R(-24,21)
        p=[(32*s,y,20,1),(40*s,y+2,14+R(1,8),1.41),(43*s,y+5,8+R(-2,3),1.74),(45*s,y+9,3+R(-3,4),1.03),(47*s,y+14,6+R(-3,3),.05)]
        tube(rng.choice([hair,lock,dark]),p,n=7,s=4)
    end()
xf=I

if MODE!='head':
    group('03  /  Cloth slip-ons')
    shoes={-1:pose((-128,-280,0),('Z',-.153)),1:pose((154,-257,0),('Z',.46))}
    for s in [-1,1]:
        xf=shoes[s]
        begin('22 • Sole '+str(s))
        def outsole(a,k,z):
            q=37+77*k*pw(cos(a),.77)
            w=31.72+2.39*sin((q-31)*.053)-2.63*gauss((q-4)/29)
            h=5.74*ease((q-84)/30)+1.25*gauss((q-16)/7)*ease(q/9)*ease((43-q)/11)
            return V((w*k*pw(sin(a),.71),-q,z+h))
        for m,prof in [(sole,[(.024,0),(.93,0),(.982,.47),(1,2.11),(1,6)]),(sole,[(.97,4),(1.003,4.95),(1.007,13.52),(.99,15.43),(.934,16.66),(.094,16)])]:
            grid([[outsole(a,k,z) for a in circle(86)] for k,z in prof],m,True,True)
        stroke(trim,lambda t:outsole(tau*t,.996,14.12),1.12,80)
        stroke(sole,lambda t:outsole(tau*t,1.001,4.61),.69,80)
        end()
        begin('23 • Black canvas and ankle '+str(s))
        lathe(skin,[(31,0,0,21,22),(51,0,0,24,25),(94,0,0,23,24)],36,3)
        last=[(-39,.28,16,29),(-37,13,15,52),(-29,22,14,60),(-18,25.2,13,61),(1,27,12,58),(20,26,11,59),(35,27.1,10,54),(51,28.24,10,43),(71,30.7,12,35),(84,29.54,13,33),(99,24,15,32),(106,17,16,29),(111,9,17,26),(112,.65,19,23)]
        def upper(q,a,dr=0):
            _,w,l,h=pick(last,q)
            return V(((w+dr)*pw(sin(a),.76),-q,(l+h)/2+((h-l)/2+dr)*pw(cos(a),.73)))
        grid([[upper(q,-a) for a in circle(44)] for q in [-39+151*t for t in steps(58)]],canvas,True,True)
        for side in [-1,1]:
            patch(canvas,lambda t,k:upper(-18+44*t-7*sin(pi*k),side*(.35+.89*k+.18*sin(t*pi)),1.56),18,7)
            stroke(lace,lambda t:upper(26-7*sin(pi*t),side*(.35+.89*t),1.82),.7,19)
            stroke(lace,lambda t:upper(12+27*t,side*(.31+.09*cos(t*pi)),1.33),.61,22)
        end()
    xf=I

    from mathutils.bvhtree import BVHTree
    import numpy as np
    def surface(*objects):
        verts=[];faces=[]
        dg=b.context.evaluated_depsgraph_get()
        for o in objects:
            m=o.evaluated_get(dg).data
            j=len(verts)
            verts.extend(v.co/U for v in m.vertices)
            faces.extend(tuple(i+j for i in f.vertices) for f in m.loop_triangles)
        return BVHTree.FromPolygons(verts,faces,all_triangles=True)
    group('04  /  Reclining pelvis')
    begin('20 • Flannel trousers')
    lathe(pants,[(161,-7,-61,46,39),(170,-7,-66,81,65),(191,-7,-72,98,79),(226,-7,-76,108,85),(261,-8,-73,106,80),(283,-12,-57,91,69),(297,-14,-44,73,49)],54,4)
    def sectionFrame(path,i,base=X):
        d=(V(path[min(len(path)-1,i+1)][:3])-V(path[max(i-1,0)][:3])).normalized()
        u=(base-d*base.dot(d)).normalized()
        return d,u,d.cross(u)
    lower={}
    for s in [-1,1]:
        leg=[(43*s,-67,227,53,63),(54*s,-103,232,58,61),(76*s,-145,237,57,57),(99*s,-183,243,55,54),(118*s,-220,243,53,52),(125*s,-239,238,51,49),(129*s,-255,221,49,46),(131*s,-262,184,46,43),(133*s,-264,141,43,41),(136*s,-265,105,42,40),(137*s,-266,86,43,41),(138*s,-266,64,41,41),(139*s,-266,47,39,40)]
        leg=[(x+(12 if s>0 else 9)*ease((i-6)/5),y+(9 if s>0 else -14)*ease((i-3)/6),z,w,h) for i,(x,y,z,w,h) in enumerate(leg)]
        p=curve(leg,6)
        rows=[]
        for i,c in enumerate(p):
            t=i/(len(p)-1)
            d,u,v=sectionFrame(p,i)
            row=[]
            for a in circle(50):
                f=1.67*sin(7*a+5*t+.31*s)+.76*sin(4*a-7*t)+.56*cos(11*a+12*t)
                f+=3.48*sin(78*t+3*a+1.5*sin(3*a+.79))*gauss((t-.48)/.151)*(.29+.71*max(0,sin(a)))
                f+=2.32*cos(73*t-1.8*sin(3*a+s))*gauss((t-.18)/.144)
                f+=5.26*sin(103*t+5*a)*gauss((t-.877)/.066)
                pt=V(c[:3])+(c[3]+f)*cos(a)*u+(c[4]+f)*sin(a)*v
                pt.z+=(19*sin(a+.34*s)+4.5*cos(3*a))*ease((t-.84)/.16)
                row.append(pt)
            rows.append(row)
        grid(rows,pants,True,True)
        lower[s]=rows
    trousers=meld(2.69,4)
    begin('21 • Turned hems and trouser seams')
    for s,rows in lower.items():
        for k in [-1,-3]:
            tube(cord,rows[k]+[rows[k][0]],.86,n=6,s=1)
        grid([[pt+(pt-V(leg[-1][:3])).normalized()*.16 for pt in row] for row in rows[-4:]],pants)
        tube(cord,[r[0 if s==1 else 25] for r in rows[12:]],.75,n=6,s=1)
    end()
    b.context.view_layer.update()
    knee=surface(trousers)
    begin('24 • Topstitch')
    for x in [4]:
        pts=[]
        for z in range(226,280,3):
            p,n,_,_=knee.ray_cast(V((x-5+12*sin((z-243)/22),-320,z)),Y)
            if p:pts.append(p+n*.21)
        tube(cord,pts,.77,n=7,s=1)
    end()

    group('05  /  Wild roses')
    # Original repeat: clusters of petals, twigs, two-tone leaves and linen flecks.
    n=512
    a,c=np.meshgrid(np.arange(n),np.arange(n))
    rgba=np.ones((n,n,4),np.float32)
    rgba[:,:,:3]=[.904,.836,.785]
    def dab(x,y,w,h,theta,col,opacity=1):
        i=np.arange(-24,25)
        xx=(round(x)+i)%n;yy=(round(y)+i)%n
        u,v=np.meshgrid(i,i)
        d=((u*cos(theta)+v*sin(theta))/w)**2+((v*cos(theta)-u*sin(theta))/h)**2
        alpha=np.clip(1.56-d,0,1)[:,:,None]*opacity
        zone=np.ix_(yy,xx)
        rgba[zone[0],zone[1],:3]=np.array(col)*alpha+rgba[zone[0],zone[1],:3]*(1-alpha)
    palettes=[(.77,.37,.26),(.81,.44,.33),(.43,.46,.49),(.54,.42,.38)]
    for i in range(5):
        for j in range(5):
            x,y=102*i+R(-31,31),102*j+R(-33,33)
            theta=R(0,tau)
            for k in range(3):
                t=theta+k*2.1
                dab(x+24*cos(t),y+24*sin(t),17,1.87,t,(.53,.43,.38),.71)
                for sign in [-1,1]:
                    angle=t+sign*.36
                    dab(x+R(27,39)*cos(angle),y+R(27,39)*sin(angle),R(8,14),R(3,6),t+sign*.87,rng.choice(palettes[2:]),R(.54,.93))
            for k in range(3):
                t=theta+k*2.09
                xx,yy=x+18*cos(t),y+18*sin(t)
                col=rng.choice(palettes)
                for ang in circle(5):
                    w=R(3,7)
                    dab(xx+w*cos(ang+t),yy+w*sin(ang+t),w,w*.72,t+ang,col,R(.66,.99))
                dab(xx,yy,3.37,3.21,t,(.91,.71,.47))
    for k in range(117):dab(R(0,512),R(0,512),R(1,5),R(1,4),R(0,tau),rng.choice(palettes),R(.42,.81))
    rgba[:,:,:3]*=np.random.default_rng(33).normal(1,.039,(n,n))[:,:,None]
    image=b.data.images.new('Dusty rose and slate',width=n,height=n,alpha=False)

    image.pixels.foreach_set(np.clip(rgba.ravel(),0,1))
    image.file_format='PNG';image.pack()
    tree=plaid.node_tree
    tex=tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.location=(-560,202)
    tree.links.new(tex.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])
    spine=[(-13,-76,234,108,82),(-14,-70,251,111,93),(-18,-50,267,109,94),(-24,-30,286,103,87),(-29,-7,312,97,78),(-34,16,336,94,65),(-40,39,350,99,59),(-45,57,370,108,49),(-48,67,381,107,46),(-50,73,387,84,42),(-53,76,390,59,43),(-55,77,392,43,42)]
    axis=V((-.112,.538,.841)).normalized()
    transverse=(X-axis*axis.x).normalized()
    longitudinal=axis.cross(transverse)
    def torso(i,t,dr=0):
        a=i*tau+pi
        x,y,z,w,h=blend(spine,t*(len(spine)-1))
        q=t+.022*sin(3*a+6*t)+.014*cos(6*a)
        f=1.68*sin(7*a+5*t)+1.31*sin(5*a-t)+.96*sin(11*a+6*t)
        f+=gauss((t-.418)/.207)*(4.14*sin(q*62)+2.41*sin(q*112))*(.41+.6*max(0,cos(a)))
        f+=gauss((t-.151)/.104)*(2.47*sin(q*87)+.92*cos(q*118))
        f+=3.08*sin(11*a+3*t)*gauss((t-.68)/.21)
        f*=.29+.71*sin(pi*t)**.55
        base=V((x,y,z))+(w+f)*sin(a)*transverse-(h+f)*cos(a)*longitudinal
        normal=transverse*sin(a)-longitudinal*cos(a)
        if t<.42:
            # Lift the hem over both raised thighs. Keep piping on the relaxed envelope.
            zoff=(9*gauss((base.x-47)/46)+12*gauss((base.x+74)/49))*ease((-base.y-66)/59)
            base.z+=zoff*(1-ease(t/.41))
            if base.y<-89:
                p,n,_,_=knee.find_nearest(base)
                gap=(base-p).dot(n)
                base+=n*(.5*(3.71-gap+sqrt((gap-3.71)**2+2.46)))*ease((-base.y-89)/29)
        return base+normal*dr
    begin('25 • Gathered printed tee')
    tee=checkpatch(torso,82,104,lambda i,j:(i*5.02,j*2.36),3.1)
    begin('26 • Bound neck and hem')
    for t,d in [(.021,.021),(.966,.034)]:
        grid([[torso(i,t+v,r) for i in steps(88)] for v,r in [(-d,-1),(-d,1.83),(-d*.81,2.54),(d*.82,2.54),(d,1.87),(d,-1)]],rib,False)
        stroke(hem,lambda i:torso(i,t+.62*d,2.59),.59,91)
        if t>.5:stroke(cloth,lambda i:torso(i,1,1),2.52,94)
    end()
    begin('27 • Neck and tendons')
    def neck(z,x,y,w,d,a,t):
        f=1.1*cos(6*a+.71*t)+1.36*gauss((t-3.1)/.61)*cos(a)
        return x+(w+f)*sin(a),y-(d+f)*cos(a),z
    lathe(skin,[(364,-45,58,37,33),(395,-51,73,42,40),(413,-56,84,32,30),(430,-62,91,28,29),(448,-67,96,29,29),(463,-72,101,33,33),(487,-77,105,27,28)],52,5,neck)
    end()
    # Sleeves are independent cut pieces with a rolled double row of thread.
    sleeves={}
    for s in [-1,1]:
        path=([(-105,60,381,24),(-129,56,382,38),(-150,47,380,38),(-169,33,373,33),(-184,18,367,32.4)] if s<0 else
              [(7,52,376,24),(34,48,370,37),(60,39,357,35),(80,30,345,33),(97,13,333,31.9)])
        p=curve(path,9)
        basis=[sectionFrame(p,i,Y) for i in range(len(p))]
        def sleeve(t,h,dr=0):
            i=round(h*(len(p)-1))
            d,u,v=basis[i]
            a=t*tau+pi*.53*s
            f=(1.77*sin(6*a+2*h)+1.11*sin(9*a-6*h)+2.2*cos(21*h+4*a)*gauss((h-.66)/.27))*(1-.7*ease((h-.69)/.3))
            return V(p[i][:3])+(u*cos(a)+v*sin(a))*(p[i][3]+f+dr)
        begin('28 • Short sleeve '+str(s))
        sleeves[s]=checkpatch(sleeve,56,len(p)-1,lambda i,j:(1.97*i,.91*j),3.2)
        begin('29 • Cuff '+str(s))
        grid([[sleeve(t,j/36,r) for t in steps(56)] for j,r in [(32,0),(32,2.07),(33,2.35),(36,2.35),(36,-1.55)]],cloth,False)
        stroke(hem,lambda t:sleeve(t,33/36,2.37),.61,59)
        stroke(rib,lambda t:sleeve(t,1,1.31),1.26,61)
        end()

    group('06  /  Upholstery')
    begin('30 • Beech feet')
    for s in [-1,1]:
        for t in [-1,1]:
            lathe(wood,[(0,229*s,28+138*t,17,17),(1,229*s,28+138*t,17.8,17.8),(33,229*s,28+138*t,21,21),(38,229*s,28+138*t,21,21)],38,3,lambda z,x,y,w,h,a,i:(x+w*pw(sin(a),.38),y-h*pw(cos(a),.38),max(0,z)))
    end()
    begin('31 • Apron and back frame')
    boxpatch(velvet,(0,25,83),261,171,53,.115,.19)
    boxpatch(velvet,(0,191,227),205,40,176,.159,.24)
    end()
    for s in [-1,1]:
        begin('32 • Arm pedestal '+str(s))
        boxpatch(suede,(s*224,17,159),45,174,128,.14,.23)
        end()
    def roll(s,y,a,k,r=0):
        x=s*225+sin(a)*(58*k+r)
        z=287+cos(a)*(51*k+r)
        z-=(13.82*gauss((y+49)/71)+12.78*gauss((y+127)/49)+7.61*gauss((y+163)/11))*min(1,k/.77)*max(0,cos(a))**3 if s<0 else 0
        z+=k*(.89*sin(8*a+.021*y)+.47*cos(17*a+.042*y))
        return V((x,y,z))
    for s in [-1,1]:
        begin('33 • Rolled arm '+str(s))
        sections=curve([(-168,.035),(-166,.61),(-163,.88),(-156,.99),(-135,1.02),(-81,1),(-20,1),(57,1.01),(107,1),(148,.97),(159,.68),(160,.15)],5)
        grid([[roll(s,y,a,k) for a in circle(68)] for y,k in sections],suede,True,True)
        end()
        begin('34 • Rolled edge '+str(s))
        stroke(piping,lambda t:roll(s,-161,t*tau,.955,.48),2.17,72)
        for side in [-1,1]:
            tube(piping,[(s*224+side*35,-147,39),(s*224+side*37,-156,71),(s*224+side*37,-156,199),(s*224+side*36,-156,249)],1.85)
        end()

    group('07  /  Gesture')
    wrists={}
    forearms={}
    for s in [-1,1]:
        path=([(-147,43,379,23),(-170,30,372,27),(-195,9,363,27),(-216,-13,353,26),(-226,-34,346,25),(-224,-53,346,23),(-218,-78,342,23),(-211,-104,337,21),(-206,-131,335,18),(-201,-155,342,16.4),(-198,-174,337,15),(-195,-184,319,14.9)] if s<0 else
              [(55,42,360,21),(77,29,345,26),(105,6,327,25),(122,-21,314,24),(129,-47,309,25),(128,-71,311,22),(118,-94,312,19),(108,-119,308,16),(103,-139,298,15),(101,-157,295,14)])
        path=curve(path,5)
        rows=[]
        for i,c in enumerate(path):
            d,u,v=sectionFrame(path,i,X)
            row=[]
            for a in circle(36):
                f=.62*cos(4*a+i*.13)+.51*sin(3*a-i*.12)
                pt=V(c[:3])+(u*cos(a)+v*sin(a))*(c[3]+f)
                if s<0 and -150<pt.y<90 and abs(pt.x+225)<58:
                    h=roll(s,pt.y,math.asin((pt.x+225)/58),1).z
                    pt.z=max(pt.z,h+.29)
                if s>0:
                    q,n,faceID,gap=knee.find_nearest(pt)
                    if n.dot(pt-q)<.41:pt=q+n*.41
                row.append(pt)
            rows.append(row)
        forearms[s]=rows
        wrists[s]=V(path[-1][:3])

    for s in [-1,1]:
        wrist=wrists[s]
        def level(x,y):
            p,_,_,_=knee.ray_cast(V((x,y,450)),-Z)
            if not p:raise RuntimeError((x,y))
            return p.z
        def at(x,t,h):
            if s<0:
                return V((-194+x+5*ease(t/43),-185-11*ease((t+14)/52)+4*ease((t-50)/24)-h,320-t))
            xx=102+x+4*ease(t/44)
            yy=-153-t*1.04
            return V((xx,yy,level(xx,yy)+h+9.65-6*ease((t-24)/35)))
        def digit(pts):return [(*at(x,t,h),r) for x,t,h,r in pts]
        begin('36 • Arm and relaxed hand '+str(s))
        grid(forearms[s],skin,True,True)
        grid([[at(x+w*sin(a),t,h+d*cos(a)) for a in circle(32)] for t,x,h,w,d in curve([(-7,0,-1,11,10),(0,0,0,15.2,12.1),(9,0,0,17,13),(22,0,0,21,13),(31,0,0,22,11),(39,0,-1,19,8),(44,0,-3,14,4)],4)],skin,True,True)
        tips=[]
        for j in range(4):
            x=18.1-12.06*j
            if s>0:x=-x
            length=[74,79,75,65][j]-(4 if s>0 else 0)
            bend=1 if s<0 else .23
            r=5.42-.28*j
            p=[(x*.79,22,-1,r*1.23),(x*.93,33,2,r*1.11),(x*1.02,41,2.2,r*.92),
               (x*1.12,.52*36+.48*length,1.8,r*.99),(x*1.16,length-10,0,r*.84),
               (x*1.13,length-4,-3*bend,r*.84),(x*1.14,length-1,-5*bend,r*.74),(x*1.14,length+1,-6*bend,r*.31)]
            tube(skin,digit(p),n=12)
            tips.append((at(x*1.13,length-5,-2*bend),V((0,-1,-.28)) if s<0 else V((0,-.13,1))))
        p=([(10,8,-4,9),(17,16,-6,8.1),(22,23,-11,7.46),(25,31,-13,6),(26,38,-14,5.51),(26,42,-14,4.44),(26,44,-14,1.76)] if s<0 else
           [(-9,5,-2,8.5),(-18,11,-3,8),(-23,18,-3,7.22),(-28,24,-2,6.72),(-31,32,-3,6.16),(-33,38,-3,5.1),(-33,41,-3,2)])
        tube(skin,digit(p),n=14,s=4)
        tips.append((at(*p[4][:3]),V((.9,-.51,-.12)) if s<0 else V((-.39,-.23,1))))
        fused=meld(1.175,7)
        if s>0:
            for vert in fused.data.vertices:
                pt=vert.co/U
                if pt.y>-129:continue
                z=level(pt.x,pt.y)+.35
                pt.z+=.5*(z-pt.z+sqrt((z-pt.z)**2+.12))
                vert.co=pt*U
            fused.data.update()
        if s<0:
            rollmesh=surface(next(o for o in sc.objects if o.name.startswith('33') and o.name.endswith('-1')))
            for vert in fused.data.vertices:
                pt=vert.co/U
                q,n,_,dist=rollmesh.find_nearest(pt)
                gap=.39+2.48*gauss((q.y+161)/7.34)
                if pt.y>-159 and n.z>.3 and n.dot(pt-q)<gap and dist<12:
                    pt=q+n*gap
                    vert.co=pt*U
            fused.data.update()
        hand=surface(fused)
        begin('37 • Nails '+str(s))
        for j,(p,n) in enumerate(tips):
            n.normalize()
            hit,v,_,_=hand.ray_cast(p+n*16,-n)
            if hit is None:raise ValueError((j,s,p))
            w=2.9-j*.17 if j<4 else 3.48
            sphere(nail,hit-v*.38,(w,1.21*w,.75),surfrot(v),n=16,h=8)
        end()

    b.context.view_layer.update()
    body=surface(trousers,tee,next(o for o in sc.objects if o.name.startswith("26")))
    back=surface(*[o for o in sc.objects if o.name[:2] in ['01','02','08','09','10','25','26','27','28','29','36']])
    group('08  /  Cushions')
    def depression(samples):
        # Soft minimum envelope, spread the weight beyond contact patches.
        p=np.array(samples)
        h=p.copy()
        for _ in range(15):
            pad=np.pad(h,1,mode='edge')
            h=np.maximum(p,(pad[2:,1:-1]+pad[:-2,1:-1]+pad[1:-1,2:]+pad[1:-1,:-2])*.248)
        return h
    def fill(backrest):
        n,m=(132,82) if backrest else (114,97)
        field=[]; dents=[]
        for j in steps(m):
            row=[];depth=[]
            for i in steps(n):
                u,v=2*i-1,2*j-1
                f=max(0,1-u**2)**.36*max(0,1-v**2)**.36
                if backrest:
                    x=(195+30*ease((j-.25)/.37))*u*(1-.063*v**14)
                    z=338+130*v*(1-.076*u**14)+5.81*cos(4.41*u+.84)*j
                    y=138+24*v-63*f
                    y+=8.21*sin(.098*x-.069*z)*gauss((z-327)/77)+8.2*sin(.097*z+.043*x)*gauss((x+79)/120)
                    y+=2.1*cos(.137*x-.069*z)+5.6*sin(.098*x-.139*z+.68*sin(x*.06))*gauss((z-407)/53)
                    p,_,_,_=back.ray_cast(V((x,257,z)),-Y)
                    depth.append(max(0,p.y-y+2.48) if p else 0)
                else:
                    x=181*u*(1-.05*v**14)
                    y=-6+177*v*(1-.056*u**14)
                    z=176+41*f+6.21*cos(.123*x-.053*y)*gauss((y+128)/56)
                    p,_,_,_=body.ray_cast(V((x,y,65)),Z)
                    depth.append(max(0,z-p.z+1.64) if p else 0)
                row.append(V((x,y,z)))
            dents.append(depth)
            field.append(row)
        data=depression(dents)
        for j,row in enumerate(field):
            for i,pt in enumerate(row):
                pt+=(Y if backrest else -Z)*data[j,i]
        def perimeter(f):
            return (f[0][:-1]+[r[-1] for r in f[:-1]]+f[-1][:0:-1]+[r[0] for r in f[:0:-1]])
        ring0=perimeter(field)
        def edge(pt,d,r):
            x,y,z=pt
            if backrest:return V((x*(1+r*.061),y*(1-d)+208*d,340+(z-340)*(1+r*.116)))
            return V((x*(1+r*.061),-6+(y+6)*(1+r*.076),z*(1-d)+109*d))
        begin('39 • Shoulder cushion' if backrest else '38 • Seat cushion')
        grid(field,suede,False)
        grid([[edge(p,d,r) for p in ring0] for d,r in [(0,0),( .15,1.01),(.43,1.42),(.76,1.2),(.98,.36),(1,0)]],suede,True,False,True)
        # Planar underside only needs a support loop and a radial fan.
        center=V((0,208,340) if backrest else (0,-6,109))
        loop=[edge(pt,1,0) for pt in ring0]
        grid([loop,[center.lerp(pt,.91) for pt in loop]],suede,True,False,True)
        first=len(verts)-len(loop)
        tip=len(verts)
        verts.append(tuple(center*U))
        for j in range(len(loop)):
            faces.append((first+(j+1)%len(loop),first+j,tip))
            ids.append(idx(suede))
        end()
        begin('41 • Shoulder piping' if backrest else '40 • Seat piping')
        for d,r in [(.165,1.09),(.834,.98)]:
            tube(piping,[edge(p,d,r) for p in ring0+[ring0[0]]],2.11,n=7,s=1)
        end()
    fill(False)
    fill(True)



# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=8 if final else 3;sc.cycles.adaptive_min_samples=3;sc.cycles.adaptive_threshold=.088
sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.transparent_max_bounces=9;sc.cycles.diffuse_bounces=1
sc.render.resolution_percentage=100;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.72,.65,.68,1);nw[1].default_value=.185
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'GeYou.glb'),export_format='GLB',export_apply=True,export_yup=True,export_texcoords=True,export_cameras=False,export_lights=False,export_animations=False)
for m,g in fabrics:
    tree=m.node_tree; nodes=tree.nodes; link=tree.links.new
    p=nodes['Principled BSDF'].inputs
    v=nodes.new('ShaderNodeTexCoord').outputs['Object']
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=151 if m!=skin else 225
    noise.inputs['Detail'].default_value=3.5;link(v,noise.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB');link(noise.outputs['Fac'],mix.inputs[0])
    for k,mul in [(1,1-.44*g),(2,1+.56*g)]:mix.inputs[k].default_value=tuple(c*mul for c in m.diffuse_color[:3])+(1,)
    link(mix.outputs[0],p['Base Color'])
    grain=nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=(340 if m in (suede,velvet) else 580);grain.inputs['Detail'].default_value=2;link(v,grain.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.53*g;bump.inputs['Distance'].default_value=.00113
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
    aim(o,(0,0,.78))
lamp('Key',(2.35,-2.73,4.09),176,1.96,(1,.9,.81))
lamp('Fill',(-2,-3,1.8),39,2.34,(.82,.88,1))
lamp('Silk',(-1.63,.66,2.42),230,1.26,(1,.64,.36))
lamp('Crown',(1.8,2.3,3.6),149,2.14,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-125,-125,0),(125,-125,0),(125,125,0),(-125,125,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','9f7275',.87))
ground=floor.materials[0].node_tree
gp=ground.nodes['Principled BSDF'].inputs
gp['Emission Color'].default_value=(.446,.254,.258,1)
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
        b.ops.wm.save_as_mainfile(filepath=str(D/'GeYou.blend'),compress=True)
    if MODE=='model':return
    b.ops.render.render(write_still=True)

if MODE=='trim':
    view('.runs/waist',-24,2,(0,-151,270),258,602,461)
    view('.runs/arm',-32,1.58,(-192,-110,314),249,493,485)
elif MODE=='test':
    view('.runs/full',-20,1.15,(0,-49,260),836,753,653)
    view('.runs/grip',-32,1.58,(-201,-133,306),181,493,487)
    view('.runs/chin',-21,1.74,(-89,104,490),205,513,516)
elif MODE=='head':
    view('.runs/face',-24,.74,(-79,107,496),161,541,540)
    view('.runs/profile',76,.59,(-79,107,496),162,460,460)
elif MODE=='draft':
    view('.runs/main',-20,1.15,(0,-49,260),836,722,632)
    view('.runs/side',90,.81,(0,-65,271),755,563,498)
    view('.runs/back',180,.74,(0,-49,271),713,532,485)
elif MODE=='fit':
    view('.runs/rest',-38,2.5,(-201,-133,301),215,518,480)
    view('.runs/knee',4,3.4,(96,-167,289),208,546,464)
    view('.runs/hair',-75,.87,(-77,92,446),267,518,480)
elif final:
    view('GeYou_Studio',-20,1.15,(0,-49,260),836,1584,1360,True)
    if MODE=='model':sys.exit(0)
    # A sheet of three stills, all using the same sculpt and projection scale.
    import numpy as np
    from tempfile import TemporaryDirectory
    sc.cycles.samples=6
    w,h=836,768
    panels=np.empty((h,w*3,4),np.float32)
    with TemporaryDirectory(dir=D/'.runs') as scratch:
        for i,(a,x,y) in enumerate([(0,0,-55),(90,0,-65),(180,0,-55)]):
            key=Path(scratch)/str(i)
            view(str(key),a,.74,(x,y,261),738,w,h)
            im=b.data.images.load(str(key)+'.png',check_existing=False)
            pixels=np.empty(w*h*4,dtype=np.float32)
            im.pixels.foreach_get(pixels)
            panels[:,w*i:w*(i+1)]=pixels.reshape((h,w,4))
            b.data.images.remove(im)
    out=b.data.images.new('Front, side and back',width=w*3,height=h,float_buffer=False)
    out.pixels.foreach_set(panels.ravel())
    out.file_format='PNG'
    out.filepath_raw=str(D/'GeYou_Views.png')
    out.save()
    sc.cycles.samples=10
    view('GeYou_Detail',-22,1.12,(-101,64,434),352,1256,1136)

