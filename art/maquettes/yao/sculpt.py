"""Yao • Press conference · static collectible. Blender 4.5 LTS, background process only.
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
U=.002805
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
skin=paint('Caramel','da9060',.54,0,.13)
warm=paint('Cheek','bf704b',.56)
crease=paint('Soft contour','9f5739',.64)
deep=paint('Deep crease','482318',.61)
lip=paint('Upper lip','a95743',.52)
rose=paint('Lower lip','d9745d',.44)
ink=paint('Lash','2c1916',.5)
hair=paint('Soft black','191618',.64)
lock=paint('Coffee','251d1d',.59)
fade=paint('Temple','382929',.71)
nail=paint('Nail','eda980',.49)
enamel=paint('Ivory','fff5e4',.36)
molar=paint('Molars','e0c5a6',.47)
mouth=paint('Mouth','2f1017',.75)
tongue=paint('Tongue','b34e50',.49)
navy=paint('Shadow thread','464767',.77)
sky=paint('Cuff stitching','acb2ce',.75)
button=paint('Mother of pearl','e9e2d6',.29,.08)
wool=paint('Worsteds','38363e',.79,0,.25)
join=paint('Welt','24232a',.74,0,.15)
line=paint('Trouser topstitch','47434a',.81)
belt=paint('Bridle leather','211c1d',.47,0,.09)
nickel=paint('Brushed metal','cebfa4',.24,.87)
shoe=paint('Polished black','242125',.295,0,.065)
panel=paint('Vamp','2b272c',.33,0,.12)
lace=paint('Cotton lace','19171b',.52)
sole=paint('Sole','161416',.52)
edge=paint('Stacked heel','342627',.43)
check=paint('Sax blue • woven checks','a7aac4',.72)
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

group('01   /   Laughter')
head=pose((-24,3,743),('Z',.136),('Y',-.269),('X',-.196))
xf=head
profileH=[(-56,3,-32,5),(-55,10,-28,15),(-53,20,-21,25),(-49,29,-13,35),(-45,32,-7,41),(-39,34,-3,43),(-32,35,-1,46.4),(-18,36.75,1,47.2),(-7,37.7,2,46),(2,37.35,3,46),(13,37,3,46),(26,36,3,45),(36,33,3,42),(44,27,3,36),(51,16,3,26),(55,3,3,5)]
def mid(t):
    return -26.8+3.35*t*t+.81*t+.35*cos(t*5)
def relief(x,z):
    ax=abs(x)
    def f(c,h,w,d):return gauss((ax-c)/w)*gauss((z-h)/d)
    return (7.6*f(23,-9,12.2,9.7)-4.51*f(16,1,10,7)+3.95*f(14,10,14,5.8)
            +1.9*f(17,1,9,3.0)+3.52*f(17,-3,11,3.35)
            +6.6*f(0,0,5.45,16)+13.6*f(0,-11,7.8,6.4)+6.8*f(8.6,-13,4.3,4.04)
            +2.97*f(0,-23,18,12)+1.48*f(4,-18,2.7,4)-2.46*f(0,-38.7,10,2.31)
            +4.58*f(0,-46,13.8,6.1)-2.4*f(21,-23,4.4,3.9)
            -1.62*f(17-.64*(z+15),-16,1.8,6.6)
            -1.17*f(3.4+.24*(z-9),10,1.07,5.3)
            -.46*sum(f(0,h-.003*x*x+.32*cos(.26*x),21,.71) for h in (20,24,28)))
def fy(x,z):
    _,w,cy,d=pick(profileH,z);c=max(0,1-(x/w)**2)**.39
    return cy-d*c-relief(x,z)*c*c
def facepoint(a,z,r=0):
    _,w,cy,d=pick(profileH,z)
    x=w*sin(a)
    y=fy(x,z) if cos(a)>0 else cy-d*cos(a)
    return V((x+r*sin(a),y-r*cos(a),z+(16.3*eased((y+36)/67)+-1.64*gauss(x/10))*eased((-z-28)/23)))
begin('Expression • jaw and cheeks')
porcelain=rampmat('Complexion','da9060')
tones=[]
def complexion(a,z):
    p=facepoint(a,z)
    x=p.x; v=abs(x)
    t=x/20.8
    rad=(t**2+((z-mid(t))/7.35)**2)**.5
    p.y+=eased((1.14-rad)*3.27)*9.3*max(0,cos(a))**.32
    blush=( .62*gauss((v-24)/11)*gauss((z+8)/8)+.32*gauss(x/11)*gauss((z+11)/6))*max(0,cos(a))
    stubble=eased((-z-20)/21)*.27
    rgb=V(color('d58b59')).lerp(V(color('d06849')),blush).lerp(V(color('59443c')),stubble)
    tones.extend((*rgb,1))
    return p
grid([[complexion(a,-56+111*t) for a in circle(220)] for t in steps(164)],porcelain,True,True)
ramp(end(),tones)
def trace(m,p,offset=.43,n=8,flat=.68,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(p,s)],s=1,n=n,axis=Y,flat=flat)
begin('Ears • raised helix')
for s in [-1,1]:
    sphere(skin,(s*37,0,-9),(8,6,14.2),rot('Y',s*.32),22,15)
    sphere(warm,(s*39,-5,-9),(5.8,1.97,10.4),rot('Y',s*.34))
    sphere(crease,(s*39.1,-6.8,-9.4),(3.49,1.12,5.45))
    tube(skin,[(s*(x-2),y,z,r) for x,y,z,r in [(36,-6,-4,1),(39,-6,2,1.87),(45,-5,3,2.1),(48,-4,-3,2.1),(47,-4,-12,1.88),(43,-4,-19,2.24),(38,-4,-20,1.65)]],n=10)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(39,-7,-15,2.1),(42,-8,-11,1.5),(41,-8,-6,1.2),(44,-8,-3,.2)]])
    sphere(skin,(s*35,-8.4,-11.5),(2.15,2.1,2.5))
end()

begin('Mirth • squint and laugh lines')
for s in [-1,1]:
    def lid(t,v=0):
        x=s*(6.8+19.8*t)
        z=.45-.89*t+3.12*sin(t*pi)+v*(.07+sin(pi*t)**.75)+s*.29
        return (x,fy(x,z)-.42-sin(pi*t)**.71*(1.13+.79*sin(v*.82)),z)
    patch(skin,lambda i,j:lid(i if s>0 else 1-i,3.56*j),29,8)
    patch(skin,lambda i,j:lid(i if s>0 else 1-i,3.17*(j-1)),29,8)
    tube(ink,[(*lid(t),.063+.83*sin(pi*t)**.56) for t in steps(28)],n=9,s=1)
    trace(crease,[(s*7,3,.08),(s*13,5.51,.28),(s*19,6,.42),(s*24,3.3,.12)],.33)
    trace(warm,[(s*8,-1,.04),(s*15,-.63,.28),(s*22,-1.29,.41),(s*28,-1.06,.05)],.36)
    trace(skin,[(s*7.8,-1,.04),(s*13.5,-1.8,.63),(s*21,-2.8,.75),(s*26,-2.6,.03)],.39)
    trace(warm,[(s*10,-1.7,.04),(s*16,-3.2,.21),(s*22,-4,.31),(s*28,-2.7,.03)],.29)
    for j in range(3):
        trace(crease if j==1 else warm,[(s*24.6,.49-j*.42,.04),(s*28,1.14-1.93*j,.26),(s*(32.6-j*.73),2.54-3.4*j,.03)],.34,6)
    trace(deep,[(s*3.9,-14.6,.06),(s*5.8,-14.06,.97),(s*8.4,-14.05,1.1),(s*10.4,-14.7,.06)],.69)
    trace(crease,[(s*10.9,-10,.08),(s*12.59,-13,.42),(s*11.4,-15.69,.31),(s*9.3,-16.2,.06)],.31)
    trace(crease,[(s*11.9,-9.2,.05),(s*17,-14.4,.57),(s*21.3,-19.4,.58),(s*22.73,-23.75,.39),(s*22,-27.5,.04)],.31)
    trace(skin,[(s*14.3,-10,.05),(s*19.2,-14,.93),(s*23.75,-20,.81),(s*24.14,-24.2,.06)],.23)
    trace(warm,[(s*3,6,.03),(s*3.6,10,.26),(s*6.8,16,.05)],.3)
    trace(warm,[(s*20,-27,.06),(s*18,-30.4,.3),(s*16.6,-31.5,.04)],.33)
end()
begin('Brows • tapered')
for s in [-1,1]:
    def brow(t):
        return blend([(6,10.6,.95),(9.5,11.1,2.84),(17,12.7,3.15),(23,12.57,2.24),(29,7.8,.1)],4*t)
    trace(hair,[(s*x,z,r) for x,z,r in [brow(t) for t in steps(21)]],1.13,10,.48,1)
    for j in range(22):
        x,z,r=brow(j/22);dz=R(-.51,.51)
        trace(lock,[(s*(x-1),z-r*.73+dz,.045),(s*x,z+.17+dz,.34),(s*(x+2.57),z+r*.74+dz,.05)],2.16,5,.61,2)
end()

begin('Laugh • open lips and oral cavity')
def smile(t,v):
    x=t*20.97
    w=.08+max(0,1-t*t)**.56
    z=mid(t)+v*w*(6.93 if v>0 else 7.37)
    return V((x,fy(x,z)+w*(5.84*(1-v*v)-1.73)-.45,z))
patch(mouth,lambda i,j:smile(i*2-1,j*2-1),70,31)
for sign,mat in [(1,lip),(-1,rose)]:
    def verm(t,v):
        p=smile(t,sign)
        w=.09+max(0,1-t*t)**.67
        z=p.z+sign*v*w*((2.68+.77*gauss((abs(t)-.31)/.24)) if sign>0 else 3.91)
        return (p.x,fy(p.x,z)-w*(1.84*(1-v)+1.71*sin(pi*v))-.26,z)
    patch(mat,lambda i,j:verm(2*i-1,j if sign>0 else 1-j),61,11)
for s in [-1,1]:
    trace(deep,[(s*19.45,-21.8+.68*s,.16),(s*20.8,-23.5+.72*s,.92),(s*20.7,-24.6+.71*s,.12)],.62)
trace(warm,[(-10,-38.4,.03),(-2,-39,.32),(6,-38.6,.3),(10,-38.3,.03)],.34)
end()
begin('Laugh • individual enamel')
def teeth(x0,x1,i,lower=False):
    def tooth(a,j):
        h=spow(sin(j),.42)
        x=(x0+x1)*.5+abs(x1-x0)*.491*spow(sin(a)*cos(j),.39)
        t=x/20.97
        top=smile(t,1)
        w=max(0,1-t*t)**.6
        z=top.z-(2.99+.91*h*3.02-.26*i)*w
        if lower:z=smile(t,-1).z+(1.09+1.05*h)*w
        y=fy(x,z)+(.29 if not lower else -1.21)+.83*(1-w)+(-1.26 if not lower else -.54)*spow(cos(a)*cos(j),.42)+.14*i
        return (x,y,z)
    grid([[tooth(a,j) for a in circle(15)] for j in [(v-.5)*(pi-.022) for v in steps(9)]],enamel if i<2 and not lower else molar,True,True,not lower)
for s in [-1,1]:
    for i,(x0,x1) in enumerate(zip([0,5.21,9.5,13,15.7],[5.21,9.5,13,15.7,17.7])):
        teeth(s*x0,s*x1,i)
    for i in range(3):teeth(s*i*4.2,s*(i+1)*4.2,i,True)
end()
begin('Laugh • tongue')
def lang(u,v):
    t=u*.59; p=smile(t,-1)
    z=p.z+(1.22+3.24*v)*(.025+(1-u*u)**.67)
    return V((p.x,fy(p.x,z)-.64+v*1.32+.41*gauss(u/.14),z))
patch(tongue,lambda u,v:lang(u*2-1,v),36,10)
end()
# Crown with brushed hair swept back from the temples.
group('02   /   Brush cut')
def hairline(a):
    u=abs(atan2(sin(a),cos(a)))
    return pick([(0,32),(.44,33),(.74,32),(.91,27),(1.13,16),(1.23,3),(1.31,7),(1.58,8),(1.87,1),(2.08,-15),(2.28,-23),(pi,-28)],u)[1]
def cap(a,t):
    start=hairline(a);z=start+(54.99-start)*sin(t*pi/2)
    v=V((sin(a),-cos(a),max(0,z-23)*.062)).normalized()
    return facepoint(a,z)+v*(.11+eased(t*3.1)*(2.15+1.15*max(0,cos(a)))+.23*sin(33*a+t*9.3)*sin(t*19))
begin('Brush • temple fade')
smoke=rampmat('Taper','241a19')
tones=[]
def base(a,t):
    fade=eased((t+.045+.18*max(0,cos(a)))*4.8)
    rgb=V(color('b47a57')).lerp(V(color('1e191b')),fade**.37)
    tones.extend((*rgb,1))
    return cap(a,t)
grid([[base(a,t) for a in circle(112)] for t in steps(37)],smoke,True,True)
ramp(end(),tones)
begin('Brush • combed tufts')
for j in range(14):
    count=int(66*cos(j*.095))
    for i in range(count):
        a=tau*(i+R(-.24,.24)+j*.36)/count
        t=.006+j*.068+R(-.011,.011)
        p=cap(a,t)
        front=max(0,cos(a))
        k=eased((p.z-5)/30)
        rr=R(.8,1.52)*(.54+.64*k)
        if t<.15 and not front>.25:continue
        drift=R(-1.3,2.52);lift=R(.67,1.36)
        def tuft(u):
            m=cap(a-.105*u,min(.998,t+(.123+.06*front)*u))
            return m+V((sin(a)*k*3.71*u+drift*u,(-front*5.36+cos(a)*-.85)*k*u+u*u*4.45,(.6+3.46*k+front*3.5*k)*u*lift)) 
        tube(rng.choice([hair,hair,lock]),[(*tuft(u),rr*r) for u,r in [(0,.13),(.35,.94),(.68,.83),(1,.056)]],s=2,n=6)
end()
xf=I

# Woven gingham tile laid on developed panels. Pixels are packed in the blend
# and embedded in the exported binary. One textile repeat spans 7.6 model units.
import numpy as np
S=256
q=(np.arange(S)+.5)/S
warp=.36+.43*(q<.5)+.15*(q<.175)+.14*((q>.66)&(q<.72))-.24*((q>.26)&(q<.325))
weave=.5*(warp[:,None]+warp[None,:])+.035*np.outer(np.sin(q*tau*28),np.cos(q*tau*28))
tile=np.ones((S,S,4),dtype=np.float32)
for k,(l,h) in enumerate(zip((.703,.722,.864),(.173,.205,.349))):tile[:,:,k]=((weave-.35)*1.34)*(h-l)+l
texture=b.data.images.new('Chambray check • 2 × 2',S,S,alpha=False)
texture.pixels.foreach_set(tile.ravel())
texture.update()
texture.pack()
tex=check.node_tree.nodes.new('ShaderNodeTexImage');tex.image=texture
check.node_tree.links.new(tex.outputs[0],check.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
group('03   /   Spread collar and yoke')
begin('Neck and clavicles')
def nape(z,x,y,w,d,a,t):
    tendon=(2.1*gauss((abs(atan2(sin(a),cos(a)))-.38-(z-651)*.011)/.17)+1.3*gauss(a/.29))*gauss((z-680)/34)
    return V((x+w*sin(a),y-(d+tendon)*cos(a),z))
lathe(skin,[(613,-6,0,31,31),(635,-7,1,38,33),(652,-9,5,34,33),(673,-10,6,28,28),(687,-12,5,29,28),(704,-17,5,28,29),(720,-21,4,28,25)],74,5,nape)
end()
body=[(451,0,0,72,48),(458,0,0,74,50),(464,-1,1,80,55),(470,-1,1,81,56),(484,-1,0,79,55),(511,-1,-1,76,55),(545,-1,0,76,53),(572,-1,2,78,54),(602,-1,4,84,57),(628,-2,6,90,55),(645,-3,7,90,52),(655,-5,8,81,47),(664,-7,8,61,41),(672,-8,6,40,36),(678,-9,6,32,33)]
def form(z,a):
    _,x,y,w,d=pick(body,z)
    f=max(0,cos(a)); rear=max(0,-cos(a))
    folds=(2.8*sin(a*14.1-z*.091)+1.7*cos(a*27-z*.19))*gauss((z-470)/19)
    folds+=(1.8*sin(z*.12+sin(a)*9)+.98*sin(z*.227+sin(a)*6.5))*(gauss((z-495)/24)+.67*gauss((z-550)/33))
    folds+=(2.14*sin(12*a-z*.047)+1.12*sin(18*a+z*.028))*(.5+.51*sin(a)**2)*gauss((z-573)/60)
    folds+=1.3*cos(z*.18+a*11)*abs(sin(a))**3*gauss((z-600)/35)+1.42*sin(17*a-z*.07)*gauss((z-644)/28)
    dx=abs(atan2(sin(a),cos(a)))
    open_v=40.4*max(0,1-dx/.87)**1.13*eased((z-590)/88)
    lean=-10.4*sin(a)*eased((z-557)/96)
    tucked=eased((z-455)/10)
    w=70.8+(w-70.8)*tucked;d=44.9+(d-44.9)*tucked;folds*=.14+.86*tucked
    return V((x+(w+folds)*sin(a),y-(d+folds+12.9*gauss(dx/.74)*eased((z-622)/56))*cos(a),z+lean-open_v+.58*sin(a*7.1+.07*z)))
def project_xz(x,z,offset=0):
    h=z; a=math.asin(max(-.88,min(.88,(x+2)/81)))
    for j in range(7):
        p=form(h,a)
        a+=(x-p.x)/max(34,pick(body,h)[3]*cos(a));h+=z-p.z
    return V((x,p.y-offset,z))
begin('Shirt • eased waist and chest')
n=136
grid([[form(451+t*227,a) for a in circle(n)] for t in steps(88)],check,uv=[[(i*63,t*32.12) for i in steps(n)] for t in steps(88)])
end()
begin('Shirt • centre front')
def strip(t,i):
    z=456+t*222
    a=(i-.5)*12.2/pick(body,z)[3]*(1-.96*eased((z-610)/68))
    return form(z,a)+V((0,-.78,0))
grid([[strip(t,i) for i in steps(8)] for t in steps(70)],check,False,uv=[[(i*1.9-.95,t*31.41+.69) for i in steps(8)] for t in steps(70)])
for i in (0,1):
    tube(navy,[strip(t,i) for t in steps(72)],.45,6,1)
    tube(sky,[strip(t,.08+i*.84) for t in steps(72)],.22,5,1)
def stud(c,n,r):
    n=V(n).normalized()
    R=Z.rotation_difference(n).to_matrix()
    sphere(button,c,(r,r,.41*r),R,14,8)
    for i in (-1,1):sphere(navy,c+R@V((r*i*.27,0,r*.38)),r*.107,n=6,h=4)
    tube(sky,[c+R@V((r*i*.28,0,r*.41)) for i in (-1,1)],.16,5,1)
for z in (478,515,552,589,626):
    stud(strip((z-456)/222,.5)-Y*.92,-Y,2.82)
end()
begin('Shirt • shoulder yoke')
for d,m in [(0,navy),(1.48,sky)]:
    tube(m,[form(644-5*sin(pi*t)+d,1.45+(tau-2.9)*t)+Y*.49 for t in steps(82)],.45 if d==0 else .22,6,1)
end()
begin('Collar • inner stand')
for s in (-1,1):
    def facing(t,i):
        a=s*(.4*i)
        return form(678,a).lerp(V((-9+s*12*i,-26+4*i,644+27.8*i-3.7*s*i)),t)
    grid([[facing(t,i) for i in steps(16)] for t in steps(8)],check,False,reverse=s<0,uv=[[(i*3,t*1.55) for i in steps(16)] for t in steps(8)])
    tube(navy,[form(678,s*.4*i) for i in steps(25)],.52,6,1)
def stand(t,i):
    a= .4+(tau-.8)*i
    p=form(678,a)
    q=V((-10+32*sin(a),5-32*cos(a),692-6.65*sin(a)-19.3*max(0,cos(a))**3))
    return p.lerp(q,t)+V((sin(a),-cos(a),0))*.51
grid([[stand(t,i) for i in steps(98)] for t in steps(11)],check,False,uv=[[(i*23,t*2.63) for i in steps(98)] for t in steps(11)])
tube(sky,[stand(1,i) for i in steps(98)],.63,7,1)
end()
begin('Collar • turn-down points')
for s in (-1,1):
    def leaf(u,t):
        a=s*(.4+u*(pi-.4))
        p=stand(1,(a+(tau if s<0 else 0)-.4)/(tau-.8))
        q=form(670+5*min(1,u*3),a)+V((3*sin(a),-3*cos(a),0))
        front=gauss(u/.229)
        q=q.lerp(V((-9+s*40,-40,645-6*s)),front)
        radial=V((sin(a),-cos(a),0))
        return p.lerp(q,t)+radial*(1.2+2.4*sin(pi*t)+t)
    grid([[leaf(u,t) for u in steps(60)] for t in steps(12)],check,False,reverse=s>0,uv=[[(s*u*12.5,t*(2.3+2.65*gauss(u/.29))) for u in steps(60)] for t in steps(12)])
    for m,w,ratio in [(navy,.72,1),(sky,.28,.936)]:
        tube(m,[leaf(u,ratio) for u in steps(68)],w,7,1)
        tube(m,[leaf((1-ratio)*.26,t) for t in steps(12)],w,7,1)
end()

group('04   /   Sleeves')
ends={}
def sleeve(s,keys):
    tag=('Right' if s<0 else 'Left')
    begin(tag+' • continuous sleeve')
    path=curve(keys,5)
    track=[]
    v=-Y; length=0
    for i,(*xyz,w,d) in enumerate(path):
        p=V(xyz);axis=section_axis(path,i)
        v=(v-axis*v.dot(axis)).normalized()
        w0=axis.cross(v)
        if i:length+=(p-track[-1][0]).length
        track.append((p,v,w0,w,d,length))
    def fabric(i,a):
        p,v,w0,w,d,L=track[i]
        q=L/length
        fold=(1.21*cos(5*a+L*.031)+.91*sin(9*a-L*.057))*sin(pi*q)**.7
        crease=gauss((q-.603)/.144)+.49*gauss((q-.89)/.14)
        fold+=crease*(1.79*cos(.261*L+4.1*sin(a+.17))+.86*sin(.532*L-4.7*cos(a-.93)))
        return p+(w+fold)*v*cos(a)+(d+fold)*w0*sin(a)
    angles=circle(72)
    grid([[fabric(i,a) for a in angles] for i in range(len(path))],check,True,False,uv=[[(u*23,L/6.96) for u in steps(72)] for *_,L in track])
    tube(navy,[fabric(i,s*.83*pi) for i in range(len(path))],.35,6,2)
    tube(sky,[fabric(i,s*.81*pi) for i in range(len(path))],.21,5,2)
    end()
    begin(tag+' • french cuff')
    p,v,w0,w,d,L=track[-1]
    ends[s]=p+axis*26
    def cuff(a,t,diff=0):
        return p+axis*(t*28-1.5)+((w+1.66-.9*t+diff)*v*cos(a)+(d+1.53+.1*t+diff)*w0*sin(a))
    grid([[cuff(a,t) for a in angles] for t in steps(12)],check,True,False,uv=[[(u*16,t*4.06) for u in steps(72)] for t in steps(12)])
    for t in (0,1):
        tube(navy,[cuff(a,t) for a in angles+[tau]],.68,7,1)
        tube(sky,[cuff(a,.071+t*.858,.17) for a in angles+[tau]],.31,6,1)
        grid([[cuff(a,t,-5*u) for a in angles] for u in steps(3)],navy,True,reverse=t==0)
    a=-1.01*s
    for off in (0,.047):tube(navy if off==0 else sky,[cuff(a+off,t,.32) for t in steps(9)],.42 if off==0 else .24,6,1)
    a+=s*.4
    stud(cuff(a,.53,.58),v*cos(a)+w0*sin(a),2.73)
    end()
sleeve(-1,[(-52,7,637,19,17),(-66,5,640,29,30),(-80,3,637,33,33),(-91,0,628,32,33),(-100,-6,607,29.9,30.6),(-109,-13,584,29,30),(-118,-23,563,27,29),(-123,-35,546,26.3,27),(-120,-45,535,24,25),(-105,-54,528,23.7,24.7),(-89,-60,524,22,22.4),(-76,-63,521,17.2,18.1)])
sleeve(1,[(54,6,621,17,19),(70,6,618,27,28),(80,6,610,30.5,31.5),(86,8,595,29,30),(90,9,566,26.6,28),(95,10,539,25.3,26.9),(101,9,509,24,25),(112,6,481,23.3,24),(117,2,465,22,22.6),(122,-3,444,21,22),(126,-6,430,19,19.3),(130,-9,417,15.7,16)])
print('Check wrist positions',ends,flush=True)

from mathutils.bvhtree import BVHTree
def cast(objects):
    verts=[]; faces=[]
    for o in objects:
        offset=len(verts)
        verts.extend([v.co/U for v in o.data.vertices])
        o.data.calc_loop_triangles()
        faces.extend([tuple(offset+j for j in tri.vertices) for tri in o.data.loop_triangles])
    return BVHTree.FromPolygons(verts,faces,all_triangles=True)
group('05   /   Hands')
abdomen=cast([o for o in sc.objects if o.name.startswith('Shirt •')])
def remesh(o,res):
    b.context.view_layer.objects.active=o
    o.select_set(True)
    o.data.remesh_voxel_size=res*U
    b.ops.object.voxel_remesh()
    mod=o.modifiers.new('Thenar integration','SMOOTH');mod.iterations=5;mod.factor=.8
    b.ops.object.modifier_apply(modifier=mod.name)
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    o.select_set(False)
def hand(s):
    global xf
    right=s<0
    tag='Right' if right else 'Left'
    base=ends[s]
    A,B,C=(X,Y,Z) if right else (V((.123,-.085,-.989)).normalized(),V((-.79,.589,-.149)).normalized(),V((-.583,-.811,.001)).normalized())
    local=Matrix((A,B,C)).transposed().to_4x4()
    local.translation=base
    xf=local
    begin(tag+' • hand and five digits')
    def palm(x,y,z,w,d,a,t):
        return V((x,y-d*cos(a)+1.22*sin(a)**2,z+w*sin(a)-3*gauss((x-41)/25)))
    grip=[(-15,3,1,12,11),(-4,2,1,15,12),(7,1,0,16.6,12),(18,.6,.3,19.4,12.5),(27,.4,0,21.8,11.3),(36,1,-.45,22.4,10),(44,1,-.3,20,8.7),(50,1.2,2,13,6),(52,2,3,8,5)]
    if not right:grip=[(x,y-1.1,z,w*.93,d*.94) for x,y,z,w,d in grip]
    lathe(skin,grip,38,3,palm)
    sphere(skin,(20,.65,12.8),(19.8,11.1,10.7),rot('Y',-.44),22,11)
    if right:
        tips=[[(9,0,8,6),(17,1.1,14.6,9.7),(24,1.1,19,9.3),(33,2,26,7),(44,3,30,6.4),(54,4,35,5.47),(57,4.5,37,3.4),(58,4.8,38,1.65)],
              [(32,0,12,7.5),(47,.8,12.5,6.8),(64,3,13.7,6.12),(78,6,14.2,5.41),(86,9,14.1,4.77),(89,10,13.9,2.3)],
              [(35,-1,1.6,7.42),(49,0,1.2,6.92),(67,2,-.1,6.36),(82,5,-1.3,5.64),(92,9,-2,4.8),(95,10,-2.1,2.42)],
              [(33,-.9,-9.3,7.3),(47,0,-10,6.62),(64,2.1,-13.4,5.76),(78,5,-16,5.21),(87,9,-17.6,4.68),(90,10,-18,2.33)],
              [(27,.6,-17,6.35),(41,1.1,-20,5.78),(54,3.7,-24.2,4.93),(67,6,-28.3,4.61),(76,9,-30.8,3.9),(78.3,10,-31.4,2.15)]]
    else:
        tips=[[(9,0,7,6),(18,1,12.9,9),(23,3,16,8.8),(34,8,21,7.41),(44,14,22.6,6.1),(50,20,22.45,5.4),(52,23,22.2,2.9)],
              [(33,-1,10.5,7),(45,-1,11,6),(62,.1,12,5.74),(76,5,12.8,5.13),(81,12,12.7,4.48),(83,15,12.4,2.7)],
              [(35,-2,.3,7),(48,-2,.2,6.55),(66,-.9,-.5,5.77),(79,7.6,-1.1,5.42),(86,18.7,-1.4,4.62),(88,22,-1.7,2.8)],
              [(33,-1,-10,6.7),(47,-1.6,-11,6.13),(64,1,-13,5.58),(73,7,-13.5,4.85),(80,18,-14,4.3),(81,21,-14.2,2.45)],
              [(28,0,-17,6),(40,1,-20,5.1),(54,3,-24.1,4.65),(62,8.22,-25.3,4.3),(68.2,16.6,-26.3,3.87),(69.8,19.3,-26.7,2.45)]]
    for path in tips:
        tube(skin,path,n=18,s=4)
        p=path[-2]
        sphere(skin,p[:3],p[-1]*.99,n=12,h=7)
    xf=I
    o=end()
    remesh(o,.83)
    if right:
        for v in o.data.vertices:
            p=v.co/U
            hit=abdomen.ray_cast(V((p.x,-150,p.z)),Y,165)[0]
            if hit:
                # The heel of the hand and finger pads settle onto the folded cloth.
                press=eased((p.x+53)/34)
                y=p.y+press*(-56.7+.00456*p.x*p.x+58.5+.66*gauss((p.z-515)/19))
                y+=5.24*gauss((p.z-548)/13)*gauss((p.x-2)/20)
                y+=2.24*gauss((p.z-529)/9)*gauss((p.x-32)/17)
                y+=3.73*gauss((p.z-485)/10)*gauss((p.x-22)/17)
                boundary=hit.y-.129
                p.y=boundary-.5*((boundary-y)+sqrt((boundary-y)**2+.56))
                v.co=p*U
        o.data.update()
        for j in range(14):
            hand_bvh=cast([o])
            pairs=abdomen.overlap(hand_bvh)
            if not pairs:break
            for k in set(i for _,index in pairs for i in o.data.loop_triangles[index].vertices):
                o.data.vertices[k].co.y-=.19*U
            o.data.update()
        palm_surface=cast([o])
        print('Check hand overlap',len(abdomen.overlap(palm_surface)),flush=True)
    surface=cast([o])
    begin(tag+' • nails and interphalangeal folds')
    for index,path in enumerate(tips):
        tip=local@V(path[-1][:3])
        root=local@V(path[-3][:3])
        tang=(tip-root).normalized()
        across=(C-tang*C.dot(tang)).normalized()
        normal=(-B+.128*C if index==0 and right else -B)
        normal=(normal-tang*normal.dot(tang)).normalized()
        across=(across-tang*across.dot(tang)-normal*across.dot(normal)).normalized()
        def place(p,lift):
            hit=surface.ray_cast(p+normal*40,-normal,80)[0]
            if hit is None:return p+normal*4
            return hit+normal*lift
        center=tip.lerp(root,.44 if index==0 else .35)
        r=path[-2][-1]
        def plate(i,j):
            a=(i-.5)*2;v=(j-.5)*2
            return place(center+tang*(v*r*(.57 if index==0 else .82)*(1-.16*a*a))+across*(a*r*(.47 if index==0 else .62)*(1-.14*v*v)),.17+.22*(1-a*a)*(1-v*v))
        patch(nail,plate,9,9)
        tube(warm,[plate(u,0) for u in steps(10)],.17,5,1)
        for k in (2,3):
            c=local@V(path[-k-1][:3])
            tube(warm,[(*place(c+across*(r*.52*(2*u-1))-tang*(.57*sin(pi*u)),.125),.025+.132*sin(pi*u)) for u in steps(10)],n=5,s=1)
    end()
hand(-1)
hand(1)

group('06   /   Tailoring')
legs={}
for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    leg=[(34,-116,2,28,29),(50,-114,1,30,33),(73,-112,2,31,34),(115,-103,2,32,35),(171,-91,1,34,35.5),(215,-82,-2,34.6,36),(242,-76,-5,36,38),(275,-69,-3,38,39),(331,-56,-1,41,42),(370,-48,2,43,45),(394,-44,2,44,47),(425,-40,3,42,49),(450,-37,1,38,47)] if s<0 else [(34,54,2,29,30),(50,53,3,30,33),(72,52,4,32,34),(114,52,4,32.2,35),(171,53,2,34,37),(211,53,0,34.5,38),(242,52,-2,36,39),(273,50,1,37,40),(330,46,2,40,43),(367,44,3,42,46),(395,43,3,43,48),(425,41,2,41,49),(450,37,2,38,47)]
    def drape(z,a,r=0,leg=leg,s=s):
        _,x,y,w,d=pick(leg,z)
        h=abs(sin(a))
        outer=max(0,s*sin(a)); inner=max(0,-s*sin(a))
        front=max(0,cos(a));back=max(0,-cos(a))
        press=2.46*gauss(h/.107)*(1-.82*eased((z-377)/58))
        fold=(2.6*sin(z*.173+4.4*sin(a)*s)+1.08*sin(z*.24-4.5*sin(a)))*gauss((z-70)/39)
        fold+=1.36*sin(a*5+.021*z)+.87*cos(a*7-.023*z)
        fold+=(1.69*sin(z*.125+5.4*sin(a)*s)+1.32*cos(z*.274+a*4.2))*gauss((z-228)/37)*(.5+back)
        fold+=2.61*sin(z*.124+5.13*sin(a)*s)*gauss((z-349)/41)*(.35+inner)
        pos=V((x+(w+fold)*sin(a),y-(d+fold+press)*cos(a),z+gauss((z-34)/38)*(10.46*front**2+(5.1 if s<0 else -3.8)*sin(a))))
        pos.y+=11.6*gauss((z-33)/31)*back**1.4
        if z>336:
            f=eased((z-336)/56)
            mid=-2.2*gauss((z-380)/52)
            radius=87-13*eased((z-386)/64)
            t=sin(a)*s
            frac=.48+.52*t if t>0 else .48+.521*t
            dx=radius*frac
            dy=math.copysign(sqrt(max(0,1-frac**2)),cos(a))*(55.8-7.3*eased((z-396)/50))
            pleat=1.3*gauss((t+.19)/.092)*gauss((z-421)/23)
            pos=pos.lerp(V((mid+s*(dx+outer*fold*.55),2-dy-(fold*.58+press+pleat)*cos(a),z)),f)
        f=eased((z-428)/16)
        if f>0:
            norm=math.hypot(pos.x/72.8,(pos.y-1)/46.7)
            if norm>1:
                pos.x*=1-f*(1-1/norm)
                pos.y=1+(pos.y-1)*(1-f*(1-1/norm))
        return pos+V((sin(a),-cos(a),0))*r
    legs[s]=drape
    begin(tag+' • pressed trousers')
    grid([[drape(t*416+34,a) for a in circle(88)] for t in steps(106)],wool)
    grid([[drape(34,a,-t*7)+Z*t*4 for a in circle(88)] for t in steps(5)],join,True,reverse=True)
    tube(join,[drape(35,a,.14) for a in circle(88)+[tau]],.55,7,1)
    tube(join,[drape(34+416*t,s*pi/2,.28) for t in steps(106)],.47,7,1)
    tube(line,[drape(34+416*t,0,.13) for t in steps(106)[:-5]],.33,6,1)
    tube(join,[drape(34+416*t,pi,.093) for t in steps(106)[:-22]],.26,6,1)
    # Slanted front pocket, and a fine jetted pocket behind the hip.
    tube(join,[drape(379+65*t,s*(1.44-.59*t),.51) for t in steps(30)],1.09,7,1)
    tube(line,[drape(379+65*t,s*(1.38-.59*t),.55) for t in steps(30)],.39,6,1)
    for d,mat,width in [(-1.3,wool,1.39),(0,join,1.03),(1.46,wool,1.26)]:
        tube(mat,[drape(420+d+1.45*cos(t*pi),pi+s*(.45-.94*t),.61) for t in steps(32)],width,8,1)
    sphere(join,drape(414,pi+float(s)*.06,1),(2.17,1.16,2.15),n=15,h=8)
    end()
begin('Trousers • fly and central seam')
for a in [0,.292]:
    tube(join,[legs[1](382+62*t,-1.135+a*eased(t*5),.13) for t in steps(32 if a==0 else 33)],.62,7,1)
end()
begin('Belt • saddle leather')
def waist(a,z,k=0):
    return V(((76.6+k+1.1*(452-z)/12)*sin(a),1-(50.6+k)*cos(a),z))
grid([[waist(a,440+t*17) for a in circle(102)] for t in steps(7)],belt,True,True)
for z in [440.6,456.2]:
    tube(belt,[waist(a,z,.2) for a in circle(102)+[tau]],1.16,7,1)
    tube(line,[waist(a,448+(z-448)*.69,.09) for a in circle(98)+[tau]],.32,5,1)
for a in (.57,-.57,1.38,-1.38,2.28,-2.28,pi):
    grid([[waist(a+(t-.5)*.082,436+24*u,1.22+.43*sin(pi*u)-5.6*(1-eased(min(u,1-u)*6))) for t in steps(6)] for u in steps(10)],wool,False)
    for q in (-.041,.041):
        tube(join,[waist(a+q,436+24*u,1.22+.43*sin(pi*u)-5.6*(1-eased(min(u,1-u)*6))) for u in steps(10)],.61,6,1)
end()
begin('Belt • frame and tongue')
tube(nickel,[(x,-52.33,z+448) for x,z in [(-10,7),(0,7),(10,7),(10.5,5),(10.5,-5),(10,-7),(0,-7),(-10,-7),(-10.5,-5),(-10.5,5),(-10,7)]],1.22,9,3)
tube(nickel,[(-11,-53,448),(-5,-53.44,448),(3,-52.6,448)],.88)
grid([[waist(.23+(u-.5)*.086,441+15*t,1.95) for u in steps(8)] for t in steps(6)],belt,False)
for a in (-.25,-.391):sphere(join,waist(a,448,.58),(1.31,.56,1.12),n=12,h=7)
end()

group('07   /   Oxfords')
for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    xf=pose((-116 if s<0 else 54,2,0),('Z',-.28 if s<0 else .54))
    # y along shoe from rounded toe to heel, width and top line last.
    last=[(-86,2,17),(-84,12,22),(-80,19.5,25.6),(-69,24.1,27.8),(-53,26,30),(-42,26.25,33.4),(-31,24.5,39),(-22,23,46),(-12,22.5,54),(4,22.5,57),(18,22,51),(27,19,46),(33,14.1,41),(36,7,37),(37,2,30)]
    def soleZ(y):
        return .044+4.1*eased((-y-61)/28)+7.34*eased((y+32)/34)
    def shoePoint(y,a,k=0):
        _,w,h=pick(last,y)
        r=.5+.5*spow(sin(a),.65)
        base=3.38+soleZ(y)
        return V((spow(cos(a),.66)*(w*(1-.11*r)+k)+s*1.7*gauss((y+52)/23),y,base+r*(h-base)+sin(a)*k))
    begin(tag+' • stacked heel and welt')
    def soleWall(y,t,w0,h0):
        return V((spow(cos(t),.34)*w0+s*1.7*gauss((y+52)/23),y,soleZ(y)+h0*(.5+.5*spow(sin(t),.34))))
    samples=[p[0] for p in curve(last,6)]
    grid([[soleWall(y,a,pick(last,y)[1]+1.59,9.6) for a in circle(28)] for y in samples],sole,True,True,True)
    for j in (-1,1):
        tube(edge,[(j*(pick(last,y)[1]+1.58)+s*1.7*gauss((y+52)/23),y,soleZ(y)+7.52) for y in samples],1.13,7,1)
    def heel(z,x,y,w,d,a,t):
        return (x+w*spow(sin(a),.58),y-d*spow(cos(a),.56),z)
    lathe(sole,[(.044,0,14,20,20),(.87,0,14,22,21),(7.5,0,14,22.34,21),(11,0,14,21.8,21.9)],42,3,heel)
    tube(edge,[heel(6.1,0,14,22.27,21,a,0) for a in circle(52)+[tau]],.61,6,1)
    for y in [-85.5,36]:
        tube(edge,[(j*4.45,y,soleZ(y)+7.82) for j in (-1,0,1)],.94,7,1)
    end()
    begin(tag+' • cap toe')
    grid([[shoePoint(y,a) for a in circle(44)] for y in samples],shoe,True,True,True)
    def tip(u,v,k):
        a=u*pi
        y=-86+v*(30+4.6*sin(a))
        return shoePoint(y,a,k)
    grid([[tip(u,v,.42) for u in steps(44)] for v in steps(23)],panel,False,reverse=True)
    tube(lace,[tip(u,1,.43) for u in steps(48)],.81,7,1)
    tube(edge,[tip(u,.947,.46) for u in steps(48)],.32,6,1)
    for i in (-1,1):
        def quarter(t,u):
            return shoePoint(-43+21*t*t+51*u,pi*.5+i*(.23+1.34*t),.78)
        grid([[quarter(t,u) for t in steps(22)] for u in steps(22)],panel,False,reverse=i>0)
        tube(lace,[quarter(t,0) for t in steps(20)],.68,6,1)
        tube(edge,[quarter(t,.049) for t in steps(20)],.45,6,1)
        tube(lace,[quarter(0,t) for t in steps(18)],.74,6,1)
    for j in range(4):
        a0=-40.2+j*5.27
        for i in (-1,1):
            p=shoePoint(a0,pi*.5+i*.316,1.24)
            sphere(lace,p,(1.86,1.46,.87),n=12,h=6)
        tube(lace,[shoePoint(a0+sin(t*pi)*.58,pi*.5+.331*(2*t-1),2) for t in steps(10)],1.09,8,1)
    lathe(lace,[(25,0,0,16,18),(44,0,0,17,21),(65,0,0,18,21)],28,3)
    end()
xf=I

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
    b.ops.export_scene.gltf(filepath=str(D/'Yao.glb'),export_format='GLB',export_yup=True,export_texcoords=True,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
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
    aim(o,(0,0,1.06))
lamp('Key',(2.4,-3.3,4.4),361,2.48,(1,.84,.72))
lamp('Fill',(-2,-3,1.55),74,2.62,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),541,1.52,(1,.54,.26))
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
        sc.render.filepath='//Yao_Studio.png'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Yao.blend'))
        sc.render.filepath=str(D/(name+'.png'))
    if MODE!='geometry':b.ops.render.render(write_still=True)
if final:
    view('Yao_Studio',-10,.49,(0,-14,408),909,1000,1580,True)
    view('Yao_Detail',-10,.48,(-9,-20,649),384,1170,1200)
    # Only the plate below uses linked duplicates. Neither delivery contains them.
    items=[o for o in sc.objects if o.type=='MESH' and o.name!='Seamless']
    for p in studio.objects:
        if p.type=='LIGHT':
            p.location.x*=1.33; p.data.size*=1.26; p.data.energy*=1.32
    for index,(ang,x) in enumerate([(-pi/2,0),(pi,385),(0,-385)]):
        turn=rot('Z',ang)
        pts=[turn@V(pt) for o in items for pt in o.bound_box]
        mid=(min(p.x for p in pts)+max(p.x for p in pts))*.5
        for o in items:
            item=o if index==2 else o.copy()
            if index!=2:studio.objects.link(item)
            item.matrix_world=Matrix.Translation((x*U-mid,0,0))@turn.to_4x4()
    sc.cycles.samples=5
    view('Yao_Views',0,.35,(0,-25,406),1172,1740,1320)
elif MODE=='detail':
    view('smile',-10,.48,(-25,-7,743),157,572,583)
    view('jaw2',74,.44,(-25,-7,743),157,443,472)
    view('hair2',-157,.54,(-25,1,743),159,368,390)
elif MODE=='cloth':
    view('pleats',-10,.49,(-5,-12,588),366,648,631)
    view('yoke',155,.46,(-10,0,580),374,480,412)
    view('stand',-66,.36,(-14,0,630),286,491,431)
elif MODE=='hand':
    view('rest',-10,.45,(-16,-40,529),192,552,431)
    view('sag',18,.43,(120,-20,343),139,335,468)
    view('collar',-10,.4,(-9,0,666),176,504,393)
    view('fit',-10,.4,(-8,0,560),542,485,702)
elif MODE=='contact':
    view('rest2',-10,.45,(-16,-40,529),192,552,431)
    view('side2',67,.45,(0,-39,515),160,474,344)
    view('sag2',-18,.43,(133,-27,343),139,335,468)
elif MODE=='suit':
    view('hero',-10,.49,(0,-15,406),881,528,915)
    view('tailor',0,.35,(-13,0,302),377,462,567)
    view('oxford',14,.61,(-28,-29,60),351,654,263)
    view('side',90,.45,(-8,0,405),913,385,853)
    view('rear',180,.35,(-8,0,405),889,483,819)
elif MODE=='hem':
    view('frontHem',-10,.41,(-3,0,428),266,504,425)
    view('backHem',167,.44,(0,0,422),250,465,378)
    view('soles',-10,.53,(-37,-15,74),356,617,287)
    view('whole',-10,.49,(-1,-8,408),887,485,863)
elif MODE=='drape':
    view('curls',-10,.32,(135,-12,346),141,335,448)
    view('left',90,.38,(121,-23,342),160,334,431)
    view('shins',180,.34,(-38,0,74),329,594,270)
    view('seams',90,.35,(0,0,214),475,273,610)
