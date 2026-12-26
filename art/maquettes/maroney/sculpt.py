"""不为所动 · static portrait. McKayla Maroney, Blender 4.5 LTS, background process only.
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
U=.00204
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
skin=paint('Apricot','ecab85',.51,0,.13)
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
hair=paint('Walnut','46291e',.46)
lock=paint('Sable','593523',.47)
silk=paint('Chestnut','70442e',.45)
dark=paint('Umber','321d19',.5)
pearl=paint('Pearl','faeee7',.28,.26)
silver=paint('Hallmarked silver','dfd9d4',.31,.76)
satin=paint('Silver relief','fff2dc',.21,.71)
cloth=paint('Warm silver fleece','b6afba',.63,0,.44)
plain=paint('Rib knit','aaa2ae',.61,0,.32)
edge=paint('Binding','ddd4da',.56,0,.21)
seam=paint('Yoke','655e6b',.61)
zipper=paint('Graphite','433e48',.44,.31)
purple=paint('Medal ribbon','70398a',.43,0,.3)
violet=paint('Woven stripe','904e9b',.45)
red=paint('Crimson','be203c')
blue=paint('Navy','263765')
pants=paint('Charcoal','302c32',.63,0,.38)
cord=paint('Tonal piping','242027',.63)
white=paint('Trainer','f6f1ef',.46)
mist=paint('Mesh panels','c6bfc6',.62,0,.37)
trim=paint('Suede','8e8792',.53)
rubber=paint('Rubber','494850',.6)
leaves=[paint('Foliage '+str(i),h,.57) for i,h in enumerate(('374423','6c7128','848536','a29d46'))]
roses=[paint('Rose '+str(i),h,.52) for i,h in enumerate(('ffc323','ffde46','ff9937','f07874','f592a5','ef8099','f6ba39'))]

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

group('01  /  Portrait')
head=pose((-4,-6,710),('Z',.026),('Y',-.016),('X',.013))
xf=head
begin('01 • Facial planes and asymmetric cheek compression')
skull=[(-58,2,-24,2),(-56,12,-22,14),(-52,21,-18,23),(-46,29,-12,31),(-37,33.5,-5,39),(-26,36,-3,42),(-13,40,0,47),(0,41,.5,46),(12,41,1,48),(31,42,4,49),(45,39,6,45),(56,32,6,39),(65,20,5,25),(69,2,4,3)]
def relief(x,z):
    a=abs(x)
    def f(c,h,w,d):return exp(-((a-c)/w)**2-((z-h)/d)**2)
    def side(c,h,w,d):return exp(-((x-c)/w)**2-((z-h)/d)**2)
    return (5.3*f(22,-11,14,12)-4.13*f(17,1,11,6.23)+3.18*f(17,11,13,5)
      +5.7*f(0,-6,5.1,16)+8.51*f(0,-16,6.19,6.23)+6.2*f(5.6,-17.7,3.65,3.3)
      -1.1*f(0,-21.7,7.4,1.7)+.86*f(2,-24.7,1.34,3.35)
      +4.8*f(1,-31,16,10)-1.43*f(0,-39.5,10,3)+4.22*f(0,-46,13,8)
      +3.3*side(21,-24,9,9)-2.72*side(16.9-.32*(z+30),-30,2.36,4.9)
      +1.51*side(11,-34,5.2,4.4)-.92*side(-10,-34,2.45,3.2))
def fy(x,z):
    _,w,cy,d=pick(skull,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
rows=[]
for t in steps(155):
    z=-58+127*t
    _,w,cy,d=pick(skull,z)
    rows.append([(w*sin(a),cy-d*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z) for a in circle(192)])
grid(rows,skin,True,True)
end()
def trace(m,data,offset=.19,n=8,flat=.72,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(data,s)],n=n,s=1,axis=Y,flat=flat)
begin('02 • Helix, concha and earring studs')
for s in [-1,1]:
    sphere(skin,(s*40.9,-.74,-10),(6.48,6.62,14.16),rot('Y',s*.212),26,16)
    sphere(ear,(s*42.8,-5.7,-9),(4.36,2.1,9.47),rot('Y',s*.2))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(38,-6,-6,1.16),(41,-6,1.6,1.98),(46,-4,3,1.8),(48,-4,-1,1.7),(47,-4,-11,1.66),(44,-5,-19,2.1),(41,-5,-22,2.68),(38,-6,-19,1.65)]],n=10)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(40.2,-7.3,-16,1.58),(44,-7.6,-11,1.39),(43.5,-7,-5,1.12),(46,-7,-2,.14)]])
    sphere(skin,(s*39.8,-7,-11),(2.84,1.83,3.61))
    sphere(silver,(s*40.61,-7.72,-21.83),3.35)
    sphere(pearl,(s*40.61,-8.8,-21.83),2.98)
end()
begin('03 • Philtrum, nostrils and pressed lips')
for s in [-1,1]:
    trace(line,[(s*2.38,-19.87,.06),(s*3.8,-19.18,.88),(s*5.6,-19.1,.9),(s*7.18,-19.65,.05)],.36)
    trace(warm,[(s*7.78,-15.7,.03),(s*8.64,-18,.35),(s*7.43,-20.4,.18),(s*5,-21,.03)],.16)
def mouthpoint(t):
    return 2.95+t*13.63,-32.37+1.28*t+.41*cos(3.23*t-.3)-.97*gauss((t-.58)/.37)+2.28*gauss((t-1)/.214)
def lips(i,j,top):
    t=(2*i-1)*(1 if top else -1);x,z0=mouthpoint(t)
    w=max(.001,1-t*t)**.66
    z=z0+j*w*(2.09+.72*gauss((abs(t)-.29)/.204)-.4*t if top else -3.12)
    return (x,fy(x,z)-.074-w*(1.86*(1-j)+1.17*sin(pi*j)**.87),z)
for top,m in [(True,lip),(False,lip2)]:
    patch(m,lambda i,j:lips(i,j,top),56,10)
tube(line,[(*lips(t,0,True)[:1],lips(t,0,True)[1]-.06,lips(t,0,True)[2],.18+.19*sin(pi*t)**.58) for t in steps(50)],n=8,s=1,axis=Y)
trace(crease,[(16,-29.62,.34),(16.75,-30.33,.31),(17.2,-31.3,.28),(17.1,-32.9,.032)],.19)
trace(warm,[(14.81,-25.2,.04),(16.,-26.7,.31),(16.75,-29.4,.32),(17.23,-30,.09)],.16)
trace(warm,[(-11.68,-36,.03),(-10.49,-34.87,.34),(-9,-34.6,.04)],.15)
end()
for s in [-1,1]:
    begin('04 • Eyes and lids '+str(s))
    # Curved white, limbal ring, iris and eyelid share a corneal profile.
    def eye(t,k,d=0):
        a=t*2-1; w=max(.0001,1-a*a)**.79
        x=s*(16.9+9.28*a)
        base=.57+.54*a+.17*s
        z=base+w*(-3.81+8.44*k)
        return V((x,fy(x,z)-.25-w*(1.56+1.84*sin(k*pi))+d*(-1),z))
    patch(sclera,lambda i,j:eye(i if s>0 else 1-i,j),44,16)
    for m,w,h,depth in [(ink,4.91,5.05,.114),(iris,4.39,4.5,.219),(pupil,3.11,3.24,.29)]:
        def disc(i,j):
            a=(i*2-1)*w
            t=.483+s*a/18.56
            top=eye(t,1).z;bot=eye(t,0).z
            height=h*sqrt(max(.0001,1-(a/w)**2))
            center=1.03+.22*s
            z=max(bot,center-height)*(1-j)+min(top,center+height)*j
            return eye(t,(z-bot)/(top-bot),depth)
        patch(m,disc,32,12)
    for a in range(11):
        t=.483+s*(a-5)*.032
        z=1.04+.22*s-sqrt(3.61**2-((a-5)*.6)**2)
        q=(z-eye(t,0).z)/(eye(t,1).z-eye(t,0).z)
        sphere(amber,eye(t,q,.31),(.14,.111,.24),n=7,h=4)
    for t,k,r in [(.483-s*.086,.672,.957),(.483+s*.116,.294,.316)]:
        sphere(glint,eye(t,k,.49),(r,.64*r,r),n=12,h=8)
    for k,m,r,d in [(0,skin,.73,.03),(1,skin,1.05,.09),(0,warm,.178,.53),(1,ink,.81,.74)]:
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
    for j in range(5):
        p=eye(.721+.052*j,1,1.24)
        tube(ink,[(*p,.61),(*(p+V((s*1.26,-.66,.74))),.38),(*(p+V((s*(2.13+j*.116),-.76,1.7))),.06)],n=6)
    end()
    begin('05 • Angled brows '+str(s))
    front=[(6,10.94+s*.06,.5),(8,11.38,2.04),(14,12.25+s*.16,2.25),(21,13.71+s*.31,1.91),(25,13.24+s*.61,1.49),(31,9.96+s*.38,.081)]
    trace(brow,[(s*x,z,r) for x,z,r in front],.41,10,.53)
    for j in range(7):
        x=6+j*.88;z=10.1+j*.21
        trace(brow,[(s*x,z,.051),(s*(x+.64),z+1.31,.31),(s*(x+2.1),z+2.79,.06)],.57,6)
    end()

group('02  /  Ponytail')
begin('06 • Brushed crown')
def cap(a,t,offset=0):
    A=abs((a+pi)%tau-pi)
    b=.49-.998*ease((A-.39)/1.35)-.39*ease((A-1.9)/.88)+.027*cos(6*a)-.038*cos(3*a)
    n=V((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))
    d=V((0,.617,.787)).normalized()
    th=math.acos(max(-.999,min(.999,n.dot(d))))
    n=(sin(th*(1-t))*n+sin(t*th)*d)/sin(th)
    lateral=sin(17*a+2.6*t)+.36*sin(35*a+2*t)
    r=1+.014*lateral+.007*cos(63*a+t*6)+.051*sin(t*pi)
    r-=.081*(1-ease(t*23))
    r+=offset/51
    return V((44.37*n.x*r,4+54.94*n.y*r,17+56.6*n.z*r))
grid([[cap(a,t*.997) for a in circle(196)] for t in steps(46)],hair,True,False)
end()
begin('07 • Combed locks')
for j in range(86):
    a=tau*(j+R(-.18,.18))/86
    w=R(.51,1.39);dist=R(.8,.96)
    c=R(.009,.056)
    tube(rng.choice([hair,lock,lock,silk,dark]),[(*cap(a+.019*sin(t*9+a*6),c+t*(dist-c),-.041),.064+w*sin(t*pi)**.65*(1.46-t)) for t in steps(29)],n=7,s=1)
for s in (-1,1):
    tube(lock,[(s*40,-19,31,1.7),(s*40,-16,20,3),(s*40.24,-13,10,2.36),(s*40.2,-10,-4,.21)],n=10)
end()
begin('08 • High tie and ruched band')
anchor=V((0,37,63))
d=V((0,.68,.74)).normalized()
v=d.cross(X)
sphere(hair,anchor,(17,18,14))
for i in range(3):
    tube(edge if i==1 else white,[(*(anchor+(i*3.11-1.4)*d+(15+.69*sin(a*9+i))*(X*cos(a)+v*sin(a))),3.29+.57*cos(10*a+i)) for a in circle(70)+[tau]],n=10,s=1)
end()
begin('09 • Falling ponytail')
p=curve([(0,39,66,12),(-2,53,74,21),(-7,69,68,26),(-10,80,48,29),(-12,84,23,27),(-12,80,4,24),(-14,82,-14,21),(-19,90,-34,19),(-18,90,-54,14),(-13,83,-68,9),(-8,82,-79,3),(-7,85,-84,.3)],6)
def pony(a,i,dr=0):
    x,y,z,r=p[i]
    norm=(V(p[min(i+1,len(p)-1)][:3])-V(p[max(i-1,0)][:3])).normalized()
    t=i/(len(p)-1)
    ang=a+.23*sin(t*9+2*a)+.12*sin(t*15+a)
    radius=r*(1+.061*cos(9*a+6*t)+.036*cos(21*a+4*t))+dr
    return V((x,y,z))+radius*(X*cos(ang)+norm.cross(X)*sin(ang)*.81)
grid([[pony(a,i) for a in circle(96)] for i in range(len(p))],hair,True,True)
for j in range(36):
    a=tau*j/36;w=R(.54,1.63)
    tube(rng.choice([lock,hair,dark,silk,lock]),[(*pony(a,i,-.24),.092+w*sin(pi*i/(len(p)-1))**.58) for i in range(len(p))],n=7,s=1)
end()
xf=I

if MODE!='head':
    group('03  /  Podium jacket')
    begin('10 • Neck')
    lathe(skin,[(610,0,0,27,25),(635,0,-1,24,22),(662,-1,1,23.8,21.7),(684,-3,0,28,24)],46,5)
    end()
    # Surface shared by the sport seams, pocket welts, crest and centre zipper
    jacket=[(387,75,52,2),(397,75.7,52.7,2),(418,73,50,2),(449,69,46,2),(472,65.4,45,2),(497,65.9,45.8,1),(520,70,49,0),(547,76,54,-1),(565,79,54,-1),(588,82,49,2),(602,81,42,3),(612,74,37,3),(622,49,31,1),(631,30,28,0),(634,27,26,0)]
    def body(a,z,dr=0):
        _,w,d,y=pick(jacket,z);g=gauss
        q=z-8*sin(3*a+z*.03)
        f=(1.58*sin(a*13+z*.062)+.78*sin(a*21-z*.05))*g((z-463)/68)
        f+=(2.41*sin(.161*q+a*4)+1.29*cos(.29*q-6*a))*g((z-474)/44)
        f+=1.77*sin(.202*q-a*3)*g((z-545)/45)*abs(sin(a))**2
        f+=1.7*sin(.223*z+5*a)*g((z-418)/22)*abs(sin(a))
        f+=2.8*g((z-466+11*sin(3*a))/5)*max(0,-cos(a))
        f*=ease((z-387)/24)*ease((630-z)/22)
        return V(((w+dr+f)*sin(a),y-(d+dr+f)*cos(a),z))
    begin('11 • Fleece and hem')
    grid([[body(a,387+t*247) for a in circle(96)] for t in steps(99)],cloth,True,True)
    grid([[body(a,z,r) for a in circle(82)] for z,r in [(387,-1),(386,.2),(386.3,1.2),(387.3,2.35),(396.5,2.34),(398,1.4),(398.3,-.71)]],plain)
    for z in (387.7,396.7):stroke(edge,lambda t:body(t*tau,z,2.32),.64,92)
    end()
    begin('12 • Standing collar')
    collar=[(617,0,.1,34.1,30),(628,0,.1,32,30.1),(640,0,0,32.73,30.4),(648,0,0,31.66,30.4),(650,0,0,30.8,29.9),(651,0,0,29.61,28.9),(650,0,0,28.2,27),(646,0,0,27.6,26),(631,0,0,27,25.36)]
    def neck(z,x,y,w,d,a,t):
        return V((w*sin(a),-d*cos(a),z-10*gauss(min(abs(a),abs(a-tau))/.22)-1.3*cos(a)))
    lathe(plain,collar,74,4,neck)
    stroke(edge,lambda t:neck(650,0,0,30.5,29.8,tau*t,1),1.15,102)
    stroke(seam,lambda t:neck(636,0,0,33,30.68,tau*t,1),.54,94)
    end()
    begin('13 • Piped sport seams and pockets')
    for s in [-1,1]:
        def piping(t,k):
            a=t*1.42
            return body(s*a,550+31*sin(a)**1.16+4.6*k,1.23)
        patch(seam,piping,52,4)
        stroke(plain,lambda t:piping(t,1.16),.74)
        stroke(edge,lambda t:piping(t,-.041),.55)
        stroke(seam,lambda t:body((1.67+.65*t)*s,552+61*t,1.11),.78,46)
        stroke(plain,lambda t:body((1.64+.65*t)*s,552+61*t,1.11),.77,46)
        stroke(seam,lambda t:body((.52+.68*(1-t))*s,564+62*t,1.07),.73,56)
        stroke(edge,lambda t:body((.54+.68*(1-t))*s,564+62*t,1.01),.74,56)
        def pocket(t,k=0,r=1.6):
            return body((.98-.279*t+.050*k)*s,412+55*t+1.01*k,r)
        patch(seam,lambda i,j:pocket(i,j*1.45-.72),26,4)
        for k in (-1,1):
            stroke(plain,lambda t:pocket(t,k),1.78,32)
            stroke(edge,lambda t:pocket(t,k,3.22),.42,33)
        stroke(zipper,lambda t:pocket(t,0,1.84),1.33,34)
        sphere(silver,pocket(.83,0,3.11),(2.6,2.2,3.42))
        tube(silver,[pocket(.84,0,4.41),pocket(.66,0,5.12)],1.25)
    stroke(seam,lambda t:body(1.31+t*(tau-2.62),565+22*sin(pi*t)**.82,1.1),1.23,84)
    stroke(edge,lambda t:body(1.31+t*(tau-2.62),568+22*sin(pi*t)**.82,1.1),.84,84)
    end()
    begin('14 • Closed two way zipper')
    def mid(z,x=0,r=0):
        y=body(0,min(z,631),1.76).y
        if z>615:y=min(y,-31.25)
        return V((x,y-r,z))
    patch(zipper,lambda i,j:mid(387+j*253,(i-.5)*5.91,.82),6,113)
    for s in [-1,1]:
        stroke(plain,lambda t:mid(387+254*t,3.72*s,1),1.24,110)
        stroke(edge,lambda t:mid(387+252*t,2.97*s,1.84),.52,106)
    for j in range(97):
        z=388+2.53*j
        tube(seam,[mid(z,-1.31,1),mid(z+.21,0,1.1),mid(z,1.31,1)],.62,n=6,s=1)
    for z in [394,635]:
        sphere(silver,mid(z,0,2.22),(2.9,2.14,3.44))
    tube(silver,[mid(634,0,3.9),mid(628,-1,4.38),mid(620,-3.4,5.97),mid(617,0,6.5),mid(620,3.4,5.97),mid(628,1,4.38),mid(634,0,3.9)],1.24,n=9)
    end()
    begin('15 • Stitched team shield')
    def crest(x,z,r):
        return body(.551+.0147*x,587+z,r)
    def shield(t,k,w=1,r=2.22):
        x=(2*t-1)
        return crest(11*w*x,w*(10-(1-k)*(23-6.2*abs(x)**1.39)),r)
    patch(blue,lambda i,j:shield(i,j,1.096,1.87),26,10)
    patch(white,shield,26,12)
    for i in range(5):
        patch(red,lambda t,k:shield(.03+.21*i+.116*t,.73*k,.95,2.79),4,6)
    patch(blue,lambda t,k:crest(10.48*(2*t-1),2.28+7.54*k,2.93),21,4)
    for i in range(4):
        for j in range(2):
            sphere(white,crest(-8+i*4.74+1.84*j,4.53+2.86*j,3.22),.88,n=7,h=5)
    for k in range(2):
        stroke(white,lambda t:shield(t,k,1.02,3),.51,24)
        stroke(white,lambda t:shield(k,t,1.02,3),.51,24)
    end()

if MODE not in ('head','chest'):
    group('04  /  Warmup trousers')
    begin('16 • Folded track pants')
    lathe(pants,[(321,0,0,21,28),(338,0,1,48,38),(361,0,2,69,48),(385,0,3,71,47),(399,0,4,66,43)],48,5)
    leg=[(34,27,-4,18,22),(47,27,-3,24,28),(51,27,-3,25,29),(64,27,-2,25,28),(73,27,-1,26.5,30),(81,27,1,26,31),(89,27,2,27,32),(101,28,2,27.8,34),(124,28,2,27.3,34),(167,29,1,28,34),(207,29,-3,28,32.52),(228,30,-5,28.8,33),(264,31,-3,30.24,36),(312,33,1,33.57,40),(352,34,3,39,46),(379,34,3,38,45),(398,32,3,35,38)]
    def trouser(s,z,a,r=0):
        _,x,y,w,d=pick(leg,z)
        q=z-8*cos(2*a+.86)-3.1*sin(3*a+.04*z+1.73*s)
        f=1.18*sin(6*a+z*.041+.29*s)+.94*sin(3*a-z*.016)+.57*sin(9*a+.044*z)
        f+=(2.95*sin(q*.198)+1.47*cos(.31*q))*gauss((z-88)/27)
        f+=2.3*sin(q*.137+2*a)*gauss((z-222)/33)*(.55+.65*max(-cos(a),0))
        f+=1.24*sin(.111*q+3*a)*gauss((z-319)/35)
        f*=ease((z-43)/16)
        xx=s*x+(w+f+r)*sin(a)
        # Keep a soft centre crease when the two trouser legs approach.
        xx+=s*(1-ease((z-287)/51))*max(0,2.06-s*xx)**1.01
        return V((xx,y-(d+f+r)*cos(a),z+6.8*gauss((z-46)/21)))
    for s in [-1,1]:
        grid([[trouser(s,46+351*t,a) for a in circle(50)] for t in steps(92)],pants,True,True)
    meld(2.18,3)
    begin('17 • Hem and side seams')
    for s in [-1,1]:
        grid([[trouser(s,z,a,r) for a in circle(52)] for z,r in [(45.1,-3),(45,0),(46,.93),(56,.51),(57,-1.04)]],pants)
        for z in [47,56]:
            stroke(cord,lambda t:trouser(s,z,t*tau,.66),.88,57)
        stroke(cord,lambda t:trouser(s,51+330*t,s*1.55,-.36),.61,118)
        stroke(pants,lambda t:trouser(s,51+330*t,s*1.6,-.34),.74,118)
    end()
    group('05  /  Trainers')
    for s in [-1,1]:
        xf=pose((27.5*s,-2,0),('Z',.113*s))
        begin('18 • Layered midsole '+str(s))
        def base(a,k,z):
            q=30+66*k*pw(cos(a),.8)
            w=24+1.81*sin((q-31)*.061)-1.39*gauss((q-4)/19)
            h=5.69*ease((q-73)/23)+3*gauss((q-14)/8)
            return V((k*w*pw(sin(a),.81),-q,z+h*(1-.051*z)))
        for m,profileS in [(rubber,[(.001,0),(.97,0),(1.02,1.42),(1.02,4),(.99,6.33)]),(white,[(.98,3.7),(1.026,4.7),(1.04,7.8),(1.03,11),(1.004,13.3),(.94,15.7),(.81,16.1)])]:
            grid([[base(a,k,z) for a in circle(74)] for k,z in profileS],m,True,True)
        stroke(mist,lambda t:base(tau*t,1.037,8.43+.98*sin(tau*4*t)),.79,70)
        stroke(white,lambda t:base(tau*t,1.022,11.45+1.29*sin(tau*4*t)),1.0,70)
        end()
        begin('19 • Pieced upper and laces '+str(s))
        last=[(-35,.21,16,22),(-32,11,14,44),(-24,19,13,53),(-12,21.3,12,55),(2,21.9,12,56),(19,21,11,54),(32,21.81,10,47),(46,23.22,11,38),(61,24.24,12,31),(72,23.64,11,29),(84,19,13,27),(91,10,16,24),(94,.31,18,21)]
        def upper(q,a,dr=0):
            _,w,l,h=pick(last,q)
            return V(((w+dr)*pw(sin(a),.79),-q,(h+l)/2+((h-l)/2+dr)*pw(cos(a),.77)))
        grid([[upper(q,-a) for a in circle(44)] for q in [-35+129*t for t in steps(55)]],mist,True,True)
        def capedge(a):return 62.1+10.9*cos(a)+3*sin(a)
        def heel(a):return 6.1-12*cos(a)
        for m,fn,lastQ in [(white,capedge,94),(trim,heel,-35)]:
            grid([[upper(fn(a)+(lastQ-fn(a))*t,-a,1.21) for a in circle(44)] for t in steps(15)],m,True,True,lastQ<0)
            stroke(white,lambda t:upper(fn(-tau*t),tau*t,1.35),.84,54)
        for side in [-1,1]:
            patch(trim,lambda t,k:upper(11+53*t,(.49+.38*k+.03*sin(pi*t))*side,1.24),22,6)
            for r in [1.1,1.3]:
                tube(white,[(*upper(-3+t*61,side*(r+.51*sin(t*pi)),1.4),.26+1.44*sin(t*pi)**.59) for t in steps(30)],s=1,n=7)
        for j in range(5):
            q=30+7.8*j
            for side in [-1,1]:
                sphere(white,upper(q,.49*side,1.65),2.07,n=10,h=7)
            tube(white,[upper(q+1.52*sin(t*pi),1.02*(t-.5),1.51+1.01*sin(t*pi)) for t in steps(15)],1.43,n=8,s=1)
            if j<4:tube(white,[upper(q+7.8*t,1.02*(t-.5),1.45) for t in steps(13)],1.04,n=7,s=1)
        for side in [-1,1]:
            tube(white,[(0,-33,50),(side*10,-30,52),(side*16,-32,45),(side*10,-34,48),(0,-33,50),(side*7,-40,47),(side*8,-51,39)],1.03,n=7)
        end()
    xf=I

if MODE!='head':
    group('06  /  Folded arms')
    flowerFrame=pose((76,-99,512),('Y',.252))
    for side in 'RL':
        top=side=='R'
        sleeveR=[(-55,2,589,16),(-67,-3,591,23),(-74,-12,584,25.1),(-76,-21,565,24.72),(-75,-34,541,23.75),(-70,-46,520,23.47),(-64,-59,506,23),(-55,-72,500,22.7),(-41,-81,498,22.45),(-20,-86,497.8,22),(1,-88,498.7,21.8),(19,-90,500.8,20.72),(35,-92,503,19.5)]
        sleeveL=[(56,6,587,16),(67,5,588,23),(74,-3,579,24.7),(77,-12,554,24.59),(77,-19,523,22.7),(76,-25,495,21.71),(74,-34,474,21.18),(67,-47,463,20.7),(55,-59,457,20.63),(35,-68,455.6,20.7),(13,-73,455.7,20.9),(-10,-75,456,20.27),(-26,-76,456.7,19.88)]
        sleeveL=[(x,y,z+2.54*ease((i-4)/4),r) for i,(x,y,z,r) in enumerate(sleeveL)]
        p=curve(sleeveR if top else sleeveL,6)
        for _ in range(4):
            p=[tuple(sum(p[i+k][j] for k in range(-4,5))/9 for j in range(4))
               if 5<=i<len(p)-5 else c for i,c in enumerate(p)]
        begin('20 • Draped sleeve '+side)
        rows=[]
        for i,c in enumerate(p):
            t=i/(len(p)-1)
            d=(V(p[min(len(p)-1,i+1)][:3])-V(p[max(i-1,0)][:3])).normalized()
            if not i:axis=Y
            axis=(axis-d*axis.dot(d)).normalized()
            perp=d.cross(axis)
            row=[]
            for a in circle(44):
                fold=t+.033*cos(2*a+.2)+.023*sin(a-.34)
                f=(1.17*sin(5*a+6*t)+.65*sin(9*a-5*t))*sin(pi*t)**.61
                f+=(1.81*sin(fold*51)+.83*cos(89*fold))*gauss((t-.41)/.157)
                f+=1.53*sin(64*fold+2)*gauss((t-.68)/.105)
                f+=1.28*sin(100*fold)*gauss((t-.91)/.067)
                vec=(axis*cos(a)+perp*sin(a))*(c[3]+f)
                vec.z*=1-.112*ease((t-.43)/.27)
                row.append(V(c[:3])+vec)
            rows.append(row)
        grid(rows,cloth)
        obj=shell(1.83)
        obj.modifiers.new('Ease','SMOOTH').iterations=3;obj.modifiers.move(2,0)
        begin('21 • Turned cuff '+side)
        q=V(p[-1][:3]);up=(Z-d*d.z).normalized()
        def barrel(a,t,r):return q+d*t+r*(up*cos(a)*.955+d.cross(up)*sin(a))
        rings=[(-6,16.67),(-2,17.3),(1,17.72),(14,17.86),(16.3,17.46),(17,16.24),(17,14.51),(15.44,13.84),(-5,13.98),(-6,16.59)]
        grid([[barrel(a,t,r) for a in circle(48)] for t,r in rings],plain)
        for t in [2,14]:
            stroke(edge,lambda i:barrel(tau*i,t,17.88),.54,40)
        tube(plain,rows[-1]+[rows[-1][0]],1.06,n=7,s=1)
        tube(plain,[r[16] for r in rows[8:]],.61,n=7,s=1)
        end()
        begin('22 • Grip and wrist '+side)
        grid([[barrel(a,t,r) for a in circle(38)] for t,r in [(2,11.9),(13,12.5),(21,12.42),(26,10.72)]],skin,True,True)
        if top:
            xf=flowerFrame
            sphere(skin,(-14,-6.31,-.1),(13.81,9.68,16.92),rot('Y',-.11))
            sphere(skin,(-9,-11,1.02),(11.93,6.66,16.51))
            for j in range(4):
                z=[12.12,4.22,-3.67,-11.07][j]
                r=[4.52,4.59,4.3,3.84][j]
                x=[.33,1.13,.6,-.4][j]
                tube(skin,[(-13,-11,z-.74,r+.41),(-4,-13.26,z+.21,r+.48),(4.86,-13.29,z+.53,r+.58),(11.62+x,-8.21,z-1.6,r+.09),(14.61+x,.65,z-1.7,r-.31),(12.61+x,7.92,z-1.22,r-.48),(7.5+x,12.2,z-.9,r-.66),(4.66+x,12.78,z-.82,r-1.9)],s=4,n=13)
            tube(skin,[(-17,-4,5,7),(-15.8,2,8.1,5.92),(-12.1,9.12,12.37,5.46),(-5.7,12.3,14,5.12),(1.14,12.7,12.62,4.61),(3.76,12.6,11,2.7)],n=16,s=4)
        else:
            sphere(skin,(-56,-75.7,457),(16.3,11.84,15.33))
            sphere(skin,(-64,-74,456),(11.6,12.4,16.11))
            for j in range(4):
                z=[468.2,460.6,452.71,445][j]
                r=[4.31,4.64,4.42,3.94][j]
                x=[-81,-84,-82.35,-79.36][j]
                tube(skin,[(-56,-80,z,r+.81),(-68,-82,z,r+.6),(x+5,-79,z+1.19,r+.34),(x,-73,z+2.27,r),(x-.7,-66,z+3.6,r-.4),(x+.8,-60.6,z+4.37,r-.63),(x+2.4,-58,z+4.7,r-1.69)],s=4,n=14)
            tube(skin,[(-53,-74,462,7.42),(-58,-67,467,6),(-65,-61,469,5.41),(-73,-60.7,470,4.54),(-76,-61.5,470,2.4)],n=14,s=4)
        fused=meld(.98,4)
        inv=flowerFrame.inverted()
        for vertex in fused.data.vertices:
            pt=vertex.co/U
            if top:
                # Seat the grip around the stem bundle and ease into the round cuff.
                span=(pt-q).dot(d)
                radial=pt-q-d*span
                limit=13.05+.072*max(0,span-16.97)**2
                if span<38 and radial.length>limit:
                    pt=q+d*span+radial.normalized()*limit
                local=inv@pt
                length=math.hypot(local.x,local.y)
                if length<7.21:
                    local.x*=7.21/length
                    local.y*=7.21/length
                    pt=flowerFrame@local
            else:
                pt.z+=(2.54+4.38*ease((pt.z-457)/14)*ease((-pt.x-42)/12))*ease((-pt.x-38)/15)
            vertex.co=pt*U
        fused.data.update()
        # Seat nail beds and small knuckle creases on the fused, posed hand.
        from mathutils.bvhtree import BVHTree
        surface=BVHTree.FromPolygons([v.co/U for v in fused.data.vertices],
                                    [f.vertices[:] for f in fused.data.loop_triangles],all_triangles=True)
        def first_hit(loc,axis):
            p,n,_,_=surface.ray_cast(xf@V(loc),xf.to_3x3()@axis)
            assert p is not None,(side,loc)
            return xf.inverted()@p,xf.to_3x3().transposed()@n
        begin('23 • Finger creases and nails '+side)
        for j in range(4):
            if top:
                z=[12.12,4.22,-3.67,-11.07][j]
                c,normal=first_hit((7.3,24,z-.93),-Y)
                center=(6.2,-25,z+.46)
            else:
                z=[468.2,460.6,452.71,445][j]
                nail_z=z+4.37+2.54+4.38*ease((z+4.37-457)/14)
                c,normal=first_hit((-98,-61.3,nail_z),X)
                center=(-73.4,-99,z+3.55+4.38*ease((z+1-457)/14))
            sphere(nail,c-normal*.29,(2.37,2.13,.72),Z.rotation_difference(normal).to_matrix(),n=14,h=7)
            fold=[]
            for t in steps(9):
                a=t*2-1
                pt,norm=first_hit(V(center)+V((.36*cos(a*pi),0,a*1.8)),Y)
                fold.append((*(pt-norm*.043),.036+.148*sin(t*pi)))
            tube(warm,fold,s=1,n=6)
        end()
        xf=I

    group('07  /  Posy')
    xf=flowerFrame
    begin('24 • Cut stems')
    # Flowers cluster toward the viewer. Seven cut ends fit inside the grasp.
    blooms=[(-17,-1,54,-.46,-.67,.67,13),(-4,1,62,-.09,-.53,.85,14.6),(17,1,57,.46,-.58,.67,14),(5,-13,42,.1,-.92,.39,13.6),(24,-6,38,.62,-.75,.24,12.4),(15,12,42,.88,.24,.42,12.9),(-11,15,48,-.53,.5,.68,14)]
    def stalk(i,z):
        a=tau*i/6 if i<6 else 0
        y=V((cos(a),sin(a),0))*(4.62 if i<6 else .07)
        p=V(blooms[i][:3])
        if z>20:y=y.lerp(V((p.x,p.y,0)),ease((z-20)/(p.z-21)))
        if z<-18:y*=1+.93*ease((-z-18)/29)
        return V((y.x,y.y,z))
    for i,bloom in enumerate(blooms):
        endZ=-46+R(-2,3.6)
        tube(leaves[1+i%3],[stalk(i,endZ+(bloom[2]-endZ)*t) for t in steps(32)],2.34,n=12,s=1)
        sphere(leaves[3],stalk(i,endZ),(1.91,1.91,.36),n=10,h=6)
    for z in [-23,-21.6,21]:
        tube(leaves[0],[V((7.42*cos(a),7.42*sin(a),z)) for a in circle(38)+[tau]],.99,n=8,s=1)
    end()
    begin('25 • Leaf blades and veins')
    for i in range(17):
        a=tau*i/17
        u=V((cos(a),sin(a),0));v=Z.cross(u)
        start=V((0,0,19+R(-2,4)))
        h=R(16,38);w=R(17,36);tilt=R(-.29,.3)
        def leaf(t,k):
            b=2*k-1
            return start+(w*t+2.9*sin(pi*t))*u+Z*(h*t-.74*abs(b)+6.1*sin(t*pi))+v*(.11+8*sin(pi*t)**.82)*b+Z*tilt*6*b*sin(pi*t)
        patch(leaves[i%3],leaf,14,6)
        stroke(leaves[2],lambda t:leaf(t,.5),.38,15)
    end()
    for i,bloom in enumerate(blooms):
        begin('26 • Layered rose '+str(i+1))
        x,y,z,nx,ny,nz,w=bloom
        xf=flowerFrame@Matrix.Translation((x,y,z))@Z.rotation_difference(V((nx,ny,nz)).normalized()).to_matrix().to_4x4()
        m=roses[i]
        sphere(leaves[0],(0,0,-5.1),(w*.81,w*.81,6.96),n=18,h=9)
        sphere(m,(0,0,.77),(w*.811,w*.811,w*.68),n=20,h=10)
        def petal(t,k):
            a=a0+spread*(t-.5)+.34*k
            r=w*(.096+.078*j)*(.47+.53*k**1.7+.063*math.sin(3*pi*k))
            r*=1-.23*(2*t-1)**2
            h=w*(-.21+(1.09-.022*j)*k-.19*(2*t-1)**2+.066*sin(a*3)*k)
            return V((r*cos(a),r*sin(a),h))
        for j in range(13):
            a0=j*2.44+.04*i
            spread=3.24-j*.109
            patch(m,petal,15,7)
            tube(m,[(*petal(t,1),.078+.58*sin(pi*t)**.51) for t in steps(18)],n=6,s=1)
        end()
    xf=I

    group('08  /  Victory ceremony')
    begin('27 • Ribbon')
    for s in [-1,1]:
        # The two hems take different paths over the shoulder.
        band=[(0,34.51,638,0,0,6.5),(23,26.1,638.3,0,0,6.5),(34.8,9.7,638,0,0,6.5),
              (35.2,-8.1,637.4,-.8,-.6,6.2),(34.3,-21.9,630.11,-3.68,-1,5.7),
              (32.2,-34.8,619.8,-5.6,-.58,4.44),(28.76,-43,606,-6.16,-.55,3.2),
              (23.81,-49.7,593,-6.22,-.41,2.47),(18.3,-56.57,577,-6.32,0,1.87),
              (13.1,-66,562,-6.43,.12,1.28),(8.2,-90,550,-6.41,.3,.77),
              (3.4,-100.11,542,-5.36,.15,.21),(1.63,-105.46,540,-5.74,.1,0)]
        def ribbon(t,k,r=0):
            x,y,z,xx,yy,zz=blend(band,t*(len(band)-1))
            return V(((x+xx*k)*s,y+yy*k-r-.193*sin(k*pi),z+zz*k))
        patch(purple,lambda i,j:ribbon(i,(j*2-1)*s),58,8)
        for k in [-.92,.92]:stroke(violet,lambda t:ribbon(t,k,.42),.39,66)
    shell(.81)
    xf=pose((2,-109.59,522),('X',-.209))
    begin('28 • Silver medal and suspension loop')
    tube(silver,[(-9,1,13),(-10,1,19),(-9,1,22),(0,1,22),(9,1,22),(10,1,19),(9,1,13)],1.01,n=9)
    xf=xf@rot('X',pi/2).to_4x4()
    profile(silver,[(-2,16.9),(-1.25,17.65),(1.25,17.65),(2.01,16.81)],52,3)
    ring(satin,2.13,16.12,1.03,62)
    ring(silver,2.25,14.82,.47,62)
    for s in [-1,1]:
        tube(satin,[(s*6,-10,2.22),(s*2,-2,2.4),(s*4,3,2.4),(s*9,9,2.31)],1.27,n=8)
        tube(satin,[(s*10,6,2.21),(s*4,4,2.52),(0,2,2.51)],.82,n=7)
    tube(satin,[(-7,-10,2.49),(0,-9.94,2.49),(7,-10,2.49)],.96,n=8)
    sphere(satin,(0,6,2.49),(2.5,2.5,1.44))
    end()
    xf=I

# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=10 if final else 3;sc.cycles.adaptive_min_samples=3;sc.cycles.adaptive_threshold=.088
sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=1
sc.render.resolution_percentage=100;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.73,.68,.72,1);nw[1].default_value=.27
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'Maroney.glb'),export_format='GLB',export_apply=True,export_yup=True,export_texcoords=False,export_cameras=False,export_lights=False,export_animations=False)
for m,g in fabrics:
    tree=m.node_tree; nodes=tree.nodes; link=tree.links.new
    p=nodes['Principled BSDF'].inputs
    v=nodes.new('ShaderNodeTexCoord').outputs['Object']
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=151 if m!=skin else 240
    noise.inputs['Detail'].default_value=3.5;link(v,noise.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB');link(noise.outputs['Fac'],mix.inputs[0])
    for k,mul in [(1,1-.44*g),(2,1+.56*g)]:mix.inputs[k].default_value=tuple(c*mul for c in m.diffuse_color[:3])+(1,)
    link(mix.outputs[0],p['Base Color'])
    if m==cloth:
        # A quiet jacquard motif woven into the fleece, no applied relief strips.
        wave=nodes.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='DIAGONAL'
        wave.inputs['Scale'].default_value=17;wave.inputs['Distortion'].default_value=7.5
        wave.inputs['Detail'].default_value=1.4;wave.inputs['Detail Scale'].default_value=2.2
        link(v,wave.inputs['Vector'])
        tinted=nodes.new('ShaderNodeMixRGB');tinted.blend_type='MULTIPLY'
        tinted.inputs[0].default_value=.086
        link(mix.outputs[0],tinted.inputs[1]);link(wave.outputs['Color'],tinted.inputs[2])
        link(tinted.outputs[0],p['Base Color'])
        wave.location=(-782,654);tinted.location=(-243,346)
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
lamp('Key',(2.64,-2.8,4.43),249,2.43,(1,.9,.81))
lamp('Fill',(-2,-3,1.8),56,2.44,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),325,1.67,(1,.64,.36))
lamp('Crown',(1.8,2.3,3.6),245,2.1,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-125,-125,0),(125,-125,0),(125,125,0),(-125,125,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','a5757e',.87))
ground=floor.materials[0].node_tree
gp=ground.nodes['Principled BSDF'].inputs
gp['Emission Color'].default_value=(.452,.252,.286,1)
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
        b.ops.wm.save_as_mainfile(filepath=str(D/'Maroney.blend'),compress=True)
    if MODE=='model':return
    b.ops.render.render(write_still=True)

if MODE=='head':
    view('.runs/face',-2,.24,(-3,-29,721),181,486,525)
    view('.runs/profile',85,.1,(0,21,710),195,480,450)
elif MODE=='draft':
    view('.runs/main',-4,.26,(0,-40,403),872,438,890)
    view('.runs/side',88,.24,(0,-26,403),872,416,832)
    view('.runs/back',174,.24,(0,-16,403),872,416,832)
elif MODE=='chest':
    view('.runs/chest',-4,.6,(0,-50,539),332,526,535)
    view('.runs/hands',61,2.61,(9,-89,509),307,510,420)
    view('.runs/handL',-73,1.01,(0,-77,525),309,489,428)
elif MODE=='fit':
    view('.runs/fit',-3,.35,(2,-44,625),426,585,722)
elif final:
    view('Maroney_Studio',-3,.23,(11,-37,401),864,944,1760,True)
    if MODE=='model':sys.exit(0)
    # A sheet of three stills, all using the same sculpt and projection scale.
    import numpy as np
    from tempfile import TemporaryDirectory
    sc.cycles.samples=6
    w,h=504,1000
    panels=np.empty((h,w*3,4),np.float32)
    with TemporaryDirectory(dir=D/'.runs') as scratch:
        for i,(a,x,y) in enumerate([(0,11,-43),(90,0,-11),(180,10,-24)]):
            key=Path(scratch)/str(i)
            view(str(key),a,.24,(x,y,401),864,w,h)
            im=b.data.images.load(str(key)+'.png',check_existing=False)
            pixels=np.empty(w*h*4,dtype=np.float32)
            im.pixels.foreach_get(pixels)
            panels[:,w*i:w*(i+1)]=pixels.reshape((h,w,4))
            b.data.images.remove(im)
    out=b.data.images.new('Front, side and back',width=w*3,height=h,float_buffer=False)
    out.pixels.foreach_set(panels.ravel())
    out.file_format='PNG'
    out.filepath_raw=str(D/'Maroney_Views.png')
    out.save()
    sc.cycles.samples=10
    view('Maroney_Detail',2,.23,(8,-47,612),418,1184,1416)

