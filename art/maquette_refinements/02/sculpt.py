"""九转 · static collectible. Yu Tao, Blender 4.5 LTS, background process only.
Shared mesh helpers, base paints and studio adapted from the Wang maquette.
Place this file in an output folder. The final mode replaces the named outputs.
Run via the shared queue with blender -b -t 2 --factory-startup --python-exit-code 1 -P sculpt.py -- draft
Use model to save the two meshes, then render.py for the stills.
"""
import bpy as b, math, random, sys, os, json
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix
from pathlib import Path
D=Path(__file__).resolve().parent
MODE=sys.argv[-1]
final=MODE=='model'
(D/'.runs').mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
sc.unit_settings.system='METRIC'
U=.0022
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
skin=paint('Honey skin','d18356',.63,0,.31)
warm=paint('Blush','bd6243',.55)
crease=paint('Soft contour','ab573c')
ear=paint('Concha','b6533b')
nail=paint('Nails','f0ab8a')
lip=paint('Vermilion','a34144')
lip2=paint('Lower lip','c75a57',.37)
mouth=paint('Mouth','390f1b',.85)
teeth=paint('Enamel','fff2d8',.28)
sclera=paint('Ivory','a37760')
iris=paint('Iris','2b1817',.39)
ink=paint('Lashes','231217')
pupil=paint('Jet','090607',.41)
hair=paint('Black tea','140e14',.62)
lock=paint('Walnut','21161a',.59)
glint=paint('Hair lustre','382528',.56)
sole=paint('Natural rubber','edddc5')
gum=paint('Gum sole','976e54')
china=paint('Porcelain','f7f0db',.21)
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

# Compact jowls and lifted chin. Uneven buccal pads & tucked corners.
group('01  /  Portrait')
head=pose((0,-24,688),('Z',-.028),('Y',-.014),('X',-.048))
xf=head
begin('01 • Cheeks, nose and jaw')
skull=[(-68,.6,-14,1),(-66,13,-15,19),(-62,25,-13,31),(-56,38,-9,44),(-46,47,-6,52),(-34,53,-5,56),(-17,56.8,-5,58.7),(0,56.4,-4,59),(12,54,0,60),(28,55,2,61),(46,52,5,57),(64,40,6,43),(76,20,7,23),(79,1,7,1)]
def relief(x,z):
    a=abs(x)
    def g(c,h,w,d):return exp(-((a-c)/w)**2-((z-h)/d)**2)
    return (8.65*g(31,-9+.027*x,18,17)+3.62*g(42,-21,13,16)
        -5.2*g(20,12.6,13,7.2)+4.5*g(20,22,19,7.4)+1.6*g(17,6,13,4.8)
        +6.1*g(0,7,7.4,17)+12.8*g(0,-5,8.5,6.9)+9.34*g(10,-7.2,4.38,4.98)
        -3.4*g(6,-9.8,2.55,1.69)-1.4*g(0,-12.4,11,1.6)+1.1*g(3.1,-14,1.8,4.5)
        +5.82*g(0,-20.8,16,10)+3.0*g(0,-22,20,17)+5.9*g(0,-39,19,11)
        -2.86*g(0,-29.2,10.7,3.25)-.42*g(0,-50,17,4.05)
        -4.23*g(16.9,-21.6,3.36,3.96)-2.03*g(14.2-.43*(z+10),-15,2.74,8.62)
        +2.12*g(23,-23,7,9))
def fy(x,z):
    _,w,cy,d=pick(skull,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
rows=[]
for t in steps(176):
    z=-68+147*t
    _,w,cy,d=pick(skull,z)
    rows.append([(w*sin(a),cy-d*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z) for a in circle(208)])
grid(rows,skin,True,True)
face=end()
# Warm cheeks, cool lower jaw and shadow beside the nose, in vertex colour.
blush=paint('Peach / fired clay','d18356',.59,0,.17)
face.data.materials[0]=blush
tint=face.data.color_attributes.new(name='Flush',type='FLOAT_COLOR',domain='POINT')
for i,(x,y,z) in enumerate(p for row in rows for p in row):
    a=abs(x)
    def g(c,h,w,d):return exp(-((a-c)/w)**2-((z-h)/d)**2)*min(1,max(0,-y/37))
    red=.27*g(32,-8,18,16)+.22*g(0,-6,16,8)+.13*g(16,-21,6,5)
    shade=.47*g(21,14,20,7)+.36*g(14,-9,4,4)+.31*g(7,-10.8,6,1.68)+.37*g(16,-21.1,3.52,3.13)+.20*g(0,-31,14,4)+.15*g(0,-50,44,16)
    tint.data[i].color=(1-shade,.99-red-.87*shade,1-.77*red-.59*shade,1)
def trace(m,data,offset=.5,n=9,flat=.72,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in data],n=n,s=s,axis=Y,flat=flat)
def patch(m,fn,u=28,v=9):
    grid([[fn(i,j) for i in steps(u)] for j in steps(v)],m,False)
begin('02 • Ears and folds')
for s in [-1,1]:
    sphere(skin,(s*54,-2,-15),(10,11.8,17.8),rot('Y',s*.25),30,22)
    sphere(ear,(s*58,-9.9,-14),(5.86,4,11.4),rot('Y',s*.3)@rot('Z',s*.36))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(50,-9,-9,2),(53,-11,-3,2.5),(59,-10,-1,3),(64,-7,-7,2.8),(64,-7,-15,2.2),(61,-9,-23,2.5),(56,-10,-29,3.2),(51,-9,-28,1.35)]],n=12)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(54,-13,-23,2.6),(59,-14,-19,1.9),(57,-14,-12,1.8),(60,-13,-9,.2)]])
    sphere(ear,(s*62.3,-4.6,-14.8),(2.24,6.1,9.82),rot('Y',s*.24),22,14)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(60,-10,-6,1.4),(63,-5,-3,2),(65,-1,-10,1.8),(64,-1,-17,1.61),(61,-4,-24,.91)]],n=10)
    sphere(skin,(s*53,-13,-16),(3.7,2.5,4))
end()
begin('03 • Recessed eyes and lid margins')
for s in [-1,1]:
    def eye(t,k,d=0):
        x=s*(10.22+21.94*t)
        mid=11.74+1.04*sin(pi*t)-1.32*t+s*.27
        z=mid+(k-.5)*(3.49+s*.21)*max(.009,sin(pi*t))**.8
        return (x,fy(x,z)-.36-3.61*sin(pi*t)**.72*(1-.46*(2*k-1)**2)-d,z)
    patch(sclera,lambda i,j:eye(i if s>0 else 1-i,j))
    for m,w,d in [(iris,.306,.16),(pupil,.221,.32)]:
        patch(m,lambda i,j:eye(.47+s*(2*i-1)*w*sqrt(1-.21*(2*j-1)**2),j,d),18,10)
    for t,k,r in [(.477-.073*s,.61,.72),(.46+.087*s,.39,.235)]:
        sphere(teeth,eye(t,k,.51),(r,.49*r,r),n=12,h=8)
    # Rolled lids emerge from the canthi and turn back into the orbital rim.
    for top in [0,1]:
        def lid(i,j):
            t=i if s==(1 if top else -1) else 1-i
            x,y,z=eye(t,top,.04)
            w=max(.012,sin(pi*t))**.65
            h=(5.62 if top else -4.34)
            z+=h*j*w
            y=fy(x,z)+(.89*j-.42)-(1-j)*1.98*w-(2.22 if top else 1.14)*w*sin(pi*j)
            return x,y,z
        patch(skin,lid,38,11)
        tube(ink if top else skin,[(*eye(t,top,.14),.057+(.92 if top else .39)*sin(pi*t)**.6) for t in steps(32)],n=8,s=1)
    trace(warm,[(s*10,15.2,.04),(s*16,17.1,.37),(s*24,17.75,.41),(s*30,15.75,.24),(s*35,12,.05)],.26)
    trace(crease,[(s*15,6.3,.02),(s*21,5.66,.28),(s*29,6.1,.22),(s*34,7,.04)],.14)
    trace(hair,[(s*9,23.5,.25),(s*14,24.9,2.2),(s*21,26.45,2.52),(s*31,25.7,1.79),(s*39,21,.09)],.69,12,.59)
    for i in range(8):
        t=i/8
        trace(lock,[(s*(10+21*t),22.2+1.87*t,.09),(s*(12+21*t),25.87,.39),(s*(14+21*t),26.1,.07)],1.01)
    trace(crease,[(s*13.6,-4,.05),(s*14.35,-7.2,.49),(s*12,-10,.29),(s*8,-11,.02)],.21)
    trace(mouth,[(s*3.9,-10.5,.06),(s*5.8,-9.49,1.24),(s*8,-9.41,1.38),(s*10,-10.21,.1)],.67,10)
    trace(warm,[(s*14,-11,.04),(s*17,-14.7,.27),(s*19.2,-18.6,.19),(s*19.5,-20.5,.04)],.15)
    for j in range(39):
        x=s*R(23,46);z=R(-21,3)
        sphere(warm,(x,fy(x,z)+.04,z),R(.11,.46),n=6,h=4)
end()
begin('04 • Cupid bow and lip seam')
def lipline(t):return -21.6+.26*t*t+.31*sin(pi*t)-.46*gauss(t/.17)
for top,m in [(True,lip),(False,lip2)]:
    def lips(i,j):
        t=(2*i-1)*(1 if top else -1); x=15.97*t
        w=max(.006,1-t*t)**.73
        z=lipline(t)+j*w*((5.62+1.63*gauss((abs(t)-.28)/.21)) if top else -7.34)
        return (x,fy(x,z)+.15-w*(3.66*(1-j)+2.74*sin(pi*j)**.76),z)
    patch(m,lips,48,13)
tube(mouth,[(16.04*t,fy(16.04*t,lipline(t))-.22-3.66*(1-t*t)**.73,lipline(t),.87-.25*abs(t)) for t in [i*2-1 for i in steps(48)]],s=1,n=10)
for s in [-1,1]:
    trace(mouth,[(s*14,-21.5,.09),(s*15.88,-21.28,.86),(s*16.92,-21.12,.71),(s*17.15,-22.88,.08)],.54)
end()

# The crowns flow towards an offset whorl. Each lock is a broad low
# lenticular section with its own tip, break line and tangent.
group('02  /  Bowl cut')
fringe=[(55,22),(63,23),(68,32),(70,44),(66,59),(54,72),(31,81),(13,85),(.22,86)]
sides=[(52,-7),(61,0),(69,10),(73,26),(69,46),(55,65),(39,78),(17,84),(.22,86)]
back=[(42,-51),(55,-46),(63,-31),(76,-10),(82,14),(73,46),(54,69),(31,82),(.22,86)]
def ease(v):
    t=max(0,min(1,v));return t*t*(3-2*t)
def cap(a,q,dr=0):
    theta=abs(atan2(sin(a),cos(a)))
    u=ease((theta-.43)/.77);v=ease((theta-1.57)/.71)
    r,z=[(1-v)*((1-u)*f+u*g)+v*h for f,g,h in zip(blend(fringe,q*8),blend(sides,q*8),blend(back,q*8))]
    z+=(-6*gauss((theta-1.16)/.13)+13*gauss((theta-1.56)/.26)+1.36*sin(5*a+.52)+1.13*cos(11*a)+.91*cos(19*a-.3)+.48*sin(28*a+.8))*(1-q)**3
    r+=dr*cos(q*1.55)
    return V((1.002*r*sin(a)-7*q*q,-r*cos(a)+18*q*q,z+dr*sin(q*1.55)))
begin('05 • Undercut and crown')
grid([[cap(a,q) for a in circle(156)] for q in steps(51)],hair,True,True)
for s in [-1,1]:
    for j in range(8):
        tube(hair,[(s*(51+j*.7),-27+j*2,18,4),(s*(53+j*.54),-20+j*1.67,5,3),(s*(51+j*.65),-20+j*1.76,-10+R(-5,4),.1)],n=8)
end()
begin('06 • Swept fringe, temples and nape')
for count,base,span in [(46,.56,1),(104,1.43,.32),(108,2.13,.078)]:
    for j in range(count):
        a=tau*(j+R(-.36,.36))/count
        start=R(-.043,.07) if count==46 else R(.01,.24)
        if count==108:start=R(.035,.58)
        endq=R(.84,1) if count!=108 else min(.99,start+R(.23,.57))
        off=R(-.071,.071)
        sweep=.154*sin(2.4*a+.71)+.046*cos(8*a)+off*.59
        w=R(.064,.124)*span
        H=R(1.12,2.36)*span**.67
        m=rng.choice([hair,hair,lock,lock,glint] if count==108 else [hair,hair,lock])
        def strand(t,k):
            q=start+(endq-start)*t
            wave=sin(pi*t**.72)**.61
            b=a+sweep*sin(4.12*t)+.43*q*q+.011*sin(9*t+3*a)+k*w*(.015+wave)
            d=(base+H*max(0,1-k*k)**.64)*(.06+wave)-.69*(1-t)**5
            return cap(b,q,d)
        if count!=108:
            rows=[]
            for t in steps(28 if count==46 else 21):
                rows.append([strand(t,sin(k)) if cos(k)>=0 else cap(a+sweep*sin(4.12*t)+.43*(start+(endq-start)*t)**2+.011*sin(9*t+3*a)+sin(k)*w*(.015+sin(pi*t**.72)**.61),start+(endq-start)*t,-.24-.67*abs(cos(k))) for k in circle(12 if count==46 else 8)])
            grid(rows,m,True,True)
        else:
            tube(m,[(*strand(t,0),.029+.21*sin(t*pi)) for t in steps(16)],n=5,s=1)
# Narrow, softly tapered filaments change direction at a displaced part.
for j in range(206):
    a=tau*(j+R(-.25,.25))/206
    start=R(.02,.40);stop=R(.71,.992)
    sway=.154*sin(2.4*a+.71)+.046*cos(8*a)+R(-.043,.043)
    p=[]
    amp=R(1.37,2.54)
    for t in steps(21):
        q=start+t*(stop-start)
        u=a+sway*sin(4.12*q)+.43*q*q+.015*sin(q*8+3*a)
        p.append((*cap(u,q,amp*sin(pi*q)**.5+.42*sin(t*pi)),.018+.26*sin(t*pi)**.58))
    tube(rng.choice([lock,hair,hair,glint]),p,n=5,s=1)
# Fine tapered breaks across the lower edge and separate wisps over the ears.
for j in range(86):
    a=R(-1.36,1.36) if j<55 else R(-.5,.52)
    first=cap(a,.18,2.5)
    p=cap(a-.043,.11,2.27)
    q=cap(a-.078,.068,1.8)+V((R(-1.9,1.9),-.8,R(-6.8,-1.73)))
    tube(rng.choice([hair,lock]),[(*first,.76),(*p,1.13 if j%3 else .64),(*q,.075)],n=6,s=5)
# Thin stray ends leave the mass of hair, especially in rim light.
for j in range(63):
    a=-2.97+j*.096+.035*cos(j*8)
    t=.035+.061*sin(j*3.73)
    m=lock if j%4 else hair
    tube(m,[(*cap(a,.43,1.4),.45),(*cap(a-t,.31,2.95),.45),(*cap(a-t*1.34,.18,3.7+sin(j)),.31),(*(cap(a-t,.083,3.3)+V((1.18*sin(j),-1.7,-4.9+2.1*cos(j*11)))),.08)],n=6,s=5)
end()
xf=I

if MODE!='head':
    group('03  /  Jersey')
    knit=paint('Storm blue','505377',.76,0,.47)
    welt=paint('Indigo binding','444668',.78,0,.71)
    blue=paint('Blue topstitch','717598',.7)
    linen=paint('Flour linen','ebd9c9',.74,0,.37)
    band=paint('Ecru twill','f5e4d3',.71,0,.46)
    dart=paint('Flax thread','c8ab93',.69)
    coal=paint('Graphite terry','322e39',.79,0,.9)
    rib=paint('Graphite edge','26232b',.74,0,.7)
    shoe=paint('Night canvas','302b33',.68,0,.7)
    lace=paint('Cord','615660',.63,0,.45)
    def solid(th=1.6,bev=.62):
        o=end()
        mod=o.modifiers.new('Cloth thickness','SOLIDIFY')
        mod.thickness=th*U;mod.offset=0
        mod=o.modifiers.new('Folded edge','BEVEL')
        mod.width=bev*U;mod.segments=3;mod.limit_method='ANGLE';mod.angle_limit=1.2
        return o
    def rolled(m,fn,t0,t1,r=.56,n=60):
        tube(m,[fn(t0+(t1-t0)*i) for i in steps(n)],r,n=7,s=1)
    begin('07 • Neck')
    lathe(skin,[(570,0,0,42,42),(603,0,-1,42,45),(628,0,-2,46.2,47.3),(654,0,-4,48,51),(687,0,-5,48,54)],64,6)
    end()
    torso=[(324,111,83,-1),(328,114,85,-1),(362,111,88,-3),(391,104,88,-5),(407,102,87,-5),(420,109,93,-6),(437,110,93,-6),(464,105,90,-4),(504,105,85,-2),(547,113,79,0),(576,109,71,1),(591,99,63,1),(604,82,57,1),(616,47,48,0),(618,40,41,0)]
    def shirtpoint(a,z,dr=0):
        _,w,d,y=pick(torso,z)
        x=w*sin(a)
        g=gauss
        f=(1.7*sin(8*a+.022*z)+1.4*cos(13*a-.015*z)+.85*cos(18*a+.004*z))
        f*=.72+g((z-422)/22)
        f+=(4*g((z-419-9*sin(4*a))/6)-3*g((z-429-8*sin(4*a))/6)+3*g((z-439-9*sin(4*a))/8))*abs(sin(a))**.5
        f+=2.3*sin(12*a+.072*z)*g((z-513)/45)*sin(a)**4
        r=dr+f*ease((616-z)/43)*(1-.89*gauss((z-392)/33))
        return ((w+r)*sin(a),y-(d+r)*cos(a),z-20*max(0,cos(a))**2*ease((z-583)/35))
    begin('08 • T-shirt and soft waist creases')
    grid([[shirtpoint(a,z) for a in circle(112)] for z in [324+294*t for t in steps(116)]],knit,True,True)
    end()
    begin('09 • Hem and collar')
    grid([[shirtpoint(a,325+12*t,1.15) for a in circle(112)] for t in steps(5)],welt)
    def collar(a,t):
        return shirtpoint(a,617-6.3*t,1.56)
    grid([[collar(a,t) for a in circle(96)] for t in steps(6)],welt,True,False,True)
    solid(2.5,.8)
    begin('10 • Collar piping')
    for t in [.05,.91]:rolled(blue,lambda a:collar(a,t),0,tau,1.32,96)
    rolled(blue,lambda a:shirtpoint(a,335,2.1),0,tau,.57,112)
    end()
    for s in [-1,1]:
        def sleeve(a,t,dr=0):
            x,y,z,rx,ry,rz=blend([(43,1,590,17,28,18),(60,1,577,26,43,28),(78,1,560,33,46,34),(94,-1,540,35,46,31),(107,-3,523,36,43,23),(119,-7,500,36,40,19),(125,-10,490,36,40,17)],t)
            u=sin(a);v=cos(a)
            g=gauss
            f=1.5*sin(6*a+.43*t+s*.3)+1.15*cos(10*a-.49*t)
            f+=g((t-3.75)/1.15)*(3*sin(3.1*t+4*a+s*.4)+2.1*cos(7*a+.7*t))*max(0,-u+.34)
            f+=(g((t-3.6+.84*u)/.32)*2.18-g((t-3.95+.87*u)/.19)*1.65)*(1-.69*max(0,u))
            f+=2.61*g((t-4.6+.51*v)/.21)*(.2-u)
            r=dr+f*ease((t-.46)/1.98)*(1-.81*ease((t-4.51)/.96))
            return (s*(x+(rx+r)*u),y-(ry+r)*v,z+(rz+.58*r)*u+1.7*v+1.38*cos(4*a+s)*ease((t-3)/2))
        begin('11 • Tailored sleeve '+str(s))
        grid([[sleeve(a,t*6) for a in circle(72)] for t in steps(59)],knit,True,False,s>0)
        grid([[sleeve(a,5.05+t*.95,1.09) for a in circle(72)] for t in steps(8)],welt,True,False,s>0)
        solid(1.82)
        begin('12 • Double stitch '+str(s))
        for t in [5.12,5.26,6]:rolled(blue if t<6 else welt,lambda a:sleeve(a,t,1.92),0,tau,.43 if t<6 else .94,72)
        rolled(welt,lambda a:sleeve(a,2.14-.24*cos(a),.79),0,tau,.82,72)
        rolled(blue,lambda a:sleeve(a,2.24-.24*cos(a),.93),0,tau,.32,72)
        end()
    group('04  /  Apron')
    # Panel bounded by the waist ties and a curved arm opening.
    def bib(a,z,dr=0):
        _,w,d,y=pick(torso,z)
        f=.74*sin(a*14+z*.022)+.64*cos(a*19-z*.015)
        f+=gauss((z-413)/17)*(2.6*sin(19*a+.07*z)+2.7*cos(27*a-.04*z)+2.3*sin(34*a))
        r=dr+6.8+f*.83+1.82*gauss((z-425-20*sin(3*a))/6)
        return ((w+r)*sin(a),y-(d+r)*cos(a),z-20*max(0,cos(a))**2*ease((z-583)/35))
    def opening(t):return .676+.56*(1-t)**1.38+.53*(1-t)**5
    def front(i,j,dr=0):return bib((2*i-1)*opening(j),397+160*j,dr)
    def apron(a,t,dr=0):
        # Broad sagging folds converging at the knot.
        z=188+209*t+(1-t)*(6*(1-cos(a))+1.47*cos(6*a)+.96*sin(9*a))
        w=135-25*t;d=98-3*t
        f=2.3*sin(10*a+.8*t)+1.35*cos(17*a+1.6*t)+1.15*cos(23*a-t)
        # The compressed outer folds span a progressively shorter arc at the tie.
        u=sin(a)+.087
        h=1.0-.61*min(1,(u/.79)**2)
        fold=(z-353-59*u*u-2.45*sin(6*a+.74))/h
        pull=gauss(((a+.14)/1.06)**6)
        f*=1-.6*pull*gauss((z-331)/62)
        f+=pull*(9.5*gauss((fold+2)/13)-3.2*gauss((fold-12)/7)+9.2*gauss((fold+44)/18)-3.7*gauss((fold+24)/9)+5.6*gauss((fold+93)/24)-2.6*gauss((fold+69)/14))
        f+=4.3*sin(17*a-4*t)*gauss((a-.89)/.34)
        f+=gauss((t-.85)/.17)*(2.21*sin(16*a+3*t)+1.52*cos(24*a-2*t))
        curve1=a-.76-.19*t
        f+=gauss((t-.58)/.32)*(6*gauss((curve1-.14)/.09)-4.9*gauss(curve1/.055)+3.24*gauss((curve1+.11)/.068))
        f+=gauss((t-.37)/.33)*4.95*cos(12*a+2*t)*abs(sin(a))
        f+=gauss((t-.55)/.4)*2.78*cos(9*a-1.9*t)
        f+=gauss((a+.75)/.42)*4.04*sin(z*.103+10*a)*gauss((t-.7)/.24)
        f+=4.2*gauss((a-.22-.59*t)/.08)*gauss((t-.71)/.21)
        r=dr+f*(1-.96*gauss((t-1)/.087))+5.4*gauss((t-.72)/.22)
        r+=3.21*gauss((a+.45-.21*t)/.098)*gauss((t-.47)/.43)
        r-=2.4*gauss((a+.53-.21*t)/.082)*gauss((t-.44)/.38)
        return ((w+r)*sin(a),-5-(d+r)*cos(a),z)
    def lower(i,j,dr=0):return apron((2*i-1)*1.69,j,dr)
    begin('13 • Bib and draped panel')
    patch(linen,front,88,58);patch(linen,lower,148,122)
    solid(2.2,.9)
    begin('14 • Turned borders')
    patch(band,lambda i,j:front(i,.917+.083*j,1.9),76,6)
    patch(band,lambda i,j:lower(i,.049*j,1.9),110,4)
    for s in [-1,1]:
        patch(band,lambda i,j:bib(s*(opening(j)-.068)+.065*i,397+160*j,1.85),6,56)
        patch(band,lambda i,j:apron(s*1.65+.069*(i-.5),j,1.9),5,55)
    solid(1.7)
    begin('15 • Seams')
    for fun,t in [(front,.926),(front,.99),(lower,.043)]:
        rolled(dart,lambda i:fun(i,t,2.79),0,1,.39,108)
    for s in [-1,1]:
        rolled(dart,lambda j:bib(s*(opening(j)-.052),397+160*j,2.7),0,1,.43)
        rolled(dart,lambda j:apron(s*1.633,j,2.78),0,1,.43)
    end()
    # Continuous strap turns around the back of the neck.
    def ribbon(m,controls,width,axis=X,n=6):
        p=curve(controls,n);rows=[]
        for i,c in enumerate(p):
            d=(V(p[min(len(p)-1,i+1)])-V(p[max(i-1,0)])).normalized()
            active=axis
            if c[2]>600:
                f=ease((c[1]+31)/49)
                active=axis*(1-f)+Z*f
            u=(active-d*active.dot(d)).normalized()
            rows.append([V(c)+width*(k-.5)*u+.82*sin(pi*k)*d.cross(u) for k in steps(6)])
        grid(rows,m,False)
        return rows
    begin('16 • Neck loop')
    straps=[]
    for s in [-1,1]:
        straps.append(ribbon(band,[(62*s,-74,545),(58*s,-71,567),(52*s,-61,593),(47*s,-43,608),(46*s,-24,618),(46*s,5,620),(39*s,29,618),(22*s,43,619),(0,47,619)],17,X if s==1 else -X))
    solid(3.5,1.35)
    begin('17 • Strap selvedges')
    for rows in straps:
        for k in [0,-1]:tube(linen,[r[k] for r in rows],1.65,s=1)
    end()
    def belt(a,t):
        z=382+16*t+2.55*sin(a)+1.85*sin(2*a)+2.7*cos(a)+4.51*gauss((a-.84)/.39)-1.78*cos(3*a)
        r=5.65+1.14*sin(pi*t)+.91*sin(4*a+.72*t)+1.5*sin(2*pi*t+3*a)*gauss((a-.88)/.56)
        return ((112+r-9*ease((.22-cos(a))/.74))*sin(a),-5-(96+r-11*ease((.45-cos(a))/.95))*cos(a),z)
    begin('18 • Waist tape')
    grid([[belt(a,t) for a in circle(112)] for t in steps(9)],band)
    solid(3.4,1.34)
    begin('19 • Piping')
    for t in [0,1]: rolled(linen,lambda a:belt(a,t),0,tau,1.83,112)
    end()
    xf=pose((78,-88,393),('Z',.52))
    begin('20 • Side bow')
    ribbon(band,[(0,-10,0),(13,-18,4),(24,-16,7),(29,-9,8),(26,-1,6),(14,2,3),(0,-3,0)],16,Z)
    ribbon(band,[(0,-3,0),(-9,-15,4),(-17,-14,6),(-22,-9,6),(-19,-4,4),(-8,-2,3),(0,-6,0)],15,Z)
    ribbon(band,[(0,-4,0),(-4,-12,-13),(-9,-14,-29),(-10,-21,-55),(-15,-26,-78),(-14,-25,-83)],18)
    ribbon(band,[(0,-4,0),(10,-12,-14),(18,-13,-32),(27,-13,-56),(29,-14,-60)],16)
    solid(2.79,1.12)
    begin('21 • Knot')
    xf=xf@pose((0,-15,0),('Y',-.42))
    lathe(band,[(-11,0,0,6,6),(-9,0,0,9,8),(-4,0,0,9.8,9),(1,0,-1,9,8),(6,0,0,9,9),(10,0,1,8.5,7),(11,0,1,6,5)],24,3)
    for j in [-5,5]:
        tube(linen,[(j,-6,-9),(j-1,-7.8,-4),(j+.5,-8,3),(j+1,-6.5,9)],.92,n=7)
    end()
    xf=I

    # Restore the approved arrangement of garnish after changing the hair.
    rng.seed(7637)
    for _ in range(172):rng.random()
    for _ in range(82):
        for j in range(4):rng.random()
        rng.randrange(3)
        for i in range(2):
            rng.random();rng.randrange(3)
            for k in range(25):rng.random()
    for _ in range(54*15):rng.random()
    group('05  /  Service')
    tray=pose((0,-215,446),('X',.276),('Z',-.012))
    xf=tray
    begin('22 • Wheel-thrown platter')
    rim_section=[(0,.2),(0,50),(-2,55),(-3,57),(-3,61),(.2,63),(2,72),(5,85),(10,99),(14,106),(16,107),(17,105),(16.6,101),(13,93),(9,84),(6.2,74),(5.2,64),(5,.2)]
    profile(china,rim_section,120,4)
    ring(china,16,106,1.16,120)
    end()
    amber=paint('Soy caramel','812f0c',.23)
    oil=paint('Chilli oil','dc6b19',.19)
    glaze=paint('Lacquer','681908',.26)
    dark=paint('Reduction','4b150b',.29)
    gold=paint('Golden edge','c25b24',.29)
    scallion=paint('Scallion','8ba82b',.43)
    green=paint('Coriander','577619',.45)
    light=paint('New leaf','93b629',.43)
    begin('23 • Pool of sauce')
    grid([[(r*(1+.017*sin(9*a)+.028*cos(7*a)+.011*sin(15*a))*sin(a),-r*(1+.017*sin(9*a)+.028*cos(7*a)+.011*sin(15*a))*cos(a),z) for a in circle(114)] for z,r in [(4,1),(4,69),(7.4,76),(7.95,75),(7.9,70),(7.9,1)]],amber,True,True)
    for j in range(60):
        a=R(0,tau);r=R(61,77)
        sphere(oil,(r*sin(a),r*cos(a),7.88+max(0,r-76)*.29),(R(.6,2.7),R(.65,2.9),.51),n=10,h=6)
    end()
    rolls=[(-48,1,23,41),(-12,37,25,50),(37,30,23,41),(48,-15,22,39),(2,-36,25,42)]
    for j,(x,y,r,h) in enumerate(rolls):
        xf=tray@pose((x,y,7),('Z',R(-1,1)),('X',R(-.08,.08)),('Y',R(-.09,.09)))
        begin('24 • Braise '+str(j+1))
        def meat(z,x,y,w,d,a,u):
            k=1+.028*cos(3*a+.4*j)+.026*sin(5*a+.1*z)+.017*sin(3*a+.36*z)+.015*sin(9*a+.1*z)
            return (w*sin(a)*k,-d*cos(a)*k,z+min(1,w/8)*(1.05*sin(3*a+.09*z)+.53*cos(7*a+.13*z)))
        lathe(glaze,[(h*z,0,0,r*t,r*t) for z,t in [(0,.62),(.04,.84),(.15,.976),(.28,.97),(.35,.94),(.41,.98),(.57,1),(.62,.954),(.68,.98),(.82,1),(.94,.96),(1,.84),(.986,.71),(.94,.55),(.91,.05)]],52,3,meat)
        sphere(dark,(0,0,h*.945),(r*.79,r*.79,1.7),n=32,h=8)
        def spiral(t,offset=0):
            a=t*tau*2.26+.8*j
            w=1+r*.776*t+offset
            return (w*sin(a),-w*cos(a),h-.85+.69*sin(3*a)+.38*cos(7*a))
        tube(amber,[(*spiral(t),2.4+1.03*sin(t*pi)) for t in steps(84)],n=9,s=1)
        tube(gold,[(x,y,z+1.96,1.27+.53*cos(t*24)) for t in steps(90) for x,y,z in [spiral(t,1.15)]],n=7,s=1)
        for i in range(6):
            a=R(0,tau);d=R(0,10)
            sphere(rng.choice([scallion,green,oil]),(sin(a)*d,cos(a)*d,h+3),(R(1,2),R(1.4,3.5),1.6),rot('Z',a),10,6)
        end()
    # Radial lobes with raised centre veins.
    for j,(x,y,z,k) in enumerate([(-9,31,60,1),(-31,-56,10,.78),(4,-34,52,.34)]):
        begin('25 • Cilantro '+str(j+1))
        for i in range(5):
            xf=tray@pose((x,y,z),('Z',i*tau/5+.5*j),('X',R(.42,1.18) if j!=1 else R(.1,1.36)),('Y',R(-.34,.34)))
            tube(green,[(0,0,-3,.79*k),(0,6*k,1*k,.71*k),(0,19*k,2*k,.26*k)])
            for turn in [-.66,0,.66]:
                def leaf(u,v):
                    w=4.65*max(.003,sin(v*pi))**.6*(1+.14*sin(7*pi*v))*(.68+v)
                    xx=(2*u-1)*w;yy=v*(18 if turn==0 else 14.7)
                    return (k*(xx*cos(turn)+yy*sin(turn)),k*(7+yy*cos(turn)-xx*sin(turn)),k*(1.1+2.73*sin(v*pi)-.29*abs(xx)+.4*cos(v*14)))
                patch(light if i%2 else green,leaf,7,17)
                rolled(scallion,lambda t:leaf(.5,t),0,.92,.24*k,14)
        end()
    xf=I

    group('06  /  Hands')
    # Construct all phalanges in the tilted dish frame. Stagger the MCP joints
    # towards the little finger. The two strongest pads take the load.
    from mathutils.bvhtree import BVHTree
    import numpy as np
    section=curve(rim_section,4)
    def conform(obj,margin,width):
        # Signed meridian distance to the thrown profile, plus its raised bead.
        # Press skin into a flat pad without ever pushing vertices into the china.
        inv=tray.inverted()
        vv=obj.data.vertices
        sel=[]; coords=[]
        for i,v in enumerate(vv):
            p=inv@(v.co/U)
            if abs(p.x)<126 and -105<p.y<75 and -14<p.z<31:
                sel.append(i);coords.append(p)
        xyz=np.array(coords)
        r=np.hypot(xyz[:,0],xyz[:,1])
        z=xyz[:,2].copy()
        d2=np.full(len(r),1.e8)
        nx=np.zeros_like(r);nz=nx.copy();sg=np.ones_like(r)
        for (az,ar),(bz,br) in zip(section,section[1:]):
            dr=br-ar;dz=bz-az
            t=np.clip(((r-ar)*dr+(z-az)*dz)/(dr*dr+dz*dz),0,1)
            x=r-ar-t*dr;h=z-az-t*dz
            e=x*x+h*h
            m=e<d2
            d2[m]=e[m]
            nx[m]=x[m];nz[m]=h[m];sg[m]=np.sign(x[m]*dz-h[m]*dr)
        d=np.sqrt(d2)*sg
        nx/=d;nz/=d
        bead=np.hypot(r-106,z-16)
        m=bead-1.18<d
        d[m]=bead[m]-1.18
        nx[m]=(r[m]-106)/bead[m];nz[m]=(z[m]-16)/bead[m]
        # Gradual radial clearance around the rolled lip. Draw the contact
        # patches gently towards the platter and let the surrounding skin fall off.
        zone=np.clip((r-100)/4,0,1)
        margin=margin+zone**2*(3-2*zone)*.26
        off=width*np.logaddexp(0,(margin-d)/width)
        xyz[:,:2]*=(1+nx*off/r)[:,None]
        xyz[:,2]+=nz*off
        for i in np.where(off>1.e-5)[0]:
            vv[sel[i]].co=(tray@V(xyz[i]))*U
        obj.data.update()
    xf=tray
    begin('Form • temporary hollow for the rim')
    profile(china,[(z+(-.045 if i<9 else -1.1 if i==9 else .24 if i==10 else 1.0 if i==11 else .07),r+(1.06 if i in [9,10,11] else 0)) for i,(z,r) in enumerate(rim_section)],120,3)
    mould=end()
    xf=I
    for s in [-1,1]:
        begin('26 • Arms and supporting fingers '+str(s))
        # Cross sections through triceps, ulna and the flexor mass. The
        # inner bend is tucked while the outer point of the elbow stays low.
        spine=curve([(108,-5,532,30,30),(124,-10,498,33,34),(134,-15,474,33,34),
            (139,-25,455,32.2,33),(141,-42,443,31,31),(140,-64,441,31.5,30),
            (134,-95,439,30.6,31),(124,-139,437,28.5,27),(117,-184,437,24,22.7),
            (113,-214,440,21,19.5),(112,-232,437,17.5,17.5),(107,-247,432,13,13),(103,-252,430,6,6)],5)
        rows=[]
        for i,(x,y,z,w,h) in enumerate(spine):
            tangent=(V(spine[min(i+1,len(spine)-1)][:3])-V(spine[max(0,i-1)][:3])).normalized()
            u=(X-X.dot(tangent)*tangent).normalized();v=tangent.cross(u)
            ringpts=[]
            for angle in circle(36):
                t=i/5;g=gauss
                ridge=2.8*g((t-4.5)/1.02)*g((sin(angle)+1)/.32)
                ridge+=1.52*g((t-6.7)/1.38)*cos(2*angle-.61)
                ridge-=3.12*g((t-4.04-.48*cos(angle))/.42)*max(0,sin(angle))
                ridge+=1.18*g((t-8.1)/1.17)*cos(3*angle+.35)
                p=V((x,y,z))+(w+ridge)*cos(angle)*u+(h+ridge)*sin(angle)*v
                ringpts.append((s*p.x,p.y,p.z))
            rows.append(ringpts if s==1 else ringpts[::-1])
        grid(rows,skin,True,True)
        xf=tray
        def handpath(pts):return [(s*x,y,z,r) for x,y,z,r in pts]
        # Cupped palm, high on the radial side, dropping towards the ulna.
        sphere(skin,(s*107,-34,-3),(17.05,26,16.67),rot('Z',-.22*s)@rot('X',-.63),36,26)
        sphere(skin,(s*109,-38,5),(13.56,20.2,12.65),rot('Z',-.39*s)@rot('X',-.48),32,24)
        sphere(skin,(s*104,-23,-13.2),(13.6,15.7,10.8),rot('Y',-.49*s),26,18)
        thumb=[(111,-30,7,11.3),(107,-37,15,10.1),(101,-43,19.75,8.35),(96,-47,21.13,7.92),(92,-50,21.76,8.14),(87.5,-52.8,22,7.38),(84.7,-54.4,21.7,6.02),(82.4,-55.7,21.4,3.81),(81.6,-56.3,21.1,1.08)]
        tube(skin,handpath(thumb),s=4,n=22)
        fingers=[
            [(111,-40,2,10.2),(104,-51,1.6,9.5),(96,-59,2.1,8.03),(90,-62,3.3,7.65),(84,-63,2.62,7.86),(76,-63.9,1.55,6.83),(70,-63.6,1.19,7.06),(65,-63.2,1.66,6.54),(62,-62.8,1.4,5.46),(59.7,-61.8,1.45,3.38),(58.8,-61.5,1.47,.93)],
            [(109,-32,-5,11),(103,-41,-8,9.55),(95,-46,-9.7,8.22),(89,-48,-10.85,7.58),(82,-49.2,-11.39,7.81),(73,-49.35,-11.4,6.88),(66,-48.55,-10.2,7.03),(59,-47.76,-6.57,6.56),(55,-47.13,-2.96,6.18),(52.3,-46.4,-.99,4.72),(50.6,-46.12,-.32,2.39),(50.35,-46,-.2,.77)],
            [(109,-27,-8,10),(101,-32,-14,9.42),(94,-34,-18.22,7.85),(87,-34.8,-21.98,7.21),(81,-34.6,-23.66,7.43),(73,-33.5,-22.97,6.46),(67,-32.9,-18.47,6.72),(62.9,-32.1,-12.98,6.21),(61.44,-31.5,-6.1,5.91),(61.3,-31.1,-2.41,5.25),(61.55,-31,.26,4.01),(61.75,-30.9,1.61,2.13),(62,-30.9,1.92,.89)],
            [(109,-20,-10,9.05),(102,-20,-16.36,8.05),(96,-21,-21.6,6.98),(90,-20.8,-26.23,6.39),(84,-19,-27.84,6.65),(77.8,-18.2,-25.5,5.91),(73,-17.5,-20.8,6.08),(70.12,-16.8,-14.15,5.33),(69,-16.3,-7.45,5.68),(69.2,-16.2,-3.21,5.24),(69.5,-16.2,-.41,4.14),(69.8,-16,1.76,2.45),(70,-15.9,2.3,.86)]
        ]
        for path in fingers:
            tube(skin,handpath(path),s=4,n=20)
        o=end()
        b.context.view_layer.objects.active=o
        o.data.remesh_voxel_size=1.02*U
        for it in [0,1]:
            b.ops.object.voxel_remesh()
            sm=o.modifiers.new('Settle grip','SMOOTH');sm.factor=.76;sm.iterations=5 if it==0 else 4
            b.ops.object.modifier_apply(modifier=sm.name)
            if it==0:
                carve=o.modifiers.new('Porcelain seat','BOOLEAN')
                carve.operation='DIFFERENCE';carve.solver='EXACT';carve.object=mould
                b.ops.object.modifier_apply(modifier=carve.name)
            else:
                # A thin sliver can detach on the inside of the saddle during
                # voxelisation. Keep only the continuous arm component.
                import bmesh
                bm=bmesh.new()
                bm.from_mesh(o.data)
                todo=[max(bm.verts,key=lambda v:v.co.z)]
                seen=set(todo)
                while todo:
                    v=todo.pop()
                    for edge in v.link_edges:
                        u=edge.other_vert(v)
                        if u not in seen:
                            seen.add(u);todo.append(u)
                debris=[v for v in bm.verts if v not in seen]
                if debris:
                    assert len(debris)<100
                    bmesh.ops.delete(bm,geom=debris,context='VERTS')
                    bm.to_mesh(o.data)
                    o.data.update()
                bm.free()
                # Subtle flexion around the knuckles in the skin itself.
                inv=tray.inverted()
                normals=[v.normal.copy() for v in o.data.vertices]
                for vertex,normal in zip(o.data.vertices,normals):
                    q=inv@(vertex.co/U);x=s*q.x;y=q.y;z=q.z
                    if x<124 and -77<y<-9 and -41<z<33:
                        dt=0
                        for x0,y0,z0,lean in [(84,-64,2,.19),(82,-49,-11,.25),(80,-35,-21,.18),(84,-19,-27,.36),
                                              (70,-64,1,.11),(68,-48,-10,.28),(68,-33,-19,.35),(73,-17,-21,.48),(96,-47,22,-.12)]:
                            dy=y-y0;dz=z-z0
                            if abs(dy)>10 or abs(dz)>10:continue
                            along=x-x0+lean*dy+.018*dz*dz
                            dt+=.38*(gauss((along+.34)/.81)+.55*gauss((along-1.35)/.7))*gauss(dy/10)*gauss(dz/11)
                        if dt>.001:vertex.co-=normal*(dt*U)
                o.data.update()
                conform(o,.043,.045)
        o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
        inv=tray.inverted()
        surface=BVHTree.FromPolygons([inv@(v.co/U) for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
        begin('27 • Shaped nails '+str(s))
        def local(p):return V((s*p[0],p[1],p[2]))
        def nailbed(center,axis,normal,length,width):
            c=local(center);u=local(axis).normalized()
            v=local(normal).cross(u).normalized()
            w=u.cross(v)
            rows=[]
            for rad,height in [(.08,-.66),(.74,-.63),(1,-.42),(1.03,.03),(.95,.26),(.70,.37),(.39,.47),(.07,.52)]:
                row=[]
                for a in circle(22):
                    x=cos(a);y=sin(a)
                    def soft(t):return math.copysign(abs(t)**.78,t)
                    q=c+rad*(u*length*soft(x)+v*width*soft(y)*(1-.045*x))
                    hit,n,_,_=surface.ray_cast(q+12*w,-w,21)
                    assert hit is not None,(center,q)
                    row.append(hit+w*height)
                rows.append(row)
            grid(rows,nail,True,True)
        nailbed((87.7,-52.7,21.9),(-1,-.6,-.1),(.11,-.59,.83),4.76,4.06)
        nailbed((65,-63.19,1.66),(-1,.16,.13),(-.12,-.71,-.79),4.13,3.61)
        nailbed((56,-47.33,-4.16),(-1,.13,.87),(-.28,-.38,-.88),4.31,3.56)
        nailbed((61.41,-31.45,-5.11),(-.07,.10,1),(-.63,-.35,-.71),4.02,3.26)
        nailbed((69.1,-16.3,-4.93),(-.052,.08,1),(-.81,-.15,-.54),3.52,2.86)
        end()
        xf=I
    unused=mould.data
    b.data.objects.remove(mould,do_unlink=True)
    b.data.meshes.remove(unused)





    # Lift the serving ensemble without altering its relative grip.
    for part in b.context.scene.objects:
        if part.name[:2] in ['22','23','24','25','27']:
            part.location.z+=24*U
        elif part.name.startswith('26'):
            for vert in part.data.vertices:
                y=vert.co.y/U
                x=abs(vert.co.x/U);z=vert.co.z/U
                h=gauss((y+73)/62)*ease((-y+7)/31)*ease((511-z)/57)*ease((173+y)/34)
                # Taper the underside along the ulna. Tension at the
                # elbow breaks the circular silhouette in frontal projection.
                vert.co.x+=U*math.copysign(1,vert.co.x)*h*(.092*(z-443)-2.2)
                vert.co.z+=U*(24*ease((-y-57)/131)+h*(.132*(x-134)+3.8*gauss((z-409)/14)-2.38*gauss((z-463)/9)))

            part.data.update()

    group('07  /  Trousers')
    begin('28 • Seat')
    lathe(coal,[(296,0,0,19,26),(311,0,0,83,64),(327,0,0,107,76),(371,0,0,98,70)],72,6)
    for s in [-1,1]:
        leg=[(43,88,0,34,39),(48,88,0,39,43),(55,88,0,40,44),(60,88,1,39,43),(68,88,2,45,48),(79,87,3,47,50),(91,84,3,45,49),(107,83,4,40,44),(133,79,2,45,49),(167,75,0,47,51),(197,69,1,53,56),(241,62,0,54,62),(291,55,0,56,67),(337,51,0,54,70)]
        def trouser(a,z,dr=0):
            _,x,y,w,d=pick(leg,z)
            q=z+14*sin(a+.65*s)+3*cos(3*a+.3)
            g=gauss
            f=2.14*sin(6*a+.019*z+s)+1.56*cos(9*a-.014*z)
            f+=3*g((q-67)/8)-3.9*g((q-75)/6)+3.1*g((q-84)/10)-2.8*g((q-95)/8)
            f+=2.9*sin(.113*z+4*a)*g((z-110)/54)+1.8*cos(10*a-.057*z)*g((z-200)/47)
            r=f+dr
            return (s*x+(w+r)*sin(a),y-(d+r)*cos(a),z+(6*s*sin(a+.7)+3*sin(3*a))*g((z-45)/26))

        grid([[trouser(a,43+294*t) for a in circle(72)] for t in steps(102)],coal,True,True)
        if s==1:
            o=end()
            b.context.view_layer.objects.active=o
            o.data.remesh_voxel_size=2.5*U
            b.ops.object.voxel_remesh()
            sm=o.modifiers.new('Ease seat seams','SMOOTH');sm.factor=.94;sm.iterations=12
            b.ops.object.modifier_apply(modifier=sm.name)
            o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
            from mathutils.bvhtree import BVHTree
            surface=BVHTree.FromObject(o,b.context.evaluated_depsgraph_get())
            def seam_point(a,z,lift):
                p,n,_,_=surface.find_nearest(V(trouser(a,z))*U)
                return p/U+n*lift
            begin('29 • Trouser seams')
            # Each cuff follows its own side.
        else:
            left=(leg,s)
            continue
        for leg,s in [left,(leg,s)]:
            grid([[trouser(a,43+12*t,1.15) for a in circle(72)] for t in steps(6)],rib)
            for z in [44,54]:rolled(coal,lambda a:trouser(a,z,1.5),0,tau,.86,72)
            rolled(rib,lambda z:seam_point(s*1.67,z,-.18),52,324,.94,128)
            rolled(coal,lambda z:seam_point(s*1.71,z,0),52,324,.65,128)
        end()
    group('08  /  Canvas shoes')
    for s in [-1,1]:
        xf=pose((91*s,1,0),('Z',s*.406))
        def pw(x):return math.copysign(abs(x)**.76,x)
        def footwear(z,x,y,w,d,a,t):
            return (w*pw(sin(a))*(1+.113*cos(a)),y-d*pw(cos(a)),z+2.8*max(0,cos(a))**7)
        begin('30 • Foxing and sole '+str(s))
        lathe(gum,[(0,0,-26,31,73),(.7,0,-26,34,76),(4,0,-26,35,77)],72,3,footwear)
        lathe(sole,[(3,0,-26,34,76),(4,0,-26,35,77),(11,0,-26,35,77),(13,0,-26,34,76),(14,0,-26,32,74)],72,3,footwear)
        for z,r,m in [(7,.72,dart),(12,1,band)]:
            rolled(m,lambda a:footwear(z,0,-26,35,77,a,0),0,tau,r,78)
        end()
        begin('31 • Upper and toe '+str(s))
        lathe(shoe,[(11,0,-26,34,76),(19,0,-26,34,75),(26,0,-23,33,71),(32,0,-16,32,63),(40,0,-8,31,54),(52,0,-1,30,44),(63,0,2,29,39),(67,0,2,24,35)],72,4,footwear)
        for a in [-1,1]:
            tube(rib,[(a*x,y,z) for x,y,z in [(32,-60,14),(31,-60,21),(26,-63,30),(19,-72,32),(10,-82,29),(0,-85,28)]],1.24)
            tube(lace,[(a*x,y,z) for x,y,z in [(33,-48,13),(32,-43,23),(28.6,-42,36),(23,-39,45),(17,-35,54)]],.75)
            tube(rib,[(a*27,21,13),(a*26,20,35),(a*25,17,52)],1.16)
        end()
        begin('32 • Eyelets and laces '+str(s))
        for i in range(5):
            y=-71+7.2*i;z=35+i*4.49;w=18.5+i*.68
            for a in [-1,1]:
                sphere(lace,(w*a,y,z-3.5),(3.58,3.9,1.4),rot('X',.55)@rot('Y',a*.62),16,8)
                sphere(rib,(w*a,y-.66,z-2.72),(2.37,2.5,1.38),rot('X',.55)@rot('Y',a*.62),12,8)
            tube(lace,[(-w,y,z-2.3),(-w*.71,y-.64,z+1.15),(0,y+.9,z+2.63),(w*.71,y+1.4,z+1.3),(w,y+1.5,z-2.3)],1.82,n=9,axis=Z,flat=.76)
        end()
    xf=I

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
    path=D/'YuTao.blend'
    sc.render.filepath='//YuTao_Studio.png'
    with tempfile.TemporaryDirectory(dir=D/'.runs') as tmp:
        raw=Path(tmp)/'YuTao.blend'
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

sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=2
# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=11 if final else 4;sc.cycles.adaptive_min_samples=4;sc.cycles.adaptive_threshold=.082
sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.cycles.diffuse_bounces=1
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.76,.68,.73,1);nw[1].default_value=.27
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'YuTao.glb'),export_format='GLB',export_apply=True,export_yup=True,export_vertex_color='ACTIVE',export_texcoords=False,export_cameras=False,export_lights=False,export_animations=False)
for m,g in fabrics:
    tree=m.node_tree; nodes=tree.nodes; link=tree.links.new
    p=nodes['Principled BSDF'].inputs
    v=nodes.new('ShaderNodeTexCoord').outputs['Object']
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=151 if m!=skin else 240
    noise.inputs['Detail'].default_value=3.5;link(v,noise.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB');link(noise.outputs['Fac'],mix.inputs[0])
    for k,mul in [(1,1-.48*g),(2,1+.57*g)]:mix.inputs[k].default_value=tuple(c*mul for c in m.diffuse_color[:3])+(1,)
    if m==blush:
        c=nodes.new('ShaderNodeVertexColor');c.layer_name='Flush'
        shade=nodes.new('ShaderNodeMixRGB');shade.blend_type='MULTIPLY';shade.inputs[0].default_value=1
        link(mix.outputs[0],shade.inputs[1]);link(c.outputs[0],shade.inputs[2]);link(shade.outputs[0],p['Base Color'])
    else:link(mix.outputs[0],p['Base Color'])
    grain=nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=580;grain.inputs['Detail'].default_value=2;link(v,grain.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.29*g;bump.inputs['Distance'].default_value=.00055
    link(grain.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],p['Normal'])
studio=b.data.collections.new('90    /    Photography • excluded from GLB');sc.collection.children.link(studio)
def add(label,data,loc):
    o=b.data.objects.new(label,data);studio.objects.link(o);o.location=loc;return o
def aim(o,target):
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,loc,pow,size,c):
    data=b.data.lights.new(name,'AREA');o=add(name,data,loc)
    data.energy=pow;data.shape='DISK';data.size=size;data.color=c
    aim(o,(0,0,1.06))
lamp('Key',(2.64,-2.8,4.43),405,2.23,(1,.84,.72))
lamp('Fill',(-2,-3,1.8),74,2.4,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),790,1.5,(1,.54,.26))
lamp('Crown',(1.8,2.3,3.6),285,2.4,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','916b66',.87))
ground=floor.materials[0].node_tree
gp=ground.nodes['Principled BSDF'].inputs
gp['Emission Color'].default_value=(.45,.25,.21,1)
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
        save_portable()
        sc.render.filepath=str(D/(name+'.png'))
    if save:return
    b.ops.render.render(write_still=True)
    clear_png(Path(sc.render.filepath))
shots={
 'Head':[(0,.42,(0,-28,700),222,440,454),(-41,.42,(-12,-27,700),224,440,454),(90,.42,(0,-22,700),235,466,454)],
 'Fit':[(0,.55,(0,-64,444),435,483,514),(-41,.55,(-28,-86,444),470,510,514),(90,.55,(0,-118,444),541,597,514)],
 'Tray':[(0,.66,(0,-246,435),332,860,354),(30,-2,(-97,-243,427),141,439,354)],
 'Portrait':[(0,.42,(0,-28,700),222,600,628),(-41,.42,(-12,-27,700),224,600,628),(90,.42,(0,-22,700),235,645,628)],
 'Studio':[(2.5,.62,(0,-54,398),882,1080,1728)],
 'Detail':[(-12,.95,(0,-130,575),511,1160,1160)],
 'Views':[(a,.58,(cx,cy,398),897,558,1000) for a,cy,cx in [(0,-54,0),(-42,-71,-23),(90,-105,0),(180,0,0)]],
 'Hands':[(0,.72,(0,-252,441),315,1192,464),(-5,-11.86,(0,-252,435),315,1192,464)],
}
def render(mode,prefix,idx=None):
    sc.cycles.samples={'Portrait':7,'Hands':7,'Studio':11,'Detail':10,'Views':7}.get(mode,3)
    for i,spec in enumerate(shots[mode]):
        if idx is not None and i!=idx:continue
        b.data.objects['Seamless'].visible_camera=spec[1]>=0
        view('.runs/'+prefix+mode+str(i),*spec)
if MODE=='model':
    view('YuTao_Studio',*shots['Studio'][0],True)
    sc.cycles.samples=3
    view('.runs/proof',2.5,.62,(0,-54,398),882,580,928)
    view('.runs/proof3',-40,.58,(-23,-71,437),529,510,563)
    view('.runs/proofB',180,.58,(0,0,470),455,430,485)
elif MODE=='head':render('Head','try')
else:render(MODE,'try')

