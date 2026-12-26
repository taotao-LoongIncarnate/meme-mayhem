"""回望 · static collectible. Usain Bolt, Blender 4.5 LTS, background process only.
Shared mesh helpers, base paints and studio adapted from the Wang maquette.
Place this file in an output folder. The final mode replaces the named outputs.
Usage: blender -b -t 3 --factory-startup --python-exit-code 1 -P sculpt.py -- draft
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
U=.00238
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


skin=paint('Sienna','743f27',.515,0,.33)
warm=paint('Sunlight','8f5033',.48)
crease=paint('Umber','572616',.57)
ear=paint('Concha','5a2313',.56)
nail=paint('Nails','b46f4f',.47)
lip=paint('Upper vermilion','6a291f')
lip2=paint('Lower vermilion','b95f45',.39)
mouth=paint('Mouth','2e0b0f',.76)
tongue=paint('Tongue','984035',.53)
teeth=paint('Enamel','fff0d7',.3)
sclera=paint('Ivory','fcead6')
iris=paint('Iris','49281a',.25)
ink=paint('Lash line','190f0e')
pupil=paint('Jet','110c0c',.23)
hair=paint('Dark roast','211718',.6,0,.37)
lock=paint('Chestnut','2b1e17',.48)
fade=paint('Temple fade','251b17',.52,0,.47)
metal=paint('Champagne','f5d19d',.23,.82)
yellow=paint('Canary race knit','ffda00',.59,0,.45)
lemon=paint('Gold piping','ffcb13',.46)
green=paint('Jade','128647',.58,0,.49)
blk=paint('Carbone','1b191f',.68,0,.62)
edge=paint('Flatlock','38333a',.52)
thread=paint('Onyx','15121a',.55)
bib=paint('Race paper','fbf8ef',.61)
scarlet=paint('Track red','d71e2c',.34,0,.25)
ruby=paint('Crimson panels','a90c1c',.4)
crimson=paint('Laces','f2393b',.45)
white=paint('Wing','fff4e5',.32)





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

# Portrait. The face has its own independent heading in the static pose.
group('01   /   Glance')
head=pose((76,0,720),('Z',.323),('Y',-.155),('X',.026))
xf=head
begin('01 • Malar plane, sockets, nose, chin')
skull=[(-51,.9,-21,1),(-49,10,-20,12),(-45,16,-17,19),(-38,21,-13,24),(-29,26,-6,31),(-19,30,-2,36),(-5,32.7,0,39),(8,33.4,1,40),(22,33.2,2,40),(35,30.8,3,36),(44,24,4,28),(50,14,5,17),(53,.3,5,.4)]
def relief(x,z):
    a=abs(x)
    def f(c,h,w,d):return exp(-((a-c)/w)**2-((z-h)/d)**2)
    line=11-.78*(z+7)-.029*(z+7)**2
    return (5.5*f(21,-4,10,9)-4.15*f(15,8,11,6.7)+4.45*f(14,17,14,5)
        +7.6*f(0,4,5.3,15)+9.1*f(0,-5,7.3,5.5)+6.6*f(8,-6,4.3,4.2)
        -2.1*f(0,-11,9,2.15)+1.1*f(2,-12,1.2,3.6)
        +4.4*f(0,-19,14,10)+4.7*f(0,-40,13,8)-2.6*f(0,-33,11,4)
        -2.1*f(line,-13,1.45,7)-2.7*f(19,-17,2.8,3)+1.4*f(22,-14,3.7,6)
        -1.4*f(22,-24,7,6)-.54*f(3,21,1.1,4))
def fy(x,z):
    _,w,cy,d=pick(skull,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
rows=[]
for t in steps(194):
    z=-51+104*t
    _,w,cy,d=pick(skull,z)
    rows.append([(w*sin(a),cy-d*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z) for a in circle(236)])
grid(rows,skin,True,True)
end()
def trace(m,data,offset=.23,n=9,flat=.72,s=4):
    p=curve(data,s)
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in p],n=n,s=1,axis=Y,flat=flat)
begin('02 • Helix and antihelix')
for s in [-1,1]:
    sphere(skin,(s*32,1,-9),(7.8,6,12.7),rot('Y',s*.23),26,16)
    sphere(ear,(s*34,-3.8,-8),(4.8,1.95,8.3),rot('Y',s*.27))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(30,-5,-3,1),(33,-5,1,1.5),(38,-4,2,2),(40,-4,-3,1.7),(39,-4,-10,1.6),(36,-5,-16,1.8),(32,-4,-20,2),(30,-4,-17,1)]],n=12)
    tube(warm,[(s*x,y,z,r) for x,y,z,r in [(31,-6,-15,1.8),(35,-6,-11,1.4),(34,-6,-6,1.15),(37,-5.7,-3,.12)]])
    sphere(skin,(s*30.9,-6,-10),(2.45,1.56,2.7))
    sphere(metal,(s*33,-6.5,-17.6),1.94)
    sphere(teeth,(s*33,-7.7,-17.6),1.31,n=9,h=6)
end()
begin('03 • Smile creases and raised brows')
for s in [-1,1]:
    def eye(t,k,d=0):
        x=s*(6.5+18.3*t)
        mid=6.6+2.23*sin(pi*t)-.54*t+s*.32
        z=mid+(k-.5)*(5.25+.22*s)*max(0,sin(pi*t))**.75
        return (x,fy(x,z)-.48-1.14*sin(pi*t)*sin(pi*k)-d,z)
    patch(sclera,lambda i,j:eye(i if s>0 else 1-i,j))
    off=.474-.135*s
    for m,w,d in [(ink,.228,.17),(iris,.202,.29),(pupil,.13,.43)]:
        patch(m,lambda i,j:eye(off+s*(2*i-1)*w*sqrt(1-.34*(2*j-1)**2),j,d),16,8)
    for t,k,r in [(off-.066*s,.68,.69),(off+.073*s,.39,.25)]:
        sphere(teeth,eye(t,k,.72),(r, .49*r,r),n=10,h=7)
    for k,m,r,d in [(0,crease,.48,.37),(1,ink,.84,.53)]:
        tube(m,[(*eye(t,k,d),.06+r*sin(pi*t)**.48) for t in steps(22)],n=8,s=1)
    trace(skin,[(s*6,6,.08),(s*11,4.5,1.05),(s*17,4.6,1.22),(s*22,4.4,.89),(s*26,6,.05)],.24)
    trace(crease,[(s*8,4,.05),(s*14,2.4,.35),(s*20,3,.29),(s*26,5,.05)])
    trace(crease,[(s*6,8,.04),(s*13,13.1,.51),(s*19,12.4,.33),(s*25,7,.04)])
    trace(hair,[(s*4,19.2,.47),(s*7,17.93,1.9),(s*13,19.4,2.4),(s*19,19.7,2.1),(s*24,17.8,1.2),(s*28,14,.13)],.84,12,.63)
    for j in range(14):
        x=5+1.35*j;z=17.85+1.5*gauss((x-18)/5)
        trace(lock,[(s*(x-.9),z-1.1,.02),(s*x,z,.29),(s*(x+2.2),z+1.4,.05)],1.68,6)
    trace(crease,[(s*3,23,.05),(s*2.7,19,.42),(s*4.4,15,.04)])
    for k in range(3):
        trace(crease,[(s*23.6,7-k*.8,.02),(s*26,7.5-k*1.8,.28),(s*29,9-k*3.7,.02)],.16)
    trace(ink,[(s*3,-8.6,.04),(s*4.8,-7.7,1.14),(s*7.2,-7.9,1.21),(s*8.9,-9,.15)],.42,10)
    trace(crease,[(s*10,-3,.05),(s*11.7,-6,.42),(s*10.3,-9,.36),(s*8,-10,.04)])
    trace(crease,[(s*11,-7,.05),(s*14.4,-10,.46),(s*18,-13,.52),(s*20,-17,.57),(s*18,-22,.08)],.19)
    trace(crease,[(s*22,-13,.04),(s*23.4,-17,.28),(s*21,-21,.04)])
for i in range(3):
    trace(crease,[(x,24.5+i*3.5+.8*cos(x*.243+i*.56),.02+.14*cos(pi*x/44)) for x in range(-22,23,4)],.12)
end()
begin('04 • Laugh')
def grin(t,k):
    w=max(0,1-t*t)**.73
    return -16.7+.65*t+(3.28*w-.87*gauss(t/.23))*k-11.16*w**1.56*(1-k)
def oral(i,k,d=.0):
    t=i*2-1
    x=17.45*t;z=grin(t,k)
    return (x,fy(x,z)-.68-d,z)
patch(mouth,oral,64,20)
patch(tongue,lambda i,j:oral(.5+.255*(2*i-1),.023+.3*j*sin(pi*i)**.57,.36),28,10)
for top,m in [(True,lip),(False,lip2)]:
    def lips(i,j):
        t=(2*i-1)*(1 if top else -1);x=17.5*t
        w=max(.0001,1-t*t)**.68
        z=grin(t,int(top))+j*w*((3.8+.81*gauss((abs(t)-.27)/.15)) if top else -4.1)
        return (x,fy(x,z)-.16-w*(2.51*(1-j)+2.33*sin(pi*j)**.74),z)
    patch(m,lips,64,14)
trace(crease,[(-8,-34,.02),(0,-35,.31),(8,-34,.02)])
end()
begin('05 • Enamel')
def pw(x):return math.copysign(abs(x)**.56,x)
for s in [-1,1]:
    for x,w,h in [(2.38,2.24,3.43),(6.86,1.97,3.23),(10.62,1.6,2.95),(13.57,1.14,2.13)]:
        def tooth(a,v):
            xx=s*x+w*pw(sin(a))*pw(cos(v))
            z=grin(xx/17.45,1)-h+.59+h*pw(sin(v))
            return xx,fy(xx,z)-1.65-1.22*pw(cos(a))*pw(cos(v)),z
        grid([[tooth(a,(t-.5)*3.13) for a in circle(18)] for t in steps(14)],teeth,True,True)
    for j in range(3):
        x=s*(1.96+3.75*j)
        z=grin(x/17.45,0)+.36
        sphere(teeth,(x,fy(x,z)-1.4,z),(1.87,.82,1.07),rot('Y',-x*.04),16,8)
end()

group('02   /   Crop & goatee')
begin('06 • Hairline')
def crop(a,t,r=0):
    th=abs(atan2(sin(a),cos(a)))
    z0=32.8-2.3*cos(6*a)*gauss(th/.67)-21*gauss((th-1.02)/.291)-33/(1+exp(-8*(th-1.22)))-31/(1+exp(-8*(th-1.86)))
    z=z0+(52.99-z0)*t
    _,w,y,d=pick(skull,z)
    r+=.34+1.6*sin(t*1.6)
    return V(((w+r*sqrt(1-t))*sin(a),y-(d+r*sqrt(1-t))*cos(a),z+r*t*t))
grid([[crop(a,t) for a in circle(118)] for t in steps(32)],fade)
end()
begin('07 • Short coils')
for i in range(2390):
    a=R(0,tau);t=1-R(.002,1)**1.04
    if t<.13:t+=.038
    v=crop(a,t)
    w=R(1.49,2.33)*(.8+.28*t)
    m=rng.choice([hair,hair,hair,lock])
    sphere(m,v,(w,w*.88,w*.84),rot('Y',a+t),8,5)
    if i%4==0:
        n=V((sin(a)*(1-t),-cos(a)*(1-t),t)).normalized()
        b1=n.cross(X if abs(n.x)<.85 else Z).normalized()
        b2=n.cross(b1)
        tube(m,[v+w*(n*.63+.69*b1*sin(k)+.71*b2*cos(k)) for k in [0,1,2,3,4,5]],w*.29,n=5,s=1)
end()
begin('08 • Tapered chin and moustache')
for s in [-1,1]:
    trace(fade,[(s*1,-11,.11),(s*5,-10.9,1.04),(s*11,-11.9,1.25),(s*15,-13.2,.75),(s*18,-16,.11)],.56)
    for j in range(93):
        x=s*R(1,15);z=-10.4-2.45*(x/15)**2+R(-.69,.69)
        trace(rng.choice([hair,lock]),[(x,z+.65,.04),(x+s*.49,z,.17),(x+s*1.25,z-.84,.02)],1.22,5,s=1)
    trace(fade,[(s*19,-18,.1),(s*19,-23,.49),(s*16,-32,.88),(s*11,-40,2.4),(s*6,-44,2)],.41)
sphere(hair,(0,-33,-45),(12.4,7,8.5),n=30,h=18)
for j in range(480):
    a=R(0,tau);x=13.4*sin(a)*sqrt(R(.02,1));z=-44+R(-5.4,6.8)+.29*abs(x)
    y=min(fy(x,max(-47,z)),-33-6*sqrt(max(0,1-(x/14)**2-((z+46)/10)**2)))
    tube(rng.choice([hair,hair,lock]),[(x,y+.61,z+2,.2),(x+R(-.73,.74),y-1.04,z,1.05),(x*.94,y-1.17,z-2.5,.81),(x*.9,y-.5,z-R(3.2,6.3),.07)],s=1,n=6)
end()
xf=I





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

if MODE!='head':
    group('03   /   Torso')
    torso=pose((0,0,0),('Z',1.293))
    xf=torso
    begin('09 • Trapezius and neck')
    lathe(skin,[(555,8,-30,58,43),(588,10,-39,64,42),(616,12,-45,67,40),(631,13,-48,66,39),(641,14,-50,55,33),(649,15,-52,41,29),(659,16,-54,27,24),(675,17,-58,22,23),(692,18,-63,23,24),(709,18,-65,25,26)],78,5)
    for s in [-1,1]:
        tube(skin,[(2*s+13,-86,628,6),(12*s+15,-77,652,4),(19*s+17,-65,674,4),(19*s+19,-52,702,5)],n=15)
    meld(1.25,6)
    # The chest follows a leaning axis. Shoulders are cut back at the armholes.
    data=[(440,62,49),(460,59,47),(486,54,44),(512,52,44),(538,58,48),(569,66,52),(590,72,56),(604,75,55),(625,75,49),(639,71,40),(648,65,30),(653,59,7)]
    def body(a,z,r=0):
        _,w,d=pick(data,z)
        g=gauss
        m=abs(sin(a))
        q=z+7*cos(a)+4*sin(3*a)
        wrinkle=(2.2*sin(.29*q)+1.42*cos(.43*q+a)+.75*sin(.73*q+3*a))*g((z-482)/31)*(.34+.74*m)
        wrinkle+=.85*sin(8*a+.052*z)*g((z-531)/68)+1.5*cos(4*a-.06*z)*g((z-602)/29)
        k=r+wrinkle*.69
        return V((.063*(z-441)+(w+k)*sin(a),-.244*(z-441)-(d+k)*cos(a),z-3.7*cos(a)*gauss((z-446)/20)))
    begin('10 • Sprinter singlet')
    grid([[body(a,446+129*t) for a in circle(164)] for t in steps(74)],yellow)
    def shoulder(u,v,back=False,r=0):
        q=2*u-1
        # Top is continuous across the shoulder. The front neckline scoops lower.
        zmax=653-(12 if back else 28)*gauss(q/.39)
        z=575+(zmax-575)*v
        a=q*(pi/2-.78*sin(v*pi*.62)**.67)
        a=pi-a if back else a
        p=body(a,z,r)
        p.y+=(-1 if back else 1)*max(0,abs(q)-.49)*2*8*v**9
        p.x+=q*7*v**5
        p.z-=abs(q)**3*3*v**5
        return p
    for back in [False,True]:
        patch(yellow,lambda i,j:shoulder(1-i if back else i,j,back),82,48)
    # Use matching loops at the crossing from lower body to upper panels.
    singlet=shell(1.22)
    import bmesh
    mesh=bmesh.new()
    mesh.from_mesh(singlet.data)
    bmesh.ops.remove_doubles(mesh,verts=list(mesh.verts),dist=.002*U)
    mesh.to_mesh(singlet.data)
    mesh.free()
    begin('11 • Taped neckline and arm openings')
    for back in [False,True]:
        stroke(blk,lambda t:shoulder(.237+.526*t,1,back,1.42),2.15)
        for side in [0,1]:
            stroke(lemon,lambda t:shoulder(side,t,back,.28),1.56)
            stroke(blk,lambda t:shoulder(.014+.972*side,t,back,.39),.58)
    for s in [-1,1]:
        a,b1=[shoulder(.5+.5*s,1,bk) for bk in [False,True]]
        stroke(lemon,lambda t:a.lerp(b1,t),1.4,8)
        c0,c1=[shoulder(.5+.263*s,1,bk,1.42) for bk in [False,True]]
        stroke(blk,lambda t:c0.lerp(c1,t)+Z*(3.22*sin(pi*t)),1.82,28)
        # Shoulder bridges over deltoids.
        patch(yellow,lambda i,j:shoulder(.5+s*(.245+.255*i),1,False).lerp(shoulder(.5+s*(.245+.255*i),1,True),j)+Z*(2.8*sin(j*pi)),25,10)
    for z in [447,452]:
        stroke(lemon,lambda t:body(t*tau,z,.45),1 if z==447 else .56,128)
    end()
    begin('12 • Side gussets and sprint slashes')
    for s in [-1,1]:
        def gusset(t,k):
            w=.155+.14*gauss(t/.26)+.29*t**6
            return body(s*pi/2+(k-.5)*w*2,446+129*t,1.04)
        patch(blk,lambda i,j:gusset(j,i),34,70)
        for back in [False,True]:
            def stripe(t,k):
                a=.69+.434*t+.043*(1-t)**2
                a+=.34*k*t**.69
                return body(s*(pi-a if back else a),467+64*t+14*t*k,1.58)
            patch(green,lambda i,j:stripe(j,i),13,33)
            def dart(t,k):
                a=.74+.56*t+.196*k*t
                return body(s*(pi-a if back else a),515+58*t+1.4*t*k,1.53)
            patch(blk,lambda i,j:dart(j,i),11,28)
    for i in range(4):
        def bolt(t,k):
            v=.04+.152*i+.30*t
            u=(.028+.022*i)+(.186-.023*i)*t+(.025+.012*i)*sin(pi*t)*k
            return shoulder(u,v,False,1.13)
        patch(blk,lambda u,v:bolt(u,v),26,5)
    shell(.51)
    group('04   /   Bib')
    def card(x,z,r=0):
        h=510+z
        a=x/67
        return body(a,h,2.55+r)
    begin('13 • Race paper and emerald strip')
    patch(bib,lambda i,j:card(74*(i-.5),60*j),48,34)
    patch(green,lambda i,j:card(74*(i-.5),46+14*j,.78),44,8)
    shell(.93)
    begin('14 • Pins and BOLT lettering')
    for x in [-33,33]:
        for z in [3,56]:
            sphere(metal,card(x,z,1.63),1.33,n=12,h=7)
    def stroke2(p,r=1.89):
        # Each letter lies on the chest curvature.
        tube(ink,[card(x,z,1.4) for x,z in curve(p,5)],r,s=1,n=10,axis=Y,flat=.41)
    stroke2([(-27.7,14),(-27.7,33)])
    for z in [14,23.5]:
        stroke2([(-27.7,z),(-19,z+.13),(-17,z+2),(-16.84,z+5),(-18.1,z+8.5),(-21,z+9.5),(-27.7,z+9.5)])
    stroke2([(-5,13.6),(-10,16),(-10.7,23.5),(-10,31),(-5,33.5),(.1,31),(.73,23.5),(.1,16),(-5,13.6),(-8,14.1)])
    stroke2([(7,33.7),(7,24),(7,14)])
    stroke2([(5.4,14),(11,14),(15.15,14)])
    stroke2([(16.2,32.4),(22,32.4),(30.5,32.4)])
    stroke2([(23.1,33),(23.1,24),(23.1,12.5)])
    end()
    xf=I







def muscle(a,b,w,d=None,out=Y,m=skin):
    a=V(a);b=V(b)
    z=(b-a).normalized();x=(out-z*out.dot(z)).normalized()
    sphere(m,(a+b)*.5,(w,d or w,(b-a).length*.5),Matrix((x,z.cross(x),z)).transposed(),52,32)
def fingertip(p,r):
    return tuple(V(p[:3])+(V(p[:3])-V(r[:3])).normalized()*p[3]*.72)+(.83,)

if MODE!='head':
    group('05   /   Drive')
    begin('15 • Right arm, triceps and trailing hand')
    tube(skin,[(53,-60,619,21),(25,-69,621,30),(-12,-75,612,26),(-53,-84,601,24),(-91,-90,590,19),(-108,-95,578,19),(-120,-100,555,20),(-133,-103,525,16.8),(-142,-108,493,12.6),(-148,-110,472,12.3),(-155,-111,459,10.9),(-157,-111,452,8.6),(-158,-111,446,5)],n=52,s=6)
    muscle((62,-63,629),(-34,-78,611),34,33)
    muscle((11,-73,602),(-89,-89,578),20.8,17.4)
    muscle((4,-74,620),(-106,-92,589),22.4,20.7)
    muscle((-101,-98,588),(-145,-104,503),20.1,18.7)
    muscle((-112,-101,584),(-130,-106,522),18.9,15.6)
    sphere(skin,(-100,-90,591),(16,16,15))
    sphere(skin,(-156,-112,452),(20.7,12.2,26),rot('Y',.34),28,20)
    muscle((-146,-112,474),(-139,-109,437),10.4,9.5)
    fingers=[]
    for i,(x,z,dx) in enumerate([(-172,442,-11),(-162,438,-10),(-152,437,-9),(-141,439,-6)]):
        length=[26,34,39,35][i]
        p=[(x+4,-113,z+13,5.7),(x,-114,z,5.1),(x+dx*.52,-114,z-length*.45,4.24),(x+dx*.91,-112,z-length*.78,3.97),(x+dx,-108,z-length,3.8)]
        fingers.append(p)
        tube(skin,p+[fingertip(p[-1],p[-2])],n=14,s=4)
        sphere(skin,(x,-115,z),5.14)
    tube(skin,[(-141,-109,461,8),(-133,-108,448,6.7),(-130,-106,437,5),(-127,-103,430,4.47),(-125,-102,428,2)],n=16,s=4)
    meld(.82,9)
    begin('16 • Trailing fingernails and joints')
    for p in fingers:
        x,y,z,r=p[-1]
        sphere(nail,(x+.48,y-5.19,z+1.1),(2.41,.94,3.44),rot('X',.48)@rot('Y',.18),14,9)
        for i in [2,3]:
            x,y,z,r=p[i]
            tube(crease,[(x-2.5,y-r+.84,z,.03),(x,y-r+.03,z+.25,.16),(x+2.5,y-r+.76,z+.55,.05)],s=3,n=6)
    sphere(nail,(-126,-107,432),(2.4,.75,3.3),rot('Y',-.46),12,9)
    end()
    begin('17 • Left arm and loose fist')
    tube(skin,[(53,54,623,21),(72,69,610,29),(81,77,584,25),(93,85,546,23),(101,91,518,19),(111,90,513,17),(125,87,531,18),(141,82,565,15.4),(151,78,593,12),(154,75,611,14)],n=48,s=6)
    muscle((59,61,650),(85,78,572),31.6,31.5)
    muscle((74,76,606),(98,86,527),23.4,21.6)
    muscle((86,76,605),(109,87,532),20,20.4)
    muscle((110,92,506),(146,82,572),18.9,18.3)
    sphere(skin,(102,90,512),(17.9,17.8,19))
    sphere(skin,(155,76,618),(19,14.2,28),rot('Y',-.11),26,18)
    muscle((160,78,591),(168,71,625),11,11)
    clenched=[]
    for i in range(4):
        x=152+4.7*i;z=647-9.85*i
        p=[(x-6,78,z-12,6.61-i*.42),(x+4.1,73,z-.2,6.3-i*.4),(x+5.2,63,z+3,5.64-i*.35),(x-4,57,z+.9,5.22-i*.35),(x-12,56,z-4.3,4.69-i*.31)]
        tube(skin,p+[fingertip(p[-1],p[-2])],n=16,s=5)
        clenched.append(p)
    tube(skin,[(147,73,607,10),(140,70,619,8.7),(136,66,631,6.3),(138,63,640,5.61),(141,62,643,3.1)],n=15,s=4)
    meld(.88,5)
    begin('18 • Leading knuckles and nails')
    for i,p in enumerate(clenched):
        x,y,z,r=p[-1]
        sphere(nail,(x+1.1,y-r+.36,z+.5),(3.1-i*.12,.67,2.4-i*.1),rot('Y',-.55),14,9)
        a,b2,c,r=p[-2]
        tube(crease,[(a+1,b2-r+.48,c-2,.04),(a,b2-r-.13,c,.18),(a-1.25,b2-r+.4,c+2,.03)],s=3,n=6)
    sphere(nail,(138,57.81,639),(3.2,.76,4.1),rot('Y',.28),16,10)
    end()



if MODE not in ('head','chest'):
    group('06   /   Stride')
    # Distal anatomical forms are blended before being fitted to the compression hem.
    begin('19 • High knee and medial calf')
    tube(skin,[(73,-32,403,38),(120,-35,395,41.8),(173,-34,382,35),(204,-33,370,30),(218,-32,360,26),(212,-32,343,24),(195,-34,312,25),(175,-36,275,26),(152,-37,234,20.6),(129,-38,188,15.7),(120,-38,154,15.3),(125,-38,142,13)],n=54,s=6)
    muscle((101,-36,413),(218,-33,374),35,28)
    muscle((103,-37,391),(211,-34,361),33,26)
    muscle((155,-41,391),(220,-39,359),26,25)
    sphere(skin,(220,-32,360),(24,24,22),rot('Y',.25),28,17)
    muscle((205,-33,335),(147,-36,237),28.9,28.1)
    muscle((201,-46,328),(153,-49,244),18.7,19)
    muscle((214,-32,340),(126,-36,173),14.6,13)
    sphere(skin,(121,-49,162),(8.3,6.8,10.4))
    thigh=meld(1.46,8)
    # Ease the covered part of the thigh into the leg opening.
    for v in thigh.data.vertices:
        p=v.co/U
        inside=min(1,max(0,(124-p.x+.43*(p.z-394))/17))
        if inside:
            p.z-=inside*max(0,p.z-416)*.95
            p.y=-35+(p.y+35)*(1-.09*inside)
            v.co=p*U
    begin('20 • Extended thigh, calf and Achilles')
    tube(skin,[(-43,34,359,39),(-76,35,323,42),(-109,35,283,34),(-132,34,253,26),(-144,33,246,23),(-181,33,220,25),(-216,32,193,27),(-251,30,167,21),(-292,28,131,15.8),(-323,27,103,15.2),(-333,27,90,14)],n=52,s=6)
    muscle((-66,36,345),(-138,37,255),34.5,32.5)
    muscle((-64,33,332),(-117,32,255),31,25)
    sphere(skin,(-128,34,251),(23,24.3,22.7))
    muscle((-151,37,248),(-243,40,178),25.2,25)
    muscle((-163,23,241),(-247,22,179),21.6,22.2)
    muscle((-154,32,225),(-311,30,111),15,13)
    sphere(skin,(-321,38,109),(10,6.5,8))
    meld(1.48,8)
    group('07   /   Compression')
    # Upper legs have different axes. Their rings blend into one waistband.
    begin('21 • Racing shorts')
    lathe(blk,[(387,-8,0,30,40),(408,-7,0,50,59),(428,-6,0,52,62),(452,-1,0,44,59),(463,3,0,41,55)],72,5)
    configs=[([(-43,-28,423,6),(-36,-28,415,31),(-18,-30,413,44),(13,-31,412,49),(43,-33,411,49),(78,-35,406,49),(103,-35,400,47.3),(124,-35,394,44.6)],-1),
             ([(24,29,450,9),(13,31,433,35),(-7,32,409,49),(-28,33,383,50),(-48,34,359,49),(-69,35,332,45.3),(-76,35,323,44.7)],1)]
    def pants(cfg,a,t,r=0):
        p,s=cfg
        n=len(p)-1
        x,y,z,w=blend(p,n*t)
        tang=(V(blend(p,min(t+.012,1)*n)[:3])-V(blend(p,max(0,t-.012)*n)[:3])).normalized()
        normal=V((.395,0,.919)) if s==-1 else V((.781,0,-.625))
        f=2.4*sin(8*a+25*t)*gauss((t-.48)/.16)+.29*sin(14*a-11*t)
        if s==-1:
            f+=1.74*sin(22*a+27*t)*gauss((t-.49)/.116)*gauss((a-2.63)/.54)
        return V((x,y,z))+(w+r+f)*(Y*cos(a)+normal*sin(a))
    for cfg in configs:
        grid([[pants(cfg,a,t) for a in circle(72)] for t in steps(66)],blk,True,True)
    shorts=meld(1.46,6)
    # Ease the hips under the slanted lower edge of the singlet.
    inv=torso.inverted()
    for vertex in shorts.data.vertices:
        v=inv@(vertex.co/U)
        if v.z>431:
            center=V((.063*(v.z-441),-.244*(v.z-441),v.z))
            q=v-center
            rho=math.hypot(q.x/52,q.y/40)
            if rho>1:
                fadein=min(1,(rho-1)/.121)
                rim=443.2+3.9*q.y/(abs(q.y)+11)-.059*max(0,vertex.co.x/U-55)
                v.z-=fadein*max(0,v.z-rim)*.984
                vertex.co=(torso@v)*U
    # Round only the waistband, retaining the cut edge at the leg openings.
    belt=shorts.vertex_groups.new(name='Waistband')
    belt.add([v.index for v in shorts.data.vertices if v.co.z > 421*U and v.co.x<86*U],1,'REPLACE')
    relax=shorts.modifiers.new('Waist ease','SMOOTH')
    relax.vertex_group=belt.name;relax.factor=.88;relax.iterations=10
    b.ops.object.modifier_apply(modifier=relax.name)
    shorts.vertex_groups.remove(shorts.vertex_groups['Waistband'])
    for cfg in configs:
        p,s=cfg
        begin('22 • Cuff '+str(s))
        grid([[pants(cfg,a,.932+.068*t,.61) for a in circle(88)] for t in steps(6)],thread)
        for t in [.94,.994]:
            stroke(edge,lambda u:pants(cfg,tau*u,t,1.1),.61,88)
        shell(.95)
        begin('23 • Fast stripe '+str(s))
        a0=pi if s==-1 else 0
        def inset(t,k):
            return pants(cfg,a0+(-.23+.17*t)+(k-.5)* .54*t,.56+.37*t,1.37)
        patch(yellow,lambda i,j:inset(j,i),14,31)
        stroke(edge,lambda i:pants(cfg,a0+.65,.45+.51*i,.51),.47,32)
        shell(.73)






    group('08   /   Track spikes')
    # Local X heel-to-toe, Y transverse. A flexed toe box for the planted foot.
    for s in [-1,1]:
        xf=(pose((121,-38,154),('Z',-.08),('Y',.531)) if s==-1 else pose((-329,27,100),('Z',.06),('Y',1.588)))
        shoeobjects=[]
        def flex(x):
            return (32 if s==1 else 8.2)*max(0,(x-55)/40)**2
        def solepoint(x,y,z):
            return V((x,y,z+flex(x)))
        def outline(a,k,z):
            x=30+64*k*pw(sin(a))
            y=21.8*k*pw(cos(a))*(.91+.084*sin(a)+.101*cos(2*a-1.9))
            return solepoint(x,-y,z)
        begin('24 • Spike plate '+str(s))
        rings=[(-34,.06),(-34,.89),(-33,.99),(-30,1),(-27,1),(-26,.98),(-26,.08)]
        grid([[outline(a,k,z) for a in circle(90)] for z,k in rings],ruby,True,True)
        stroke(scarlet,lambda t:outline(t*tau,1,-29),1.37,88)
        shoeobjects.append(end())
        # Vary vamp height, width and centre independently.
        profileS=[(-34,1,-26,-23),(-31,11,-29,-1),(-24,18,-29,10),(-12,18,-29,7),(1,18,-29,2),(15,18.7,-29,5),(30,19.3,-29,-1),(46,21,-29,-8),(61,21.9,-29,-11),(77,19.8,-29,-14),(88,14.2,-29,-16),(93,6,-29,-21),(94,.7,-28,-23)]
        def vamp(a,x,dr=0):
            _,w,lo,hi=pick(profileS,x)
            return solepoint(x,(w+dr)*pw(cos(a)),(lo+hi)/2+pw(sin(a))*((hi-lo)/2+dr))
        begin('25 • Red mesh upper '+str(s))
        grid([[vamp(a,x) for a in circle(52)] for x in [-34+128*t for t in steps(88)]],scarlet,True,True)
        stroke(ruby,lambda t:solepoint(-3+21*sin(t*tau),16.3*cos(t*tau),3.3-2.7*sin(t*tau)+1.72*cos(t*tau)**4),2.26,52)
        shoeobjects.append(end())
        begin('26 • Heel, vamp and contrast wings '+str(s))
        for side in [1,-1]:
            def flap(i,j):
                x=-23+88*i
                a=.68-1.22*i+(.38+1.04*i**2)*j*sin(pi*i)**.57
                return vamp(a if side==1 else pi-a,x,1.08)
            patch(white,flap,44,10)
            def heel(i,j):
                x=-32+31*i
                a=-.79+(1.71-.95*i)*j
                return vamp(a if side==1 else pi-a,x,.9)
            patch(ruby,heel,20,11)
            stroke(crimson,lambda i:heel(i,.96),.57,28)
            def flap2(i,j):
                x=13+53*i
                a=.69+.81*j
                return vamp(a if side==1 else pi-a,x,.74)
            patch(ruby,flap2,24,8)
        stroke(crimson,lambda i:vamp(tau*i,74,.37),.64,48)
        shoeobjects.append(shell(.73))
        begin('27 • Tongue and crossed laces '+str(s))
        patch(scarlet,lambda i,j:vamp(.97+1.21*j,11+58*i,1.6),40,10)
        for i in range(6):
            x=19+7.34*i
            for side in [-1,1]:
                a0=.97 if side==1 else pi-.97
                sphere(thread,vamp(a0,x,1.63),1.86,n=10,h=6)
                tube(crimson,[vamp(a0+side*t*1.2,x+6*t,1.78+1.5*sin(pi*t)) for t in steps(12)],1.15,n=8,s=1)
        for side in [-1,1]:
            tube(crimson,[(21,0,6),(25,side*10,9),(21,side*15,10),(16,side*9,9),(20,0,6),(28,side*3,5),(36,side*9,1)],1.29)
        shoeobjects.append(end())
        begin('28 • Pins '+str(s))
        for x,y in [(48,13),(48,-13),(62,15),(62,-15),(76,11),(76,-11),(87,0),(-20,9),(-20,-9)]:
            z=-34+flex(x)
            sphere(ruby,(x,y,z),(3.7,3.7,2.2),n=12,h=6)
            lathe(metal,[(z-5.6,x,y,.94,.94),(z-4.8,x,y,1.36,1.36),(z-2,x,y,2.4,2.4),(z-1.4,x,y,2.4,2.4)],10,2)
        shoeobjects.append(end())
        if s==1:
            # The lowest point of the forefoot sits on Z=0.
            dz=min(v.co.z for o in shoeobjects for v in o.data.vertices)
            for o in shoeobjects:o.data.transform(Matrix.Translation((0,0,-dz)))
    xf=I



# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=8 if final else 3;sc.cycles.adaptive_min_samples=3;sc.cycles.adaptive_threshold=.105
sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=1
sc.render.resolution_percentage=100;sc.render.threads_mode='FIXED';sc.render.threads=3
sc.view_settings.view_transform='Khronos PBR Neutral';sc.view_settings.look='None'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.76,.68,.73,1);nw[1].default_value=.27
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'Bolt.glb'),export_format='GLB',export_apply=True,export_yup=True,export_texcoords=False,export_cameras=False,export_lights=False,export_animations=False)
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
lamp('Key',(2.64,-2.8,4.43),323,2.27,(1,.9,.81))
lamp('Fill',(-2,-3,1.8),74,2.4,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),621,1.26,(1,.64,.36))
lamp('Crown',(1.8,2.3,3.6),230,2.4,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','76585c',.87))
ground=floor.materials[0].node_tree
gp=ground.nodes['Principled BSDF'].inputs
gp['Emission Color'].default_value=(.39,.243,.227,1)
ground.links.new(ground.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],gp['Emission Strength'])
add('Seamless',floor,(0,0,-.00035))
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
        b.ops.wm.save_as_mainfile(filepath=str(D/'Bolt.blend'),compress=True)
    b.ops.render.render(write_still=True)






if MODE=='head':
    view('.runs/face',25,.47,(75,0,724),142,494,494)
    view('.runs/look',-38,.44,(75,0,724),149,385,385)
elif MODE=='chest':
    view('.runs/chest',25,.46,(10,0,602),495,604,509)
    view('.runs/straight',88,.52,(22,0,606),421,430,488)
elif MODE=='draft':
    view('.runs/main',25,.49,(-49,0,391),864,641,780)
    view('.runs/side',0,.48,(-49,0,391),864,586,686)
    view('.runs/back',-117,.47,(-19,0,391),863,436,680)


elif MODE=='check':
    view('.runs/fit',24,.56,(35,-29,428),344,558,402)
    view('.runs/portrait',-3,.57,(-155,-112,450),149,416,422)
    view('.runs/shoe',0,.56,(42,0,420),330,574,446)
    view('.runs/front',90,.54,(-60,0,388),867,340,722)


elif final:
    view('Bolt_Studio',25,.47,(-50,0,389),855,1224,1530,True)
    import numpy as np
    from tempfile import TemporaryDirectory
    # The three orthographic stills retain identical elevation and scale.
    sc.cycles.samples=6
    h=1000
    views=[(90,466,0),(0,796,-51),(-90,466,0)]
    width=sum(row[1] for row in views)
    sheet=np.empty((h,width,4),np.float32)
    left=0
    with TemporaryDirectory(dir=D) as scratch:
        for a,w,x in views:
            key=Path(scratch)/str(a)
            view(str(key),a,.46,(x,0,389),858,w,h)
            im=b.data.images.load(str(key)+'.png',check_existing=False)
            pixels=np.empty(w*h*4,dtype=np.float32)
            im.pixels.foreach_get(pixels)
            sheet[:,left:left+w]=pixels.reshape((h,w,4))
            left+=w
            b.data.images.remove(im)
    out=b.data.images.new('Front, side, rear',width=width,height=h,float_buffer=False)
    out.pixels.foreach_set(sheet.ravel())
    out.file_format='PNG'
    out.filepath_raw=str(D/'Bolt_Views.png')
    out.save()
    sc.cycles.samples=9
    view('Bolt_Detail',26,.59,(53,-5,638),361,1160,1088)
