"""还是喝一口吧 · static portrait. Chae Hyung-won, Blender 4.5 LTS, background process only.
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
U=.00182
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
skin=paint('Apricot','ecad8a',.51,0,.13)
warm=paint('Coral','b9664c',.5)
crease=paint('Dimple','9d4d3b',.55)
ear=paint('Ear','ca7659',.55)
nail=paint('Shell','efb49c',.4)
lip=paint('Upper lip','af6153',.45)
lip2=paint('Lower lip','d77868',.45)
line=paint('Lip line','632d25',.61)
ink=paint('Eyelash','361f19',.61)
brow=paint('Brows','58311f',.59)
pupil=paint('Pupil','1c1112',.51)
iris=paint('Hazel iris','734027',.54)
amber=paint('Iris flecks','ac7240',.43)
sclera=paint('Sclera','ffede1',.47)
glint=paint('White','ffffff',.26)
hair=paint('Walnut','40241a',.46)
lock=paint('Sable','5d3523',.47)
silk=paint('Chestnut','86533a',.45)
dark=paint('Umber','321d19',.5)
silver=paint('Pewter','ccc2b9',.33,.86)
gun=paint('Black steel','2d2526',.38,.56)
cloth=paint('Toffee fleece','be8863',.66,0,.36)
rib=paint('Rib knit','a87251',.62,0,.27)
edge=paint('Binding','d69971',.63,0,.23)
seam=paint('Shadow','74462e',.68)
zipper=paint('Antique zip','ac825d',.36,.62)
shirt=paint('Undershirt','fff0d8',.66,0,.15)
plaid=paint('Cocoa tweed','ffffff',.72)
welt=paint('Twill seams','39221c',.64)
cocoa=paint('Coat facing','583728',.68,0,.42)
horn=paint('Tortoise buttons','2b1916',.36)
pants=paint('Coal wool','29242a',.64,0,.39)
cord=paint('Tonal piping','19151c',.61)
white=paint('Chalk leather','f4e8d9',.44,0,.12)
mist=paint('Cream','eadccb',.51)
trim=paint('Nubuck','c9b7aa',.6)
rubber=paint('Crepe rubber','d6bfaa',.62)
lace=paint('Lace','fff7e9',.61)
seat=paint('Espresso leather','372d34',.53,0,.29)
pad=paint('Leather piping','211a20',.49)
bronze=paint('Dark bronze','514341',.34,.59)
mic=paint('Powder coating','292229',.56,.35)
black=paint('Rubber foot','151214',.61)
meshwire=paint('Nickel grille','b0a6a1',.42,.76)
table=paint('Cafe top','604c45',.44,.19)
jade=paint('Emerald straw','02766a',.36)
jade2=paint('Wall of straw','034e43',.4)
tea=paint('Black tea','692704',.28)
toptea=paint('Liquid surface','a24a0a',.19)
def clear(name,h,alpha,r):
    m=paint(name,h,r)
    m.diffuse_color[3]=alpha
    m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=alpha
    m.surface_render_method='DITHERED'
    return m
pet=clear('Clear cup','ffebdf',.055,.2)
rim=clear('Rolled rim','fff8f1',.29,.19)
ice=clear('Ice','ffc469',.66,.18)
dew=clear('Condensation','ffdfc3',.24,.19)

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

group('01  /  Side glance')
head=pose((-13,-21,725),('Z',.145),('Y',-.202),('X',-.051))
xf=head
begin('01 • Cheeks, nose and taper of jaw')
skull=[(-67,2,-30,2),(-65,12,-28,14),(-61,18.3,-23,25),(-54,25,-17,31.7),(-45,32,-9,39),(-35,37,-4,45),(-17,42,0,51),(-3,43,1,51.7),(16,44,2,54),(34,44,4,52),(49,40,5,47),(61,31,6,37),(69,15,6,18),(71,2,5,3)]
def relief(x,z):
    a=abs(x)
    def f(c,h,w,d):return exp(-((a-c)/w)**2-((z-h)/d)**2)
    return (3.49*f(23,-14,15,11)-3.83*f(18,1,11,6.7)+3.02*f(18,12,14,6.2)
      +7.2*f(0,-9,5.2,21)+11.68*f(0,-20,6.18,6.3)+6.65*f(6.07,-21.8,3.22,3.72)
      -1.57*f(0,-26.56,5.3,1.87)+.73*f(2.14,-29.7,1.42,3.82)
      +4.21*f(1,-39,18,11)-1.55*f(0,-49,10,3)+4.02*f(0,-57,12,8)
      -1.46*f(15,-41,2.8,4.1))
def fy(x,z):
    _,w,cy,d=pick(skull,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
rows=[]
for t in steps(155):
    z=-67+138*t
    _,w,cy,d=pick(skull,z)
    rows.append([(w*sin(a),cy-d*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z) for a in circle(192)])
grid(rows,skin,True,True)
end()
def trace(m,data,offset=.19,n=8,flat=.72,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(data,s)],n=n,s=1,axis=Y,flat=flat)
begin('02 • Helix, concha and earring studs')
for s in [-1,1]:
    sphere(skin,(s*43.8,-.74,-10),(6.48,6.62,14.16),rot('Y',s*.212),26,16)
    sphere(ear,(s*44.8,-5.7,-9),(4.36,2.1,9.47),rot('Y',s*.2))
    tube(skin,[(s*(x+2.5),y,z,r) for x,y,z,r in [(38,-6,-6,1.16),(41,-6,1.6,1.98),(46,-4,3,1.8),(48,-4,-1,1.7),(47,-4,-11,1.66),(44,-5,-19,2.1),(41,-5,-22,2.68),(38,-6,-19,1.65)]],n=10)
    tube(skin,[(s*(x+2.5),y,z,r) for x,y,z,r in [(40.2,-7.3,-16,1.58),(44,-7.6,-11,1.39),(43.5,-7,-5,1.12),(46,-7,-2,.14)]])
    sphere(skin,(s*39.8,-7,-11),(2.84,1.83,3.61))
end()
begin('03 • Cupid bow, vermilion and lip seal')
for s in [-1,1]:
    trace(line,[(s*2.55,-24.12,.05),(s*4.24,-23.59,.98),(s*6.28,-23.55,1.01),(s*7.59,-24.16,.05)],.39)
    trace(warm,[(s*8.17,-20.61,.03),(s*9.12,-22.6,.35),(s*8.19,-24.37,.18),(s*5.24,-25.17,.03)],.16)
def lips(t,j,side):
    x=14.57*t
    w=max(.001,1-t*t)**.78
    z=-39.62+.62*t+.57*w-.37*gauss(t/.17)
    z+=side*w*(1.61*gauss(t/.16)+j*(4.47+.84*gauss((abs(t)-.28)/.16) if side==1 else 5.43))
    bulge=(3.26+1.58*gauss(t/.29))*(1-j)+2.92*sin(pi*j)**.87
    return V((x,fy(x,z)-.08-w*bulge,z))
for s,m in [(1,lip),(-1,lip2)]:
    patch(m,lambda i,j:lips(s*(2*i-1),j,s),52,13)
    tube(line,[(*lips(s*(.095+.905*t),0,1),.081+.31*(1-t)**.41) for t in steps(28)],s=1,n=7)
patch(line,lambda i,j:lips(.64*i-.32,0,-1).lerp(lips(.64*i-.32,0,1),j)+Y*.38,26,4)
end()
sip=head@((lips(0,0,1)+lips(0,0,-1))*.5)
for s in [-1,1]:
    begin('04 • Eyes and lids '+str(s))
    # Curved white, limbal ring, iris and eyelid share a corneal profile.
    def eye(t,k,d=0):
        a=t*2-1; w=max(.0001,1-a*a)**.79
        x=s*(18.55+10.94*a)
        base=.35+.57*a+.14*s
        z=base+w*(-3.12+6.84*k)
        return V((x,fy(x,z)-.25-w*(1.56+1.84*sin(k*pi))+d*(-1),z))
    patch(sclera,lambda i,j:eye(i if s>0 else 1-i,j),44,16)
    for m,w,h,depth in [(ink,4.91,5.05,.114),(iris,4.39,4.5,.219),(pupil,3.11,3.24,.29)]:
        def disc(i,j):
            a=(i*2-1)*w
            t=.49+s*(4.52+a)/21.88
            top=eye(t,1).z;bot=eye(t,0).z
            height=h*sqrt(max(.0001,1-(a/w)**2))
            center=.89+.14*s
            z=max(bot,center-height)*(1-j)+min(top,center+height)*j
            return eye(t,(z-bot)/(top-bot),depth)
        patch(m,disc,32,12)
    for t,k,r in [(.49+s*.139,.64,.721),(.49+s*.28,.33,.214)]:
        sphere(glint,eye(t,k,.49),(r,.64*r,r),n=12,h=8)
    for k,m,r,d in [(0,skin,.73,.03),(1,skin,1.05,.09),(0,warm,.178,.53),(1,ink,.71,.74)]:
        tube(m,[(*eye(t,k,d),.051+(r+.13*(t-.4))*sin(pi*t)**.54) for t in steps(28)],n=10,s=1)
    for lower in [False,True]:
        def lid(i,j):
            t=i if (s<0)==lower else 1-i
            p=eye(t,0 if lower else 1)
            z=p.z+(-3.21 if lower else 3.38)*j
            return (p.x,fy(p.x,z)-.03-((fy(p.x,p.z)-p.y)+.08)*(1-j)**1.8,z)
        patch(skin,lid,30,9)
    trace(warm,[(s*7.74,.5,.07),(s*11,5,.44),(s*16,7.28,.46),(s*21,7.12,.46),(s*26,4,.09)],.18)
    trace(skin,[(s*10,-3,.04),(s*15,-4.71,.57),(s*21,-3.72,.43),(s*25,-1.41,.065)],.06)
    end()
    begin('05 • Angled brows '+str(s))
    front=[(6,12.67+s*.37,.5),(8,13.09,1.86),(14,14.4+s*.48,2.07),(21,14.84+s*.51,2.22),(25,14.11+s*.48,1.49),(31,11.43+s*.41,.081)]
    trace(brow,[(s*x,z,r) for x,z,r in front],.41,10,.53)
    for j in range(7):
        x=6+j*.88;z=12.12+j*.18
        trace(brow,[(s*x,z,.051),(s*(x+.64),z+1.31,.31),(s*(x+2.1),z+2.79,.06)],.57,6)
    end()

group('02  /  Curtain waves')
begin('06 • Crown, temples and nape')
def scalp(a,t,dr=0):
    A=abs((a+pi)%tau-pi)
    b=.51-1.28*ease((A-.52)/1.36)-.71*ease((A-1.55)/.91)
    b+=.055*cos(a*9)
    p=b+(pi/2-.013-b)*t
    r=1+.027*cos(15*a+4*t)+.021*sin(7*a+3*t)+.013*cos(29*a-5*t)
    r+=dr/51-.08*(1-ease(t*10))
    return V(((50.7*r)*sin(a)*cos(p),3-(59.2*r)*cos(a)*cos(p),11+61.3*r*sin(p)))
grid([[scalp(a,t) for a in circle(162)] for t in steps(44)],hair,True,False)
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
            f=radius*(1+.049*cos(9*a+2*t)+.06*cos(5*a-3*t))
            return V(c[:3])+f*(v*cos(a)*depth+w*sin(a))
        rows.append([at(a) for a in circle(18)])
        path.append([at(pi+(j-(detail-1)/2)*.39+.14*sin(5*t)) for j in range(detail)])
    grid(rows,m,True,True)
    for j in range(detail):
        r=R(.26,.54)
        tube(rng.choice([hair,silk,dark,lock,silk]),[(*q[j],.044+r*sin(pi*k/(len(p)-1))**.66) for k,q in enumerate(path)],s=1,n=5)
for s in [-1,1]:
    begin('07 • Back layers '+str(s))
    for j in range(8):
        a=1.52+.213*j
        data=[]
        for k,t in enumerate([.98,.8,.59,.41,.27,.12,.03]):
            ang=s*(a+.154*sin(pi*t*2+a)+.04*cos(j*3))
            q=scalp(ang,t,2.61+1.58*sin(t*pi))
            if k==6:q.z-=R(6,16)
            data.append((*q,[3,9,11,10,9,5,.13][k]))
        tress(data,rng.choice([hair,lock,hair]),.69,V((-s*sin(a),cos(a),0)),2,4)
    for j in range(5):
        tress([(s*(44-4*j),12+j*6,21,4.6),(s*(41-4*j),21+j*5,1,9.99),(s*(39-4*j),21+j*4,-23,10.71),(s*(34-4*j),21+j*3,-44,7.1),(s*(27-3*j),13+j*3,-66+1.5*j,.27)],hair,.8,-Y,1)
    end()
    begin('08 • Part and sweeping locks '+str(s))
    def swept(points,m=lock,depth=.71,d=3):
        tress([(s*x,y,z+(2.1 if s>0 else -.8),r) for x,y,z,r in points],m,depth,Y,d+2)
    # Broad waves roll away from the centre, then turn back toward each ear.
    for j in range(5):
        swept([(1,-30+j*11,55,6.6),(11,-37+j*12,68,10.83),(24,-35+11*j,67-j*1.17,13.21),(40,-24+j*10,55-j*1.41,12.82),(51,-15+8*j,38,11.24),(57,-1+j*7,30-j*3.2,7.7),(60,17+j*6,38-j*5.6,.27)],hair if j%2 else lock,.87,2)
    swept([(2,-35,52,4.22),(9,-48,64,10),(24,-50,59,11.8),(36,-44,42,12.44),(50,-32,28,11.56),(60,-15,22,5.36),(64,-4,29,.27)],lock,.92,4)
    swept([(3,-36,50,4),(12,-53,61,8.5),(24,-55,53,9.81),(31,-54,34,10.75),(43,-43,20,10.32),(55,-30,13,6.4),(63,-15,17,.23)],hair,.76,4)
    swept([(35,-30,41,7.5),(46,-30,26,12.4),(50,-19,8,9.05),(44,-15,-2,4.8),(42,-13,-13,.33)],hair,.8,3)
    swept([(34,-40,40,5.3),(40,-41,29,9.36),(48,-30,18,7.84),(53,-14,8,5.26),(51,3,-1,.21)],lock,.81)
    if s<0:
        swept([(2,-41,49,4.65),(11,-57,52,7.14),(18,-58,42,9.21),(22,-59,26,10.72),(34,-52,14,7.22),(44,-42,7,4.52),(53,-26,8,.22)],hair,.8,4)
        swept([(4,-49,50,3.69),(12,-56,42,5.74),(14,-58,26,5.74),(10,-60,16,3.13),(4,-60,10,.13)],lock,.74,2)
        swept([(15,-55,47,3),(21,-61,29,5.49),(28,-59,16,4.28),(38,-50,9,2.62),(44,-41,12,.14)],lock,.72,2)
    else:
        swept([(2,-40,47,4.26),(9,-53,52,6.86),(19,-58,43,7.32),(25,-56,29,7.62),(35,-49,20,6.06),(48,-32,12,.28)],hair,.79)
        swept([(7,-53,48,3.33),(16,-59,40,4.99),(23,-59,26,4.49),(24,-60,15,2.29),(21,-58,10,.16)],lock,.72,2)
    # Tapered flyaways pick up the warm rim without covering the eye.
    for j in range(3):
        q=j*2.7
        tube(silk if j==0 else lock,[(s*x,y,z,r) for x,y,z,r in [(4,-45,55,.12),(12,-57-q*.23,63-q,.41),(25,-61,53-q,1.08-j*.21),(36,-54,37-q,.75),(49,-42,25-q,.53),(59,-34,25-q,.39),(63,-24,31-q,.048)]],s=5,n=6)
    end()
xf=I

if MODE!='head':
    group('03  /  Iced tea')
    cup=V((17.5,-124,636))
    # An open lid and hollow tube share the same centreline.
    origin=sip+head.to_3x3()@V((0,-1.41,-.33))
    direction=(cup-origin).normalized()
    print('Drink',origin,cup,direction)
    xf=pose(cup)
    def radius(z):return 27.25+.085*z
    begin('10 • Cold cup wall')
    profile(pet,[(-78,19.74),(-77,20.43),(-74,20.96),(-42,23.68),(-3,27.02),(-2.3,27.43),(-2.33,26.65),(-5,26.31),(-42,23.19),(-74,20.49),(-76,19.81)],68,2)
    end()
    begin('11 • Raised lip and rolled foot')
    ring(rim,-76.94,20.11,.84,56)
    ring(rim,-4.02,27.71,1.26,66)
    ring(rim,-.43,28.53,1.15,66)
    ring(pet,-6.81,27.54,.77,56)
    end()
    begin('12 • Perforated lid')
    # Slit surrounds an oblique section of the straw. Every row leaves a real hole.
    def lid(a,z,r):
        return V((sin(a)*r,-cos(a)*r,z))+V((direction.x,direction.y,0))*(z/direction.z)*max(0,1-(r-2.91)/12)
    grid([[lid(a,z,r) for a in circle(68)] for r,z in [(29.54,-5.6),(29.61,-4.32),(29.18,-.33),(27.56,1.17),(25.1,1.28),(24.8,2.49),(23.49,3.36),(21.85,2.42),(17.9,.42),(3.29,.29),(2.86,.54),(2.823,.12),(2.85,-.48),(3.17,-.6),(18,-.41),(23,2.23),(26,.34),(28.36,-.28),(28.7,-5.12)]],rim)
    end()
    begin('13 • Amber tea')
    profile(tea,[(-75.77,19.23),(-75.31,19.98),(-72.7,20.37),(-37,23.56),(-20,24.91),(-18.74,24.42)],64,2)
    profile(toptea,[(-19,24.72),(-18.46,24.86),(-18.44,24.38),(-18.79,23.8)],64,2)
    end()
    begin('14 • Floating ice')
    xf0=xf.copy()
    for i in range(6):
        a=1.22+i*.899
        xf=xf0@pose((15*sin(a),-15*cos(a),R(-20,-14)),('Z',a+R(-.36,.36)),('Y',R(-.44,.44)),('X',R(-.43,.43)))
        boxpatch(ice,(0,0,0),R(4.8,6.02),R(4.53,5.84),R(5.37,7.21),.21,.39)
    xf=xf0
    end()
    begin('15 • Beads of condensation')
    for i in range(182):
        a=R(-1.84,1.95);z=R(-73,-9);r=R(.206,.753)
        if (z>-58 and a>-.652) or z>-14:continue
        sphere(dew,(radius(z)*sin(a),-radius(z)*cos(a),z),(r,r,r*R(1,1.51)),n=7,h=5)
    end()
    begin('16 • Continuous green straw')
    xf=pose(origin)@surfrot(direction).to_4x4()
    length=(cup-origin).length+29
    grid([[(r*sin(a),-r*cos(a),t) for a in circle(32)] for t,r in [(0,1.76),(.13,2.02),(.38,2.12),((cup-origin).length-4,2.12),((cup-origin).length,2.12),((cup-origin).length+4,2.12),(length-.15,2.12),(length,2.05),(length,1.78)]],jade)
    grid([[(1.78*sin(a),-1.78*cos(a),t) for a in circle(32)] for t in [length,0]],jade2)
    end()
    xf=I

if MODE not in ('head','cup'):
    group('04  /  Chair')
    begin('17 • Soft cushion')
    boxpatch(seat,(0,-10,265.5),141,132,16.5,.195,.4)
    end()
    begin('18 • Seat welt and support rails')
    for z in [251,261]:
        tube(pad,[(141.1*pw(sin(a),.4),-10-132.11*pw(cos(a),.4),z) for a in circle(86)+[tau]],1.46,n=8,s=1)
    boxpatch(gun,(0,-10,246),139,130,6,.08,.41)
    for s in [-1,1]:
        tube(bronze,[(s*123,88,238),(s*127,105,275),(s*128,127,370),(s*125,139,446)],6.86,n=13)
        for f in [-1,1]:
            tube(bronze,[(s*136,f*128-10,5,6.91),(s*135,f*126-10,29,6.67),(s*118,f*109-10,249,7.25)],n=16,s=4)
        tube(gun,[(-130,s*117-10,119),(130,s*117-10,119)],4.91,n=12)
    xf=pose((0,132,366),('X',-.11))
    boxpatch(seat,(0,0,0),133,13.5,91,.17,.36)
    for s in [-1,1]:
        tube(pad,[(s*127,5,-80),(s*132,2,-54),(s*132,1,45),(s*129,1,78),(s*121,1,88),(s*101,1,90),(s*73,1,91),(0,1,91)],1.35,n=7)
    end()
    xf=I
    begin('19 • Four rubber feet')
    for s in [-1,1]:
        for f in [-1,1]:
            xf=pose((s*136,f*128-10,0))
            grid([[(r*sin(a),-r*cos(a),z) for a in circle(20)] for z,r in [(0,6.8),(.71,7.49),(11.27,7.31),(12,7.02)]],black,True,True)
    end()
    xf=I
    group('05  /  Side table and microphone')
    tablePos=V((-238,-42,0))
    xf=pose(tablePos)
    begin('30 • Table pedestal and rim')
    grid([[(r*sin(a),-r*cos(a),z) for a in circle(72)] for z,r in [(0,62),(1,64.2),(8.86,64.2),(10,63.41),(11,61),(11.12,8.74),(12.7,8.32),(385,8.32),(386,10.69),(387,74.2),(388,75.46),(397.89,75.5),(399,74.9),(400,73.5)]],bronze,True,True)
    ring(silver,398.48,74.41,.7,69)
    profile(table,[(399,73),(399.7,73.39),(400.61,73.18),(401,72.56)],78,2)
    end()
    # Compute the angle where both the grille and butt rest on the table.
    incline=.091
    def micframe(a):
        return pose(tablePos+V((-38,0,418)),('Y',pi/2+a))
    def shaft():
        begin('31 • Handle and end stop')
        profile(mic,[(8,12.84),(16,12.37),(24,11.21),(33,10.67),(78,8.76),(83,8.14),(86,7.39),(88,6.04)],36,3)
        ring(black,83,8.1,.93)
        for z in [21,24]:ring(black,z,11.52,.76)
        ring(bronze,16,12.45,.91)
        return end()
    def grille():
        begin('32 • Braided microphone grille')
        sphere(gun,(0,0,0),(16.19,16.19,16.09),n=40,h=20)
        for sign in [-1,1]:
            for j in range(27):
                phase=tau*j/27
                def braid(t):
                    b=(t-.5)*2.82
                    a=phase+sign*1.47*b
                    r=16.46+.152*sin(27*2.94*b)*sign
                    return (r*sin(a)*cos(b),-r*cos(a)*cos(b),r*sin(b),.13+.36*cos(b))
                tube(meshwire,[braid(t) for t in steps(38)],s=1,n=5)
        ring(meshwire,0,16.49,.87,64)
        ring(silver,9,13.82,.82,48)
        sphere(meshwire,(0,0,-16.19),(2.62,2.62,.6),n=14,h=6)
        return end()
    xf=I
    objs=[shaft(),grille()]
    for _ in range(6):
        frame=micframe(incline)
        low=[min((frame@(v.co/U)).z for v in o.data.vertices) for o in objs]
        incline+=(low[0]-low[1])/85
    for o in objs:
        for v in o.data.vertices:
            v.co=((frame@(v.co/U))+V((0,0,401.009-min(low))))*U
        o.data.update()
    xf=I

    group('06  /  Seated silhouette')
    begin('20 • Flannel trousers')
    lathe(pants,[(270,0,-3,41,61),(281,0,-4,76,80),(307,0,-6,90,91),(351,0,-6,91,78),(375,0,-3,78,62),(399,0,-4,66,55)],48,4)
    def sectionFrame(path,i,base=X):
        d=(V(path[min(len(path)-1,i+1)][:3])-V(path[max(i-1,0)][:3])).normalized()
        u=(base-d*base.dot(d)).normalized()
        return d,u,d.cross(u)
    lower={}
    for s in [-1,1]:
        leg=[(41*s,32,341,44,49),(47*s,-14,339,55,59),(57*s,-63,337,55,58),(76*s,-115,341,52,57),(93*s,-161,345,50,54),(104*s,-195,345,48,50),(110*s,-218,335,46,47),(111*s,-230,310,43,43),(107*s,-233,272,40,40),(102*s,-235,215,38,39),(93*s,-238,150,36,37),(85*s,-242,94,34,36),(81*s,-245,60,34,35)]
        if s<0:
            leg=[(x+38*ease((i-7)/5),y-22*ease((i-7)/5),z,w,h) for i,(x,y,z,w,h) in enumerate(leg)]
        p=curve(leg,6)
        rows=[]
        for i,c in enumerate(p):
            t=i/(len(p)-1)
            d,u,v=sectionFrame(p,i)
            row=[]
            for a in circle(50):
                f=.94*sin(7*a+5*t+.31*s)+.76*sin(4*a-7*t)+.56*cos(11*a+12*t)
                f+=2.75*sin(78*t+3*a+1.5*sin(3*a+.79))*gauss((t-.48)/.151)*(.29+.71*max(0,sin(a)))
                f+=2.32*cos(73*t-1.8*sin(3*a+s))*gauss((t-.18)/.144)
                f+=1.21*sin(67*t+5*a)*gauss((t-.91)/.059)
                pt=V(c[:3])+(c[3]+f)*cos(a)*u+(c[4]+f)*sin(a)*v
                row.append(pt)
            rows.append(row)
        grid(rows,pants,True,True)
        lower[s]=rows
    trousers=meld(2.62,4)
    for vert in trousers.data.vertices:
        pt=vert.co/U
        if pt.z>365:
            # Seated fabric turns under the knit waistband.
            rho=math.hypot(pt.x/89,(pt.y+2)/67)
            top=377.7+32*ease((rho-1.21)/.74)+30*ease((.96-rho)/.3)
            pt.z-=.5*((pt.z-top)+sqrt((pt.z-top)**2+4))
        if -156<pt.y<107 and pt.z<296:
            # Flatten the load area of the trousers against the cushion.
            pt.z=max(282,pt.z)+.071*max(0,1-(pt.z-282)/14)
        vert.co=pt*U
    trousers.data.update()
    begin('21 • Pressed hems')
    for s,rows in lower.items():
        for k in [-1,-3]:
            tube(cord,rows[k]+[rows[k][0]],.87,n=6,s=1)
        tube(cord,[r[0 if s==1 else 25] for r in rows[12:]],.57,n=6,s=1)
    end()
    group('07  /  Chalk sneakers')
    shoes={-1:pose((-41,-266,0),('Z',.122)),1:pose((79,-246,0),('Z',.68))}
    for s in [-1,1]:
        xf=shoes[s]
        begin('22 • Sole '+str(s))
        def outsole(a,k,z):
            q=37+77*k*pw(cos(a),.77)
            w=31.72+2.39*sin((q-31)*.053)-2.63*gauss((q-4)/29)
            h=5.74*ease((q-84)/30)+2.32*gauss((q-17)/9)
            return V((w*k*pw(sin(a),.71),-q,z+h))
        for m,prof in [(rubber,[(.024,0),(.93,0),(.982,.47),(1,2.11),(1,6)]),(mist,[(.97,4),(1.003,4.95),(1.007,13.52),(.99,15.43),(.934,16.66),(.094,16)])]:
            grid([[outsole(a,k,z) for a in circle(86)] for k,z in prof],m,True,True)
        stroke(white,lambda t:outsole(tau*t,.996,14.12),1.12,80)
        stroke(trim,lambda t:outsole(tau*t,1.001,4.61),.69,80)
        end()
        begin('23 • Leather upper and lacing '+str(s))
        lathe(cord,[(31,0,0,21,22),(51,0,0,24,25),(94,0,0,23,24)],36,3)
        last=[(-39,.28,16,29),(-37,13,15,52),(-29,22,14,60),(-18,25.2,13,61),(1,27,12,58),(20,26,11,59),(35,27.1,10,54),(51,28.24,10,43),(71,30.7,12,35),(84,29.54,13,33),(99,24,15,32),(106,17,16,29),(111,9,17,26),(112,.65,19,23)]
        def upper(q,a,dr=0):
            _,w,l,h=pick(last,q)
            return V(((w+dr)*pw(sin(a),.76),-q,(l+h)/2+((h-l)/2+dr)*pw(cos(a),.73)))
        grid([[upper(q,-a) for a in circle(44)] for q in [-39+151*t for t in steps(58)]],white,True,True)
        for side in [-1,1]:
            patch(mist,lambda t,k:upper(21+51*t,(.394+.31*k+.07*sin(pi*t))*side,1.14),22,6)
            for j in range(2):
                stroke(trim,lambda t:upper(65+3.13*j-5*sin(pi*t),side*(.61+1.18*t),1.01),.45,25)
            tube(mist,[(*upper(-32+t*91,side*(1.49+.19*sin(t*pi)),1.16),.76+1.79*sin(t*pi)**.59) for t in steps(30)],s=1,n=8)
            stroke(trim,lambda t:upper(-30+t*86,side*(1.39+.19*sin(t*pi)),1.41),.48,33)
        sphere(white,(0,-24,53),(18,12,15),rot('X',.49))
        for j in range(5):
            q=30+8.95*j
            for a in [-.48,.48]:
                sphere(trim,upper(q,a,1.4),2.4,n=11,h=7)
            tube(lace,[upper(q+1.67*sin(pi*t),(t-.5)*.97,2.21+1.56*sin(pi*t)) for t in steps(17)],1.55,n=8,s=1)
            if j<4:tube(lace,[upper(q+8.95*t,.97*(t-.5),1.34) for t in steps(12)],1.09,n=8,s=1)
        end()
    xf=I

    group('08  /  Hoodie')
    begin('24 • Neck')
    lathe(skin,[(552,-9,-5,49,42),(608,-12,-6,38,33),(646,-13,-9,32,31),(680,-14,-14,29,31),(705,-16,-16,37,34)],46,5)
    end()
    begin('25 • Jersey crew neck')
    lathe(shirt,[(540,-6,-7,66,42),(580,-10,-5,70,46),(607,-10,-5,60,44),(621,-10,-6,38,34)],56,5)
    tube(white,[(-11+39.1*sin(a),-6-41.61*cos(a),622-7*cos(a)) for a in circle(54)+[tau]],2.46,n=8,s=1)
    end()
    torso=[(378,92,73,-3,2),(396,93,71,-3,0),(420,84,72,-4,-1),(431,85,75,-7,-2),(443,81,69,-2,-3),(459,76,65,-1,-4),(487,74,64,0,-6),(518,80,66,2,-8),(557,90,66,3,-9),(587,101,61,4,-10),(603,101,56,6,-11),(613,91,51,6,-11),(626,63,43,5,-11),(636,42,36,4,-11)]
    def hoodie(a,z,r=0):
        _,w,d,y,x=pick(torso,z)
        p=z+6*sin(3*a+1)
        f=1.73*sin(6*a+.032*z)+1.61*sin(5*a-z*.054)+.71*cos(11*a+z*.012)
        f+=3.04*sin(.14*p+5*a)*gauss((z-448)/28)
        f+=1.26*sin(.11*p+7*a)*gauss((z-494)/64)
        f*=ease((z-395)/28)*ease((636-z)/25)
        return V((x+(w+r+f)*sin(a),y-(d+r+f)*cos(a),z))
    def openAngle(z):return .014+.915*ease((z-563)/83)
    def panel(i,j):
        z=383+250*j;a=openAngle(z)
        return hoodie(a+(tau-2*a)*i,z)
    begin('26 • Fleece body')
    patch(cloth,panel,76,64)
    shell(2.62)
    begin('27 • Ribbing, drawcords and front zip')
    grid([[hoodie(a,z,r) for a in circle(76)] for z,r in [(382,-1),(382,1.98),(383,3.2),(401,3.12),(404,1.72),(405,-.93)]],rib)
    for j in range(82):
        a=(j-41)*.034
        tube(cloth,[hoodie(a,383,3.16),hoodie(a,402,3.16)],.47,n=5,s=1)
    for s in [-1,1]:
        stroke(seam,lambda t:hoodie(s*openAngle(384+247*t),384+247*t,1.91),2.26,84)
        stroke(zipper,lambda t:hoodie(s*openAngle(384+244*t),384+244*t,3.54),1.08,86)
        stroke(edge,lambda t:hoodie(s*(.032+openAngle(384+244*t)),384+244*t,1.74),.87,82)
    for z in range(388,565,3):
        tube(silver,[hoodie(-.017,z,3.86),hoodie(.017,z+.31,3.86)],.72,n=6,s=1)
    sphere(silver,hoodie(0,566,5.34),(3.67,2.48,4.63))
    stroke(silver,lambda t:hoodie(.04*sin(t*tau),558+7.65*cos(t*tau),7.13),.91,38)
    end()
    begin('28 • Hood folds')
    def hood(a,k):
        A=min(a,tau-a);f=cos(a)
        w=68+18*sin(pi*k)-7*k
        depth=67+19*sin(k*pi)-6*k
        z=(563+37*k)+42*sin(k*pi*.7)-52*gauss((A-pi)/.92)*(1-k)**2+14*gauss((A-1.38)/.79)
        amp=(3.4*sin(5*a-4*k)+1.6*cos(12*a+7*k))*sin(pi*k)
        w+=amp;depth+=amp
        taper=.38+.62*ease((A-.24)/1.07)
        return V((-11+w*sin(a)*taper,7-depth*cos(a)+13*max(0,-f),z-27*(1-ease((A-.24)/.87))))
    patch(cloth,lambda i,j:hood(.5+(tau-1)*i,j),78,20)
    shell(6.4)
    begin('29 • Hood cowl and tie ends')
    stroke(edge,lambda t:hood(.5+(tau-1)*t,1),3.54,84)
    stroke(seam,lambda t:hood(pi,t),1.59,33)
    for s in [-1,1]:
        cap=[(-10+60*s,17,638,4.8),(-11+65*s,0,638,9.7),(-11+65*s,-22,632,10.66),(-11+56*s,-41,621,11.48),(-11+42*s,-56,610,10.89),(-11+26*s,-62,596,8.57),(-11+10*s,-65,580,5.43),(-11+2*s,-67,566,1.7)]
        tube(cloth,cap,n=16,s=5,axis=Y,flat=.74)
        tube(edge,[(x,y-4.21,z+r*.684,.35 if j in (0,7) else 1.26) for j,(x,y,z,r) in enumerate(cap)],n=8)
        sphere(zipper,(-10+s*35,-65.81,605),2.59,n=12,h=7)
        tube(seam,[(-10+s*35,-64,605),(-10+s*29,-67,582),(-9+s*31,-70,550),(-8+s*26,-73,521)],1.58,n=8)
        tube(zipper,[(-8+s*26,-73,521),(-8+s*25,-73.1,514)],1.79,n=8)
    end()

    # A repeating woven tile, generated locally and packed in both files.
    import numpy as np
    n=384
    a,c=np.meshgrid(np.arange(n),np.arange(n))
    def stripe(t):
        p=t/n
        return np.clip((.145-abs(p-.5))*n*.56,0,1)
    u,v=stripe(a),stripe(c)
    grain=np.random.default_rng(971).normal(1,.222,(n,n))
    twill=(np.sin((a-c)*tau/6)>.07)
    check=(u*(.64+.36*twill)+v*(1-.36*twill))/1.64
    rgba=np.ones((n,n,4),np.float32)
    base=np.array(color('583d37'))
    highlight=np.array(color('d3a37e'))
    rgba[:,:,:3]=(base+(highlight-base)*check[:,:,None]**1.37)*grain[:,:,None]
    image=b.data.images.new('Double-faced tweed',width=n,height=n,alpha=False)
    rgba[:,:,:3]=rgba[:,:,:3]**.531
    image.pixels.foreach_set(np.clip(rgba.ravel(),0,1))
    image.file_format='PNG';image.pack()
    tree=plaid.node_tree
    tex=tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.location=(-560,202)
    tree.links.new(tex.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])

    group('09  /  Checked overcoat')
    # Top-to-bottom profiles for the front edge, outer thigh and centre back.
    def coat(a,z,s):
        _,w,d,y,x=pick(torso,max(383,z))
        w+=11;d+=11
        edgeA=.401+.166*gauss((z-533)/74)+.269*ease((z-569)/67)+.607*ease((461-z)/95)
        ang=edgeA+(pi-edgeA)*a
        dr=2.63*sin(8*ang+.024*z)+1.56*sin(13*ang-.043*z)
        dr+=3.41*sin(.148*z+2.41*ang)*gauss((z-432)/39)
        front=V((x+s*(w+dr)*sin(ang),y-(d+dr)*cos(ang),z))
        # Fan the front quarters out across the lap while the back gathers behind the seat.
        cut=1-ease(a/.61)
        f=ease((440-z)/77)*cut
        pt=front.lerp(V((s*(133+5*cos(9*a)+3*sin(z*.066)), -133+329*a,396-38*a)),f)
        if z<381:
            h=(381-z)/165
            drape=1-ease((a-.371)/.37)
            skirt=V((s*(133+32*h+3.56*cos(21*a+h*2.7)+1.47*sin(h*7-9*a)), -128+304*a-14*h,386-166*h-39*a))
            back=V((s*116*sin(pi*(1-a)),101-138*(1-a)**2,375-83*h))
            hem=back.lerp(skirt,drape)
            pt=pt.lerp(hem,ease((381-z)/45))
            # Round the drop over the cushion instead of slicing through it.
            if abs(pt.x)>74:
                pt.z+=max(0,285.2-pt.z)*(1-ease((abs(pt.x)-146)/13))
                pt.x+=s*5*ease((355-z)/73)*gauss((a-.43)/.27)
        return pt
    for s in [-1,1]:
        begin('33 • Checked front and back '+str(s))
        def outer(t,j):
            a=t if s>0 else 1-t
            return coat(a,216+410*j,s)
        checkpatch(outer,72,71,lambda t,j:(5.1*t+.18,6.74*j+.11),5.78)
        begin('34 • Front edge and centre seam '+str(s))
        stroke(welt,lambda t:coat(0,216+410*t,s),2.11,81)
        stroke(cocoa,lambda t:coat(t,216,s),2.43,74)
        stroke(welt,lambda t:coat(1,216+410*t,s),1.73,72)
        end()
        begin('35 • Notched lapel '+str(s))
        cuts=[(36,-78,441,1),(46,-81,476,13),(56,-78,517,24),(61,-75,549,34),(66,-67,580,37),(67,-63,589,37),(52,-60,598,25),(54,-55,602,33),(53,-41,615,22),(45,-29,628,8)]
        def lapel(t,j):
            x,y,z,w=blend(cuts,j*(len(cuts)-1));k=(t-.5)*s
            return V((-7+s*(x+k*w),y+w*k*.32-7.11*sin(pi*j)-3.28*sin(pi*t),z-k*w*.37))
        checkpatch(lapel,13,63,lambda i,j:(.56*i-.75*j+.61,3.05*j+.16*i+.67),4.24)
        begin('36 • Lapel piping and button '+str(s))
        for i in [0,1]:
            stroke(welt,lambda t:lapel(i,t),1.46,64)
        if s<0:
            for z in [442,498]:
                q=coat(.022,z,s)
                sphere(horn,q+V((0,-3.7,0)),(6.12,2.41,6.12))
                for x in [-1.26,1.26]:sphere(cocoa,q+V((x,-5.96,0)),.84,n=8,h=5)
        end()

if MODE!='head':
    from mathutils.bvhtree import BVHTree
    def surface(o):
        return BVHTree.FromPolygons([v.co/U for v in o.data.vertices],[f.vertices[:] for f in o.data.loop_triangles],all_triangles=True)
    def wristcircle(a,t,r):
        return wrist+d*t+(u*cos(a)*.91+v*sin(a))*r
    def wristbase():
        grid([[wristcircle(a,t,r) for a in circle(28)] for t,r in [(-19,12.1),(-5,13.6),(4,13.67),(12,14.1),(20,12.7)]],skin,True,True)
    group('10  /  Hands and sleeves')
    for side in ('L','R'):
        raised=side=='L'
        if raised:
            wrist=V((62,-115,562))
            d=V((-.49,-.37,.792)).normalized()
        else:
            if MODE=='cup':continue
            wrist=V((-94,-156,413.42))
            d=V((.26,-.819,-.524)).normalized()
        u=(Z-d*d.z).normalized();v=d.cross(u)
        def endpoint(t,r):return (*list(wrist+d*t),r)
        if MODE!='cup':
            path=([(73,6,594,18),(94,-2,588,31.22),(104,-9,557,32.5),(108,-12,514,31.12),(114,-23,480,31),(119,-43,458,30.4),(119,-63,454,29.81),(113,-80,466,29.5),endpoint(-92,29.36),endpoint(-62,28.42),endpoint(-38,26.91),endpoint(-22,26.94)] if raised else
                  [(-86,5,596,19),(-114,-1,587,31.59),(-120,-10,554,33.1),(-122,-18,515,32.1),(-125,-34,476,32.44),(-125,-53,458,31.66),(-121,-78,446,30.78),endpoint(-77,29.4),endpoint(-53,28.73),endpoint(-32,27.53),endpoint(-22,27.19)])
            path=curve(path,6)
            for _ in range(5):
                path=[tuple(sum(path[i+k][j] for k in range(-4,5))/9 for j in range(4))
                   if 5<=i<len(path)-7 else c for i,c in enumerate(path)]
            basis=[];axis=Y;arc=[0]
            for i,c in enumerate(path):
                if i:arc.append(arc[-1]+(V(c[:3])-V(path[i-1][:3])).length)
                tangent,axis,cross=sectionFrame(path,i,axis)
                basis.append((axis,cross))
            def sleeve(t,h):
                i=round(h*(len(path)-1))
                c=path[i]
                a=tau*t+(3.64 if raised else 2.21)
                l,r=basis[i]
                q=h+.024*sin(3*a+2.3)+.028*cos(a*2)
                f=1.33*sin(7*a+4*h)+.72*cos(5*a+8*h)
                f+=(2.66*sin(59*q)+1.1*cos(93*q))*gauss((h-.52)/.16)
                f+=1.39*cos(73*q)*gauss((h-.77)/.15)
                return V(c[:3])+(l*cos(a)+r*sin(a))*(c[3]+f*ease((1-h)/.18))
            begin('37 • Checks around elbow '+side)
            sl=checkpatch(sleeve,48,len(path)-1,lambda i,j:(3*i+.32,arc[round(j*(len(arc)-1))]/60+.76),4.15)
            mod=sl.modifiers.new('Ease','SMOOTH');mod.iterations=4;sl.modifiers.move(2,0)
            begin('38 • Tailoring '+side)
            stroke(welt,lambda t:sleeve(t,1),1.43,48)
            for i in range(3):
                k=len(path)-3-2*i
                pt=sleeve(.72,k/(len(path)-1));n=(pt-V(path[k][:3])).normalized()
                sphere(horn,pt+3*n,(3.29,3.29,1.27),surfrot(n),n=15,h=9)
            end()
        begin('39 • Rib cuff '+side)
        grid([[wristcircle(a,t,r) for a in circle(48)] for t,r in [(-34,20.81),(-22,21.2),(-7,20.2),(-2,19.89),(-1,18.84),(-1,16.71),(-2,16.23),(-29,15.86)]],rib)
        for a in circle(46):tube(edge,[wristcircle(a,t,r) for t,r in [(-22,21.19),(-7,20.16),(-2,19.81)]],.407,s=1,n=6)
        stroke(cloth,lambda t:wristcircle(tau*t,-2,19.68),.82,48)
        end()

        begin('40 • Wrist and five digits '+side)
        wristbase()
        if raised:
            sphere(skin,(52,-121,589),(12.2,15,23.5),rot('Y',-.26))
            sphere(skin,(49,-129,599),(9.9,15.3,18.57),rot('X',.31))
            def grip(a,z,r):
                return (*list(cup+V(((radius(z)+r+.44)*sin(a),-(radius(z)+r+.44)*cos(a),z))),r)
            tips=[]
            for j in range(4):
                z=[-16.7,-27.5,-38.66,-49.11][j]
                r=[5.31,5.59,5.22,4.77][j]
                a=[-.225,-.456,-.363,-.12][j]
                h=[1.71,2.51,2.32,1.89][j]
                path=[grip(1.52,z-7.32,r+1.31),grip(1.21,z-2.8,r+.91),grip(.907,z-.43,r+.49),grip(.54,z+h,r+.32),grip(.25,z+h*.81,r-.14),grip(a+.169,z-.71,r-.36),grip(a,z-2.57,r-.58),grip(a-.094,z-3.44,r-1.84),grip(a-.14,z-3.81,1.32)]
                tube(skin,path,n=14,s=3)
                tips.append((a+.072,z-1.74))
            tube(skin,[grip(1.61,-45,9.01),grip(1.94,-39,8.13),grip(2.21,-33,7.42),grip(2.51,-27,6.57),grip(2.9,-21,5.98),grip(3.13,-20.44,5.22),grip(3.23,-20.6,2.8)],n=16,s=5)
            tips.append((3.007,-20.82))
        else:
            knee=surface(trousers)
            def atop(x,a,dr):
                center=V((x,-197,330))
                normal=V((0,-sin(a),cos(a)))
                p,n,_,_=knee.ray_cast(center+normal*125,-normal)
                assert p is not None,(x,a)
                return p+normal*dr
            def digit(x,a,r):return (*atop(x,a,r+.17),r)
            tube(skin,[(*list(wrist+d*6),13.57),digit(-92,-.51,11.31),digit(-95,-.29,10.7),digit(-96,-.09,9.54),digit(-96,.26,7.16),digit(-96,.37,3.18)],n=16)
            tips=[]
            for j in range(4):
                a=[1.175,1.314,1.238,1.06][j]
                r=[4.34,4.44,4.27,3.98][j]
                x=-82.32-10.17*j
                shift=(1.5-j)*2.31
                tube(skin,[digit(-93-(j-1.5)*4,-.59,8.17),digit(x-1.87,-.283,8.21),digit(x,-.11,8.01),digit(x+.43,.16,7.42),digit(x+1.44+.39*shift,.39,r+1.29),digit(x+3.18+shift,.74,r+.16),digit(x+5.29+shift,a-.19,r),digit(x+5.34+shift,a,r-.46),digit(x+5.1+shift,a+.053,2.31)],n=13,s=3)
                tips.append((x+5.1+shift,a-.097))
            tube(skin,[digit(-85,-.49,8.41),digit(-81,-.29,8.66),digit(-77,-.121,8.16),digit(-74,.084,7.22),digit(-71,.29,6.49),digit(-69,.49,4.61),digit(-69,.562,2.37)],n=14,s=4)
            tips.append((-69.6,.402))
            tube(skin,[digit(-103,-.24,8.26),digit(-91,-.19,9.2),digit(-83,-.067,8.69),digit(-77,.06,7.56)],n=14,s=3)
            # A web joins the metacarpals before the fingers separate.
            for j in range(3):
                m=-86.9-10.2*j
                tube(skin,[digit(m,-.25,6.36),digit(m,.022,7.14),digit(m+.27,.24,6.46),digit(m+.96,.394,5.1),digit(m+1.31,.48,3.32)],n=11,s=3)
        fused=meld(1.04,5)
        for vertex in fused.data.vertices:
            pt=vertex.co/U
            span=(pt-wrist).dot(d)
            if span<23:
                radial=pt-wrist-span*d
                limit=14.33+.082*max(0,span)**2
                if radial.length>limit:pt=wrist+span*d+radial.normalized()*limit
            if raised:
                p=pt-cup
                dist=math.hypot(p.x,p.y)
                limit=radius(p.z)+.203
                if dist<limit:
                    pt.x=cup.x+p.x*limit/dist;pt.y=cup.y+p.y*limit/dist
            else:
                p,n,_,delta=knee.find_nearest(pt)
                if (pt-p).dot(n)<.32:pt=p+n*.32
            vertex.co=pt*U
        fused.data.update()
        begin('41 • Nail beds '+side)
        hand=surface(fused)
        for j,(a,z) in enumerate(tips):
            if raised:
                axis=V((sin(a),-cos(a),0))
                pos=cup+axis*57+Z*z
            else:
                axis=V((0,-sin(z),cos(z)))
                pos=atop(a,z,0)+axis*33
            hit,n,_,_=hand.ray_cast(pos,-axis)
            if hit is None:raise ValueError((j,side,pos))
            sphere(nail,hit-n*.44,(3.73,2.81,.81) if raised else (2.91,3.86,.76),surfrot(n),n=14,h=7)
        end()



# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=10 if final else 3;sc.cycles.adaptive_min_samples=3;sc.cycles.adaptive_threshold=.088
sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.transparent_max_bounces=9;sc.cycles.diffuse_bounces=1
sc.render.resolution_percentage=100;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.73,.68,.72,1);nw[1].default_value=.27
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'Hyungwon.glb'),export_format='GLB',export_apply=True,export_yup=True,export_texcoords=True,export_cameras=False,export_lights=False,export_animations=False)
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
lamp('Key',(2.64,-2.8,4.43),227,2.41,(1,.9,.81))
lamp('Fill',(-2,-3,1.8),53,2.34,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),415,1.42,(1,.64,.36))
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
        b.ops.wm.save_as_mainfile(filepath=str(D/'Hyungwon.blend'),compress=True)
    if MODE=='model':return
    b.ops.render.render(write_still=True)

if MODE=='close':
    view('.runs/close',-14,.49,(-87,-159,394),184,491,429)
    view('.runs/coat',-14,.625,(-23,-46,596),468,604,725)
elif MODE=='head':
    print('sip',sip)
    view('.runs/face',-14,.48,(-5,-41,716),197,530,529)
    view('.runs/profile',91,.21,(0,-13,718),205,486,477)
elif MODE=='cup':
    view('.runs/drink',-13,.52,(4,-86,663),276,524,681)
    view('.runs/drinkside',66,.34,(4,-67,667),301,507,533)
elif MODE=='draft':
    view('.runs/main',-14,.66,(-32,-75,410),900,614,855)
    view('.runs/side',90,.53,(-30,-113,410),899,558,794)
    view('.runs/back',180,.44,(-47,-58,410),892,524,788)
elif MODE=='fit':
    view('.runs/lap',-27,2.12,(-21,-143,414),570,654,518)
    view('.runs/hand',38,.31,(42,-92,560),334,507,493)
    view('.runs/sideL',-84,.53,(0,-134,348),562,532,583)
elif final:
    view('Hyungwon_Studio',-14,.555,(-55,-94,410),897,1216,1760,True)
    if MODE=='model':sys.exit(0)
    # A sheet of three stills, all using the same sculpt and projection scale.
    import numpy as np
    from tempfile import TemporaryDirectory
    sc.cycles.samples=6
    w,h=730,1000
    panels=np.empty((h,w*3,4),np.float32)
    with TemporaryDirectory(dir=D/'.runs') as scratch:
        for i,(a,x,y) in enumerate([(0,-71,-90),(90,-58,-105),(180,-71,-108)]):
            key=Path(scratch)/str(i)
            view(str(key),a,.46,(x,y,411),892,w,h)
            im=b.data.images.load(str(key)+'.png',check_existing=False)
            pixels=np.empty(w*h*4,dtype=np.float32)
            im.pixels.foreach_get(pixels)
            panels[:,w*i:w*(i+1)]=pixels.reshape((h,w,4))
            b.data.images.remove(im)
    out=b.data.images.new('Front, side and back',width=w*3,height=h,float_buffer=False)
    out.pixels.foreach_set(panels.ravel())
    out.file_format='PNG'
    out.filepath_raw=str(D/'Hyungwon_Views.png')
    out.save()
    sc.cycles.samples=10
    view('Hyungwon_Detail',-8,.69,(0,-89,573),530,1328,1440)

