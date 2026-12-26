"""骑马舞 · static collectible. PSY, Blender 4.5 LTS, background process only.
Shared mesh helpers, base paints and studio adapted from the Wang maquette.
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
final=MODE=='final'
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
sc.unit_settings.system='METRIC'
sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=2
U=.00214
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
skin=paint('Peach resin','d78d61',.475,0,.16)
warm=paint('Blush','bb6c44',.56)
crease=paint('Folds','914727',.56)
ear=paint('Concha','ac5635')
nail=paint('Nails','eca281',.47)
lip=paint('Upper lip','9a4333')
lip2=paint('Lower lip','ca624d',.38)
mouth=paint('Mouth','290d13',.8)
tongue=paint('Tongue','bf5454',.52)
teeth=paint('Ivory','fff2da',.32)
ink=paint('Ink','241615',.46)
hair=paint('Espresso','211717',.44)
lock=paint('Sable','33211c',.42)
silk=paint('Chestnut','4c3327',.44)
metal=paint('Rhodium','d8d2c6',.23,.8)
frame=paint('Acetate','100f15',.21)
glass=paint('Smoke','121217',.28,.72)
blue=paint('Cobalt twill','28549b',.69,0,.73)
azure=paint('Lapel face','315fa5',.51,0,.48)
cord=paint('Blue serge seam','244d85',.68)
tape=paint('Satin facing','18171e',.39,0,.31)
bow=paint('Black silk','211d22',.37,0,.29)
black=paint('Wool trouser','292429',.77,0,.7)
seam=paint('Inseam','19161d',.71)
shirt=paint('Poplin','fff5e9',.61,0,.25)
stitch=paint('Stitching','d8c7b8',.67)
button=paint('Horn','201c1a',.31)
enamel=paint('Patent leather','18151b',.172)
white=paint('White kid','f6ecdf',.41,0,.18)
sole=paint('Stack leather','19151a',.47)
lace=paint('Cord','28242a',.54)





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
    if objname.startswith('03 '):
        import bmesh
        bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        bm.to_mesh(mesh);bm.free()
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

group('01  /  Laugh')
head=pose((-5,-25,714),('Z',-.062),('Y',-.235),('X',-.123))
xf=head
begin('01 • Cheeks, nose and smiling chin')
skull=[(-78,2,-16,1),(-76,16,-16,17),(-71,28,-15,32),(-63,38,-14,42),(-52,47,-9,50),(-37,54,-5,56),(-19,56,-3,59),(-4,54,-1,59),(14,52,0,59),(32,51,2,57),(48,46,4,51),(59,35,5,42),(67,21,6,24),(70,1,6,2)]
def relief(x,z):
    a=abs(x)
    def f(c,h,w,d):return exp(-((a-c)/w)**2-((z-h)/d)**2)
    l=14-.8*(z+4)-.023*(z+4)**2
    return (7*f(31,-11,17,16)-3*f(22,13,14,9)+3.3*f(21,24,19,7)
        +8*f(0,5,7,19)+12.4*f(0,-5,9.8,7.8)+7.3*f(10,-7,5,5)
        -2.3*f(0,-12,12,2.9)+.82*f(3,-13,1.62,4)
        +4*f(0,-24,21,14)+7.5*f(0,-54,19,13)-2.2*f(0,-44,13,4)
        +3.7*f(28,-22,12,11)-1.4*f(23,-23,4,6)
        -2*f(l,-14,2.59,11)-2.3*f(21,-22,3.3,3.8)
        -3.1*f(0,-65+.015*a*a,27,2.65))
def fy(x,z):
    _,w,cy,d=pick(skull,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
rows=[]
for t in steps(152):
    z=-78+148*t
    _,w,cy,d=pick(skull,z)
    rows.append([(w*sin(a),cy-d*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z) for a in circle(180)])
grid(rows,skin,True,True)
end()
def trace(m,data,offset=.19,n=8,flat=.72,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(data,s)],n=n,s=1,axis=Y,flat=flat)
begin('02 • Earlobes, crinkles and nostrils')
for s in [-1,1]:
    sphere(skin,(s*52,1,-10),(8.9,8.5,16.7),rot('Y',s*.24),26,16)
    sphere(ear,(s*54.6,-5.4,-9),(5.75,2.3,10.4),rot('Y',s*.22))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(49,-6,-5,1.6),(52,-6,3,2.3),(58,-5,4,2.6),(61,-4,-3,2.1),(60,-5,-13,2.3),(57,-5,-21,2.55),(53,-6,-24,2.9),(50,-5,-20,1.5)]],n=10)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(51,-8,-18,2.2),(55,-8,-13,1.72),(54,-8,-7,1.3),(57,-7,-3,.19)]])
    sphere(skin,(s*50,-8,-11),(3.3,2.46,3.5))
    trace(ink,[(s*8,25,.21),(s*15,29,2.4),(s*24,30,2.72),(s*32,28,1.8),(s*39,23,.1)],.87)
    trace(crease,[(s*10,11,.08),(s*16,14,.76),(s*25,15,1.1),(s*35,11,.04)],.48)
    trace(warm,[(s*14,6,.04),(s*25,4,.32),(s*34,7,.04)])
    trace(ink,[(s*4,-9.6,.04),(s*6.4,-8.8,1.31),(s*8.8,-9.1,1.44),(s*10.8,-10,.1)],.62,10)
    trace(crease,[(s*13,-4,.06),(s*14,-8,.47),(s*10,-11,.36),(s*7,-11.6,.04)])
    trace(warm,[(s*14,-7,.04),(s*19,-13,.65),(s*21.9,-19,.81),(s*23,-24,.14)])
    trace(crease,[(s*19,-22,.08),(s*21,-22,.69),(s*22,-19,.11)])
    trace(warm,[(s*25,-16,.03),(s*27,-22,.32),(s*26,-26,.04)])
end()
begin('03 • Open smile')
def grin(t,k):
    w=max(0,1-t*t)**.68
    return -22.2+1*t+(4.8*w-1.04*gauss(t/.23))*k-16.2*w**1.54*(1-k)
def oral(i,k,d=0):
    t=i*2-1;x=19.6*t;z=grin(t,k)
    return (x,fy(x,z)-.92-d,z)
patch(mouth,oral,50,19)
patch(tongue,lambda i,j:oral(.5+.34*(2*i-1),.007+.44*j*sin(pi*i)**.59,.7+1.3*sin(pi*j)*sin(pi*i)),28,10)
for top,m in [(True,lip),(False,lip2)]:
    def lips(i,j):
        t=(2*i-1)*(1 if top else -1);x=19.6*t
        w=max(.0001,1-t*t)**.68
        z=grin(t,int(top))+j*w*((3.45+.8*gauss((abs(t)-.27)/.15)) if top else -4.9)
        return (x,fy(x,z)-.18-w*(2.5*(1-j)+2.53*sin(pi*j)**.74),z)
    patch(m,lips,48,13)
trace(warm,[(-8,-43,.04),(0,-44.2,.47),(8,-43,.05)])
end()
begin('04 • Enamel')
for s in [-1,1]:
    for x,w,h in [(2.84,2.77,3.84),(8.1,2.35,3.52),(12.53,1.98,3.22),(16.13,1.53,2.47)]:
        def tooth(a,v):
            xx=s*x+w*pw(sin(a),.58)*pw(cos(v),.59)
            z=grin(xx/19.6,1)-h+.53+h*pw(sin(v),.56)
            return xx,fy(xx,z)-1.93-1.46*pw(cos(a))*pw(cos(v)),z
        grid([[tooth(a,(t-.5)*3.13) for a in circle(16)] for t in steps(12)],teeth,True,True)
    for j in range(3):
        x=s*(2.2+4.26*j)
        z=grin(x/19.6,0)-.29
        sphere(teeth,(x,fy(x,z)-1.89,z),(2.19,.73,1.09),rot('Y',-x*.035),14,8)
end()
group('02  /  Round shades')
begin('05 • Smoked lenses')
# Convex lenses bend back to the temples. Local front faces -Y.
def lens(s,a,r=1,dr=0):
    x=22.1+16.7*r*sin(a)*(1+.074*r*cos(a))
    z=13.2+15.32*r*cos(a)+1.07*r*sin(a)
    return V((x*s,-69.4+.288*(x-22.1)+3.2*r*r-dr,z))
for s in [-1,1]:
    grid([[lens(s,a,r) for a in circle(64)] for r in [.003,.22,.43,.65,.81,.98,1.03]],glass,True,False,s<0)
lenses=shell(1.62);surface_lens=lenses.data
import bmesh
bm=bmesh.new();bm.from_mesh(surface_lens)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.14*U)
bm.to_mesh(surface_lens);bm.free()
begin('06 • Acetate rims, keyhole bridge and temples')
for s in [-1,1]:
    stroke(frame,lambda i:lens(s,tau*i,1.031,.25),1.98,80)
    stroke(ink,lambda i:lens(s,tau*i,.944,.66),.45,66)
    tube(frame,[(s*x,y,z,r) for x,y,z,r in [(34,-63,24,1.3),(41,-60.6,24,2.25),(44,-57,22,2.36),(47,-49,20,1.98),(52,-26,15,1.88),(55,-4,9,1.74),(56,5,6,1.63),(55,8,2,1.23)]],n=10)
    tube(frame,[(s*37.9,-62,17,1.34),(s*42,-60,19,2.07),(s*43,-59,23,1.86)],n=10)
    sphere(metal,(s*41.55,-62.75,22.09),(.89,.61,.73),n=12,h=7)
tube(frame,[(-6,-70.4,17,1.9),(-4,-72,19,1.61),(0,-73.2,19.8,1.65),(4,-72,19,1.61),(6,-70.4,17,1.9)],n=12)
end()
group('03  /  Pompadour')
begin('07 • Taper at the temple and nape')
def cap(a,t,r=0):
    th=abs(atan2(sin(a),cos(a)))
    z0=54-10*gauss((th-.74)/.38)-43/(1+exp(-11*(th-1.045)))-44/(1+exp(-9*(th-2)))
    z0+=5*gauss((th-1.64)/.21)
    z=z0+(69.99-z0)*t
    _,w,y,d=pick(skull,z)
    h=(2.25+3*t+r)*sqrt(1-t)
    return V(((w+h)*sin(a),y-(d+h)*cos(a),z+(3+r)*t**2))
grid([[cap(a,t) for a in circle(94)] for t in steps(38)],hair)
for s in [-1,1]:
    for j in range(34):
        a=s*(.59+j*.079+R(-.023,.023))
        w=R(1.94,3.16)
        def comb(t,h):
            return cap(a+s*.47*t+.06*sin(pi*t),t*.99,h)
        tube(rng.choice([hair,hair,lock]),[(*comb(t,0),.08+w*sin(pi*t)**.73) for t in steps(18)],s=1,n=8,flat=.7)
        tube(rng.choice([lock,hair,silk]),[(*comb(t,w*.71*sin(pi*t)),.02+.22*sin(pi*t)) for t in steps(16)],s=1,n=5)
end()
begin('07 • Crown')
for j in range(39):
    a=tau*j/39
    tube(hair if j%3 else lock,[(*cap(a+.53*t,.65+.348*t,1.28*sin(pi*t)),.06+1.54*sin(pi*t)) for t in steps(11)],n=7,s=1)
end()
begin('08 • Lifted wave')
# A continuous swept roll under a second layer of overlapping locks.
def wave(a,t,r=0):
    x,y,z,w,d=blend([(25,-34,54,1,1),(19,-36,59,12,10),(4,-36,68,17,13),(-14,-30,70,20,14),(-29,-18,65,20,13),(-38,-3,54,17,10),(-43,8,37,15,7),(-46,17,21,1,1)],t*7)
    up=V((-.75*t-.06,-.6*(1-t),.85-.51*t)).normalized()
    axis=V((-.74,.54+t*.43,.29-1.02*t)).normalized()
    v=axis.cross(up).normalized()
    return V((x,y,z))+(w+r)*v*sin(a)+(d+r)*up*cos(a)
grid([[wave(a,t) for a in circle(40)] for t in steps(52)],hair,True,True)
for j in range(32):
    a=tau*j/32
    w=R(1.41,2.68)
    def pom(t,r=0):return wave(a-.92*t+.16*sin(2*pi*t),t,r)
    tube(rng.choice([hair,hair,lock]),[(*pom(t),.04+w*sin(pi*t)**.66) for t in steps(23)],s=1,n=8)
    tube(rng.choice([lock,silk]),[(*pom(t,w*.9*sin(pi*t)**.66),.022+.26*sin(pi*t)) for t in steps(20)],s=1,n=5)
end()
xf=I






def surface_weld(o,dist=.001):
    import bmesh
    m=bmesh.new();m.from_mesh(o.data)
    bmesh.ops.remove_doubles(m,verts=list(m.verts),dist=dist*U)
    m.to_mesh(o.data);m.free()
if MODE!='head':
    group('04  /  Cobalt dinner jacket')
    begin('09 • Neck')
    lathe(skin,[(591,13,1,46,40),(630,11,-4,38,39),(663,6,-9,41,42),(694,0,-13,44,44)],52,4)
    end()
    # Unfastened skirts separate at the bottom. Front hem rises over the bent thigh.
    torso=[(351,123,89,-4),(369,117,86,-4),(394,110,83,-3),(431,100,82,-3),(458,96,81,-1),(490,93,82,-1),(525,98,83,0),(567,106,80,2),(599,109,70,3),(621,105,58,2),(636,90,50,1),(647,61,43,0),(653,39,37,-3)]
    def cx(z):return -3+.054*(z-353)
    def edge_angle(z):
        return .025+.062*(1-unit((z-351)/95))+.339*(1-unit((z-351)/95))**2.52+.342*ease((z-469)/161)
    def suit(a,z,r=0):
        _,w,d,y=pick(torso,z)
        g=gauss
        wrinkle=1.32*sin(7*a+.024*z)+.69*sin(14*a-.048*z)
        q=z+8*sin(3*a+.22)
        wrinkle+=(3.8*g((q-413)/8)-3.1*g((q-423)/8)+2.8*g((q-438)/8))*g((a+1.1)/.74)
        wrinkle+=3.34*sin(.153*q+5*a)*g((z-481)/30)*abs(sin(a))**2
        wrinkle+=2.57*sin(.142*q+4*a)*g((z-464)/28)*max(-cos(a),0)
        wrinkle+=1.65*sin(.215*z-4*abs(a))*g((z-459)/24)*g(a/.62)
        f=r+.82*wrinkle*ease((648-z)/40)
        hem=(44*g((a+1.12)/.83)+12*g((a+1.87)/1.19)+12*g((a+.43)/.47))*g((z-351)/83)
        hem+=10*g((a+1.16)/.74)*g((z-401)/57)
        dr=g((a+1.01)/.92)*g((z-351)/60)*31
        zz=z+hem-(z-353)*.00039*w*sin(a)+(9+9*max(0,-sin(a)))*gauss((abs(a)-edge_angle(z))/.32)*g((z-351)/27)
        return V((cx(z)+(w+f+dr*.44)*sin(a),y-(d+f+dr)*cos(a),zz))
    def jacket(t,z,s,r=0):
        a=edge_angle(z)
        split=.062*(1-ease((z-351)/73))
        p=suit(s*(a+t*(pi-a-split)),z,r)
        # Roll the outer front corners toward the opening before the binding.
        if s>0:
            p.z+=7*(1-sqrt(max(0,1-(1-unit(t/.084))**2)))*gauss((z-351)/23)
        return p
    for s in [-1,1]:
        begin('10 • Tailored front and back '+str(s))
        patch(blue,lambda i,j:jacket(i if s>0 else 1-i,351+302*j,s),68,78)
        shell(2.9)
        begin('11 • Edge binding and darts '+str(s))
        stroke(tape,lambda t:jacket(0,351+147*t,s,.5),1.48,58)
        stroke(tape,lambda t:jacket(t,351,s,.24),1.41,70)
        stroke(cord,lambda t:jacket(1,351+297*t,s,0),1.02,82)
        for a in [.787,1.653,2.254]:
            stroke(cord,lambda t:suit(a*s,355+241*t,.05),.57,66)
        end()
    begin('11 • Satin undercollar')
    patch(tape,lambda i,j:suit(1.16+i*(tau-2.32),644+j*5.9,1.88),84,6)
    shell(1.55)
    begin('12 • Buttoned shirt')
    def bibpoint(x,z,r=0):
        _,w,d,y=pick(torso,z)
        return V((cx(z)+x,y-(d-2.1)*sqrt(max(.001,1-(x/w)**2))-r,z))
    patch(shirt,lambda i,j:bibpoint((i-.5)*84,463+173*j),45,36)
    patch(shirt,lambda i,j:bibpoint((i-.5)*13,470+158*j,1.18),7,32)
    shell(1.52)
    begin('13 • Button stand, plissé and pearl studs')
    for x in [-20,-16,-12,-6,6,12,16,20]:
        stroke(stitch,lambda t:bibpoint(x,508+111*t,1.01),.49,32)
    for z in [493,524,558,592]:
        sphere(shirt,bibpoint(0,z,2.51),(3.3,1.7,3.3),n=16,h=8)
        for x in [-.84,.84]:sphere(stitch,bibpoint(x,z,4.04),.47,n=7,h=4)
    end()
    begin('14 • Stand collar')
    lathe(shirt,[(613,12,-4,48,48),(628,10,-4,46,46),(644,7,-6,43,44),(655,6,-6,43,44),(659,6,-6,43,44)],56,4)
    end()
    begin('15 • Wing tips')
    for s in [-1,1]:
        patch(shirt,lambda u,v:V((9+s*(4+u*25+v*6),-74+v*24+u*7,613+v*35-8*u+u*v*7)),14,12)
    shell(2.6)
    def lapel(t,k,s):
        z=476+172*t
        # A satin outer strip follows the notch.
        width=.018+.237*sin(pi*t)**.76+.122*t
        width-=.074*gauss((t-.827)/.021)
        a=edge_angle(z)+width*k-.022
        p=suit(a*s,z,3.2+2.8*sin(k*pi)*sin(t*pi)+1.2*t)
        p.z+=k*8.2*gauss((t-.824)/.023)
        return p
    for s in [-1,1]:
        begin('16 • Rolled peak lapel '+str(s))
        patch(azure,lambda i,j:lapel(j,i if s==1 else 1-i,s),16,85)
        patch(tape,lambda i,j:lapel(j,.713+.313*i,s)+V((s*.84,-1.15,.24)),5,85)
        shell(1.76)
        begin('17 • Welt pocket '+str(s))
        def welt(t,k):
            return suit(s*(.573+.685*t),438+6.9*k+3*t,2.45)
        patch(tape,welt,29,4)
        if s>0:
            patch(azure,lambda i,j:suit(.556+i*.56,562+9*j+4*i,2.53),30,5)
        shell(2.13)
    begin('18 • Horn button and stitched loop')
    pos=suit(.06,455,3.6)
    sphere(button,pos,(7.65,3.62,7.65),n=24,h=13)
    stroke(tape,lambda t:suit(.1+.126*t,455,1.23),1.43,12)
    for x in [-1.44,1.44]:
        for z in [-1.44,1.44]:sphere(ink,pos+V((x,-3.39,z)),.81,n=8,h=5)
    end()
    group('05  /  Black tie')
    xf=pose((11,-81,624),('Y',.081),('X',.05))
    begin('19 • Pleated bow')
    for s in [-1,1]:
        def wing(u,v):
            x,w,h=blend([(1,5,5),(9,8,8),(19,10,12.2),(26,9.5,14.3),(29,8,13.2),(30,2.4,7),(30.3,.2,.5)],u*6)
            return V((s*x,(w+1.63*sin(6*v+u)*sin(pi*u))*cos(v)+u*3.4,h*pw(sin(v),.78)+u*.54))
        grid([[wing(t,s*a) for a in circle(36)] for t in steps(24)],bow,True,True)
        for k in [-1,1]:
            tube(tape,[(s*5,-7,0,.22),(s*12,-8,k*2,1.2),(s*19,-8,k*4,1.08),(s*27,-4,k*9,.06)],n=8)
    grid([[(7.2*pw(sin(a))*pw(cos(v)), -3-9*pw(cos(a))*pw(cos(v)),8.14*pw(sin(v))) for a in circle(24)] for v in [(t-.5)*3.13 for t in steps(17)]],tape,True,True)
    end()
    xf=I





# A wrist frame is shared by the sleeve, cuff opening and hand.
def cross_section(c,d,axis,w,h,N=36):
    d=V(d).normalized()
    u=(axis-d*axis.dot(d)).normalized();v=d.cross(u)
    return [V(c)+w*cos(a)*u+h*sin(a)*v for a in circle(N)]
if MODE!='head':
    group('06  /  Crossed sleeves')
    for s in [-1,1]:
        top=s<0
        side='R' if top else 'L'
        wrist=V((-26,-213,544) if top else (-6,-186.63,514))
        d=V((.706,-.611,-.386) if top else (-.778,-.488,-.396)).normalized()
        u=(Z-d*d.z).normalized()
        v=d.cross(u)
        def endpt(t,w):return (*list(wrist+d*t),w)
        path=([(-67,12,610,15),(-84,3,621,29),(-92,-19,621,37),(-98,-48,611,37.5),(-105,-85,594,36),(-106,-120,575,36),(-96,-149,564,34),endpt(-72,33.4),endpt(-53,32),endpt(-34,29),endpt(-21,27)] if top else
          [(74,14,602,16),(95,5,603,27),(107,-21,596,36),(111,-55,581,35),(110,-89,558,34),(93,-119,544,32.5),endpt(-91,32),endpt(-68,30),endpt(-49,27.5),endpt(-34,25.6)])
        begin('20 • Dinner sleeve '+side)
        p=curve(path,7)
        for _ in range(3):
            # Smooth the bend before parallel transport of the sleeve sections.
            p=[tuple(sum(p[i+k][j] for k in range(-4,5))/9 for j in range(4))
               if 5<=i<len(p)-10 else c for i,c in enumerate(p)]
        rows=[];axis=Z.copy()
        for i,c in enumerate(p):
            tangent=(V(p[min(i+1,len(p)-1)][:3])-V(p[max(0,i-1)][:3])).normalized()
            axis=(axis-tangent*axis.dot(tangent)).normalized()
            perp=tangent.cross(axis)
            row=[]
            for a in circle(52):
                t=i/(len(p)-1)
                fold=t+.037*cos(2*a+.5*s)+.022*sin(a-.34)
                f=(1.33*sin(5*a+6*t)+.93*sin(9*a-5*t))*sin(pi*t)**.6
                f+=(2.27*sin(fold*53)+1.13*cos(76*fold))*gauss((t-.41)/.22)
                f+=1.98*sin(64*fold+2)*gauss((t-.65)/.126)
                row.append(V(c[:3])+(c[3]+f)*(axis*cos(a)+perp*sin(a)))
            rows.append(row)
        grid(rows,blue)
        sleeve=shell(2.48)
        sm=sleeve.modifiers.new('Relax raglan','SMOOTH')
        sm.factor=.72;sm.iterations=4
        sleeve.modifiers.move(2,0)
        begin('21 • Sleeve seam and cuff buttons '+side)
        tube(cord,[row[25] for row in rows[7:]],.62,n=6,s=1)
        tube(azure,rows[-1]+[rows[-1][0]],1.23,n=7,s=1)
        for i in range(3):
            c=p[-4-i*3]
            norm=(-u*.84+v*(.55 if top else -.55)).normalized()
            center=V(c[:3])+norm*(c[3]+.72)
            sphere(button,center,(3.54,3.54,2.27),Z.rotation_difference(norm).to_matrix(),16,9)
        end()
        begin('22 • White barrel cuff '+side)
        cuffprofile=[(-44,22.3),(-19,22.2),(-6,21.4),(-2,21),(-1.4,20.1),(-2.2,19.2),(-6.4,19.4),(-18,19.9),(-44,20.1)]
        grid([cross_section(wrist+d*t,d,u,r*.955,r) for t,r in curve(cuffprofile,3)],shirt)
        for h in [-4.1,-19.4]:
            row=cross_section(wrist+d*h,d,u,20.68 if h>-10 else 21.4,21.49 if h>-10 else 22.37)
            tube(stitch,row+[row[0]],.43,n=6,s=1)
        sphere(metal,wrist-d*10-16.7*u+(13.7 if top else -13.7)*v,2.42,n=12,h=7)
        end()
        # Rotated knuckle row; fingers flex toward the palm on the far side.
        begin('23 • Closed fist and wrist '+side)
        offset=wrist+V((s*-30,-27 if top else -23,-27))
        def hand(x,y,z):return offset+V((-s*x,y,z+.07*x))
        grid([cross_section(wrist+d*t,d,u,w,h,32) for t,w,h in [(-21,14,16),(-12,15.3,17.04),(-1,16.2,17.24),(9,16.1,17.91),(18,16.4,18.45),(29,14.5,17.6),(38,10.1,12.1)]],skin,True,True)
        sphere(skin,hand(-3,2,1),(25.2,17.6,21.4),rot('Y',.47*s),28,18)
        muscle=hand(-9,2,11)
        sphere(skin,muscle,(23,17,16),rot('Y',.36*s),22,15)
        fingers=[]
        for j in range(4):
            x=18.15-12.11*j
            z=[.45,1.72,1.16,1.71][j]+(1.81 if j==3 else 0)
            y=[-9,-11,-10,-6.6][j]
            w=[6.79,6.99,6.85,6.29][j]
            pathF=[(x-5,y+7,z+10,w+1.8),(x,y,z-.31,w+.75),(x+1.2,y-1.3,z-12,w),(x+.62,y+1,z-20,w-.36),(x-.33,y+10,z-23,w-1.01),(x-1.2,y+19,z-19,w-1.4),(x-1.51,y+22,z-13,w-1.9),(x-1.57,y+22,z-10,2)]
            tube(skin,[(*hand(x1,y1,z1),r) for x1,y1,z1,r in pathF],n=13,s=4)
            fingers.append(pathF)
        tube(skin,[(*hand(x,y,z),r) for x,y,z,r in [(7,8,5,10),(17,9,2,10),(23,10,-6,8.6),(20,12,-15,7.93),(12,16,-19,6.6),(7,16,-18,3.9)]],n=15,s=4)
        meld(1.19,3)
        begin('24 • Knuckle details '+side)
        for j,finger in enumerate(fingers):
            x,y,z,r=finger[2]
            tube(warm,[(*hand(x-3,y-r+1,z),.04),(*hand(x,y-r+.03,z-.9),.33),(*hand(x+3,y-r+.94,z-.13),.03)],s=3,n=6)
        sphere(nail,hand(11,19.3,-23.2),(4.4,3.71,.97),rot('X',.38),16,9)
        end()







if MODE not in ('head','chest'):
    group('07  /  Pleated trousers')
    # Proximal thigh sweeps are merged into one seat. The far leg hangs almost vertical.
    begin('25 • Trousers')
    lathe(black,[(312,-10,-13,34,46),(324,-9,-10,62,63),(343,-8,-6,87,72),(374,-7,-5,102,75),(405,-5,-3,96,74),(436,-3,-2,86,72)],64,4)
    high=[(-27,-13,367,49),(-63,-31,358,52),(-97,-61,356,53),(-134,-93,353,48),(-165,-120,349,43),(-182,-132,341,42),(-187,-136,314,41),(-188,-136,272,37),(-189,-135,238,33),(-190,-133,215,33)]
    low=[(31,-6,374,52),(61,-18,346,52),(92,-39,302,52.4),(122,-61,260,46.4),(129,-65,236,43),(115,-52,199,42),(100,-35,158,42),(88,-21,110,39),(82,-15,69,38)]
    def pant(s,t,a,r=0):
        p=high if s<0 else low
        q=t*(len(p)-1)
        x,y,z,w=blend(p,q)
        tan=(V(blend(p,min(q+.45,len(p)-1))[:3])-V(blend(p,max(0,q-.45))[:3])).normalized()
        u=(X-tan*tan.x).normalized()
        v=tan.cross(u)
        f=1.04*sin(a*6+.05*z)+.54*sin(a*11-.015*z)
        k=t+.037*sin(3*a)+.008*cos(6*a)
        f+=(2.43*sin(k*71)+1.47*sin(k*51))*gauss((t-.51)/.131)
        f+=2.15*sin(34*t+4*a)*gauss((t-.31)/.15)
        f+=1.7*cos(4*a-.024*z)*gauss((t-.82)/.17)
        return V((x,y,z))+(w+r+f)*(u*cos(a)+v*sin(a)*1.035)
    for s in [-1,1]:
        grid([[pant(s,t,a) for a in circle(58)] for t in steps(74)],black,True,True)
    pants=meld(2.32,12)
    # Ease both thighs beneath the finished curved hem.
    for vertex in pants.data.vertices:
        p=vertex.co/U
        if p.z<235:continue
        raised=ease((-p.x-14)/37)
        front=ease((-p.y-17)/46)
        if raised:
            capheight=385+12*gauss((p.x+108)/45)
            p.z-=max(0,p.z-capheight)*raised*front*.91
        if p.x>0:
            drop=max(0,349-p.z)
            rr=math.hypot(p.x/(108+.73*drop),(p.y+4)/(75+.56*drop))
            if rr>1:
                blendin=ease((p.z-235)/116)*ease(p.x/36)
                p.x*=1-blendin*(1-1/rr)
                p.y=(p.y+4)*(1-blendin*(1-1/rr))-4
        vertex.co=p*U
    relax=pants.modifiers.new('Soft pleats','SMOOTH')
    relax.factor=.87;relax.iterations=8
    b.ops.object.modifier_apply(modifier=relax.name)
    from mathutils.bvhtree import BVHTree
    dg=b.context.evaluated_depsgraph_get()
    nearest=BVHTree.FromObject(pants,dg)
    def oncloth(p,r):
        pt,n,_,_=nearest.find_nearest(V(p)*U)
        return pt/U+n*r
    for s in [-1,1]:
        begin('26 • Pressed seam '+str(s))
        stroke(seam,lambda t:oncloth(pant(s,.349+.624*t,pi if s<0 else 0),-.02),.61,84)
        stroke(black,lambda t:oncloth(pant(s,.53+.446*t,pi*.5),.05),.71,54)
        end()
        begin('27 • Trouser turn-up '+str(s))
        grid([[pant(s,.96+.04*t,a,.69) for a in circle(60)] for t in steps(7)],black)
        stroke(seam,lambda t:pant(s,.964,t*tau,1.31),.46,60)
        shell(1.47)
        begin('28 • Ribbed sock '+str(s))
        def knit(z,x,y,w,d,a,t):
            r=.26*cos(a*24)+.62*cos(t*6+.51*cos(a))
            return x+(w+r)*sin(a),y-(d+r)*cos(a),z
        if s<0:
            lathe(seam,[(147,-190,-139,15,16),(171,-190,-138,19.3,20.8),(188,-190,-136,21,22),(203,-189,-135,22,24),(230,-188,-135,24,26)],84,5,knit)
        else:
            lathe(seam,[(26,76,-12,14,16),(43,77,-12,18.9,20.6),(59,79,-12,21.8,23),(83,83,-16,25,26),(103,88,-20,27,29)],84,5,knit)
        end()





if MODE not in ('head','chest'):
    group('08  /  Spectator shoes')
    for s in [-1,1]:
        planted=s>0
        xf=pose((77,-11,0),('Z',.957)) if planted else pose((-186,-123,129),('Z',-.49),('X',.356))
        # Longitudinal shoe last. q increases from heel to tip.
        last=[(-39,.3,16,22),(-37,12,16,42),(-32,20,15,57),(-22,24.6,15,61),(-9,26,14,55),(6,26,13,52),(23,25.6,10,54),(34,26.5,8,51),(49,29.7,7,42),(63,31.2,7,34),(78,30.8,7.4,30),(91,28,8.6,27),(101,21,10,26),(108,11.6,12,22),(110,.25,15,17)]
        def upper(q,a,dr=0):
            _,w,l,h=pick(last,q)
            return V(((w+dr)*pw(sin(a),.75),-q,(h+l)/2+((h-l)/2+dr)*pw(cos(a),.77)))
        begin('29 • White vamp '+str(s))
        grid([[upper(q,-a) for a in circle(44)] for q in [-39+149*t for t in steps(62)]],white,True,True)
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
            patch(enamel if cos(a)<-.42 else white,lambda u,v:throat(a+u*tau/60,v),1,6)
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


# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=10 if final else 3;sc.cycles.adaptive_min_samples=3;sc.cycles.adaptive_threshold=.088
sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=1
sc.render.resolution_percentage=100;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.76,.68,.73,1);nw[1].default_value=.27
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'PSY.glb'),export_format='GLB',export_apply=True,export_yup=True,export_texcoords=False,export_cameras=False,export_lights=False,export_animations=False)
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
lamp('Key',(2.64,-2.8,4.43),381,2.4,(1,.9,.81))
lamp('Fill',(-2,-3,1.8),74,2.4,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),750,1.37,(1,.64,.36))
lamp('Crown',(1.8,2.3,3.6),301,2.2,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','966e69',.87))
ground=floor.materials[0].node_tree
gp=ground.nodes['Principled BSDF'].inputs
gp['Emission Color'].default_value=(.398,.241,.222,1)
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
cam=add('Portrait',b.data.cameras.new('Lens'),(0,0,0));sc.camera=cam;cam.data.type='ORTHO'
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
        b.ops.wm.save_as_mainfile(filepath=str(D/'PSY.blend'),compress=True)
    b.ops.render.render(write_still=True)



if MODE=='head':
    view('.runs/face',-10,.4,(-5,-25,715),207,540,540)
    view('.runs/profile',79,.45,(-5,-25,715),208,420,420)
elif MODE=='chest':
    view('.runs/front',-10,.55,(0,-75,605),461,572,568)
    view('.runs/wrist',54,.56,(0,-180,525),295,482,446)
    view('.runs/top',-24,13,(0,-170,545),362,490,418)
elif MODE=='draft':
    view('.runs/main',-10,.48,(-30,-66,406),892,525,820)
    view('.runs/side',-85,.55,(0,-95,406),896,468,742)
    view('.runs/back',174,.54,(-29,0,406),892,466,744)
elif MODE=='fit':
    view('.runs/main2',-10,.6,(-30,-66,406),880,624,935)
    view('.runs/hem',27,.6,(2,-93,545),407,566,505)
    view('.runs/toe',157,.5,(-15,-40,394),875,468,722)

elif final:
    view('PSY_Studio',-10,.55,(-34,-69,403),881,1024,1584,True)
    # A sheet of three stills, all using the same sculpt and projection scale.
    import numpy as np
    from tempfile import TemporaryDirectory
    sc.cycles.samples=6
    w,h=556,1000
    panels=np.empty((h,w*3,4),np.float32)
    with TemporaryDirectory(dir=D/'.runs') as scratch:
        for i,(a,x,y) in enumerate([(0,-36,-60),(90,0,-94),(180,-36,-24)]):
            key=Path(scratch)/str(i)
            view(str(key),a,.51,(x,y,403),883,w,h)
            im=b.data.images.load(str(key)+'.png',check_existing=False)
            pixels=np.empty(w*h*4,dtype=np.float32)
            im.pixels.foreach_get(pixels)
            panels[:,w*i:w*(i+1)]=pixels.reshape((h,w,4))
            b.data.images.remove(im)
    out=b.data.images.new('Front, side and back',width=w*3,height=h,float_buffer=False)
    out.pixels.foreach_set(panels.ravel())
    out.file_format='PNG'
    out.filepath_raw=str(D/'PSY_Views.png')
    out.save()
    sc.cycles.samples=10
    view('PSY_Detail',9,.56,(3,-107,627),424,1120,1184)
