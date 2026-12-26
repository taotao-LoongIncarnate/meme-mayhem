"""Johnson • A raised brow · static collectible. Blender 4.5 LTS, background process only.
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
U=.00238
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
skin=paint('Amber bronze','c47d52',.51,0,.13)
warm=paint('Temple','af704a',.56)
crease=paint('Soft contour','965136',.61)
deep=paint('Deep crease','421f15',.62)
lip=paint('Upper lip','95533a',.52)
rose=paint('Lower lip','b76c51',.44)
nail=paint('Nail','e0a27e',.49)
hair=paint('Brow arch','261c19',.65)
low=paint('Brow root','1c1312',.57)
browmat=paint('Brow','332320',.51)
ink=paint('Lash line','2b1914',.56)
sclera=paint('Sclera','f8ebe2',.39)
iris=paint('Chestnut','77422b',.31)
limbal=paint('Limbal','3c211b',.37)
pupil=paint('Pupil','150f11',.25)
glint=paint('Reflection','ffffff',.12)
glint.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,1,1,1)
glint.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.9
cotton=paint('Black merino','262327',.79,0,.31)
rib=paint('Ribbed collar','1e1c20',.76,0,.31)
thread=paint('Thread','383338',.82)
button=paint('Horn','1e1b1e',.26)
wool=paint('Worsteds','302b2d',.79,0,.28)
join=paint('Welt','201c1f',.74,0,.16)
line=paint('Trouser topstitch','423c40',.82)
nickel=paint('Brushed steel','c8c1bc',.29,.84)
chrome=paint('Polished steel','f4eee6',.17,.94)
dial=paint('Graphite','323136',.32,.32)
shoe=paint('Polished black','242024',.285,0,.067)
panel=paint('Vamp','2e292c',.34,0,.1)
lace=paint('Elastic','1d191c',.75,0,.23)
sole=paint('Sole','141214',.51)
edge=paint('Stacked heel','352a28',.43)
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

group('01   /   The raised eyebrow')
head=pose((-18,-23,744),('Z',.074),('Y',-.299),('X',.073))
xf=head
profileH=[(-56,1.26,-28.4,3.5),(-55,10.6,-26,14),(-52,18.6,-22,22.1),(-48,25.4,-17,28),(-43,30.6,-9,35),(-37,32.5,-6,40),(-26,33.4,-3,44),(-15,35.8,0,47),(-6,37.3,1,48),(7,36.7,1,47),(18,36.2,2,48),(29,34.3,3,46),(38,30.9,4,41),(46,25.3,4,34),(52,18,4,25),(56,10.8,4,14),(57.6,4.4,4,6),(58,.84,4,1.14)]
def furrow(x,h):
    return h+.0021*x*x+2.95*gauss((x-18)/9)-1.22*gauss((x+16)/13)+.65*sin(x*.41)
def relief(x,z):
    ax=abs(x)
    def f(c,h,w,d):return gauss((ax-c)/w)*gauss((z-h)/d)
    return (5.3*f(23,-7,11,9)-2.42*f(27,-21,5,12)-4.17*f(15,6,11,7.1)
            +5.34*f(14,14+6*eased((x+3)/16),15,6.21)
            +1.26*f(16,-.3,11,3.41)+8.27*f(0,1,6.3,19)
            +12.45*f(0,-10.7,7.47,6.3)+7.4*f(8.81,-11.3,4.79,4.32)
            +3.1*f(0,-18,12,6)+1.5*f(3,-16,1.73,4)-1.69*f(0,-34.6,11,3.7)
            +5.74*f(0,-44,15.8,6.61)-1.28*f(0,-45,2.2,5)
            -2.17*f(18,-24,3.7,4)-2.01*f(14.5-.47*(z+12),-17,1.74,8.2)
            -1.45*f(22+.185*(z+29),-29,1.54,10.21)
            -1.45*f(3.21+.25*(z-17),17,1.3,7.9)
            +.68*f(1.6,19,2.49,6.4)
            -.59*sum(f(0,furrow(x,h),24,.86) for h in (25.6,30.4,34.8)))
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
    return V((x+r*sin(a),y-r*cos(a),z+(19.2*eased((y+42)/73))*eased((-z-28)/28)))

begin('Face • cheeks and chin')
porcelain=rampmat('Ochre and umber','c47d52')
tones=[]
def complexion(a,z):
    p=facepoint(a,z)
    x=p.x; v=abs(x)
    blush=(.58*gauss((v-25)/11)*gauss((z+8)/9)+.32*gauss(x/11)*gauss((z+9)/6))*max(0,cos(a))
    shadow=gauss((v-18)/12)*gauss((z-12)/8)*max(0,cos(a))
    rgb=V(color('c47d52')).lerp(V(color('b76340')),blush).lerp(V(color('683523')),.47*shadow)
    shadow_beard=clamp(((-z-18)+v*.12)/23)*eased((20-p.y)/38)
    rgb=rgb.lerp(V(color('704938')),.43*shadow_beard)
    tones.extend((*rgb,1))
    return p
grid([[complexion(a,-56+114*t) for a in circle(212)] for t in steps(176)],porcelain,True,True)
porcelain.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.48
ramp(end(),tones)
def trace(m,p,offset=.43,n=8,flat=.68,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(p,s)],s=1,n=n,axis=Y,flat=flat)
begin('Ears • raised helix')
for s in [-1,1]:
    sphere(skin,(s*36,0,-10),(8,6,14.2),rot('Y',s*.32),22,15)
    sphere(warm,(s*38,-5,-9),(5.8,1.97,10.4),rot('Y',s*.34))
    sphere(crease,(s*38.1,-6.8,-9.4),(3.49,1.12,5.45))
    tube(skin,[(s*(x-3),y,z,r) for x,y,z,r in [(36,-6,-4,1),(39,-6,2,1.87),(45,-5,3,2.1),(48,-4,-3,2.1),(47,-4,-12,1.88),(43,-4,-19,2.24),(38,-4,-20,1.65)]],n=10)
    tube(skin,[(s*(x-1),y,z,r) for x,y,z,r in [(39,-7,-15,2.1),(42,-8,-11,1.5),(41,-8,-6,1.2),(44,-8,-3,.2)]])
    sphere(skin,(s*36,-8.4,-11.5),(2.15,2.1,2.5))
end()



begin('Nose • nostrils and glabella')
for s in (-1,1):
    trace(deep,[(s*3.4,-13.67,.08),(s*5.3,-13.39,.88),(s*7.7,-13.24,1.07),(s*10.3,-13.8,.04)],.55)
    trace(crease,[(s*12.5,-8.2,.05),(s*13.4,-12,.42),(s*11.31,-14.7,.29),(s*9.1,-15.3,.04)],.27)
    for j in range(1):
        trace(crease if j==0 else warm,[(s*(12.4+1.5*j),-9.5,.05),(s*(15.37+2.3*j),-12,.41),(s*(18.7+2*j),-19.1,.39),(s*(20.91+2*j),-25.3,.29),(s*(21.5+j),-34,.05)],.33)
    trace(warm,[(s*26,-19,.03),(s*26,-27,.24),(s*24,-32,.17),(s*21,-35,.05)],.16)
    trace(warm,[(s*3.5,16,.04),(s*4.6,22,.19),(s*7,26,.03)],.37)
end()

begin('Forehead • concentric folds')
for h in (25.6,30.4,34.8):
    trace(warm,[(-21+46*t,furrow(-21+46*t,h),.021+.143*sin(t*pi)**.7*(.44+t*.86)) for t in steps(38)],.23,6,.53,1)
for s in (-1,1):
    trace(crease,[(s*2.6,10,.04),(s*3.6,17,.23),(s*4.8,22,.24),(s*6.6,26,.035)],.28)
end()
begin('Lips • half smile')
def smile(t,v,high):
    x=t*18.6
    mid=-26.9+.97*t*t-1.16*t-.37*gauss(t/.19)+1.08*gauss((t+.87)/.31)
    w=.018+(1-t*t)**.72
    z=mid+v*w*((3.26+.97*gauss((abs(t)-.31)/.24)) if high else -4.55)
    return V((x,fy(x,z)-w*(1.97*(1-v)+2.54*sin(pi*v)**.86)-.24,z))
for high,m in [(True,lip),(False,rose)]:
    patch(m,lambda i,j:smile(2*i-1,j if high else 1-j,high),46,11)
tube(deep,[(*(smile(i*2-1,0,True)-Y*.39),.12+.51*sin(pi*i)**.5) for i in steps(45)],n=8,s=1)
end()

begin('Eyes • asymmetric apertures')
def eye(s,t,v):
    x=s*(6.71+20.21*t)
    w=.021+sin(pi*t)**.731
    z=5.11+1.52*t+.71*s+w*((5.32 if s>0 else 3.38)*v if v>0 else (4.07 if s>0 else 2.61)*v)
    y=fy(x,z)-.68-w*(4.11-2.09*v*v)
    return V((x,y,z))
for s in (-1,1):
    patch(sclera,lambda i,j:eye(s,i if s>0 else 1-i,2*j-1),44,16)
    for e in (-1,1):
        def lid(i,v):
            t=i if s*e>0 else 1-i
            p=eye(s,t,e);w=sin(pi*t)**.73+.021
            z=p.z+e*v*w*(4.1 if e>0 else 3.6)
            return (p.x,fy(p.x,z)-(.68+w*2.02)*(1-v)-1.36*sin(pi*v)*w-.14,z)
        patch(skin,lid,38,8)
        tube(ink if e>0 else crease,[(*eye(s,t,e),.027+(.56 if e>0 else .31)*sin(pi*t)**.57) for t in steps(42)],n=8,s=1)
    trace(crease,[(s*7,9,.035),(s*15,13.81+2.03*s,.37),(s*21,13.1+2*s,.43),(s*26,9.7,.07)],.35)
    trace(warm,[(s*8,2.5,.04),(s*15,-1.48,.34),(s*21,-.85,.44),(s*26,2.8,.056)],.32)
    for j in range(3):
        trace(crease if j==1 else warm,[(s*26,6.18-j*.38,.04),(s*29,6.42-1.98*j,.26),(s*(33-j*.33),8.2-3.2*j,.03)],.29,6)
end()
begin('Eyes • clipped irises and highlights')
for s in (-1,1):
    # Intersect concentric pigment layers with the two independent lid contours.
    cx=16.52+.21*s;cz=eye(s,(cx-6.71)/20.21,0).z+.62
    def gaze(x,z,k=0):
        t=(x-6.71)/20.21
        bottom=eye(s,t,-1).z; middle=eye(s,t,0).z;top=eye(s,t,1).z
        v=(z-middle)/((top-middle) if z>middle else (middle-bottom))
        p=eye(s,t,v)
        return V((p.x,p.y-k,z))
    for mat,r,k in [(limbal,4.44,.125),(iris,3.82,.169),(pupil,2.55,.22)]:
        def pigment(i,j):
            x=cx+(.998*r*(2*i-1))*s
            t=(x-6.71)/20.21
            d=sqrt(r*r-(x-cx)**2)
            lo=max(cz-d,eye(s,t,-1).z+.028)
            hi=min(cz+d,eye(s,t,1).z-.028)
            return gaze(x,lo+j*(hi-lo),k)
        patch(mat,pigment,39,14)
    for j in range(27):
        a=j*tau/27
        if s<0 and abs(sin(a))>.49:continue
        tube(limbal,[(*gaze(cx+r*cos(a),cz+r*sin(a),.19),.067) for r in (2.52,3.11,3.67)],n=5,s=1)
    sphere(glint,gaze(cx+s*1.35,cz+1.12,.41),(.82,.4,.81),n=15,h=9)
    sphere(glint,gaze(cx-s*1.02,cz-1.22,.35),.29,n=8,h=6)
end()
begin('Brows • independent arches')
for s in (-1,1):
    knots=([(4.61,13.6,.23),(9,16.2,2.2),(16.5,20.77,2.2),(21.7,22.92,2.19),(26.2,21.33,1.44),(30.4,16.18,.06)] if s>0 else
           [(4.34,11.96,.12),(9.1,12.33,2.3),(15.5,12.52,2.43),(22,13.72,1.94),(26,12.61,1.13),(30.2,9.82,.05)])
    def brow(t):return blend(knots,(len(knots)-1)*t)
    trace(browmat,[(s*x,z,r) for x,z,r in [brow(t) for t in steps(36)]],.79,12,.59,1)
    for j in range(29):
        x,z,r=brow(.091+.73*(j+.3)/29)
        trace(low if j%3 else hair,[(s*(x-.44),z-r*.59,.043),(s*x,z+.09,.13),(s*(x+.93),z+r*.46,.041)],.83+r*.50,5,.53,2)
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

group('02   /   Henley')
body=rot('Z',.199).to_4x4()
xf=body
begin('Neck • trapezius and throat')
def throat(z,x,y,w,d,a,t):
    turn=abs(a if a<pi else a-tau)
    tendon=gauss((turn-.36-(z-667)*.012)/.16)
    flex=2.64*tendon*gauss((z-691)/36)
    folds=1.58*gauss((turn-pi)/.86)*gauss((z-707)/28)*cos((z+4*cos(3*a))*.37)
    k=cos(a)
    d+=1.84*gauss((turn-.21)/.128)*gauss((z-642)/16)-1.98*gauss(turn/.107)*gauss((z-643)/8)
    return (x+(w+flex+folds)*sin(a),y-(d+flex+folds+2.4*gauss((z-679)/5)*gauss(turn/.27))*k,z)
lathe(skin,[(597,-6,-11,49,43),(614,-6,-10,46,41),(630,-7,-8,43,38),(643,-7,-7,42,35),(654,-7,-8,40,32),(667,-7,-11,37,29),(682,-9,-11,36,31),(702,-13,-11,34,31),(720,-16,-12,33,32),(735,-20,-13,29,25),(741,-20,-13,19,20)],72,5,throat)
end()
shirt=[(433,5,0,84,55),(440,5,0,85,56),(453,5,0,84,55),(464,5,0,82,55),(482,4,0,77,54),(506,3,0,78,54),(532,0,0,82,56),(559,-3,-1,92,58),(582,-5,-2,104,65),(601,-6,-3,113,65),(621,-7,-2,117,59),(639,-8,0,115,53),(655,-9,0,105,47),(670,-9,0,81,45),(684,-9,-2,53,43),(694,-9,-5,42,41)]
def slit(t):
    return .287*eased((t-.64)/.398)
def jersey(a,t,r=0):
    z,x,y,w,d=blend(shirt,15*t)
    u=sin(a);v=cos(a);h=abs(u)
    front=max(0,v); back=max(0,-v)
    cinch=eased((z-448)/27)*(1-eased((z-630)/45))
    fold=.98*sin(7*a+z*.042)+.72*cos(13*a-.023*z)+.29*cos(19*a-.12*z)
    for level,slope,amount,span,center,spread in [(462,-12,3.4,6,-.32,.87),(478,-24,3.55,6.5,-.44,.64),(491,24,2.1,5.32,.61,.53),(506,-34,2.3,5,-.7,.48),(527,22,1.62,5,.72,.46),(558,-19,1.89,4.4,-.5,.52),(564,17,1.33,5,.54,.42)]:
        c=(z-level-slope*u+3.4*cos(6*a))/span
        fold+=amount*(gauss(c)-.84*gauss(c-1.23))*gauss((u-center)/spread)
    fold+=1.09*sin(.207*z+u*8)*gauss((z-520)/66)*h**3
    b=cinch*fold+r
    pec=8.9*gauss((z-594)/26)*gauss((h-.45)/.29)*front**.53-2.6*gauss(h/.091)*gauss((z-599)/32)*front
    pec+=2.81*gauss((z-615)/27)*gauss((h-.51)/.46)*back
    z+=u*6*eased((z-492)/155)-30*front**2*eased((z-626)/68)+1.8*sin(3*a)*gauss((z-435)/31)
    return V((x+(w+b)*u,y-(d+b+pec)*v,z))
def chest(u,t,extra=0):
    angle=slit(t)*(1-2*u)+tau*u
    amp=.176+.097*(1-eased((t-.089)/.056))
    return jersey(angle,t,extra+amp*cos(138*tau*u))
begin('Henley • rib knit')
grid([[chest(u,t) for u in steps(414)] for t in steps(124)],cotton,False)
# Weld the centre front below the slit without closing the V.
remap={}
compact=[]
for k,v in enumerate(verts):
    if k%415==414 and slit((k//415)/124)==0:
        remap[k]=remap[k-414]
    else:
        remap[k]=len(compact)
        compact.append(v)
verts=compact
faces=[tuple(remap[k] for k in f) for f in faces]
for s in (-1,1):
    tube(rib,[jersey(s*(pi/2+.08*sin(t*pi)),t,.45) for t in steps(92)[:-20]],.71,7,1)
end()
begin('Henley • folded hem')
grid([[chest(u,.127*t,.71) for u in steps(414)[:-1]] for t in steps(9)],rib,True)
grid([[chest(u,0,.7-t*8)+Z*t*3 for u in steps(180)[:-1]] for t in steps(3)],rib,True,reverse=True)
for t in [.004,.126]:
    tube(rib,[chest(u,t,.66) for u in steps(174)],.78,7,1)
end()
# Top two buttons open. Separate binding around the V returns under the back neck.
begin('Henley • bound neck and split placket')
def collar(a,u):
    p=jersey(a,1-.059*(1-u))
    return p+V((sin(a),-cos(a),.44))*(.81+1.4*sin(pi*u))
def seam(t):
    return slit(1)+t*(tau-2*slit(1))
grid([[collar(seam(t),u) for t in steps(130)] for u in steps(11)],rib,False)
grid([[collar(seam(t),1)-V((sin(seam(t)),-cos(seam(t)),.42))*u*13 for t in steps(130)] for u in steps(7)],rib,False)
for v in [.03,.17,.96]:
    tube(thread if v==.17 else rib,[collar(seam(t),v) for t in steps(130)],.27 if v==.17 else .79,7,1)
def band(s,t,u):
    f=slit(t)+((u-.5)*10.72+2.25)/blend(shirt,t*15)[3]
    return jersey(s*f,t,1.65+.36*s+.48*sin(pi*u))
for s in (-1,1):
    grid([[band(s,.575+.416*t,u) for u in steps(10)] for t in steps(68)],rib,False,reverse=s<0)
    for u in [.014,.906]:
        tube(rib if u<.5 else thread,[band(s,.575+.416*t,u) for t in steps(65)],.57 if u<.5 else .24,7,1)
    tube(rib,[band(s,.99,t) for t in steps(10)],.83,8,1)
    tube(rib,[band(s,.575,t) for t in steps(10)],.79,7,1)
end()
begin('Henley • horn buttons')
for s,t in [(-1,.957),(-1,.814),(1,.63)]:
    origin=band(s,t,.5)
    n=(band(s,t+.002,.5)-band(s,t-.002,.5)).normalized()
    q=rot('X',-atan2(n.y,n.z))
    sphere(button,origin-Y*.83,(3.71,1.39,3.71),q,23,12)
    tube(thread,[origin+q@V((3.01*cos(a),-1.92,3.01*sin(a))) for a in circle(27)+[tau]],.42,7,1)
    for off in [-.84,.84]:
        sphere(rib,origin+q@V((off,-2.19,0)),(.55,.22,.61),n=9,h=6)
    tube(thread,[origin+q@V((x,-2.44,.12)) for x in [-.84,0,.84]],.23,6,1)
end()
xf=I
proximity(byprefix('Face'),byprefix('Henley • bound'))

group('03   /   Sleeves')
xf=body
bases={}
for s in [-1,1]:
    tag='Left' if s>0 else 'Right'
    wrist=V((4+s*111,-34,467+s*5))
    a=V((s*.688,.366,.723)).normalized()
    c=a.cross(-Y).normalized()
    b0=c.cross(a).normalized()
    bases[s]=wrist,a,b0,c
    start=21.5 if s>0 else 2
    # Each row describes a local section normal to the arm, including the cuff.
    path=[(*(wrist+a*start),17.3,17.8),(*(wrist+a*(start+10)),18.4,18.9),(*(wrist+a*(start+21)),20,21),
          (2+s*142,-18,499+s*5,25,26),(-1+s*158,-12,519+s*5,30,29),
          (-3+s*168,-8,538+s*5,30.9,30),(-4+s*168,-6,557+s*5,31.4,30.5),
          (-5+s*158,-5,575+s*5,33.3,32.6),(-6+s*143,-4,590+s*5,36,35.8),
          (-6+s*127,-2,606+s*5,35.2,36),(-6+s*111,-1,619+s*5,39.9,38.1),
          (-6+s*93,0,629+s*5,37.8,35.9),(-6+s*79,0,641+s*5,27.2,25),
          (-6+s*62,0,642+s*5,14,12)]
    if s>0:path[3]=(s*151,-14.9,511,24.2,24)
    def sleeve(t,u,extra=0):
        k=13*t
        x,y,z,r,d=blend(path,k)
        axis=(V(blend(path,min(k+.62,13))[:3])-V(blend(path,max(0,k-.62))[:3])).normalized()
        angle=blend([(43,),(43,),(43,),(42,),(32,),(15,),(-15,),(-35,),(-44,),(-46,),(-53,),(-59,),(-75,),(-84,)],k)[0]*pi/180
        slope=.39*(1-eased((k-2.4)/4.7))
        axis=V((s*sin(angle),slope,cos(angle))).normalized()
        e=axis.cross(-Y).normalized()
        f=e.cross(axis).normalized()
        q=tau*u
        local=f*cos(q)+e*sin(q)
        turn=sin(q)*s
        inward=max(0,-turn)
        crease=gauss((k-5.57)/1.45)
        ribbing=.198*cos(53*q)
        folds=(1.72*sin((k-4.72)*6.17+2.62*turn+2*cos(q))+.66*cos(k*9+3*cos(q)))*crease*(.54+.48*inward)
        folds+=.89*sin(7*q+2*k)*gauss((k-3)/1.27)
        folds+=.79*sin(4*q-.92*k)*gauss((k-8)/2.8)
        compression=1-.096*inward**2*crease
        return V((x,y,z))+(f*cos(q)*d+e*sin(q)*r)*compression+local*(folds+ribbing+extra)
    begin(tag+' • flexed sleeve')
    grid([[sleeve(t,u) for u in steps(159)[:-1]] for t in steps(112)],cotton,True)
    tube(rib,[sleeve(.829,u,.31) for u in steps(128)],.66,6,1)
    tube(thread,[sleeve(.842,u,.26) for u in steps(118)],.28,6,1)
    tube(rib,[sleeve(t,.75 if s==1 else .25,.38) for t in steps(109)],.62,6,1)
    end()
    begin(tag+' • sleeve cuff')
    grid([[sleeve(t*.139,u,.88) for u in steps(159)[:-1]] for t in steps(12)],rib,True)
    grid([[sleeve(0,u,1-t*8)+a*2.2*t for u in steps(114)[:-1]] for t in steps(3)],rib,True,reverse=True)
    for t in [.002,.133]:
        tube(rib,[sleeve(t,u,1.02) for u in steps(106)],.73,7,1)
    end()
xf=I

group('04   /   Tailoring')
xf=body@pose((5,0,31))@Matrix.Diagonal((1.03,1.02,.948,1))
legs={}
for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    leg=[(34,-116,2,28,29),(50,-114,1,30,33),(73,-112,2,31,34),(115,-103,2,32,35),(171,-91,1,34,35.5),(215,-82,-2,34.6,36),(242,-76,-5,36,38),(275,-69,-3,38,39),(331,-56,-1,41,42),(370,-48,2,43,45),(394,-44,2,44,47),(425,-40,3,42,49),(450,-37,1,38,47)] if s<0 else [(34,54,2,29,30),(50,53,3,30,33),(72,52,4,32,34),(114,52,4,32.2,35),(171,53,2,34,37),(211,53,0,34.5,38),(242,52,-2,36,39),(273,50,1,37,40),(330,46,2,40,43),(367,44,3,42,46),(395,43,3,43,48),(425,41,2,41,49),(450,37,2,38,47)]
    def drape(z,a,r=0,leg=leg,s=s):
        _,x,y,w,d=pick(leg,z)
        if s<0:
            x-=27.2*(1-eased((z-39)/357))
            y+=5.5*(1-eased((z-80)/234))
        else:
            x-=45*(1-eased((z-82)/303))
        w-=1.85*(1-eased((z-50)/224))
        d-=1.45*(1-eased((z-50)/224))
        h=abs(sin(a))
        outer=max(0,s*sin(a)); inner=max(0,-s*sin(a))
        front=max(0,cos(a));back=max(0,-cos(a))
        press=2.46*gauss(h/.107)*(1-.82*eased((z-377)/58))
        fold=(.64*sin(z*.173+4.4*sin(a)*s)+.45*sin(z*.24-4.5*sin(a)))*gauss((z-70)/39)
        fold+=.81*sin(a*5+.021*z)+.87*cos(a*7-.023*z)
        fold+=(1.69*sin(z*.125+5.4*sin(a)*s)+1.32*cos(z*.274+a*4.2))*gauss((z-228)/37)*(.5+back)
        fold+=3.03*sin(z*.124+5.13*sin(a)*s)*gauss((z-349)/41)*(.35+inner)
        pos=V((x+(w+fold)*sin(a),y-(d+fold+press)*cos(a),z+gauss((z-34)/38)*(3.06*front**2+(-4.6 if s<0 else -.85)*sin(a))))
        pos.y+=3.3*gauss((z-33)/31)*back**1.4
        if z>336:
            f=eased((z-336)/56)
            mid=-2.2*gauss((z-380)/52)
            radius=88.4-14.6*eased((z-381)/51)
            t=sin(a)*s
            frac=.48+.52*t if t>0 else .48+.521*t
            dx=radius*frac
            dy=math.copysign(sqrt(max(0,1-frac**2)),cos(a))*(55.8-8.3*eased((z-378)/48))
            pleat=1.3*gauss((t+.19)/.092)*gauss((z-421)/23)
            pos=pos.lerp(V((mid+s*(dx+outer*fold*.55),2-dy-(fold*.58+press+pleat)*cos(a),z)),f)
        f=eased((z-419)/17)
        if f>0:
            norm=math.hypot(pos.x/72.8,(pos.y-1)/46.7)
            if norm>1:
                pos.x*=1-f*(1-1/norm)
                pos.y=1+(pos.y-1)*(1-f*(1-1/norm))
        return pos+V((sin(a),-cos(a),0))*r
    legs[s]=drape
    begin(tag+' • pressed trousers')
    grid([[drape(t*412+34,a) for a in circle(88)] for t in steps(106)],wool)
    grid([[drape(34,a,-t*7)+Z*t*4 for a in circle(88)] for t in steps(5)],join,True,reverse=True)
    tube(line,[drape(46,a,.075) for a in circle(88)+[tau]],.29,6,1)
    tube(join,[drape(35,a,.14) for a in circle(88)+[tau]],.55,7,1)
    tube(join,[drape(34+412*t,s*pi/2,.28) for t in steps(106)],.47,7,1)
    tube(line,[drape(34+412*t,0,.13) for t in steps(106)[:-5]],.33,6,1)
    tube(join,[drape(34+412*t,pi,.093) for t in steps(106)[:-22]],.26,6,1)
    # Slanted front pocket, and a fine jetted pocket behind the hip.
    tube(join,[drape(370+57*t,s*(1.44-.59*t),.51) for t in steps(30)],1.09,7,1)
    tube(line,[drape(370+57*t,s*(1.38-.59*t),.55) for t in steps(30)],.39,6,1)
    for d,mat,width in [(-1.3,wool,1.39),(0,join,1.03),(1.46,wool,1.26)]:
        tube(mat,[drape(404+d+1.45*cos(t*pi),pi+s*(.45-.94*t),.61) for t in steps(32)],width,8,1)
    sphere(join,drape(398,pi+float(s)*.06,1),(2.17,1.16,2.15),n=15,h=8)
    end()
begin('Trousers • fly and central seam')
for a in [0,.292]:
    tube(join,[legs[1](380+50*t,-1.135+a*eased(t*5),.13) for t in steps(32 if a==0 else 33)],.62,7,1)
end()

xf=I
group('05   /   Chelsea boots')
for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    xf=body@pose((-142 if s<0 else 14,7 if s<0 else 2,0),('Z',-.247 if s<0 else 1.01))@Matrix.Diagonal((1.074,1.14,1.08,1))
    # y along shoe from rounded toe to heel, width and top line last.
    last=[(-86,2,17),(-84,12,22),(-80,19.5,25.6),(-69,24.1,27.8),(-53,26,30),(-42,26.25,33.4),(-31,24.5,39),(-22,23,50),(-12,22.5,64),(4,22.5,73),(18,22,67),(27,19,54),(33,14.1,42),(36,7,37),(37,2,30)]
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
    begin(tag+' • boot last and gussets')
    grid([[shoePoint(y,a) for a in circle(44)] for y in samples],shoe,True,True,True)


    def shaft(z,x,y,w,d,a,t):
        return V((x+w*spow(sin(a),.81),y-d*spow(cos(a),.74),z))
    last2=[(15,0,4,21,28),(25,0,3,22,28.7),(38,0,3,21.7,27.6),(51,0,3,20.74,24.8),(67,0,4,20.4,22.25),(75,0,4,19.5,21.37),(85,0,4,18.5,20)]
    lathe(shoe,last2,54,5,shaft)
    for j in (-1,1):
        def elastic(u,t,k):
            v=2*u-1
            z=35.4+4.6*v**4+23.21*t
            _,x,y,w,d=pick(last2,z)
            return shaft(z,x,y,w+k,d+k,j*(pi*.5+(.42+.17*t)*v),t)
        grid([[elastic(u,t,.43) for u in steps(24)] for t in steps(24)],lace,False,reverse=j<0)
        tube(panel,[elastic(u,0,.71) for u in steps(28)],.84,7,1)
        for u in (0,1):tube(panel,[elastic(u,t,.71) for t in steps(18)],.79,7,1)
        tube(edge,[shoePoint(-63+53*t,pi*.5+j*(.76+.78*t),.26) for t in steps(35)],.44,6,1)
    end()
xf=I
group('06   /   Hands at waist')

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
    dec.ratio=.63
    b.ops.object.modifier_apply(modifier=dec.name)
    o.select_set(False)



# A separate smooth support envelope protects the hand silhouette from sharp knit edges.
waist=cast(byprefix('Henley • rib','Henley • folded','Right • pressed','Left • pressed','Trousers • fly'))
def hand(s):
    global xf
    tag='Left' if s>0 else 'Right'
    base,a,b0,c=bases[s]
    begin(tag+' • hand and five digits')
    delta=5*s
    local=body@pose((4,0,delta))@Matrix.Diagonal((s,1,1,1))
    xf=local
    # Down the wrist towards metacarpals. The thenar pad rolls behind the waist.
    start=V((111,-34,467));direction=V((.688,.366,.723)).normalized()
    tube(skin,[(*(start+direction*t),r) for t,r in [(29,14.7),(16,14.96),(5,14.69),(-3,14.3),(-10,14.62)]]+[(98,-38,452,14.81),(91,-37,449,13.52),(85,-35,447,9.6),(79,-34,445,4)],n=32,s=4)
    sphere(skin,(95,-34,451),(15.6,16.9,17.2),rot('Y',.52),n=32,h=21)
    sphere(skin,(89,-34,451),(17.2,16,19.4),rot('Y',.51),n=27,h=16)
    def palm(z,x,y,w,d,q,t):
        return (x+w*sin(q),y-d*cos(q)+.39*w*sin(q),z+.31*w*sin(q))
    lathe(skin,[(430,85,-36,4,5),(434,84,-36,10,8),(439,83,-37,16,10),(449,83,-38,20.6,11.7),(459,84,-37,21.1,12.2),(465,87,-35,18.8,11.4),(472,92,-30,12,9),(476,94,-27,5,5)],36,4,palm)
    paths=[
        [(97,-33,456,11),(94,-24,462,12.3),(89,-13,469,10.5),(86,-2,474,8.31),(83,11,477,7),(79,23,478,6.12),(78,26,478,3.7)],
        [(84,-40,458,10.6),(71,-45,463,8.2),(59,-48,468,7.12),(47,-53,468,6.19),(35,-56,464,5.58),(30,-57,461,4.95),(27,-57.4,460,2.81)],
        [(85,-41,453,9.58),(70,-46,452,8.4),(58,-50,450,7.4),(43,-55,443,6.36),(31,-58,436,5.86),(26,-59,433,5.19),(23,-59,431,2.73)],
        [(88,-38,446,9.41),(73,-44,441,7.67),(62,-48,437,6.74),(51,-53,430,6.12),(42,-56,423,5.29),(38,-56,420,4.89),(35,-56,418,2.88)],
        [(89,-34,440,7.94),(78,-41,432,6.9),(70,-45,425,6.01),(63,-48,418,5.38),(57,-50,412,4.67),(54,-50,409,4.27),(52,-50,407,2.42)]]
    if s>0:
        for i in range(1,5):
            paths[i]=[(x+4*eased(j/4),y,z-1.33*eased(j/4),r) for j,(x,y,z,r) in enumerate(paths[i])]
    # Put distal pads on the actual trouser and knit surfaces.
    for index,path in enumerate(paths):
        if not index:continue
        for j,(x,y,z,r) in enumerate(path):
            w=eased(j/3.42)
            p=local@V((x,y,z))
            d=local.to_3x3()@Y
            hit=waist.ray_cast(p-d*28,d,74)[0]
            if hit is not None:
                shift=(hit-p).dot(d)-r*.97
                if index==2:shift=-1.02
                if index==3:shift=min(3.7,shift)
                path[j]=(x,y+w*max(-4,min(14,shift)),z,r)
    for path in paths:
        tube(skin,path,n=19,s=4)
        p=path[-2]
        sphere(skin,p[:3],p[-1]*.99,n=14,h=9)
        k=path[1];sphere(skin,k[:3],(k[3]*1.09,k[3]*1.095,k[3]),n=16,h=10)
    xf=I
    o=end()
    remesh(o,.88)
    # Maintain a small positive stand-off along the actual waist normal.
    inv=body.inverted()
    def conform(p):
        v=inv@p
        inward=V((5-v.x,-v.y*2,0)).normalized()
        dr=body.to_3x3()@inward
        hit=waist.ray_cast(p-dr*35,dr,60)[0]
        if hit is None:return p
        gap=(hit-p).dot(dr)-.25
        return p+dr*(.5*(gap-sqrt(gap*gap+.48)))
    # Extensor relief is confined to the back of each hand, away from the fingertips.
    inverse=local.inverted()
    for v in o.data.vertices:
        p=inverse@(v.co/U)
        if p.y<-38 and 58<p.x<113:
            t=clamp((p.x-65)/42)
            high=461.6+6*t+1.24*sin(5*t)
            lift=0
            for i in range(4):
                ridge=high-11.5*i*(1-.54*t)-2.51*sin(pi*t)
                lift+=gauss((p.z-ridge)/2.41)*(.52+.29*sin(pi*t))
                lift+=gauss((p.z-ridge-.7)/4.44)*gauss((p.x-72-i*2)/6.14)*1.16
            lift+=.49*gauss((p.z-441.5-.52*(p.x-69)-1.5*sin(.33*p.x))/1.54)
            p.y-=lift*eased((-38-p.y)/9)*eased((p.x-58)/11)*eased((113-p.x)/12)
        v.co=conform(local@p)*U
    # Soften the boundary of the pressed palm before final collision checks.
    b.context.view_layer.objects.active=o
    o.select_set(True)
    mod=o.modifiers.new('Surface finish','SMOOTH');mod.iterations=3;mod.factor=.68
    b.ops.object.modifier_apply(modifier=mod.name)
    o.select_set(False)
    o.data.update()
    for j in range(18):
        hits=waist.overlap(cast([o]))
        if not hits:break
        for i in set(k for _,f in hits for k in o.data.loop_triangles[f].vertices):
            v=o.data.vertices[i]
            v.co+=V((v.co.x,v.co.y*1.4,0)).normalized()*(U*.39)
        o.data.update()
    print('Check hip clearance',tag,len(hits),flush=True)
    surface=cast([o])

    begin(tag+' • nail plates and knuckles')
    for index,path in enumerate(paths):
        tip=conform(local@V(path[-1][:3]))
        root=conform(local@V(path[-3][:3]))
        tang=(tip-root).normalized()
        d=V((1,.28,.4)) if index==0 else V((.26,-1,.04))
        normal=local.to_3x3()@d
        normal=(normal-tang*normal.dot(tang)).normalized()
        across=tang.cross(normal).normalized()
        def place(p,lift):
            hit=surface.ray_cast(p+normal*9.4,-normal,21)[0]
            if hit is None:return p+normal*4
            return hit+normal*lift
        center=tip.lerp(root,.44 if index==0 else .43)
        r=path[-2][-1]
        def plate(i,j):
            a=(i-.5)*2;v=(j-.5)*2
            return place(center+tang*(v*r*.69*(1-.22*a*a))+across*(a*r*.58*(1-.14*v*v)),.17+.22*(1-a*a)*(1-v*v))
        patch(nail,plate,9,9)
        tube(warm,[plate(u,0) for u in steps(10)],.17,5,1)
        for k in ((2,) if index==0 else (2,3)):
            c=conform(local@V(path[-k-1][:3]))
            tube(warm,[(*place(c+across*(r*.48*(2*u-1))-tang*(.57*sin(pi*u)),.125),.025+.132*sin(pi*u)) for u in steps(10)],n=5,s=1)
    end()

    return o
hands={s:hand(s) for s in [-1,1]}

group('07   /   Steel watch')
base,a,b0,c=bases[1]
w=base+a*8.1
out=(b0-.05*c).normalized()
right=a.cross(out).normalized()
xf=body@Matrix.Translation(w)@Matrix((out,right,a)).transposed().to_4x4()
begin('Bracelet • articulated steel links')
profile(nickel,[(-6.9,14.4),(-6.86,15.46),(-5.8,16.34),(5.8,16.34),(6.86,15.46),(6.9,14.4)],62,2)
for i in range(27):
    angle=tau*i/27
    def link(a,z,r):return V((r*cos(a),r*sin(a),z))
    for z1,z2,delta,m in [(-6.76,-2.46,.0,nickel),(-2.41,2.41,.5,chrome),(2.46,6.76,.0,nickel)]:
        def stripe(u,t):
            a=angle+(u-.5+delta)*.223
            return link(a,z1+(z2-z1)*t,16.27+.64*sin(pi*t)**.38*sin(pi*u)**.39)
        patch(m,stripe,6,5)
end()
xf=body@Matrix.Translation(w+out*17.41)@Matrix((right,a,out)).transposed().to_4x4()
begin('Watch • bezel and crown')
profile(chrome,[(-1.22,7.5),(-.97,9.18),(-.5,10.5),(1.2,10.8),(2.5,10.49),(3.46,9.45),(3.67,8.57)],68,3)
ring(nickel,2.85,9.61,.81,64)
ring(chrome,3.74,8.88,.47,64)
sphere(nickel,(10.71,0,1.6),(1.64,1.81,1.51),n=18,h=10)
end()
begin('Watch • unbranded dial')
profile(dial,[(3.53,8.5),(3.83,8.53),(3.88,8.47)],62,2)
for i in range(60):
    q=i*tau/60
    tube(chrome,[(r*sin(q),r*cos(q),4.02) for r in ([6.61,8.07] if i%5==0 else [7.56,8.06])],.24 if i%5==0 else .109,6,1)
tube(nickel,[(-4.44,2.3,4.29),(0,0,4.33),(5.41,3.68,4.34)],.37,8,1)
tube(chrome,[(1,.7,4.74),(-3.84,-5.53,4.74)],.116,6,1)
sphere(chrome,(0,0,4.96),(.66,.66,.37),n=12,h=7)
end()
xf=I
proximity(byprefix('Watch • bezel'),byprefix('Left • sleeve cuff'))
proximity(byprefix('Watch • bezel'),[hands[1]])

# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=7 if final else 3
sc.cycles.device='CPU';sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.82,.76,.87,1);nw[1].default_value=.19
b.context.view_layer.update()
if final:
    print('Check total',len(sc.objects),'pieces',sum(len(o.data.loop_triangles) for o in sc.objects),'triangles',flush=True)
    b.ops.export_scene.gltf(filepath=str(D/'Johnson.glb'),export_format='GLB',export_yup=True,export_texcoords=False,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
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
lamp('Key',(2.4,-3.3,4.4),294,2.32,(1,.86,.74))
lamp('Fill',(-2,-3,1.55),44,2.41,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),369,1.28,(1,.61,.34))
lamp('Crown',(1.8,2.3,3.6),142,2.5,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','a07773',.87))
bp=floor.materials[0].node_tree.nodes['Principled BSDF'].inputs
bp['Emission Color'].default_value=(*color('d59d99'),1)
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
        sc.render.filepath='//Johnson_Studio.png'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Johnson.blend'),compress=False)
        sc.render.filepath=str(D/(name+'.png'))
    if MODE!='geometry':
        b.ops.render.render(write_still=True)
        private_png(folder/(name+'.png'))
if final:
    view('Johnson_Studio',-1,.39,(-5,-23,404),882,1000,1540,True)
    view('Johnson_Detail',2,.32,(-18,-23,706),242,1140,1200)
    # Only the plate below uses linked duplicates. Neither delivery contains them.
    items=[o for o in sc.objects if o.type=='MESH' and o.name!='Seamless']
    for p in studio.objects:
        if p.type=='LIGHT':
            p.location.x*=1.33; p.data.size*=1.26; p.data.energy*=1.32
    for index,(ang,x) in enumerate([(-pi/2,0),(pi,468),(0,-468)]):
        turn=rot('Z',ang)
        pts=[turn@V(pt) for o in items for pt in o.bound_box]
        mid=(min(p.x for p in pts)+max(p.x for p in pts))*.5
        for o in items:
            item=o if index==2 else o.copy()
            if index!=2:studio.objects.link(item)
            item.matrix_world=Matrix.Translation((x*U-mid,0,0))@turn.to_4x4()
    sc.cycles.samples=5
    view('Johnson_Views',0,.35,(0,-25,406),1412,2060,1310)
elif MODE=='detail':
    view('brow',-8,.32,(-18,-23,744),163,548,565)
    view('face',9,.38,(-18,-23,744),156,410,418)
    view('side',-73,.39,(-18,-23,744),163,418,423)
elif MODE=='sweater':
    view('chest',-3,.38,(-5,-30,621),396,539,578)
    view('neck',37,.37,(-12,-31,680),222,430,485)
    view('nape',161,.33,(-8,-11,686),262,375,415)
    view('study',-1,.32,(-18,-23,706),242,523,544)
elif MODE=='arm':
    view('arms',-3,.39,(-2,-22,609),493,690,570)
    view('collar',12,.31,(-8,-23,662),171,422,375)
    view('rear',165,.39,(2,-6,579),478,552,401)
    view('elbow',-95,.48,(-135,-19,550),249,379,458)
elif MODE=='waist':
    view('fit',-3,.39,(-2,-23,406),885,550,884)
    view('spread',-5,.55,(3,-34,460),359,846,397)
    view('watch',57,.57,(121,-19,462),165,446,393)
    view('thumb',-137,.51,(-83,-1,473),169,399,368)
    view('heel',-3,.6,(-53,-32,71),342,582,276)
elif MODE=='fit':
    view('spread2',-5,.55,(3,-34,460),355,840,374)
    view('watch2',42,.64,(109,-19,462),153,444,395)
    view('sides',-83,.49,(-90,-10,452),176,432,371)
    view('stance',0,.42,(-2,-20,405),886,540,856)
    view('sidefull',-90,.42,(-5,-10,405),883,342,842)
    view('rearfull',180,.39,(-3,0,405),881,494,841)
elif MODE=='hands':
    view('pads',-4,.5,(3,-33,456),344,834,344)
    view('backhand',39,.58,(100,-33,452),149,386,333)
    view('waist',-52,.64,(-64,-26,450),164,385,318)
elif MODE=='compare':
    view('refined',2,.32,(-18,-23,706),242,610,642)
    view('throat',-21,.32,(-9,-25,654),138,415,313)
