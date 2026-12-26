"""Streep • Ovation · static collectible. Blender 4.5 LTS, background process only.
Usage: blender -b -t 2 --factory-startup --python-exit-code 1 -P sculpt.py -- detail
Replace detail with final to save native model, GLB and studio plates.
"""
import os
if os.name=='nt':
    import ctypes as ct
    k32=ct.windll.kernel32
    this=ct.c_void_p(-1)
    current,system=ct.c_size_t(),ct.c_size_t()
    if k32.GetProcessAffinityMask(this,ct.byref(current),ct.byref(system)):
        allowed=[1<<i for i in range(64) if current.value & (1<<i)]
        mask=sum(allowed[-2:])
        if not k32.SetProcessAffinityMask(this,ct.c_size_t(mask)): raise RuntimeError('CPU limit failed')
        if not k32.SetPriorityClass(this,64): raise RuntimeError('Priority limit failed')
        print('Blender idle priority, affinity',hex(mask),flush=True)
import bpy as b, math, random, sys, os, json
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix, Quaternion as Q
from pathlib import Path
D=Path(__file__).resolve().parent
MODE=sys.argv[-1]
final=MODE in ('final','geometry')
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
sc.unit_settings.system='METRIC'
U=.00210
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
    p['Specular IOR Level'].default_value=.32
    m.diffuse_color=p['Base Color'].default_value=(*color(h),1)
    p['Roughness'].default_value=rough
    p['Metallic'].default_value=metal
    if grain: fabrics.append((m,grain))
    return m
skin=paint('Caramel','e6a377',.54,0,.13)
warm=paint('Cheek','cc805c',.56)
crease=paint('Soft contour','ad6649',.64)
deep=paint('Deep crease','482318',.61)
lip=paint('Upper lip','a23936',.52)
rose=paint('Lower lip','cc5856',.44)
ink=paint('Lash','2c1916',.5)
hair=paint('Soft black','815035',.64)
lock=paint('Coffee','a6693f',.59)
fade=paint('Temple','76482d',.71)
nail=paint('Nail','eeb09b',.49)
enamel=paint('Ivory','fff5e4',.36)
molar=paint('Molars','e0c5a6',.47)
mouth=paint('Mouth','2f1017',.75)
tongue=paint('Tongue','b34e50',.49)
honey=paint('Honey','c38556',.49)
light=paint('Straw','ddaa79',.47)
low=paint('Root','684133',.59)
browmat=paint('Brow','74412b',.51)
sclera=paint('Sclera','f6e6d7',.36)
iris=paint('Grey blue','4d7684',.36)
limbal=paint('Limbal','263943',.32)
pupil=paint('Pupil','191924',.25)
glint=paint('Catchlight','ffffff',.15)
frame=paint('Acetate','271516',.23)
amber=paint('Tortoise','773718',.31)
lens=paint('Optical','c9e6e2',.15)
lens.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.019
lens.diffuse_color=(*color('c9e6e2'),.019)
lens.surface_render_method='BLENDED'
gold=paint('Gold','e6a345',.21,.86)
champagne=paint('Champagne','ffd786',.16,.79)
crepe=paint('Jet crepe','211d22',.84,0,.33)
satin=paint('Silk edge','29242a',.67,0,.19)
thread=paint('Fell stitch','151419',.68)
leather=paint('Calfskin','211b20',.29,0,.07)
sole=paint('Heel','151215',.49)
welt=paint('Welt','432d26',.51)
seat=paint('Heather','4b4145',.91,0,.65)
cord=paint('Piping','49383a',.81,0,.32)
wood=paint('Walnut','382627',.39,0,.32)
def group(name):
    global batches
    batches=b.data.collections.new(name)
    sc.collection.children.link(batches)
def begin(name):
    global objname,verts,faces,ids,mats
    global pattern
    pattern={}
    objname=name;verts=[];faces=[];ids=[];mats=[]
def end():
    if not verts: return
    mesh=b.data.meshes.new(objname)
    mesh.from_pydata(verts,[],faces)
    if pattern:
        uv=mesh.uv_layers.new(name='Cut')
        for k,vals in pattern.items():
            for loop_i,v in zip(mesh.polygons[k].loop_indices,vals):
                uv.data[loop_i].uv=v
    for m in mats: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',ids)
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    mesh.update()
    o=b.data.objects.new(objname,mesh);batches.objects.link(o)

    return o
def idx(m):
    if m not in mats:mats.append(m)
    return mats.index(m)
def grid(rows,m,loop=True,caps=False,reverse=False,uv=None):
    n=len(rows[0]); start=len(verts); k=idx(m)
    for row in rows:
        verts.extend(tuple((xf@V(v))*U) for v in row)
    for i in range(len(rows)-1):
        for j in range(n if loop else n-1):
            a=start+i*n+j;c=start+i*n+(j+1)%n
            faces.append((a,c,c+n,a+n) if not reverse else (a,a+n,c+n,c))
            if uv is not None:
                corners=[uv[i][j],uv[i][j+1],uv[i+1][j+1],uv[i+1][j]]
                pattern[len(faces)-1]=corners if not reverse else [corners[l] for l in (0,3,2,1)]
            ids.append(k)
    if caps:
        caps=[tuple(range(start+n-1,start-1,-1)),tuple(range(len(verts)-n,len(verts)))]
        faces.extend([c[::-1] for c in caps] if reverse else caps)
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
        a=(t-.5)*(pi-.032)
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

def patch(m,fn,u=26,v=9):
    grid([[fn(i,j) for i in steps(u)] for j in steps(v)],m,False)
def spow(x,e):return math.copysign(abs(x)**e,x)
def section_axis(points,i):
    return (V(points[min(len(points)-1,i+1)][:3])-V(points[max(0,i-1)][:3])).normalized()

def rampmat(label,base):
    m=paint(label,base,.59)
    v=m.node_tree.nodes.new('ShaderNodeVertexColor')
    v.layer_name='Tints'
    m.node_tree.links.new(v.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    return m
def ramp(obj,colors):
    attr=obj.data.color_attributes.new(name='Tints',domain='POINT',type='FLOAT_COLOR')
    attr.data.foreach_set('color',colors)
    obj.data.update()
def clamp(x):return min(1,max(0,x))
def eased(x):return clamp(x)**2*(3-2*clamp(x))

group('01   /   Ovation')
head=pose((0,-60,565),('Z',.045),('Y',-.072),('X',-.201))
xf=head
profileH=[(-64,2,-26,6),(-63,10,-23,18),(-60,16,-20,24),(-55,21,-14,31),(-46,28,-6,39),(-33,34,-3,43),(-20,38.5,0,47),(-7,42.2,1,48),(6,42,2,48),(18,41,3,48),(33,40,4,47),(43,36,5,44),(52,28,6,36),(59,14,6,22),(61,3,6,4)]
def mid(t):
    return -29.54+4.27*t*t+.47*t-.21*cos(5*t)
def relief(x,z):
    ax=abs(x)
    def f(c,h,w,d):return gauss((ax-c)/w)*gauss((z-h)/d)
    return (5.44*f(24,-8,13,10)-4.52*f(18,9,12,7.7)+2.73*f(15,19,16,5.81)
            +1.52*f(18,2,10,4)+8.8*f(0,2,5.61,19)
            +13.87*f(0,-7,6.95,6.23)+6.8*f(7.85,-9.1,3.92,3.75)
            +2.16*f(0,-16,12,6)+1.26*f(3,-13,1.92,4)-1.52*f(0,-48,11,3.12)
            +3.57*f(0,-55,10.9,5.61)-1.9*f(18,-25,4.12,4)
            -1.62*f(15-.51*(z+14),-15,1.51,8.25)
            -1.24*f(23+.24*(z+32),-32,1.61,9.21)
            -.93*f(4.1+.24*(z-20),20,1.07,5.3)
            -.42*sum(f(0,h-.003*x*x+.32*cos(.26*x),23,.74) for h in (27,31.2,35.4)))
def fy(x,z):
    _,w,cy,d=pick(profileH,z);c=max(0,1-(x/w)**2)**.47
    return cy-d*c-relief(x,z)*c*c
def facepoint(a,z,r=0):
    _,w,cy,d=pick(profileH,z)
    x=w*sin(a)
    y=fy(x,z) if cos(a)>0 else cy-d*cos(a)
    return V((x+r*sin(a),y-r*cos(a),z+(23.7*eased((y+42)/73))*eased((-z-31)/29)))

begin('Face • cheeks and chin')
porcelain=rampmat('Cream and rose','e5a279')
tones=[]
def complexion(a,z):
    p=facepoint(a,z)
    x=p.x; v=abs(x)
    t=x/17.4
    rad=(abs(t)**2.45+abs((z-mid(t))/12.22)**2.45)**.408
    p.y+=eased((1.16-rad)*3.44)*12.3*max(0,cos(a))**.29
    blush=(.58*gauss((v-25)/11)*gauss((z+8)/9)+.32*gauss(x/11)*gauss((z+9)/6))*max(0,cos(a))
    shadow=gauss((v-18)/12)*gauss((z-12)/8)*max(0,cos(a))
    rgb=V(color('e9ac81')).lerp(V(color('de725a')),blush).lerp(V(color('945346')),.47*shadow)
    tones.extend((*rgb,1))
    return p
grid([[complexion(a,-64+125*t) for a in circle(202)] for t in steps(154)],porcelain,True,True)
ramp(end(),tones)
def trace(m,p,offset=.43,n=8,flat=.68,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(p,s)],s=1,n=n,axis=Y,flat=flat)
begin('Ears • raised helix')
for s in [-1,1]:
    sphere(skin,(s*41,0,-10),(8,6,14.2),rot('Y',s*.32),22,15)
    sphere(warm,(s*43,-5,-9),(5.8,1.97,10.4),rot('Y',s*.34))
    sphere(crease,(s*43.1,-6.8,-9.4),(3.49,1.12,5.45))
    tube(skin,[(s*(x+2),y,z,r) for x,y,z,r in [(36,-6,-4,1),(39,-6,2,1.87),(45,-5,3,2.1),(48,-4,-3,2.1),(47,-4,-12,1.88),(43,-4,-19,2.24),(38,-4,-20,1.65)]],n=10)
    tube(skin,[(s*(x+4),y,z,r) for x,y,z,r in [(39,-7,-15,2.1),(42,-8,-11,1.5),(41,-8,-6,1.2),(44,-8,-3,.2)]])
    sphere(skin,(s*39,-8.4,-11.5),(2.15,2.1,2.5))
end()


begin('Eyes • swept lids and lashes')
def eye(s,t,v):
    x=s*(8.3+21.1*t)
    w=.023+sin(pi*t)**.738
    z=7.68+1.78*t+s*.35+w*(4.99*v if v>0 else 3.14*v)
    y=fy(x,z)-.58-w*(3.21-1.81*v*v)
    return V((x,y,z))
for s in (-1,1):
    patch(sclera,lambda i,j:eye(s,i if s>0 else 1-i,2*j-1),32,12)
    for e in (-1,1):
        def lid(i,v):
            t=i if s*e>0 else 1-i
            p=eye(s,t,e);w=sin(pi*t)**.71+.021
            z=p.z+e*v*w*(3 if e>0 else 2.6)
            return (p.x,fy(p.x,z)-(.58+w*1.4)*(1-v)-1.33*sin(pi*v)*w-.16,z)
        patch(skin,lid,32,7)
        tube(ink if e>0 else crease,[(*eye(s,t,e),.034+(.71 if e>0 else .32)*sin(pi*t)**.57) for t in steps(30)],n=8,s=1)
    trace(crease,[(s*8,12,.067),(s*15,16.6,.34),(s*21,16.3,.43),(s*27,12.7,.09)],.39)
    trace(warm,[(s*9,3.5,.04),(s*16,.9,.29),(s*24,1.35,.34),(s*29,4.8,.03)],.32)
    for j in range(4):
        trace(crease if j==2 else warm,[(s*28,8.18-j*.38,.04),(s*31,9.42-1.98*j,.26),(s*(35-j*.33),10.9-3.2*j,.03)],.29,6)
    for k in range(5):
        p=eye(s,.73+.051*k,1)
        tube(ink,[(*p,.31),(*(p+V((1.04*s,-.42,1.26))),.17),(*(p+V((1.91*s,.19,1.67))),.035)],n=5,s=2)
    trace(deep,[(s*3.4,-10.61,.07),(s*5.3,-10.58,.85),(s*7.4,-10.25,.96),(s*9.7,-10.4,.06)],.63)
    trace(crease,[(s*10.1,-6.2,.05),(s*11.6,-9,.39),(s*10.31,-11.7,.27),(s*9.1,-12.3,.04)],.27)
    for j in range(2):
        trace(crease if j==0 else warm,[(s*(10.4+1.5*j),-5.5,.05),(s*(14.39+2.3*j),-12,.41),(s*(18.5+2*j),-19.1,.39),(s*(20.91+2*j),-25.3,.29),(s*(21.5+j),-34,.05)],.33)
    trace(warm,[(s*26,-19,.03),(s*26,-27,.29),(s*24,-33,.24),(s*19,-42,.05)],.25)
    trace(warm,[(s*3.5,16,.04),(s*4.6,22,.19),(s*7,26,.03)],.37)
end()
begin('Eyes • blue grey iris and pupils')
for s in (-1,1):
    def gaze(a,r,k):
        x=18.51-.44*s+r*cos(a)
        t=(x-8.3)/21.1
        z=9.89+.29*s+r*sin(a)
        v=(z-eye(s,t,0).z)/((.023+sin(pi*t)**.738)*(4.99 if z>eye(s,t,0).z else 3.14))
        p=eye(s,t,v)
        return V((p.x,p.y-k,z))
    for mat,l,h,k in [(limbal,3.59,4.42,.16),(iris,2.19,3.61,.19),(pupil,.014,2.24,.23)]:
        grid([[gaze(a,l+(h-l)*t,k) for a in circle(42)] for t in steps(4)],mat,reverse=s>0)
    for i in range(23):
        a=tau*i/23
        tube(limbal,[(*gaze(a,2.25,.24),.05),(*gaze(a+.04,3.32,.24),.035)],n=4,s=1)
    sphere(glint,gaze(pi*.5+.72*s,2.08,.41),(.81,.36,.88),n=12,h=8)
    sphere(glint,gaze(-pi*.5-.7*s,2.72,.31),.32,n=8,h=5)
end()
begin('Brows • arch')
for s in (-1,1):
    def brow(t):return blend([(7.6,21.5,.23),(12,23.9,1.54),(19,25.4,1.92),(26,23.5,1.29),(31,19.8,.05)],4*t)
    trace(browmat,[(s*x,z,r) for x,z,r in [brow(t) for t in steps(25)]],.72,10,.51,1)
    for j in range(23):
        x,z,r=brow(j/23)
        trace(low if j%3 else hair,[(s*(x-.93),z-r*.73,.04),(s*x,z+.12,.18),(s*(x+1.75),z+r*.64,.04)],1.39,5,.45,2)
end()

begin('Cheer • open lips and oral cavity')
def smile(t,v):
    x=t*17.41
    w=.08+max(0,1-abs(t)**2.44)**.454
    z=mid(t)+v*w*(11.24 if v>0 else 12.34)
    return V((x,fy(x,z)+w*(8.34*(1-v*v)-1.73)-.45,z))
patch(mouth,lambda i,j:smile(i*2-1,j*2-1),70,31)
for sign,mat in [(1,lip),(-1,rose)]:
    def verm(t,v):
        p=smile(t,sign)
        w=.09+max(0,1-t*t)**.67
        z=p.z+sign*v*w*((3.36+.66*gauss((abs(t)-.31)/.24)) if sign>0 else 3.96)
        return (p.x,fy(p.x,z)-w*(1.84*(1-v)+1.71*sin(pi*v))-.26,z)
    patch(mat,lambda i,j:verm(2*i-1,j if sign>0 else 1-j),61,11)
for s in (-1,1):
    trace(deep,[(s*16.91,-22.7+.45*s,.06),(s*17.57,-25.39+.39*s,.64),(s*17.69,-28.8+.39*s,.09)],.51)
trace(warm,[(-8.9,-48.25,.03),(-3,-48.9,.31),(4,-48.9,.27),(10,-48.2,.03)],.28)
end()
begin('Cheer • individual enamel')
def teeth(x0,x1,i,lower=False):
    def tooth(a,j):
        h=spow(sin(j),.42)
        x=(x0+x1)*.5+abs(x1-x0)*.491*spow(sin(a)*cos(j),.39)
        t=x/17.41
        top=smile(t,1)
        w=max(0,1-t*t)**.6
        z=top.z-(2.99+.91*h*3.02-.26*i)*w
        if lower:z=smile(t,-1).z+(1.09+1.05*h)*w
        y=fy(x,z)+(.29 if not lower else -1.21)+.83*(1-w)+(-1.26 if not lower else -.54)*spow(cos(a)*cos(j),.42)+.14*i
        return (x,y,z)
    grid([[tooth(a,j) for a in circle(15)] for j in [(v-.5)*(pi-.022) for v in steps(9)]],enamel if i<2 and not lower else molar,True,True,not lower)
for s in [-1,1]:
    for i,(x0,x1) in enumerate(zip([0,4.46,8.51,11.6,13.53],[4.46,8.51,11.6,13.53,15.12])):
        teeth(s*x0,s*x1,i)

end()
begin('Cheer • tongue')
def lang(u,v):
    t=u*.81; p=smile(t,-1)
    z=p.z+(-1.38+9.46*v)*(.025+(1-u*u)**.67)
    return V((p.x,fy(p.x,z)-2.89+v*4.63+.26*gauss(u/.14),z))
patch(tongue,lambda u,v:lang(u*2-1,v),36,10)
end()

group('02   /   Acetate and gold')
def framey(x):return -55.34+.00488*x*x
def ringpoint(s,t,u=1):
    a=t*tau
    z=spow(sin(a),.72)
    x=s*(22.33+u*spow(cos(a),.671)*(17.66+1.49*z))
    return V((x,framey(x),8.57+u*z*10.73+.057*(abs(x)-22)))
begin('Glasses • rounded rims and bridge')
for s in (-1,1):
    tube(frame,[(*ringpoint(s,t),1.14+.91*max(0,sin(tau*t))**.67) for t in steps(78)],s=1,n=10)
    for j in range(11):
        start=R(.012,.87)
        tube(amber,[(*(ringpoint(s,start+u*.034)-Y*1.13),.04+.46*sin(u*pi)**.68) for u in steps(7)],s=1,n=6)
    sphere(frame,(s*40.5,framey(40.5)+.16,15.84),(3.6,2.15,3.35),n=16,h=9)
    sphere(gold,(s*41.53,framey(40.5)-1.98,16.59),(.92,.3,.58),n=10,h=7)
tube(frame,[(-7,-55.3,15,1.63),(-3.4,-56,16.6,1.86),(0,-56.33,16.75,1.84),(3.4,-56,16.6,1.86),(7,-55.3,15,1.63)],n=10)
end()
begin('Glasses • nose pads')
for s in (-1,1):
    tube(frame,[(s*5.09,-55.1,9,.96),(s*5.76,-52.31,7.3,.82),(s*6.11,-50.95,5.2,.91)],n=9)
pads=end()
for v in pads.data.vertices:
    p=head.inverted()@(v.co/U)
    p.y=min(p.y+2.56*eased((9.4-p.z)/4.3),fy(p.x,p.z)-.25)
    v.co=(head@p)*U
pads.data.update()
begin('Glasses • temples')
for s in [-1,1]:
    tube(frame,[(s*x,y,z,r) for x,y,z,r in [(41.3,-47.15,16.4,2.21),(43.1,-42.7,16,2.03),(44.7,-28,13.14,1.67),(45.1,-12,8.45,1.52),(45.36,-3,6.45,1.52),(45.8,4.82,3.9,1.51),(45,10.36,-6,1.91)]],n=10)
    tube(gold,[(s*44.87,-44,16),(s*45.68,-38,15),(s*46.01,-33.8,14.45)],.84)
end()
begin('Glasses • lenses')
for s in (-1,1):
    grid([[ringpoint(s,t,u*.956+.009)+Y*.21 for t in steps(60)[:-1]] for u in steps(9)],lens,True,reverse=s>0)
end()
def jewel(center,rad,ax=I):
    p=V(center)
    grid([[p+ax.to_3x3()@V((rad[0]*sin(a+.32)*r,rad[1]*cos(a+.32)*r,rad[2]*h)) for a in circle(6)] for h,r in [(-1,.26),(-.57,.95),(-.21,1),(.64,.51),(1,.13)]],gold,True,True,True)
    for i in range(len(ids)-26,len(ids)):
        if i%4==1:ids[i]=idx(champagne)
begin('Gold drops • ear ornaments')
for s in (-1,1):
    p=V((s*43.6,-6.5,-19.4))
    sphere(gold,p,(1.8,1.8,2.1),n=15,h=9)
    g=head.to_3x3().inverted()@(-Z)
    tube(gold,[p+g,p+g*7],.66,8,2)
    jewel(p+g*12.2,(5.38,4.5,6.9),head.inverted())
drops=end()
for face in drops.data.polygons:face.use_smooth=False

group('03   /   Honey blonde')
# Paired swept panels over the crown. Parameter u runs from the off-centre
# part to the temple. The low rows gather into the nape.
def comb(s,u,t,extra=0):
    a=(1.285*s-.241)*u+.241
    z=pick([(0,41),(.35,40.6),(.58,37),(.72,32),(.87,20),(1,11)],u)[1]
    p=facepoint(a,z,.21)
    q=u*pi*.5
    h=cos(q); m=sin(q)
    offset=6.3*(1-u)
    k=1.41 if s<0 else .78
    locks=[p,(offset+s*47*m,-32+24*m*m,8+48*h+6.1*k*h),(offset+s*51.7*m,-16+20*m*m,5+62*h+.91*k),(offset*.63+s*54.3*m,5+4*m*m,-6+75*h),
           (offset*.31+s*53*m,29-12*m*m,-19+80*h),(s*48*m,49-24*m*m,-28+72*h),
           (s*38*m,60-26*m*m,-34+56*h),(s*24*m,58-19*m*m,-37+39*h),
           (s*10.4*m,54.5-11*m*m,-34+13*h)]
    c=V(blend(locks,t*8))
    normal=V((s*m,-h*cos(t*pi*1.33),h*sin(t*pi*1.32)-.33*m**6)).normalized()
    wave=sin(23*u+5.2*t+1.13*sin(9*t))+1.1*sin(11.4*u+7*t)
    c+=normal*(extra+eased(t/.18)*sin(pi*t)**.6*(wave+1.83*gauss((u-.26)/.22)))
    c.x+=s*6.4*eased(u/.25)*sin(pi*t)*gauss((t-.17)/.23)*h
    return c
begin('Coiffure • swept crown')
for s in (-1,1):
    grid([[comb(s,u,t) for u in steps(57)] for t in steps(53)],hair,False,reverse=s<0)
    grid([[comb(s,1,t).lerp(V((s*23,15,3)),u*.98) for u in steps(4)] for t in steps(42)],low,False,reverse=s<0)
end()
begin('Coiffure • ribbons of hair')
for s in (-1,1):
    for i in range(25):
        u=(i+.5)/25
        amp=R(.71,1.22);phase=R(-3,3)
        def curl(t,shift=0,e=0):
            a=clamp(u+.012*sin(t*14+phase)*sin(pi*t)+shift)
            return comb(s,a,t,e+.43+sin(pi*t)**.69*.92*amp)
        tube(rng.choice([lock,lock,honey,hair]),[(*curl(t),.21+amp*(sin(pi*t)**.53*2.16+gauss((t-.15)/.13)*1.32)) for t in steps(27)],n=8,s=1)
        for j in range(2):
            off=R(-.023,.023)
            m=rng.choice([honey,light,lock,honey])
            tube(m,[(*curl(t,off,.11+amp*(sin(pi*t)**.53*2.27+gauss((t-.15)/.13)*1.38)),.051+R(.29,.59)*sin(pi*t)**.42) for t in steps(33)],n=5,s=1)
end()
xf=I
tie=head@V((0,52,-28))
begin('Tie • black velvet')
sphere(thread,tie,(15,13,10),rot('X',.73),n=24,h=15)
end()
begin('Ponytail • low knot')
path=[(*tie,9),(*(tie+V((-2,11,-4))),16),(-4,17,504,21),(-4,32,484,26),(-5,40,459,25),(-4,42,434,20),(1,45,417,12),(8,42,409,4)]
tube(hair,[(*p[:3],p[3]*.91) for p in path],n=31,s=5)
for j in range(40):
    a=tau*(j+.12)/40; phase=R(-.6,.6)
    def tail(t,w):
        x,y,z,r=blend(path,t*7)
        q=a+.22*sin(t*5.5+phase)
        d=V(blend(path,min(1,t+.016)*7)[:3])-V(blend(path,max(0,t-.016)*7)[:3])
        c=d.normalized().cross(X).normalized()
        return V((x,y,z-3*t*t*sin(a*5)))+(r+w)*(sin(q)*X+cos(q)*c)
    tube(rng.choice([honey,lock,hair,lock]),[(*tail(t,0),.27+sin(pi*t)**.51*2.56) for t in steps(25)],n=7,s=1)
    tube(rng.choice([honey,honey,light,lock]),[(*tail(t,2.64*sin(pi*t)**.51),.031+sin(pi*t)**.74*R(.27,.64)) for t in steps(24)],n=5,s=1)
end()
from mathutils.bvhtree import BVHTree
def cast(objects):
    verts=[]; faces=[]
    for o in objects:
        offset=len(verts)
        verts.extend([v.co/U for v in o.data.vertices])
        o.data.calc_loop_triangles()
        faces.extend([tuple(offset+j for j in tri.vertices) for tri in o.data.loop_triangles])
    return BVHTree.FromPolygons(verts,faces,all_triangles=True)
def byprefix(*names):return [o for o in sc.objects if o.name.startswith(names)]
def proximity(x,y):
    bvh=cast(x)
    dist=min(bvh.find_nearest(v.co/U)[3] for o in y for v in o.data.vertices)
    print('Check',x[0].name,'vs',y[0].name,len(bvh.overlap(cast(y))),'sample',round(dist,4),flush=True)
proximity(byprefix('Face'),byprefix('Glasses • rounded'))
proximity(byprefix('Face'),byprefix('Glasses • nose'))
proximity(byprefix('Ears'),byprefix('Glasses • temples'))
proximity(byprefix('Gold drops'),byprefix('Coiffure','Ponytail'))

group('04   /   Cupped hands')
def remesh(o,res):
    b.context.view_layer.objects.active=o
    o.select_set(True)
    o.data.remesh_voxel_size=res*U
    b.ops.object.voxel_remesh()
    # Remove isolated voxel specks before shaping the contact plane.
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(o.data)
    remain=set(bm.verts)
    remove=[]
    while remain:
        front=[remain.pop()];part=front.copy()
        while front:
            v=front.pop()
            for edge in v.link_edges:
                q=edge.other_vert(v)
                if q in remain:
                    remain.remove(q);front.append(q);part.append(q)
        if len(part)<96:remove.extend(part)
    if remove:
        bmesh.ops.delete(bm,geom=remove,context='VERTS')
        bm.to_mesh(o.data)
    bm.free()
    mod=o.modifiers.new('Thenar integration','SMOOTH');mod.iterations=5;mod.factor=.8
    b.ops.object.modifier_apply(modifier=mod.name)
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    o.select_set(False)

wrists={}
facial=byprefix('Face','Mirth','Eyes','Cheer','Brows')
# Work in the cheek coordinate frame. Only the inside contact surface is pressed.
def sculpt_hand(s):
    global xf
    tag='Right' if s<0 else 'Left'
    A=V((s*.553,-.833,0));B=V((-s*.833,-.553,0))
    def pt(a,b,z):
        x=44+.137*(-z-42)-1.71*gauss((z+57)/20)
        y=-56+.127*(z+39)
        return V((s*x,y,z))+a*A+b*B
    wrists[s]=head@pt(0,0,-88)
    xf=head
    begin(tag+' • palm and fingers')
    def palm(z,a,b,w,d,u,t):
        v=w*sin(u)
        return pt(a+v,b+d*cos(u)+.012*v*v,z)
    lathe(skin,[(-99,0,0,3,3),(-94,0,0,8.12,7.64),(-90,0,0,11.1,9.85),(-83,0,.1,14.11,10.81),(-74,-1,0,17.6,10.7),(-64,-1,0,18.5,10),(-55,-.5,0,18.8,9),(-48,-1,0,18.5,7.65),(-43,-1.4,0,17.35,6.84),(-40,-2,0,14.7,5),(-38,-4,0,8,3)],38,3,palm)
    paths=[]
    for j,(a,z,r) in enumerate([(-14.1,-6.45,4.49),(-4.69,-4.07,4.57),(4.72,-7.5,4.38),(13.31,-14.6,3.87)]):
        tip=pt(a*1.085,3.7+.013*a*a,z)
        def digit(t):
            u=a*(.956+.177*t)
            v=.011*a*a+4.7*t*t-1.33*sin(pi*t)+.33*sin(j)
            return pt(u,v,-52+(z+52)*t)
        path=[(*digit(t),r*mult) for t,mult in [(0,1.26),(.19,1.19),(.31,1.08),(.53,1.04),(.69,.94),(.81,.933),(.936,.87),(1,.51)]]
        paths.append(path)
        tube(skin,path,n=14,s=3)
        sphere(skin,path[-2][:3],path[-2][-1],n=13,h=7)
    thumb=[(*pt(-3,1,-77),7.12),(*pt(-8,4.5,-72.4),9),(s*36,-57,-69,8.2),(s*28,-51,-66,6.26),(s*19,-47,-63.5,5.6),(s*13,-45,-60.5,4.55),(s*10,-44,-59.8,2.5)]
    paths.append(thumb)
    tube(skin,thumb,n=18,s=4)
    sphere(skin,thumb[-2][:3],4.44,n=16,h=8)
    xf=I
    # The forearm and palm are fused before relaxation, leaving the cuff independent.
    p=wrists[s]
    bend=V((s*109,-149,393))
    tube(skin,[(*(p.lerp(bend,t)+V((0,-3*sin(pi*t),0))),r) for t,r in [(-.08,3.2),(-.039,8.78),(.01,11.23),(.12,12.31),(.31,13.43),(.5,15.3),(.67,15.04)]],n=22,s=4)
    o=end()
    remesh(o,.721)
    # Relax the wrist only. Preserve the shape of the distal phalanges.
    region=o.vertex_groups.new(name='Wrist transition')
    region.add([v.index for v in o.data.vertices if (v.co/U-p).length<15],1,'REPLACE')
    relax=o.modifiers.new('Wrist','SMOOTH')
    relax.vertex_group=region.name
    relax.iterations=24;relax.factor=.66
    b.context.view_layer.objects.active=o;o.select_set(True)
    b.ops.object.modifier_apply(modifier=relax.name)
    o.vertex_groups.clear();o.select_set(False)
    inv=head.inverted()
    # Translate the whole depth profile, maintaining ordering along the y axis.
    # Compute a smooth upper envelope of the cheek-contact corrections in XZ.
    import numpy as np
    local=np.array([tuple(inv@(v.co/U)) for v in o.data.vertices])
    x,y,z=local.T
    front=(z>-66)&(np.abs(x)<42)
    cheekmesh=cast(facial)
    rot=head.to_3x3()
    # Restrict candidate samples to a uniform submillimetre lattice in XZ.
    conflict={}
    for i in np.nonzero(front)[0]:
        px,py,pz=local[i]
        hit=cheekmesh.ray_cast(head@V((px,-100,pz)),rot@Y,87)[0]
        if hit is None:continue
        need=py-(inv@hit).y+.66
        key=(round(px*1.7),round(pz*1.7))
        if need>conflict.get(key,(0,))[0]:conflict[key]=(need,px,pz)
    adjustment=np.zeros_like(x)
    for need,px,pz in sorted(conflict.values(),reverse=True):
        take=(np.abs(x-px)<13)&(np.abs(z-pz)<13)
        adjustment[take]=np.maximum(adjustment[take],need-.041*((x[take]-px)**2+(z[take]-pz)**2))
    print('Check cheek correction',tag,len(conflict),adjustment.max(),flush=True)
    for i in np.nonzero(adjustment>0)[0]:o.data.vertices[int(i)].co-=rot@Y*float(adjustment[i])*U
    o.data.update()
    surface=cast([o])
    begin(tag+' • nails and skin creases')
    normalmatrix=head.to_3x3()
    for j,path in enumerate(paths):
        p=V(path[-2][:3])
        tang=(p-V(path[-4][:3])).normalized()
        normal=-B if j<4 else V((0,-.36,1))
        normal=(normal-tang*normal.dot(tang)).normalized()
        across=tang.cross(normal).normalized()
        r=path[-2][-1]
        def place(point,normal,h):
            n=normalmatrix@normal
            h0=surface.ray_cast(head@point+n*8.4,-n,15)[0]
            if h0 is None:return head@point+n*r
            return h0+n*h
        def plate(u,v):
            t=2*u-1;w=2*v-1
            return place(p-tang*1.87+across*(t*r*.64*(1-.18*w*w))+tang*(w*r*.81*(1-.17*t*t)),normal,.18+.17*(1-t*t)*(1-w*w))
        patch(nail,plate,9,9)
        for k in [3,5]:
            q=V(path[-k][:3])
            if j==4 and k==5:continue
            for side in (1,-1):
                tube(warm,[(*place(q+across*(r*1.02*(u-.5))+tang*(sin(pi*u)*.51),normal*side,.11),.03+.156*sin(pi*u)) for u in steps(9)],s=1,n=5)
    for j in (-1,1):
        tube(warm,[(*place(pt(13.3*(2*u-1),4,-54.7-j*5+2.4*sin(pi*u)),B,.065),.041+.171*sin(pi*u)) for u in steps(17)],n=5,s=1)
    end()
    h=byprefix(tag+' • ')
    for ob in h[1:]:
        for step in range(20):
            hits=cheekmesh.overlap(cast([ob]))
            if not hits:break
            for k in {v for _,j in hits for v in ob.data.loop_triangles[j].vertices}:
                ob.data.vertices[k].co-=head.to_3x3()@Y*.16*U
            ob.data.update()
    for ob in h:
        for v in ob.data.vertices:
            p=inv@(v.co/U)
            v.co-=head.to_3x3()@Y*.29*U*eased((p.z+86)/21)
        ob.data.update()
    # Keep both the nail plates and knuckle folds just outside the skin of the chin.
    proximity(facial,h)
    proximity(byprefix('Glasses','Gold drops','Ears'),h)
for s in (-1,1):sculpt_hand(s)
print('Check wrists',wrists,flush=True)

group('05   /   Wrap dress')
begin('Neck • collarbones')
def neckline(z,x,y,w,d,a,t):
    q=abs(atan2(sin(a),cos(a)))
    sinew=1.73*gauss((q-.41-(z-475)*.008)/.169)*gauss((z-502)/34)
    slope=.99*gauss((z-462-9*sin(q))/2.3)*gauss((q-.67)/.55)
    return V((x+w*sin(a),y-(d+sinew+slope)*cos(a),z))
lathe(skin,[(395,0,-46,26,35),(420,0,-47,37,42),(443,0,-44,40,36),(463,0,-43,36,30),(483,0,-43,26,25),(504,0,-50,23,23),(531,0,-59,25,26),(548,0,-60,22,19)],68,5,neckline)
end()
body=[(326,0,-8,67,52),(337,0,-11,65,51),(351,0,-14,66,51),(373,0,-20,70,53),(396,0,-27,78,60),(415,0,-32,81,61),(430,0,-34,85,56),(451,0,-35,89,48),(459,0,-35,85,44),(469,0,-36,65,37),(474,0,-39,48,33),(479,0,-42,26,27)]
def bust(z,a):
    _,x,y,w,d=pick(body,z)
    front=max(0,cos(a))
    angle=atan2(sin(a),cos(a))
    dx=abs(angle)
    v=front**3
    r=sqrt(((z-338)*.66)**2+((angle-.74)*66)**2)
    phase=atan2((z-338)*.77,(.74-angle)*66)
    gather=(3.63*sin(16*phase-.015*r)+1.63*sin(28*phase+.022*r))*gauss(r/82)*eased(r/17)*eased((421-z)/44)
    notch=69*max(0,1-dx/.99)**1.18
    fold=1.12*cos(11*a+z*.037)*gauss((z-400)/65)
    drape=3.95*gauss((dx-.49)/.37)*gauss((z-410)/28)
    return V(((w+fold+.48*gather)*sin(a),y-(d+fold+gather+drape)*cos(a),z+.52*sin(3*a)))
begin('Dress • fitted bodice')
def aperture(z):
    w=pick(body,z)[3]
    return math.asin(min(.989,max(0,(z-408)*.364/w)))
def lapel(z,s,w):
    k=aperture(z)
    a=s*(k+w*8.7/pick(body,z)[3])
    return bust(z,a)+V((sin(a),-cos(a),.25))*(1.09+.61*sin(w*pi))
grid([[bust(326+82*t,a) for a in circle(160)] for t in steps(44)],crepe)
def cut(t,i):
    z=408+71*t
    k=aperture(z)
    return bust(z,k+(tau-2*k)*i)
grid([[cut(t,i) for i in steps(160)] for t in steps(60)],crepe,False)
end()
begin('Dress • surplice neckline')
for s in (-1,1):
    grid([[lapel(408+71*t,s,u) for u in steps(7)] for t in steps(60)],satin,False,reverse=s<0)
    tube(satin,[lapel(408+71*t,s,0) for t in steps(60)],.75,7,1)
    grid([[lapel(408+71*t,s,0).lerp(V((0,-52,405+71*t)),u) for u in steps(6)] for t in steps(60)],crepe,False,reverse=s>0)
tube(satin,[cut(1,i) for i in steps(90)],.98,8,1)
def wrap(t,u):
    a=.78*t-.113*(1-u)
    return bust(408-71*t,a)+V((sin(a),-cos(a),0))*(1.22+.44*sin(pi*u))
grid([[wrap(t,u) for u in steps(8)] for t in steps(66)],satin,False,reverse=True)
tube(thread,[wrap(t,1) for t in steps(66)],.48,6,1)
end()
begin('Dress • gathered sash')
for j in range(2):
    def band(a,t):
        u=abs(atan2(sin(a-.79),cos(a-.79)))
        p=bust(337+(t+j-1)*(4+7.34*eased(u/.93)),a)
        return p+V((sin(a),-cos(a),0))*(1.36+1.45*sin(pi*t))
    grid([[band(a,t) for a in circle(130)] for t in steps(7)],crepe)
    tube(thread,[band(a,1) for a in circle(130)+[tau]],.41,6,1)
end()
begin('Brooch • faceted lozenge')
center=bust(337,.78)+V((2.9,-4.1,0))
grid([[center+rot('Z',.66)@V((w*8.21*sin(a),y,w*11.87*cos(a))) for a in circle(4)] for y,w in [(-5.4,.064),(-.5,1),(1.7,1),(3.1,.54)]],gold,True,True,True)
for j in (1,3,5):ids[j]=idx(champagne)
brooch=end()
for f in brooch.data.polygons:f.use_smooth=False

for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    p=wrists[s]; elbow=V((s*109,-149,393))
    def fore(t):return p.lerp(elbow,t)+V((0,-3*sin(pi*t),0))
    keys=[(s*38,-31,441,18),(s*57,-34,441,24),(s*73,-43,439,27.2),(s*86,-64,430,26.4),(s*98,-93,410,25),(s*105,-113,395,24),(s*107,-131,388,23.1),(s*104,-145,394,22.4),(s*98,-150,407,21.5),(*fore(.703),20),(*fore(.54),18.4),(*fore(.381),16.75),(*fore(.33),16.52)]
    track=[];v=Z
    path=curve(keys,6)
    for i,(*xyz,r) in enumerate(path):
        axis=section_axis(path,i)
        v=(v-v.dot(axis)*axis).normalized()
        b0=axis.cross(v)
        track.append((V(xyz),v,b0,r))
    def sleeve(i,a,d=0):
        c,v,b0,r=track[i]
        t=(i%len(path))/(len(path)-1)
        fold=(.74*cos(a*6+5*t)+.58*sin(a*5-4*t))*sin(pi*t)**.6
        fold+=(1.14*sin(64*t+2.46*sin(a*2))+.93*sin(44*t+3*cos(a)))*gauss((t-.54)/.17)
        fold+=.86*sin(t*51+2*sin(a))*gauss((t-.275)/.093)
        return c+(r+fold+d)*(v*cos(a)+b0*sin(a))
    begin(tag+' • draped sleeve')
    grid([[sleeve(i,a) for a in circle(59)] for i in range(len(path))],crepe,True,True)
    ob=end()
    remesh(ob,1.82)
    begin(tag+" • sleeve edge")
    grid([[sleeve(-1,a,-4.6*t)-axis*t*2.12 for a in circle(59)] for t in steps(5)],satin)
    tube(satin,[sleeve(-1,a) for a in circle(59)+[tau]],.78,7,1)
    tube(thread,[sleeve(-4,a,.08) for a in circle(59)+[tau]],.33,6,1)
    end()

group('06   /   Sitting folds')
begin('Dress • cascades from the clasp')
# Front travels over the thigh and down over the knee. The back rests on
# the top face of the cushion before it falls behind the calf.
# width, side Y, front Y, rear Y, side Z, front Z, rear Z
knees=[(65,-11,-62,40,337,337,337),
       (71,-7,-69,53,318,321,317),
       (81,-5,-85,78,301,303,297),
       (90,-13,-116,89,278,296,272),
       (92,-28,-157,84,255,296,244),
       (91,-43,-184,66,237,285,225),
       (85,-65,-193,21,226,265,218.77),
       (80,-82,-194,-37,221,242,218.55),
       (78,-103,-191,-91,211,223,215),
       (76,-121,-187,-91,176,209,171),
       (74,-128,-183,-94,145,191,116)]
def skirt(t,a):
    w,ys,yf,yr,zs,zf,zr=blend(knees,t*(len(knees)-1))
    h=sin(a); f=cos(a);u=atan2(h,f);front=max(0,f)
    x=w*h
    y=ys+(yf-ys-10*eased((t-.44)/.24))*f**(.71-.27*eased((t-.39)/.24)) if f>0 else ys+(yr-ys+4.1*eased((t-.77)/.21))*(-f)**.72
    z=zs+(zf-zs)*f**1.55 if f>0 else zs+(zr-zs)*(-f)**1.23
    lin=atan2(1.29*t,.74-u)
    ripple=(2.56*sin(14*lin+4.1*t)+.51*cos(19*lin+4*t))
    ripple*=gauss(t/.39)*eased(t/.19)*eased((pi-abs(u))/.88)
    drape=2.91*sin(9*a-4*t+.37*sin(17*t))+1.96*sin(14*a+6*t)
    drape*=eased((t-.16)/.56)*(1-.965*gauss((t-.724)/.174)*eased((.48-f)/.41))
    # Fan of creases pulled from the clasp, then eased out toward the hip.
    width=eased((.81-u)/1.89)
    pleat=0
    for j in range(4):
        band=.031+.024*j+width*(.12+.088*j)
        q=(t-band)/(.016+.018*width)
        pleat+=gauss(q-.91)-1.34*gauss(q+.36)
    pleat*=eased((.74-u)/1.53)*eased((u+2.76)/1.21)*3.13
    arc=(u+.29+1.41*(t-.47))
    crease=(-6.72*gauss(arc/.085)+4.21*gauss((arc-.15)/.135))*gauss((t-.674)/.259)
    crease+=(-3.7*gauss((arc+.43)/.101)+3.16*gauss((arc+.58)/.121))*gauss((t-.574)/.234)
    r=ripple+drape+pleat+crease

    z+=front*r*gauss((t-.38)/.2)+.42*pleat-3.2*gauss(h/.23)*gauss((t-.47)/.17)*front
    edge=eased((t-.74)/.26)
    z+=edge*(4.8*sin(a*4+.19)+2.11*sin(a*7+.53))
    p=V((x+h*r*(1-.86*gauss((u+1.55)/.63)),y-f*r,z))
    p.y-=eased((t-.779)/.045)*max(0,p.y+87.8)
    delta=218.45-p.z
    p.z+=.5*(delta+sqrt(delta*delta+.54))*(1-eased((t-.771)/.044))
    return bust(336.9,a).lerp(p,eased(t/.082))
grid([[skirt(t,a) for a in circle(156)] for t in steps(99)],crepe,True,reverse=True)
end()
begin('Dress • folded hem')
grid([[skirt(1,a)-V((2*sin(a),-2*cos(a),-4))*t for a in circle(156)] for t in steps(5)],crepe)
tube(satin,[skirt(1,a) for a in circle(156)+[tau]],.75,7,1)
tube(thread,[skirt(.985,a) for a in circle(156)+[tau]],.33,6,1)
end()
group('07   /   Salon chair')
def upholster(z,x,y,w,d,a,t):
    return V((x+w*spow(sin(a),.57),y-d*spow(cos(a),.57),z))
begin('Chair • seat cushion')
lathe(seat,[(147,0,20,95,89),(148,0,20,104,94),(152,0,20,109,99),(163,0,20,112,101),(192,0,20,112,102),(205,0,20,108,99),(213,0,20,102,92),(218.31,0,20,90,82),(218.45,0,20,82,73)],80,4,upholster)
for z,w,d in [(153,110,100),(201,110.3,100.5)]:
    tube(cord,[upholster(z,0,20,w,d,a,0) for a in circle(96)+[tau]],.91,7,1)
end()
begin('Chair • upholstered back')
lathe(seat,[(188,0,102,88,13),(215,0,106,96,16),(252,0,112,98,16.5),(330,0,126,103,17.5),(355,0,129,99,16.1),(367,0,130,90,14),(373,0,130,74,12),(375,0,130,42,8),(376,0,130,12,2)],74,5,upholster)
tube(cord,[(x,126.8+(z-344)*.17,z) for x,z in [(-95,214),(-99,274),(-103,330),(-99,353),(-87,369),(-60,375),(0,376.6),(60,375),(87,369),(99,353),(103,330),(99,274),(95,214)]],1,7,4)
end()
for s in (-1,1):
    for j in (-1,1):
        begin('Chair • foot '+str(s)+' '+str(j))
        lathe(wood,[(z,s*(85+11*(1-z/160)),20+j*(70+14*(1-z/160)),w,w*1.06) for z,w in [(.042,5.61),(1.4,6.25),(5,6.43),(16,6.77),(38,7.1),(130,10.55),(148,11.4),(161,11.5)]],26,3)
        end()

group('08   /   Court shoes')
for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    yaw=.071 if s<0 else .179
    base=V((s*33,-120+2*s,0))
    xf=pose(base,('Z',yaw))
    begin(tag+' • legs and feet')
    def leg(z,x,y,w,d,a,t):
        knee=gauss((z-178)/49)
        return V((x-2.6*eased((z-139)/65)+(w-2.4*eased((z-152)/43))*sin(a)*(1+.033*sin(3*a)*knee),y+3.9*eased((z-164)/38)-(d-2.48*eased((z-152)/42))*cos(a)-.9*max(0,cos(a))**5*knee,z))
    lathe(skin,[(12,0,-42,10.2,11.6),(16,0,-40,13.4,16.4),(21,0,-33,14.3,16.7),(27,0,-24,13,18.2),(35,0,-14,12.9,20.2),(43,0,-6,13.5,21.6),(53,0,-2,14.1,18.5),(63,0,-.5,15.2,15.8),(76,0,0,13.8,15.3),(94,0,-1,15.2,16.8),(118,0,-7,19,20.8),(146,-s*1.96,-15,24,23.55),(163,-s*2.85,-21,24.9,24.1),(185,-s*3,-27,24,24.9),(206,-s*4,-32,23.4,24.7),(226,-s*4.21,-34,24.2,26.4),(246,-s*4.4,-31,24.4,25.9)],46,4,leg)
    end()
    def outsole(a,v,d=0):
        f=cos(a); r=sin(a)
        y=-28.5-51*spow(f,.921)
        w=18.4+3.16*gauss((y+54)/22)-2.71*gauss((y+19)/13)
        x=(w+d)*spow(r,.86)
        z=.042+2.12*eased((-y-59)/21)+26.2*eased((y+42)/49)
        return V((x,y-d*f,z+4.7*v))
    begin(tag+' • sole and heel')
    grid([[outsole(a,v,.74*sin(pi*v)) for a in circle(88)] for v in steps(6)],sole)
    # Fill the arch with shank sections following the longitudinal slope.
    for v in (0,1):
        def basefoot(u,t):
            a=pi*(.003+.994*t)
            p=outsole(a,v);p.x*=u*2-1
            return p
        grid([[basefoot(i,t) for i in steps(7)] for t in steps(60)],sole,False,reverse=v==0)
    def heel(z,x,y,w,d,a,t):
        return V((x+w*spow(sin(a),.67),y-d*spow(cos(a),.71),z))
    lathe(leather,[(.042,0,10,9.4,9),(.9,0,10,9.82,9.45),(4,0,10,9.88,9.53),(14,0,10,10.12,9.81),(23,0,8,12.5,11.55),(28,0,7,14.71,13.32),(31.1,0,6.7,14.44,14.1)],32,4,heel)
    tube(welt,[heel(1.86,0,10,9.91,9.62,a,0) for a in circle(38)+[tau]],.57,6,1)
    tube(welt,[outsole(a,.95,.28) for a in circle(88)+[tau]],.56,7,1)
    end()
    begin(tag+' • satin pump')
    def pump(a,t):
        p=outsole(a,.87)
        f=cos(a);h=sin(a)
        top=V(((16.87+1.64*f)*spow(h,.83),-14-32*spow(f,.85),22.6+31.6*eased((.7-f)/1.62)-4.16*gauss((f-.19)/.37)))
        q=p.lerp(top,t)+V((h*(1.61+1.55*max(0,-f)),-3.91*f,5.2*max(0,f)**5))*sin(pi*t)
        return q
    grid([[pump(a,t) for a in circle(88)] for t in steps(24)],leather)
    grid([[pump(a,1)+V((-2.55*sin(a),2.61*cos(a),-3.2))*t for a in circle(88)] for t in steps(5)],sole)
    tube(leather,[pump(a,1) for a in circle(88)+[tau]],.77,7,1)
    end()
    xf=I
proximity(byprefix('Chair • seat'),byprefix('Dress • cascades'))
proximity(byprefix('Dress • cascades','Dress • folded'),byprefix('Right • legs','Left • legs'))
proximity(byprefix('Right • palm'),byprefix('Left • palm'))

for ob in byprefix('Left • palm','Right • palm','Dress • cascades'):
    bvh=cast([ob]);tri=[set(t.vertices) for t in ob.data.loop_triangles]
    hits=[(i,j) for i,j in bvh.overlap(bvh) if i<j and tri[i].isdisjoint(tri[j])]
    print('Check self',ob.name,len(hits),flush=True)
    if hits:
        indices={k for i,j in hits for k in tri[i]}
        pts=[ob.data.vertices[k].co/U for k in indices]
        print('Check affected range',[(min(x[i] for x in pts),max(x[i] for x in pts)) for i in range(3)],flush=True)

# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=6 if final else 3
sc.cycles.device='CPU';sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.85,.78,.87,1);nw[1].default_value=.235
b.context.view_layer.update()
if final:
    print('Check total',len(sc.objects),'pieces',sum(len(o.data.loop_triangles) for o in sc.objects),'triangles',flush=True)
    b.ops.export_scene.gltf(filepath=str(D/'Streep.glb'),export_format='GLB',export_yup=True,export_texcoords=False,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
for m,g in fabrics:
    tree=m.node_tree; nodes=tree.nodes; link=tree.links.new
    p=nodes['Principled BSDF'].inputs
    v=nodes.new('ShaderNodeTexCoord').outputs['Object']
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=189 if m!=skin else 240
    noise.inputs['Detail'].default_value=3.5;link(v,noise.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB');link(noise.outputs['Fac'],mix.inputs[0])
    for k,mul in [(1,1-.84*g),(2,1+1.15*g)]:mix.inputs[k].default_value=tuple(c*mul for c in m.diffuse_color[:3])+(1,)
    link(mix.outputs[0],p['Base Color'])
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
    aim(o,(0,0,.84))
lamp('Key',(2.4,-3.3,4.4),331,2.25,(1,.84,.72))
lamp('Fill',(-2,-3,1.55),85,2.62,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),358,1.51,(1,.65,.39))
lamp('Crown',(1.8,2.3,3.6),205,2.5,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','d3acaa',.87))
add('Seamless',floor,(0,0,-.00035))
cam=add('Portrait',b.data.cameras.new('Lens'),(0,0,0));sc.camera=cam;cam.data.type='ORTHO'
def view(name,deg,high,center,scale,w,h,save=False):
    a=math.radians(deg);tar=V(center)*U
    cam.location=tar+V((8*sin(a),-8*cos(a),high));aim(cam,tar)
    cam.data.ortho_scale=scale*U
    sc.render.resolution_x=w;sc.render.resolution_y=h
    folder=D if final else D/'.runs'
    folder.mkdir(exist_ok=True)
    sc.render.filepath=str(folder/(name+'.png'))
    if save:
        for screen in b.data.screens:
            for ar in screen.areas:
                if ar.type=='VIEW_3D':
                    ar.spaces.active.region_3d.view_perspective='CAMERA'
                    ar.spaces.active.overlay.show_overlays=False
                    ar.spaces.active.shading.color_type='MATERIAL'
        sc.render.filepath='//Streep_Studio.png'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Streep.blend'))
        sc.render.filepath=str(D/(name+'.png'))
    if MODE!='geometry':b.ops.render.render(write_still=True)
if final:
    view('Streep_Studio',-23,.54,(0,-41,322),715,1060,1536,True)
    view('Streep_Detail',-17,.39,(0,-77,519),304,1152,1190)
    # Only the plate below uses linked duplicates. Neither delivery contains them.
    items=[o for o in sc.objects if o.type=='MESH' and o.name!='Seamless']
    for p in studio.objects:
        if p.type=='LIGHT':
            p.location.x*=1.33; p.data.size*=1.26; p.data.energy*=1.32
    for index,(ang,x) in enumerate([(-pi/2,0),(pi,420),(0,-420)]):
        turn=rot('Z',ang)
        pts=[turn@V(pt) for o in items for pt in o.bound_box]
        mid=(min(p.x for p in pts)+max(p.x for p in pts))*.5
        for o in items:
            item=o if index==2 else o.copy()
            if index!=2:studio.objects.link(item)
            item.matrix_world=Matrix.Translation((x*U-mid,0,0))@turn.to_4x4()
    sc.cycles.samples=5
    view('Streep_Views',0,.37,(0,-26,324),1260,1950,1110)
elif MODE=='detail':
    view('head',-18,.36,(0,-60,565),170,599,631)
    view('profile',90,.34,(0,-62,565),173,492,498)
elif MODE=='comb':
    view('coiffure',-19,.37,(0,-57,567),177,534,581)
    view('ear',86,.38,(0,-29,535),231,453,482)
    view('fall',-153,.45,(0,-20,532),262,401,507)
elif MODE=='hands':
    view('hands',-19,.39,(0,-83,528),244,585,628)
    view('frontal',0,.39,(0,-81,541),211,504,537)
    view('right',-66,.4,(0,-75,533),241,462,482)
    view('tail',137,.5,(0,-21,521),267,382,461)
elif MODE=='top':
    view('bodice',-23,.52,(0,-75,482),357,575,643)
    view('side',90,.37,(0,-72,490),349,433,504)
    view('back',160,.38,(0,-50,477),367,451,492)
elif MODE=='top2':
    view('bodice2',-23,.52,(0,-75,482),357,575,643)
    view('sideview',90,.37,(0,-72,490),349,433,504)
    view('silk',-5,.46,(0,-43,397),270,481,416)
elif MODE=='seat':
    view('frontdress',-23,.5,(0,-55,352),482,512,556)
    view('sidedress',90,.36,(0,-25,316),514,531,562)
    view('reardress',146,.52,(0,-25,351),471,411,477)
elif MODE=='chair':
    view('hero',-23,.54,(0,-41,322),715,565,812)
    view('front',0,.47,(0,-42,217),491,447,556)
    view('gown',-67,.51,(0,-30,229),461,581,522)
    view('heels',-27,.49,(0,-122,60),237,591,342)
    view('pumps',90,.41,(0,-157,52),180,479,336)
elif MODE=='skirt':
    view('skirt',-23,.53,(0,-60,258),382,553,452)
    view('lap',78,.41,(0,-40,245),422,566,405)
    view('portrait',-17,.39,(0,-77,519),304,546,562)
elif MODE=='release':
    view('cupped',-19,.39,(0,-83,528),244,498,545)
    view('drape',-23,.46,(0,-67,249),371,436,392)
    view('underside',171,.31,(0,-79,166),267,414,320)
