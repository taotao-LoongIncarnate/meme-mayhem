"""Arató • Porcelain · static collectible. Blender 4.5 LTS, background process only.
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
        mask=sum(allowed[-4:-2] if len(allowed)>=4 else allowed[-2:])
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
U=.00215
sc.render.use_stamp=False
for key in dir(sc.render):
    if key.startswith('use_stamp_') and isinstance(getattr(sc.render,key),bool):setattr(sc.render,key,False)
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
skin=paint('Peach','db956c',.51,0,.13)
warm=paint('Temple','c68061',.56)
crease=paint('Soft contour','a55e45',.61)
deep=paint('Deep crease','421f15',.62)
lip=paint('Upper lip','a3523d',.52)
rose=paint('Lower lip','bd6a51',.44)
nail=paint('Nail','e0a27e',.49)
hair=paint('Brow arch','f0e7d7',.65)
low=paint('Brow root','b69f89',.57)
browmat=paint('Brow','d1c0ae',.51)
ink=paint('Lash line','2b1914',.56)
sclera=paint('Sclera','e6d7cc',.39)
iris=paint('Grey hazel','536161',.31)
limbal=paint('Limbal','35363b',.37)
pupil=paint('Pupil','150f11',.25)
glint=paint('Reflection','ffffff',.12)
glint.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,1,1,1)
glint.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.9
silver=paint('Silver','d6c9bd',.66)
white=paint('White strands','f2eadc',.57)
beard=paint('Shadow beneath beard','c2a895',.72)
mouth=paint('Smile line','511f1c',.64)
enamel=paint('Porcelain teeth','ffefd9',.36)
molar=paint('Enamel shadow','f1d9bc',.41)
check=paint('Chambray gingham','9aa5bf',.74)
navy=paint('Seam','626982',.68)
sky=paint('Thread','c4c5d5',.6)
button=paint('Mother of pearl','e1d9ce',.34,.04)
wool=paint('Twilled navy','28283c',.81,0,.33)
join=paint('Welt','191b29',.74,0,.14)
line=paint('Trouser topstitch','3f3f54',.76)
belt=paint('Bridle leather','583321',.51,0,.12)
nickel=paint('Buckle','d4b497',.27,.84)
shoe=paint('Chestnut leather','78442a',.33,0,.1)
panel=paint('Burnished toe','864c31',.32,0,.12)
lace=paint('Cotton lace','43291d',.56)
sole=paint('Sole','221919',.51)
edge=paint('Stacked heel','4c2f26',.47)
pink=paint('Rose porcelain','efa3b8',.22)
glaze=paint('Rim glaze','ffcad6',.21)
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

group('01   /   Before the smile')
head=pose((-13,-19,734),('Z',-.114),('Y',-.084),('X',-.046))
xf=head
profileH=[(-64,3,-22,5),(-63,11,-21,17),(-60,20,-17,27),(-55,28,-11,36),(-48,34,-7,41),(-39,39,-4,46),(-25,44,-1,50),(-11,47,0,51),(3,47.5,1,50),(14,47.7,1,51),(26,47.6,2,51),(38,45,3,48.2),(48,40,4,43),(56,32,4,35),(62,22.1,5,24),(65,13,5,14),(66.3,6,5,6),(66.64,1.4,5,1.7)]
def furrow(x,h):
    return h+.0021*x*x+1.23*gauss((x-13)/11)+.48*sin(x*.29)
def relief(x,z):
    ax=abs(x)
    def f(c,h,w,d):return gauss((ax-c)/w)*gauss((z-h)/d)
    return (11.14*f(29,-10,12,10)-2.88*f(34,-24,7,11)-6.4*f(19,4,14,8.1)
            +7.37*f(14,12.9-.13*ax,19,6.41)
            +5.41*f(19,-2.2,11,4.2)-1.83*f(18,-6.5+.018*(ax-16)**2,10,1.58)
            +8.61*f(0,-1,7.16,21)+12.61*f(0,-11.5,9.44,7.33)+7.7*f(10.5,-12.3,4.58,4.4)
            +4.11*f(0,-22,15,6)+1.31*f(3,-19,2.1,4)-1.81*f(0,-39,12,3.7)
            +4.7*f(0,-49,14,7.3)-3.63*f(21,-26,4.7,4)
            -2.38*f(16.9-.63*(z+13),-17,1.91,8.2)
            -1.81*f(26+.19*(z+30),-31,1.91,11.21)
            -2.87*f(3.33+.24*(z-18),17,1.47,9.9)
            +.83*f(1.6,19,2.49,6.4)
            -1.32*sum(f(0,furrow(x,h),27,.98) for h in (24.6,31.9,38.9))
            -1.1*sum(f(34,-3-3*j+.14*(ax-30)*(1-j),8,.95) for j in range(3)))
# Interpolate the cranium in height rather than by control-point index.
from functools import lru_cache
@lru_cache(maxsize=2048)
def cranial(z):
    i=next((n for n in range(len(profileH)-1) if z<=profileH[n+1][0]),len(profileH)-2)
    a,l,h,d=profileH[max(i-1,0)],profileH[i],profileH[i+1],profileH[min(i+2,len(profileH)-1)]
    r=h[0]-l[0];t=clamp((z-l[0])/r)
    return tuple((1-eased(t))*l[k]+eased(t)*h[k]+r*t*(1-t)*((1-t)*(h[k]-a[k])/(h[0]-a[0])-t*(d[k]-l[k])/(d[0]-l[0])) for k in range(4))
def fy(x,z):
    _,w,cy,d=cranial(z);c=max(0,1-(x/w)**2)**.47
    return cy-d*c-relief(x,z)*c*c
def facepoint(a,z,r=0):
    _,w,cy,d=cranial(z)
    x=w*sin(a)
    y=fy(x,z) if cos(a)>0 else cy-d*cos(a)
    return V((x+r*sin(a),y-r*cos(a),z+(21.8*eased((y+42)/81))*eased((-z-38)/26)))

begin('Face • cheeks and chin')
porcelain=rampmat('Ochre and umber','d38962')
tones=[]
def complexion(a,z):
    p=facepoint(a,z)
    x=p.x; v=abs(x)
    blush=(.58*gauss((v-30)/11)*gauss((z+8)/9)+.32*gauss(x/11)*gauss((z+9)/6))*max(0,cos(a))
    shadow=gauss((v-19)/13)*gauss((z-3)/9)*max(0,cos(a))
    rgb=V(color('d18c62')).lerp(V(color('d66c5b')),blush).lerp(V(color('754642')),.78*shadow)
    shadow_beard=clamp(((-z-18)+v*.12)/23)*eased((20-p.y)/38)
    rgb=rgb.lerp(V(color('704938')),.18*shadow_beard)
    if cos(a)>0:
        amber=gauss((v-18.9)/15)*gauss((z+2.4)/7.6)
        fold=gauss((v-24-.35*(z+25))/3.57)*gauss((z+24)/9)
        rgb=rgb.lerp(V(color('793e2f')),.21*amber+.32*fold)
        rgb=rgb.lerp(V(color('c3a993')),eased((-z-29+v*.24)/14)*.57)
    # Recess only the vermilion aperture, keeping both cheeks high.
    r=((x/21.9)**2+((z-(-30.1+4.39*(x/21.9)**2))/3.68)**2)**.5
    p.y+=6.62*eased((1.21-r)*4.1)*max(0,cos(a))**.42
    tones.extend((*rgb,1))
    return p
grid([[complexion(a,-64+130.64*t) for a in circle(212)] for t in steps(176)],porcelain,True,True)
porcelain.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.48
ramp(end(),tones)
def trace(m,p,offset=.43,n=8,flat=.68,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(p,s)],s=1,n=n,axis=Y,flat=flat)
begin('Ears • raised helix')
for s in [-1,1]:
    sphere(skin,(s*46,0,-10),(8,6,16.2),rot('Y',s*.32),22,15)
    sphere(warm,(s*48,-5,-9),(5.8,1.97,10.4),rot('Y',s*.34))
    sphere(crease,(s*48.1,-6.8,-9.4),(3.49,1.12,5.45))
    tube(skin,[(s*(x+7),y,z,r) for x,y,z,r in [(36,-6,-4,1),(39,-6,2,1.87),(45,-5,3,2.1),(48,-4,-3,2.1),(47,-4,-12,1.88),(43,-4,-19,2.24),(38,-4,-20,1.65)]],n=10)
    tube(skin,[(s*(x+9),y,z,r) for x,y,z,r in [(39,-7,-15,2.1),(42,-8,-11,1.5),(41,-8,-6,1.2),(44,-8,-3,.2)]])
    sphere(skin,(s*46,-8.4,-11.5),(2.15,2.1,2.5))
end()



begin('Nose • nostrils and glabella')
for s in (-1,1):
    trace(deep,[(s*4,-15.67,.08),(s*6.3,-15.39,.88),(s*9.7,-15.24,1.07),(s*11.9,-15.8,.04)],.55)
    trace(crease,[(s*13.8,-10.2,.05),(s*14.9,-13,.42),(s*13.31,-15.7,.29),(s*10.1,-16.3,.04)],.27)
    for j in range(1):
        trace(crease if j==0 else warm,[(s*(15.4+1.5*j),-9.5,.05),(s*(18.21+2.3*j),-12,.41),(s*(22.7+2*j),-19.1,.39),(s*(25.91+2*j),-25.3,.29),(s*(24.5+j),-34,.05)],.33)
    trace(warm,[(s*26,-19,.03),(s*26,-27,.24),(s*24,-32,.17),(s*21,-35,.05)],.16)
    trace(warm,[(s*3.5,16,.04),(s*4.6,22,.19),(s*7,26,.03)],.37)
end()

begin('Forehead • concentric folds')
for h in (24.6,31.9,38.9):
    trace(warm,[(-29+57*t,furrow(-29+57*t,h),.021+.143*sin(t*pi)**.7*(.44+t*.86)) for t in steps(38)],.23,6,.53,1)
for s in (-1,1):
    trace(crease,[(s*2.6,10,.04),(s*3.6,17,.23),(s*4.8,22,.24),(s*6.6,26,.035)],.28)
end()

begin('Eyes • tired lids')
def eye(s,t,v):
    x=s*(8.22+22.8*t)
    w=.021+sin(pi*t)**.731
    z=4.85-2.44*t+.16*s+w*((2.98+.12*s)*v if v>0 else 2.21*v)
    y=fy(x,z)-.68-w*(4.41-2.39*v*v)
    return V((x,y,z))
for s in (-1,1):
    patch(sclera,lambda i,j:eye(s,i if s>0 else 1-i,2*j-1),44,16)
    for e in (-1,1):
        def lid(i,v):
            t=i if s*e>0 else 1-i
            p=eye(s,t,e);w=sin(pi*t)**.73+.021
            z=p.z+e*v*w*(5.09 if e>0 else 4.43)
            return (p.x,fy(p.x,z)-(.68+w*2.02)*(1-v)-1.36*sin(pi*v)*w-.14,z)
        patch(skin,lid,38,8)
        tube(ink if e>0 else crease,[(*eye(s,t,e),.027+(.69 if e>0 else .41)*sin(pi*t)**.57) for t in steps(42)],n=8,s=1)
    trace(crease,[(s*8,7.9,.04),(s*16,11.46,.39),(s*24,10.19,.48),(s*31,5.7,.05)],.34)
    trace(crease,[(s*9,1.3,.05),(s*15,-3.28,.3),(s*23,-3.69,.33),(s*28,-1.2,.33),(s*31,2.1,.04)],.26)
    trace(crease,[(s*11,-3,.06),(s*18,-6.63,.33),(s*26,-5.24,.37),(s*32,-1.61,.069)],.29)
    trace(warm,[(s*13,-6.33,.05),(s*20,-8.23,.21),(s*30,-6.24,.21),(s*34,-3.9,.04)],.23)
    for j in range(5):
        trace(crease if j%2==0 else warm,[(s*29.5,3-j*.35,.045),(s*34,4.1-1.93*j,.28),(s*(40-j*.37),7.91-j*3.41,.18),(s*(43-j*.37),10.6-j*4.1,.027)],.31,6)
end()
begin('Eyes • clipped irises and highlights')
for s in (-1,1):
    # Intersect concentric pigment layers with the two independent lid contours.
    cx=19.51-.94*s;cz=eye(s,(cx-8.22)/22.8,0).z+.36
    def gaze(x,z,k=0):
        t=(x-8.22)/22.8
        bottom=eye(s,t,-1).z; middle=eye(s,t,0).z;top=eye(s,t,1).z
        v=(z-middle)/((top-middle) if z>middle else (middle-bottom))
        p=eye(s,t,v)
        return V((p.x,p.y-k,z))
    for mat,r,k in [(limbal,4.29,.125),(iris,3.67,.169),(pupil,2.53,.22)]:
        def pigment(i,j):
            x=cx+(.998*r*(2*i-1))*s
            t=(x-8.22)/22.8
            d=sqrt(r*r-(x-cx)**2)
            lo=max(cz-d,eye(s,t,-1).z+.028)
            hi=min(cz+d,eye(s,t,1).z-.028)
            return gaze(x,lo+j*(hi-lo),k)
        patch(mat,pigment,39,14)
    for j in range(27):
        a=j*tau/27
        if abs(sin(a))>.42:continue
        tube(limbal,[(*gaze(cx+r*cos(a),cz+r*sin(a),.19),.067) for r in (2.71,3.37,3.92)],n=5,s=1)
    sphere(glint,gaze(cx+s*1.35,cz+.69,.41),(.48,.28,.52),n=15,h=9)
    sphere(glint,gaze(cx-s*1.02,cz-1.22,.35),.29,n=8,h=6)
end()

begin('Brows • lifted inner ends')
for s in (-1,1):
    def brow(t):
        x,z,r=blend([(6.9,16.89,.22),(10,13.43,1.61),(16,12.28,1.66),(23,11.6,1.49),(29,10.1,1.11),(35,5.64,.07)],5*t)
        return s*x,z+s*.46,r
    trace(browmat,[brow(t) for t in steps(36)],.97,10,.61,1)
    for j in range(51):
        x,z,r=brow((j+.71)/52)
        v=sin(j*4.73)*.79
        trace(rng.choice([silver,white,low,hair]),[(x-s*.71,z-r*(.83-.26*v),.045),(x+s*.88,z+r*(.21+v),.28),(x+s*(2.23+1.42*v),z+r*(.94+v)-.77,.04)],.99+.56*r+.34*sin(1.21*j),6,.52,3)
end()
begin('Smile • stretched lips')
def smile(t,v):
    x=t*21.92; w=.063+max(0,1-t*t)**.55
    z=-30.1+4.39*t*t+.53*t+.17*sin(5*t)+v*w*(2.79 if v>0 else 2.64)
    return V((x,fy(x,z)+w*(4.01*(1-v*v)-1.32)-.32,z))
patch(mouth,lambda i,j:smile(i*2-1,j*2-1),68,21)
for sign,mat in [(1,lip),(-1,rose)]:
    def verm(t,v):
        p=smile(t,sign)
        w=.06+max(0,1-t*t)**.66
        z=p.z+sign*v*w*((2.21+.52*gauss((abs(t)-.31)/.24)) if sign>0 else 2.95)
        return (p.x,fy(p.x,z)-w*(1.63*(1-v)+1.86*sin(pi*v))-.31,z)
    patch(mat,lambda i,j:verm(2*i-1,j if sign>0 else 1-j),61,11)
for s in (-1,1):
    trace(deep,[(s*20.63,-23.3+.4*s,.04),(s*21.67,-26.3+.41*s,.63),(s*21.4,-29.38+.41*s,.07)],.49)
end()
begin('Smile • upper teeth')
for s in [-1,1]:
    for i,(x0,x1) in enumerate(zip([0,4.91,9.56,13.33,16.42],[4.91,9.56,13.33,16.42,18.99])):
        def tooth(a,j):
            h=spow(sin(j),.38)
            x=s*(x0+x1)*.5+abs(x1-x0)*.49*spow(sin(a)*cos(j),.37)
            t=x/21.92
            top=smile(t,1)
            w=max(0,1-t*t)**.6
            z=top.z-(2.46+2.59*h-.13*i)*w
            y=fy(x,z)+.46+.69*(1-w)-1.24*spow(cos(a)*cos(j),.42)+.14*i
            return (x,y,z)
        grid([[tooth(a,j) for a in circle(16)] for j in [(v-.5)*(pi-.033) for v in steps(9)]],enamel if i<2 else molar,True,True,True)
end()
group('02   /   Silver hair')
def beardpoint(a,t,extra=0):
    u=abs(a)
    upper=pick([(0,-40.2),(.29,-42),(.57,-33.1),(.78,-28),(.99,-23),(1.18,-14),(1.28,1),(1.55,-19)],u)[1]
    lower=-63.22+u**3*5.24
    z=lower+t*(upper-lower)
    off=(2.09+2.44*gauss(a/.75))*(1-.88*t*t)+extra+.32*sin(27*a+t*4)*sin(pi*t)
    return facepoint(a,z,off)-Z*(3.77*max(0,1-t)**1.54)
begin('Beard • salt and pearl')
grid([[beardpoint(1.51*(2*i-1),t) for i in steps(122)] for t in steps(33)],beard,False)
grid([[beardpoint(1.51*(2*i-1),0).lerp(V((i*9-4.5,-25,-54)),t) for i in steps(122)] for t in steps(4)],beard,False,reverse=True)
for side in (-1,1):
    grid([[beardpoint(side*1.51,t).lerp(V((17*side,0,-31)),u*.96) for u in steps(4)] for t in steps(27)],beard,False,reverse=side<0)
for j in range(415):
    a=R(-1.47,1.47);v=R(.085,.78)
    q=R(-.115,.086)
    w=R(.31,.74)
    tube(rng.choice([silver,hair,white,silver,beard]),[(*beardpoint(a+q*t+.023*sin(t*6),v-.11+(1.18-v)*t,.32+.44*sin(pi*t)),.039+w*sin(t*pi)**.71) for t in steps(8)],s=1,n=5)
end()
begin('Moustache • feathered corners')
for s in (-1,1):
    def st(t):
        x,z,r=blend([(.05,-22.05,2.32),(5,-22.31,3.11),(11.3,-21.82,3.05),(17,-21.49,2.8),(21,-22.13,2.35),(23.3,-26.24,1.84),(23.1,-31.61,.22)],6*t)
        return x*s,z+.35*s,r
    trace(beard,[st(t) for t in steps(36)],1.29,13,.55,1)
    for i in range(85):
        x,z,r=st((i+.47)/86)
        t=eased(i/19)
        twist=sin(4.32*i)
        length=2.64+twist*.96
        depth=1.52+r*.46+.56*sin(i*2.46)
        locks=[]
        for u in steps(7):
            xx=x+s*length*(u-.29)*t+.21*sin(u*4)+s*.49*sin(pi*u)*twist
            zz=z+r*(1.27-2.09*u)+twist*.46-u*(.56+.71*twist)
            locks.append((xx,fy(xx,zz)-depth-.74*sin(u*pi),zz,.037+(.39+twist*.16)*sin(pi*u)**.44))
        tube(rng.choice([white,silver,hair,beard,silver]),locks,s=1,n=5)
    for i in range(89):
        a=s*(.55+.49*i/89)
        lift=sin(i*1.407)
        tube(rng.choice([white,beard,hair,silver]),[(*beardpoint(a+s*(.068*t+.02*sin(4*t)),1.07+.095*lift-.28*t,.64+sin(t*pi)*.21),.024+.3*sin(pi*t)**.5) for t in steps(6)],n=5,s=1)
end()
def fringe(s,u,t,r=0):
    a=s*(1.214+1.9276*u+.042*sin(t*5.22)*gauss(u/.37)+.053*sin(t*7+3*u)*sin(pi*u))
    upper=pick([(0,32),(.103,47),(.24,51),(.43,43),(.72,28),(1,20)],u)[1]
    lower=pick([(0,-4),(.099,6),(.187,8),(.32,-11),(.47,-32),(.81,-37),(1,-36)],u)[1]
    z=upper+(lower-upper)*t
    wave=sin(31*u+3*t)+.71*sin(48*u-4*t)
    return facepoint(a,z,r+.42+sin(pi*t)**.56*(2.49+.61*wave))
begin('Hair • temple and nape')
for s in (-1,1):
    grid([[fringe(s,u,t) for u in steps(65)] for t in steps(35)],silver,False,reverse=s>0)
    grid([[fringe(s,0,t).lerp(facepoint(s*1.177,fringe(s,0,t).z,-.82),v) for v in steps(6)] for t in steps(36)],browmat,False,reverse=s<0)
    for j in range(17):
        k=j/17
        def temple(t):
            v=fringe(s,k*.052,t)
            return facepoint(s*(1.153+.162*k+.031*sin(6*t+.57*k)+.024*cos(t*7.47+7*k)),v.z+3.26*k+1.89*cos(19*k),.77+2.91*k*sin(pi*t))
        tube(rng.choice([silver,hair,browmat,white]),[(*temple(t),.06+R(.41,.69)*sin(pi*t)**.59) for t in steps(20)],s=1,n=6)
    for i in range(82):
        u=(i+.34)/82
        amp=R(.56,1.39)
        drift=R(.016,.054)
        phase=R(0,pi*2)
        def strand(t,off):
            v=clamp(u+drift*sin(t*5.7+phase)*sin(pi*t)*.52)
            return fringe(s,v,t,off+amp*(.25+sin(t*pi)*1.59))+Z*(2.4*cos(t*pi)*(1+.67*sin(47*u)))
        tube(rng.choice([silver,hair,white,silver]),[(*strand(t,0),.067+1.09*amp*sin(pi*t)**.62) for t in steps(18)],s=1,n=6)
        tube(rng.choice([hair,white]),[(*strand(t,amp*.91),.037+.29*sin(pi*t)**.42) for t in steps(18)],s=1,n=5)
end()
begin('Hair • fine crown wisps')
for j in range(39):
    q=R(-.83,.54);w=R(-.49,2.23)
    pts=[]
    for t in steps(22):
        a=(t-.5)*2.81
        pts.append((44.1*sin(a),4-45*sin(q)*cos(a)+3.4*cos(5*t+.1*j),25+(41.5+w)*cos(a)*cos(q)+.78*sin(t*9+j*.74),.043+R(.12,.32)*sin(t*pi)**.58))
    tube(rng.choice([white,hair,silver]),pts,s=1,n=5)
end()
xf=I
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

# Woven gingham tile laid on developed panels. Pixels are packed in the blend
# and embedded in the exported binary. One textile repeat spans 7.9 model units.
import numpy as np
S=256
q=(np.arange(S)+.5)/S
warp=.36+.43*(q<.5)+.15*(q<.175)+.14*((q>.66)&(q<.72))-.24*((q>.26)&(q<.325))
weave=.5*(warp[:,None]+warp[None,:])+.035*np.outer(np.sin(q*tau*28),np.cos(q*tau*28))
tile=np.ones((S,S,4),dtype=np.float32)
for k,(l,h) in enumerate(zip((.827,.838,.891),(.159,.215,.408))):tile[:,:,k]=((weave-.35)*1.34)*(h-l)+l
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
lathe(skin,[(600,-3,-9,38,39),(627,-6,-6,40,37),(650,-7,-8,36,34),(670,-8,-7,33,35),(690,-9,-6,34,36),(704,-12,-6,35,37),(720,-13,-8,31,34)],72,6,nape)
end()
body=[(451,0,0,83,62),(458,0,0,88,65),(464,-1,-4,94,71),(470,-1,-8,95,76),(484,-1,-11,95,81),(511,-2,-13,95,82),(545,-2,-9,93,76),(572,-2,-4,90,67),(602,-2,1,92,63),(628,-3,3,91,59),(645,-4,3,84,52),(655,-5,4,73,47),(664,-6,4,58,45),(672,-7,3,47,42),(678,-8,2,38,39)]
def form(z,a):
    _,x,y,w,d=pick(body,z)
    f=max(0,cos(a)); rear=max(0,-cos(a))
    folds=(2.8*sin(a*14.1-z*.091)+1.7*cos(a*27-z*.19))*gauss((z-470)/19)
    folds+=(1.8*sin(z*.12+sin(a)*9)+.98*sin(z*.227+sin(a)*6.5))*(gauss((z-495)/24)+.67*gauss((z-550)/33))
    folds+=(2.14*sin(12*a-z*.047)+1.12*sin(18*a+z*.028))*(.5+.51*sin(a)**2)*gauss((z-573)/60)
    folds+=1.3*cos(z*.18+a*11)*abs(sin(a))**3*gauss((z-600)/35)+1.42*sin(17*a-z*.07)*gauss((z-644)/28)
    dx=abs(atan2(sin(a),cos(a)))
    open_v=42.1*max(0,1-dx/.91)**1.13*eased((z-590)/88)
    lean=-4.3*sin(a)*eased((z-557)/96)
    tucked=eased((z-451)/13)
    w=81.8+(w-81.8)*tucked;d=60.1+(d-60.1)*tucked;folds*=.14+.86*tucked
    return V((x+(w+folds)*sin(a),y-(d+folds+13.7*gauss(dx/.74)*eased((z-622)/56))*cos(a),z+lean-open_v+.58*sin(a*7.1+.07*z)))
def project_xz(x,z,offset=0):
    h=z; a=math.asin(max(-.88,min(.88,(x+2)/81)))
    for j in range(7):
        p=form(h,a)
        a+=(x-p.x)/max(34,pick(body,h)[3]*cos(a));h+=z-p.z
    return V((x,p.y-offset,z))
begin('Shirt • eased waist and chest')
n=136
grid([[form(451+t*227,a) for a in circle(n)] for t in steps(88)],check,uv=[[(i*71,t*29.62) for i in steps(n)] for t in steps(88)])
end()
begin('Shirt • centre front')
def strip(t,i):
    z=456+t*222
    a=(i-.5)*12.2/pick(body,z)[3]*(1-.96*eased((z-610)/68))
    return form(z,a)+V((0,-.78,0))
grid([[strip(t,i) for i in steps(8)] for t in steps(70)],check,False,uv=[[(i*1.67-.835,t*28.97+.65) for i in steps(8)] for t in steps(70)])
for i in (0,1):
    tube(navy,[strip(t,i) for t in steps(72)],.45,6,1)
    tube(sky,[strip(t,.08+i*.84) for t in steps(72)],.22,5,1)
def stud(c,n,r):
    n=V(n).normalized()
    R=Z.rotation_difference(n).to_matrix()
    sphere(button,c,(r,r,.41*r),R,14,8)
    for i in (-1,1):sphere(navy,c+R@V((r*i*.27,0,r*.38)),r*.107,n=6,h=4)
    tube(sky,[c+R@V((r*i*.28,0,r*.41)) for i in (-1,1)],.16,5,1)
for z in (465,506,547,588,629):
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
        return form(678,a).lerp(V((-8+s*15*i,-34+3*i,641+23.91*i-1.86*s*i)),t)
    grid([[facing(t,i) for i in steps(16)] for t in steps(8)],check,False,reverse=s<0,uv=[[(i*3,t*1.55) for i in steps(16)] for t in steps(8)])
    tube(navy,[form(678,s*.4*i) for i in steps(25)],.52,6,1)
def stand(t,i):
    a= .4+(tau-.8)*i
    p=form(678,a)
    q=V((-8+39*sin(a),1-40*cos(a),686-2.74*sin(a)-21.1*max(0,cos(a))**2))
    return p.lerp(q,t)+V((sin(a),-cos(a),0))*.51
grid([[stand(t,i) for i in steps(98)] for t in steps(11)],check,False,uv=[[(i*27,t*2.63) for i in steps(98)] for t in steps(11)])
tube(sky,[stand(1,i) for i in steps(98)],.63,7,1)
end()
begin('Collar • turn-down points')
for s in (-1,1):
    def leaf(u,t):
        a=s*(.4+u*(pi-.4))
        p=stand(1,(a+(tau if s<0 else 0)-.4)/(tau-.8))
        q=form(670+5*min(1,u*3),a)+V((3*sin(a),-3*cos(a),0))
        front=gauss(u/.229)
        q=q.lerp(V((-6+s*39,-58.7,636-3*s)),front)
        radial=V((sin(a),-cos(a),0))
        return p.lerp(q,t)+radial*(1.2+2.4*sin(pi*t)+t+5.66*front*t*sin(pi*t))
    grid([[leaf(u,t) for u in steps(60)] for t in steps(12)],check,False,reverse=s>0,uv=[[(s*u*14.8,t*(2.3+2.65*gauss(u/.29))) for u in steps(60)] for t in steps(12)])
    for m,w,ratio in [(navy,.72,1),(sky,.28,.936)]:
        tube(m,[leaf(u,ratio) for u in steps(68)],w,7,1)
        tube(m,[leaf((1-ratio)*.26,t) for t in steps(12)],w,7,1)
end()

proximity(byprefix('Face','Beard'),byprefix('Collar • turn'))

group('04   /   Sleeves')
ends={}
def sleeve(s,keys):
    tag=('Right' if s<0 else 'Left')
    begin(tag+' • continuous sleeve')
    path=curve(keys,6)
    track=[]
    v=-Y; length=0
    for i,(*xyz,w,d) in enumerate(path):
        p=V(xyz);axis=section_axis(path,i)
        if s<0 and i<30:
            span=9
            smooth=(V(path[min(i+span,len(path)-1)][:3])-V(path[max(0,i-span)][:3])).normalized()
            axis=axis.lerp(smooth,1-eased((i-18)/12)).normalized()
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
    grid([[fabric(i,a) for a in angles] for i in range(len(path))],check,True,False,uv=[[(u*23,L/7.79) for u in steps(72)] for *_,L in track])
    tube(navy,[fabric(i,s*.83*pi) for i in range(len(path))],.35,6,2)
    tube(sky,[fabric(i,s*.81*pi) for i in range(len(path))],.21,5,2)
    end()
    begin(tag+' • french cuff')
    p,v,w0,w,d,L=track[-1]
    ends[s]=p+axis*26
    def cuff(a,t,diff=0):
        return p+axis*(t*29-1.5)+((w+1.66-.9*t+diff)*v*cos(a)+(d+1.53+.1*t+diff)*w0*sin(a))
    grid([[cuff(a,t) for a in angles] for t in steps(12)],check,True,False,uv=[[(u*15,t*3.64) for u in steps(72)] for t in steps(12)])
    for t in (0,1):
        tube(navy,[cuff(a,t) for a in angles+[tau]],.68,7,1)
        tube(sky,[cuff(a,.071+t*.858,.17) for a in angles+[tau]],.31,6,1)
        grid([[cuff(a,t,-5*u) for a in angles] for u in steps(3)],navy,True,reverse=t==0)
    a=-.91*s
    for off in (0,.047):tube(navy if off==0 else sky,[cuff(a+off,t,.32) for t in steps(9)],.42 if off==0 else .24,6,1)
    a+=s*.4
    stud(cuff(a,.53,.58),v*cos(a)+w0*sin(a),2.73)
    end()

sleeve(-1,[(-53,4,621,14,14),(-68,4,627,28,29),(-86,1,619,33,33),(-99,-6,599,32.3,32.7),(-112,-14,572,29.8,30.3),(-125,-24,548,28.1,29.3),(-134,-38,531,27.2,28.6),(-139,-53,524,27,28.1),(-141,-70,523,26,27),(-140,-89,529,24.7,25),(-138,-104,535,22.2,23.2),(-136,-112,539,18.5,19.1)])
sleeve(1,[(53,5,618,15,15),(67,4,623,28,29),(82,3,614,32.7,32),(93,2,598,31.3,30.6),(100,1,571,28.7,28.1),(105,-2,542,27.8,27.1),(111,-4,510,26,26.3),(118,-6,482,24.2,24.8),(123,-9,456,23.6,23.6),(126,-13,437,22.7,23.9),(128,-17,427,23.1,22),(129,-19,420,16.8,17.4)])
print('Check wrists',ends,flush=True)
group('05   /   Porcelain')
P=V((-47,-155,556))
xf=Matrix.Translation(P)
begin('Cup • rose stoneware')
profile(pink,[(-32,.12),(-32,18),(-32,21),(-31.55,22.81),(-29.7,23.72),(-25.2,24.2),(-4,25.1),(18,25.72),(29.44,26.17),(31.4,26.01),(32,25.09),(31.9,24.02),(31.21,23.42),(28,23.06),(18,22.49),(-5,21.82),(-22,20.68),(-25.4,20.31),(-27.2,18.78),(-27.6,15),(-27.6,.12)],84,3)
cup=end()
begin('Handle blank')
tube(pink,[(-24.54,0,20.2,5.41),(-29.24,0,21.44,4.27),(-42,0,23.08,3.83),(-51,0,19.7,4.02),(-55,0,13,4.04),(-55.2,0,1,4.12),(-54.72,0,-11.8,3.83),(-49.4,0,-20.05,3.81),(-39,0,-21.49,3.8),(-28,0,-21.11,4.11),(-22.82,0,-18.24,5.31)],n=24,s=5,axis=Y)
blank=end()
b.context.view_layer.objects.active=cup
mod=cup.modifiers.new('Fired together','BOOLEAN')
mod.operation='UNION';mod.solver='EXACT';mod.object=blank
b.ops.object.modifier_apply(modifier=mod.name)
b.data.objects.remove(blank,do_unlink=True)
cup.data.polygons.foreach_set('use_smooth',[True]*len(cup.data.polygons))
cup.data.materials.append(glaze)
for poly in cup.data.polygons:
    if poly.center.z/U>P.z+31.16:poly.material_index=1
cup.data.update()
xf=I
proximity([cup],byprefix('Shirt'))
proximity([cup],byprefix('Face','Beard'))

group('06   /   A quiet pause')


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
    dec=o.modifiers.new('Curvature savings','DECIMATE')
    dec.ratio=.62
    b.ops.object.modifier_apply(modifier=dec.name)
    o.select_set(False)




def fingers(paths,local,tag):
    global xf
    right=tag=='Right'
    for path in paths:
        tube(skin,path,n=18,s=5)
        for k in [-2,1]:
            p=path[k]
            sphere(skin,p[:3],p[-1]*1.016,n=14,h=9)
    xf=I
    o=end()
    remesh(o,.73 if right else .85)
    if right:
        for v in o.data.vertices:
            x,y,z=v.co/U-P
            q=gauss((x+74)/13)*eased((-y-10)/7)
            v.co.y-=U*q*sum(1.18*gauss((z-t-.16*(x+70))/3.32) for t in [-20,-11,-1,9])
        o.data.update()
        # Resolve pressure against the ceramic after fusing the knuckles.
        cup_surface=cast([cup])
        for v in o.data.vertices:
            p=v.co/U
            near,no,idx,dist=cup_surface.find_nearest(p)
            gap=(p-near).dot(no)-.165
            if gap<.66:
                p+=no*.5*(sqrt(gap*gap+.11)-gap)
                v.co=p*U
        o.data.update()
        for loop in range(10):
            conflicts=cup_surface.overlap(cast([o]))
            if not conflicts:break
            for k in set(i for _,f in conflicts for i in o.data.loop_triangles[f].vertices):
                v=o.data.vertices[k]
                q,no,idx,dist=cup_surface.find_nearest(v.co/U)
                v.co+=no*(.19*U)
            o.data.update()
        print('Check grip',len(conflicts),[tuple(round(v,1) for v in (o.data.vertices[o.data.loop_triangles[f].vertices[0]].co/U-P)) for i,f in conflicts[::max(1,len(conflicts)//6)]],flush=True)
    surface=cast([o])
    begin(tag+' • nail plates and knuckles')
    for index,path in enumerate(paths):
        tip=local@V(path[-1][:3])
        root=local@V(path[-3][:3])
        tang=(tip-root).normalized()
        d=(V((.31,-.38,1)) if index==0 else Y) if right else -Y
        normal=local.to_3x3()@d
        normal=(normal-tang*normal.dot(tang)).normalized()
        across=tang.cross(normal).normalized()
        def place(p,lift):
            hit=surface.ray_cast(p+normal*8.4,-normal,18)[0]
            if hit is None:return p+normal*4
            return hit+normal*lift
        center=tip.lerp(root,.41 if index==0 else .42)
        r=path[-2][-1]
        def plate(i,j):
            a=(i-.5)*2;v=(j-.5)*2
            return place(center+tang*(v*r*.71*(1-.22*a*a))+across*(a*r*.57*(1-.14*v*v)),.17+.22*(1-a*a)*(1-v*v))
        patch(nail,plate,9,9)
        tube(warm,[plate(u,0) for u in steps(10)],.17,5,1)
        if right and index>0:continue
        for k in ((2,) if index==0 else (2,3)):
            c=local@V(path[-k-1][:3])
            tube(warm,[(*place(c+across*(r*.48*(2*u-1))-tang*(.57*sin(pi*u)),.125),.025+.132*sin(pi*u)) for u in steps(10)],n=5,s=1)
    if right:
        for j,path in enumerate(paths[1:]):
            for k in (1,2):
                p=local@V(path[k][:3])
                def fold(u):
                    start=p+V((.91*sin(u*pi),-18,(2*u-1)*2.81))
                    hit=surface.ray_cast(start,Y,24)[0]
                    return (hit or p)-Y*.14
                tube(warm,[(*fold(u),.041+.18*sin(pi*u)) for u in steps(9)],n=6,s=1)
    end()
    return o
anchor=ends[-1]-P
local=Matrix.Translation(P)
xf=local
begin('Right • hand around handle')
tube(skin,[(*(anchor+V((-.2374,.861,-.417))*16),16.3),(*anchor,15.1),(-82,10,-4,16.3),(-80,1,-4,14.4),(-74,-4,-3,13),(-71,-7,-3,7),(-70,-10,-3,3)],n=29,s=5)
sphere(skin,(-75,-3,-4),(14.9,16.9,25.3),rot('Y',.166),n=27,h=19)
sphere(skin,(-74,-5,7.4),(14.7,13.4,16.4),rot('Y',.3),n=20,h=14)
sphere(skin,(-73,-4,-18),(11.24,13,12),rot('X',.51),n=21,h=14)
grip=[[(-79,1,4,8.7),(-75,1,12,10.7),(-67,-1,20,9.1),(-58,-2.33,26.13,7.68),(-49,-2.16,32.22,6.41),(-41,-2,32.3,5.71),(-35,-2.1,31.91,5.24),(-32.4,-2.11,31.83,3.36)]]
for i,(z,r) in enumerate([(11.57,6.04),(.16,5.9),(-11.39,5.47),(-27.3,5.24)]):
    # The first three digits pass through the aperture; the fifth supports the underside.
    offset=3.45-.66*i
    lower=i==3
    grip.append([(-76,-5,z+7.84 if lower else z-.96,6.31),(-69,-11.91,z+5.39 if lower else z-1.26,7.64-.56*i),(-51,-12.2,z+.66*(i-1),r+.39),(-45+offset,-10.21,z+.28,r+.24),
                 (-40.1+offset,-2.31,z-1.94 if lower else z-.11,r*.93),(-42+offset,6.71,z-1.87 if lower else z-.26,r*.91),(-48+offset,11.36 if lower else 9.89,z+.14,r*.86),(-56+offset,11.2 if lower else 7.23,z+.34,r*.76),(-59+offset,11.02 if lower else 7.57,z+.48,r*.43)])
right_hand=fingers(grip,local,'Right')
proximity([cup],[right_hand])
begin('Left • hand at rest')
base=ends[1]
A=V((.002,-.164,-.987)).normalized()
B=V((-.573,.822,-.14)).normalized()
C=A.cross(B).normalized()*-1
B=A.cross(C).normalized()
local=Matrix((A,B,C)).transposed().to_4x4()
local.translation=base
xf=local

def palm(x,y,z,w,d,a,t):
    return V((x,y-d*cos(a)+1.22*sin(a)**2,z+w*sin(a)-3*gauss((x-41)/25)))
grip=[(-15,0,1,14.9,14.9),(-4,1,1,15.8,14.6),(7,1,0,16.6,12),(18,.6,.3,19.4,12.5),(27,.4,0,21.8,11.3),(36,1,-.45,22.4,10),(44,1,-.3,20,8.7),(50,1.2,2,13,6),(52,2,3,8,5)]
grip=[(x,y-1.1,z,w*.93,d*.94) for x,y,z,w,d in grip]
lathe(skin,grip,38,3,palm)
sphere(skin,(20,.65,12.8),(19.8,11.1,10.7),rot('Y',-.44),22,11)
tips=[[(9,0,7,6),(18,1,12.9,9),(23,3,16,8.8),(34,8,21,7.41),(44,14,22.6,6.1),(50,20,22.45,5.4),(52,23,22.2,2.9)],
              [(33,-1,10.5,7),(45,-1,11,6),(62,.1,12,5.74),(76,5,12.8,5.13),(81,12,12.7,4.48),(83,15,12.4,2.7)],
              [(35,-2,.3,7),(48,-2,.2,6.55),(66,-.9,-.5,5.77),(79,7.6,-1.1,5.42),(86,18.7,-1.4,4.62),(88,22,-1.7,2.8)],
              [(33,-1,-10,6.7),(47,-1.6,-11,6.13),(64,1,-13,5.58),(73,7,-13.5,4.85),(80,18,-14,4.3),(81,21,-14.2,2.45)],
              [(28,0,-17,6),(40,1,-20,5.1),(54,3,-24.1,4.65),(62,8.22,-25.3,4.3),(68.2,16.6,-26.3,3.87),(69.8,19.3,-26.7,2.45)]]
resting=fingers(tips,local,'Left')
group('07   /   Tailoring')
xf=Matrix.Diagonal((1.136,1.318,1,1))
legs={}
for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    leg=[(34,-116,2,28,29),(50,-114,1,30,33),(73,-112,2,31,34),(115,-103,2,32,35),(171,-91,1,34,35.5),(215,-82,-2,34.6,36),(242,-76,-5,36,38),(275,-69,-3,38,39),(331,-56,-1,41,42),(370,-48,2,43,45),(394,-44,2,44,47),(425,-40,3,42,49),(450,-37,1,38,47)] if s<0 else [(34,54,2,29,30),(50,53,3,30,33),(72,52,4,32,34),(114,52,4,32.2,35),(171,53,2,34,37),(211,53,0,34.5,38),(242,52,-2,36,39),(273,50,1,37,40),(330,46,2,40,43),(367,44,3,42,46),(395,43,3,43,48),(425,41,2,41,49),(450,37,2,38,47)]
    def drape(z,a,r=0,leg=leg,s=s):
        _,x,y,w,d=pick(leg,z)
        ease=1-eased((z-43)/293)
        x+=(17.8 if s<0 else -38.4)*ease
        if s<0:x+=6.97*gauss((z-198)/98)
        y+=(-5.71 if s<0 else 4.21)*ease
        d-=4.92*ease
        w-=2.74*ease
        h=abs(sin(a))
        outer=max(0,s*sin(a)); inner=max(0,-s*sin(a))
        front=max(0,cos(a));back=max(0,-cos(a))
        press=1.91*gauss(h/.107)*(1-.82*eased((z-377)/58))
        fold=(2.15*sin(z*.173+4.4*sin(a)*s)+1.08*sin(z*.24-4.5*sin(a)))*gauss((z-70)/39)
        fold+=1.62*sin(a*5+.021*z)+.87*cos(a*7-.023*z)
        fold+=(2.43*sin(z*.125+5.4*sin(a)*s)+1.32*cos(z*.274+a*4.2))*gauss((z-228)/37)*(.5+back)
        fold+=3.37*sin(z*.124+5.13*sin(a)*s)*gauss((z-349)/41)*(.45+inner)
        pos=V((x+(w+fold)*sin(a),y-(d+fold+press)*cos(a),z+gauss((z-34)/38)*(11.13*front**2+(-3.74 if s<0 else -2.21)*sin(a))))
        pos.y+=6.6*gauss((z-33)/31)*back**1.4
        if z>336:
            f=eased((z-336)/56)
            mid=-2.2*gauss((z-380)/52)
            radius=85-11*eased((z-386)/64)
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
    tube(line,[drape(46,a,.19) for a in circle(88)+[tau]],.29,6,1)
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

xf=I
group('08   /   Oxfords')
for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    xf=pose((-111.51 if s<0 else 17.7,-5 if s<0 else 8.2,0),('Z',-.262 if s<0 else .766))@Matrix.Diagonal((1.095,1.076,1,1))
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
        tube(edge,[(j*(pick(last,y)[1]+1.58)+s*1.7*gauss((y+52)/23),y,soleZ(y)+7.52) for y in samples],1.01,7,1)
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

# Tuck the checked hem into a sloping belt line.
for o in byprefix('Right • pressed','Left • pressed','Trousers','Shirt • eased','Shirt • centre','Belt'):
    for v in o.data.vertices:
        x,y,z=v.co/U
        f=eased((z-335)/93)*(1-eased((z-480)/67))
        v.co=V((x,y,z+f*(-9.5-.051*x+.126*y)))*U
    o.data.update()
proximity(byprefix('Left • pressed'),[resting])

# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=6 if final else 3
sc.cycles.device='CPU';sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.82,.76,.87,1);nw[1].default_value=.19
b.context.view_layer.update()
if final:
    print('Check total',len(sc.objects),'pieces',sum(len(o.data.loop_triangles) for o in sc.objects),'triangles',flush=True)
    b.ops.export_scene.gltf(filepath=str(D/'Arato.glb'),export_format='GLB',export_yup=True,export_texcoords=True,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
for m,g in fabrics:
    tree=m.node_tree; nodes=tree.nodes; link=tree.links.new
    p=nodes['Principled BSDF'].inputs
    v=nodes.new('ShaderNodeTexCoord').outputs['Object']
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=294 if m!=skin else 325
    noise.inputs['Detail'].default_value=3.5;link(v,noise.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB');link(noise.outputs['Fac'],mix.inputs[0])
    for k,mul in [(1,1-.84*g),(2,1+1.01*g)]:mix.inputs[k].default_value=tuple(c*mul for c in m.diffuse_color[:3])+(1,)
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
lamp('Key',(2.4,-3.3,4.4),272,2.22,(1,.86,.74))
lamp('Fill',(-2,-3,1.55),43,2.37,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),439,1.22,(1,.61,.34))
lamp('Crown',(1.8,2.3,3.6),154,2.2,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','a07773',.87))
bp=floor.materials[0].node_tree.nodes['Principled BSDF'].inputs
bp['Emission Color'].default_value=(*color('d29da4'),1)
tree=floor.materials[0].node_tree
camera_only=tree.nodes.new('ShaderNodeLightPath')
gain=tree.nodes.new('ShaderNodeMath');gain.operation='MULTIPLY';gain.inputs[1].default_value=.91
tree.links.new(camera_only.outputs['Is Camera Ray'],gain.inputs[0]);tree.links.new(gain.outputs[0],bp['Emission Strength'])
add('Seamless',floor,(0,0,-.00004))
cam=add('Portrait',b.data.cameras.new('Lens'),(0,0,0));sc.camera=cam;cam.data.type='ORTHO'
def private_png(path):
    # Keep the original encoded image stream, exclude EXIF and render timing text.
    raw=path.read_bytes()
    offset=8
    payload=bytearray(raw[:8])
    while offset<len(raw):
        size=int.from_bytes(raw[offset:offset+4],'big')
        code=raw[offset+4:offset+8]
        if code not in (b'tEXt',b'iTXt',b'zTXt',b'eXIf'):
            payload.extend(raw[offset:offset+size+12])
        offset+=size+12
    assert offset==len(raw)
    path.write_bytes(payload)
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
                for space in ar.spaces:
                    if space.type=='FILE_BROWSER' and space.params:
                        # Reset factory browser history including trailing bytes in the fixed field.
                        space.params.directory=b'/'*240
                        space.params.directory=b'//'
                if ar.type=='VIEW_3D':
                    ar.spaces.active.region_3d.view_perspective='CAMERA'
                    ar.spaces.active.overlay.show_overlays=False
                    ar.spaces.active.shading.color_type='MATERIAL'
        sc.render.filepath='//Arato_Studio.png'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Arato.blend'),compress=False)
        sc.render.filepath=str(D/(name+'.png'))
    if MODE!='geometry':
        b.ops.render.render(write_still=True)
        private_png(folder/(name+'.png'))
if MODE=='contact':
    for obj in sc.objects:
        if obj.type=='MESH' and not obj.name.startswith(('Right • hand','Right • nail','Cup','Right • french')):obj.hide_render=True
    view('backhand',144,1.02,(-94,-151,554),156,435,341)
    view('under',-41,-1.55,(-96,-151,555),166,395,325)
elif final:
    view('Arato_Studio',-19,.38,(-20,-27,405),884,905,1490,True)
    view('Arato_Detail',-16,.27,(-24,-61,658),357,1080,1260)
    # Only the plate below uses linked duplicates. Neither delivery contains them.
    items=[o for o in sc.objects if o.type=='MESH' and o.name!='Seamless']
    for p in studio.objects:
        if p.type=='LIGHT':
            p.location.x*=1.33; p.data.size*=1.26; p.data.energy*=1.32
    for index,(ang,x) in enumerate([(-pi/2,0),(pi,408),(0,-408)]):
        turn=rot('Z',ang)
        pts=[turn@V(pt) for o in items for pt in o.bound_box]
        mid=(min(p.x for p in pts)+max(p.x for p in pts))*.5
        for o in items:
            item=o if index==2 else o.copy()
            if index!=2:studio.objects.link(item)
            item.matrix_world=Matrix.Translation((x*U-mid,0,0))@turn.to_4x4()
    sc.cycles.samples=5
    view('Arato_Views',0,.35,(0,-25,406),1248,1824,1304)
elif MODE=='detail':
    view('gaze',-19,.26,(-13,-19,734),176,541,560)
    view('front',1,.34,(-13,-19,734),171,410,430)
    view('profile',76,.35,(-13,-19,734),173,389,413)
    view('hair',-152,.41,(-13,-19,734),176,367,385)
elif MODE=='shirt':
    view('jersey',-19,.39,(-6,-43,617),428,664,663)
    view('smile',-15,.32,(-13,-20,730),176,469,506)
    view('handle',-40,.89,(-72,-141,553),173,397,386)
    view('shirtback',137,.46,(0,2,584),325,412,486)
elif MODE=='grip':
    view('held',-19,.46,(-96,-148,556),172,551,411)
    view('through',142,.73,(-90,-148,556),178,451,346)
    view('thumb',-51,6,(-96,-148,555),171,450,406)
    view('portrait',-19,.35,(-22,-68,639),381,563,629)
    view('rest',-6,.48,(132,-29,352),152,323,421)
elif MODE=='hold':
    view('fist',-19,.57,(-96,-149,556),172,546,409)
    view('panel',-19,.33,(-23,-71,623),424,504,556)
    for obj in sc.objects:
        if obj.type=='MESH' and not obj.name.startswith(('Right • hand','Right • nail','Cup','Right • french','Seamless')):obj.hide_render=True
    view('loop',138,.32,(-94,-151,554),156,435,341)
    b.data.objects["Seamless"].hide_render=True
    view('below',-28,-3,(-96,-151,555),166,395,325)
elif MODE=='all':
    view('whole',-19,.38,(-20,-27,405),884,543,893)
    view('frontAll',0,.38,(-11,-22,406),880,441,840)
    view('sideAll',90,.38,(1,-55,404),887,399,814)
    view('backAll',180,.35,(-11,-22,406),887,395,795)
    view('hip',-32,.46,(-6,-33,431),311,526,394)
    view('shoes',-19,.51,(-37,-21,59),284,543,247)
elif MODE=='adjust':
    view('pose',-19,.37,(-20,-27,405),879,546,899)
    view('close',-16,.28,(-24,-61,658),357,589,688)
    view('sidearm',-90,.39,(-67,-67,554),325,414,441)
    view('fingers',-24,.49,(128,-29,351),134,325,432)

elif MODE=='refine':
    view('read',-16,.26,(-13,-19,734),177,581,588)
    view('readFront',0,.26,(-13,-19,734),171,442,454)
    view('hand2',-19,.46,(-96,-148,556),172,551,411)
    view('repose',-19,.38,(-20,-27,405),884,543,893)
    view('rightCuff',-104,-.62,(-131,-130,544),92,327,374)
    view('sag',58,.38,(0,-33,421),884,404,791)

elif MODE=='tailor':
    view('lapel',-16,.32,(-21,-61,658),357,594,693)
    view('features',-12,.43,(-12,-20,725),146,488,515)
    view('flank',49,.54,(-7,-12,666),212,476,388)
