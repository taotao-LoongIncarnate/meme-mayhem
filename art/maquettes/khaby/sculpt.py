"""Khaby Lame · static collectible. Blender 4.5 LTS, background process only.
Usage: blender -b -t 2 --factory-startup --python-exit-code 1 -P sculpt.py -- final
The original surfaces are kept intact. Only bare hand shading changes.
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
assert b.app.background and b.app.version == (4,5,18)
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix, Quaternion as Q
from pathlib import Path
D=Path(__file__).resolve().parent
MODE=sys.argv[-1]
final=MODE in ('final','model')
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
sc.unit_settings.system='METRIC'
U=.00227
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
    if name in ('Chocolate','Pupil','Warm ivory'): p['Specular IOR Level'].default_value=.1
    m.diffuse_color=p['Base Color'].default_value=(*color(h),1)
    p['Roughness'].default_value=rough
    p['Metallic'].default_value=metal
    if grain: fabrics.append((m,grain))
    return m
skin=paint('Umber','5e3625',.53,0,.16)
warm=paint('Sienna','8a5035',.55)
crease=paint('Contour','4b261c',.61)
deep=paint('Umber shadow','311710',.69)
palm=paint('Palm','a86843',.59,0,.12)
nail=paint('Nails','bb795b',.44)
line=paint('Palm crease','904f32',.72)
lip=paint('Top lip','633325',.5)
lip2=paint('Bottom lip','8f4d38',.46)
sclera=paint('Warm ivory','f1e2ce',.41)
iris=paint('Chocolate','3d211a',.39)
ink=paint('Lashes','221414',.49)
pupil=paint('Pupil','0c0807',.38)
glint=paint('Catchlight','fffdf5',.17)
hair=paint('Curls','170f10',.64)
lock=paint('Cocoa','291a19',.65)
fade=paint('Faded temple','392320',.68)
trim=paint('Mulberry knit','74587d',.81,0,.45)
stitch=paint('Seam tape','977da3',.76,0,.36)
plum=paint('Hood interior','51395b',.89,0,.36)
cord=paint('Braided drawcord','82628d',.71,0,.35)
nickel=paint('Gunmetal','6d576e',.29,.57)
red=paint('Vermilion ink','bb4437',.75,0,.39)
brown=paint('Carbon ink','402e34',.72,0,.45)
jeans=paint('Black denim','2b282c',.83,0,.48)
seam=paint('Washed edges','2d272d',.79,0,.37)
thread=paint('Tobacco topstitch','806450',.75)
canvas=paint('Calfskin','eedac6',.51,0,.12)
sole=paint('Rubber','f9e7d5',.63)
tape=paint('Cotton','fff8eb',.8)
gum=paint('Outsole','c7ab93',.72)
zipper=paint('Eyelets','e9d4b8',.32,.29)
dye=paint('Cloud dye • violet','ffffff',.83)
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

group('01  /  Portrait')
head=pose((36,-64,734),('Z',.044),('Y',.175),('X',.046))
xf=head
begin('Face • bridge, wings, cheeks, chin')
profileH=[(-68,2,-32,3),(-66,14,-30,15),(-61,23,-23,26),(-53,30,-13,38),(-44,36,-7,43),(-32,40,-4,46),(-18,43,-2,48),(-4,44,0,49),(12,45,2,50),(28,45,4,51),(40,44,5,50),(53,38,6,45),(62,28,6,34),(68,15,6,19),(70,1,6,2)]
def relief(x,z):
    u=abs(x)
    def g(a,h,w,d):return gauss((u-a)/w)*gauss((z-h)/d)
    # Upper orbital ridge, cheek planes, narrow bridge and flared alae.
    return (3.3*g(19,25,16,7)-4.3*g(20,10,13,9)+1.8*g(20,1,12,3)+
            4.9*g(26,-7,12,12)+7.7*g(0,3,6.5,17)+14.6*g(0,-10,11.8,8.45)+
            8.8*g(11.5,-12,5.1,5.8)-1.3*g(15.9,-13,1.65,4.3)+
            3.6*g(0,-25,19,14)+2.2*g(5,-22,3.2,5)+4.4*g(0,-38,24,9)+
            3.7*g(0,-57,19,7)-2.1*g(0,-46,11,3.5)-
            1.3*g(24+.43*(z+29),-23,1.8,7)-1.5*g(25,-33,2.8,5)-
            1.35*g(6,32,1.7,5)-.78*g(2,33,1.5,4)-
            sum(.79*g(0,h-.004*x*x+.39*sin(x*.37),29,1.14) for h in (38,42.4,46)))
def fy(x,z):
    _,w,cy,d=pick(profileH,z); c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
def facepoint(a,z,r=0):
    _,w,cy,d=pick(profileH,z)
    return V(((w+r)*sin(a),cy-(d+r)*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z))
grid([[facepoint(a,-68+138*t) for a in circle(208)] for t in steps(202)],skin,True,True)
end()
def trace(m,data,offset=.35,n=9,flat=.72,s=4):
    path=curve(data,s)
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in path],n=n,s=1,axis=Y,flat=flat)
def patch(m,fn,u=32,v=10):
    grid([[fn(i,j) for i in steps(u)] for j in steps(v)],m,False)
begin('Auricles • helix / tragus and concha')
for s in [-1,1]:
    sphere(skin,(s*44,-.6,-11),(10.8,7,18.1),rot('Y',s*.26),28,16)
    sphere(crease,(s*46,-6,-10),(7,2.47,12.7),rot('Y',s*.25))
    sphere(deep,(s*45,-8,-12),(4,1.3,6.2))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(39,-7,-4,1.2),(43,-7,3,2.1),(50,-6,5,2.25),(54,-5,0,2.36),(54,-5,-10,2.25),(52,-5,-18,2.16),(47,-5,-24,2.55),(41,-5,-23,.7)]],n=12)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(44,-9,-19,2.5),(47,-9,-14,1.9),(46,-9,-8,1.55),(50,-9,-4,.32)]])
    tube(warm,[(s*47,-9,-10,1.5),(s*48,-9,-8,1.1),(s*52,-8,-6,.09)])
    sphere(skin,(s*40,-10,-13),(3,2.8,4))
end()
begin('Direct gaze • sclera, irises, eyelid rims and folds')
for s in [-1,1]:
    def eye(t,k,extra=0):
        x=s*(9.6+22*t)
        mid=10.2+1.49*sin(pi*t)-1.89*t+(1.05 if s<0 else 0)
        z=mid+(k-.48)*(8.25 if s<0 else 7.4)*sin(t*pi)**.72
        return V((x,fy(x,z)-.44-3.35*sin(t*pi)**.88*(1-.68*(k-.5)**2)-extra,z))
    patch(sclera,lambda i,j:eye(i if s>0 else 1-i,j))
    for m,w,d in [(ink,.249,.18),(iris,.223,.3),(pupil,.145,.48)]:
        def lens(i,j):
            f=.474+s*.071
            k=j if m!=pupil else .122+.75*j
            t=f+s*(2*i-1)*w*sqrt(max(.001,1-(2*j-1)**2*(.73 if m!=pupil else .995)))
            return eye(t,k,d)
        patch(m,lens,26,12)
    for j,r in [(-.093,.75),(.086,.29)]:
        sphere(glint,eye(.474+s*(.071+j),.71 if j<0 else .38,.86),(r,r*.44,r),n=11,h=8)
    for k,m,r,d in [(0,skin,1.58,-.38),(1,skin,2.0,-.66),(0,deep,.62,.55),(1,ink,.91,.68)]:
        pts=[]
        for t in steps(32):
            p=eye(t,k,d)
            if m==skin:p.z+=(1 if k else -1)*1.38*sin(pi*t)
            pts.append((*p,.08+r*sin(pi*t)**.58))
        tube(m,pts,n=9,s=1)
    trace(crease,[(s*8,15,.06),(s*14,19,.65),(s*21,20,.72),(s*29,16,.53),(s*34,10,.04)],.23)
    trace(crease,[(s*10,7,.02),(s*18,3,.47),(s*26,3,.65),(s*33,6,.27),(s*35,7,.02)],.14)
    trace(skin,[(s*10,5,.02),(s*19,1.35,1.18),(s*27,1.4,1.06),(s*34,5,.03)],.18)
    trace(deep,[(s*6.7,-15.3,.09),(s*9.3,-14.57,1.28),(s*11.5,-14.9,1.52),(s*13,-15.7,.27)],.71,11,.88)
    trace(crease,[(s*13.3,-8,.04),(s*15.7,-12,.48),(s*14.6,-16,.42),(s*12,-18,.02)],.16)
    trace(crease,[(s*16,-16,.04),(s*21,-21,.5),(s*25,-28,.46),(s*26,-34,.53),(s*25,-37,.04)],.19)
    trace(skin,[(s*18,-16,.09),(s*23,-21,1.12),(s*27,-27,1.32),(s*27.5,-35,.89),(s*25,-39,.04)],.2)
end()
begin('Raised brows • asymmetric arches and forehead furrows')
for s in [-1,1]:
    dz=1.19 if s<0 else -.28
    def brow(t):
        return blend([(8,32+dz,.6),(10,33+dz,2.7),(17,33+dz,3.1),(24,32+dz,2.85),(31,29+dz,2.25),(37,23+dz,.08)],5*t)
    trace(lock,[(s*x,z,r) for x,z,r in [brow(t) for t in steps(18)]],1.06,10,.49,1)
    for j in range(29):
        x,z,r=brow(j/29);off=R(-.8,.8)
        trace(ink,[(s*(x-1.2),z-r*.76+off,.03),(s*x,z+.3+off,.48),(s*(x+3.7),z+r*.73+off,.06)],2.16,6,.68,2)
    trace(crease,[(s*8,37,.07),(s*6,33,.58),(s*5.7,30,.34),(s*7,28,.03)],.15)
for h in [38,42.4,46]:
    trace(crease,[(x, h-.004*x*x+.39*sin(x*.37),.023+.29*gauss(x/21)) for x in range(-29,30,2)],.14,6,.52,1)
end()
begin('Closed mouth • compressed lips / dimples')
def lips(t,k,top):
    x=22.1*t
    arch=1.8*(1-t*t)+.61*sin(t*4.7)-.85*gauss(t/.15)
    seamz=-34.1+arch
    w=max(0,1-t*t)**.79
    h=((5.3+1.5*gauss((abs(t)-.29)/.23)) if top else -9.5)
    z=seamz+k*w*h
    depth=w*(3.4*(1-k)+3.5*sin(pi*k)**.85)+.24
    return V((x,fy(x,z)-depth,z))
for top,m in [(True,lip),(False,lip2)]:
    patch(m,lambda i,j:lips(2*i-1,j if top else 1-j,top),56,15)
tube(deep,[(*(lips(t*2-1,0,True)-Y*.46),.19+.68*sin(pi*t)**.43) for t in steps(52)],n=9,s=1)
for s in [-1,1]:
    trace(deep,[(s*20.6,-33.4,.17),(s*23,-33.5,1.25),(s*24.5,-35,.06)],.62)
    trace(crease,[(s*21,-31,.04),(s*23,-32,.49),(s*24,-36,.04)],.28)
trace(crease,[(-10,-46,.06),(0,-46.1,.58),(10,-46,.05)],.21)
end()

begin('Short cut • graduated temples / hairline')
def hairline(a):
    u=abs(atan2(sin(a),cos(a)))
    return blend([(0,57),(.47,56),(.88,50),(1.08,45),(1.19,30),(1.33,16),(1.6,11),(1.84,5),(2.24,-6),(pi,-13)],next((i+(u-a0)/(a1-a0) for i,(a0,a1) in enumerate(zip([0,.47,.88,1.08,1.19,1.33,1.6,1.84,2.24],[.47,.88,1.08,1.19,1.33,1.6,1.84,2.24,pi])) if u<=a1),9))[1]
def scalp(a,t):
    z0=hairline(a)
    z=z0+(70-z0)*sin(t*pi/2)
    p=facepoint(a,z)
    normal=V((sin(a),-cos(a),max(0,z-25)*.044)).normalized()
    return p+normal*(.45+min(1,t*3.65)*4.38)
for m,lo,hi in [(fade,0,.08),(lock,.08,.16),(hair,.16,1)]:
    grid([[scalp(a,lo+t*(hi-lo)) for a in circle(112)] for t in steps(20)],m,True,lo>.1)
end()
begin('Short cut • coiled tufts')
for j in range(38):
    t=(j+.5)/38
    for i in range(max(4,int(86*cos(t*1.5)))):
        a=tau*(i+R(-.5,.5))/max(4,int(86*cos(t*1.5)))
        tt=max(0,t+R(-.015,.015))
        p=scalp(a,tt)
        w=R(1.46,2.33)*min(1,.3+4.7*tt)
        m=rng.choice([lock,hair,hair]) if tt>.1 else rng.choice([fade,lock])
        sphere(m,p,(w*1.21,w,w*.88),rot('Z',a+.52),n=8,h=5)
        if tt>.09 and i%3==0:
            tube(m,[(*(p+rot('Z',a)@V((w*cos(k),-w*.76,w*sin(k)))),.54) for k in [t*4.84 for t in steps(6)]],s=1,n=5)
end()
xf=I

group('02  /  Washed violet')
from mathutils import noise
def dyed():
    o=end()
    attr=o.data.color_attributes.new(name='Violet',type='FLOAT_COLOR',domain='POINT')
    purple=V(color('4d375e')); lavender=V(color('987399'))
    rgba=[]
    for v in o.data.vertices:
        p=v.co*15.4
        n=noise.fractal(p,.87,2,5,noise_basis='PERLIN_NEW')
        b1=noise.noise(p*2.18,noise_basis='PERLIN_NEW')
        weight=max(.02,min(.97,.37+.74*n+.1*b1))
        rgba.extend([*purple.lerp(lavender,weight**1.4),1])
    attr.data.foreach_set('color',rgba)
    o.data.update()
vertex=dye.node_tree.nodes.new('ShaderNodeVertexColor');vertex.layer_name='Violet'
dye.node_tree.links.new(vertex.outputs[0],dye.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
begin('Neck • forward lean')
lathe(skin,[(585,15,-24,33,35),(625,18,-27,32,32),(651,20,-35,30,32),(683,26,-45,29,34),(708,30,-54,29,30),(722,32,-61,23,23)])
end()
begin('Pullover • leaning torso')
body=[(388,1,0,80,45),(394,2,1,89,54),(401,2,1,94,57),(415,1,0,97,57),(432,3,-1,95,54),(453,5,-4,92,53),(478,8,-7,87,50),(517,10,-13,84,50),(567,12,-18,87,53),(609,15,-23,94,53),(636,16,-26,100,49),(657,17,-26,97,47),(674,18,-28,79,44),(680,19,-29,46,39)]
def torso(z,x,y,w,d,a,t=0):
    front=max(0,cos(a))
    ripple=(2.6*sin(8*a+z*.037)+1.89*sin(12*a-z*.019))*gauss((z-428)/42)+3.12*sin(10*a+z*.047)*gauss((z-565)/73)+1.8*sin(a*14+z*.023)
    valley=53*max(0,(z-604)/76)**1.3*front**6
    return V((x+(w+ripple)*sin(a),y-(d+ripple)*cos(a),z-valley-4.1*sin(a*3+z*.018)*gauss((z-408)/39)))
lathe(dye,body,144,7,torso)
dyed()
def coat(z,a):
    _,x,y,w,d=pick(body,z)
    return torso(z,x,y,w,d,a)
def surface(z,x,offset=1.15):
    # Solve front surface by two-variable correction; keep seam piping on folds.
    a=math.asin(max(-.97,min(.97,(x-10)/89)))
    h=z
    for _ in range(6):
        p=coat(h,a)
        h+=z-p.z
        a+=(x-p.x)/(85*max(.31,cos(a)))
    return V((x,p.y-offset,z))
begin('Ribbed hem')
def rib(z,x,y,w,d,a,t):
    return (x+w*sin(a),y-d*cos(a),z+3.9*sin(a*2-.67))
lathe(trim,[(371,0,0,87,51),(374,0,0,90,54),(392,1,0,89,52),(398,1,0,84,49)],100,3,rib)
for a in circle(154):
    tube(cord,[rib(z,1,0,w,d,a,0) for z,w,d in [(374,89.7,54),(387,89.6,53.3),(396,86.7,50)]],.58,5,2)
end()
begin('Kangaroo pocket')
def pocket(t,u):
    z=401+63*t
    hw=73-26*t*t
    x=3+(2*u-1)*hw
    z-=3.5*sin(pi*u)*(1-t)
    return surface(z,x,2.1+4.6*sin(pi*u)*sin(t*pi))
grid([[pocket(t,u) for u in steps(68)] for t in steps(36)],dye,False)
dyed()
begin('Pocket welts and double topstitch')
for u in [0,1]:
    edge=[pocket(t,u) for t in steps(30)]
    tube(trim,edge,2.89,10,1)
    tube(stitch,[p+V((1.1-2.2*u,-2.53,0)) for p in edge],.65,6,1)
for k in [0,1]:
    tube(trim,[pocket(k,t) for t in steps(46)],1.65,8,1)
    tube(stitch,[pocket(k,t)-Y*.94-Z*1.56 for t in steps(46)],.61,6,1)
end()
begin('Chest • two dry brush strokes')
for j,m in enumerate([brown,red]):
    x0=-31-j*2;z0=515+j*23
    def brush(t,k,off=0):
        h=(sin(t*pi)**.53)*(1+.17*sin(t*13))
        return surface(z0+73*t+(k-.43)*26*h+2.2*sin(t*6)+off,x0+(114-11*j)*t-9*k*h,1.11+j*.76)
    grid([[brush(t,k) for t in steps(52)] for k in steps(12)],m,False)
    for i in range(42):
        q=R(.02,.78);ln=R(.028,.21)
        k=rng.choice([R(-.27,.08),R(.93,1.25)])
        tube(m,[(*brush(q+t*ln,k,1.46*t),.045+sin(pi*t)*R(.36,1.13)) for t in steps(9)],n=6,s=1)
end()
begin('Hood • draped back and throat')
def hood(a,t):
    f=max(0,cos(a));back=max(0,-cos(a))
    base=V((17+57*sin(a),-28-49*cos(a)+8*back,635-54*back**3-6*f))
    rim=V((20+64*sin(a),-28-60*cos(a)+24*back,699-71*f**4-8*back))
    return base.lerp(rim,t)+V((13*sin(a),-10*cos(a)+18*back,3*cos(2*a)))*sin(pi*t)+V((1.8*sin(3*a)*sin(t*9),0,1.2*sin(7*a+t*6)))
grid([[hood(a,t) for a in circle(120)] for t in steps(46)],dye)
grid([[hood(a,1)-V((sin(a),-cos(a),0))*(12*t)-Z*(22*t*t) for a in circle(120)] for t in steps(14)],dye)
dyed()
begin('Hood • lining and folded rim')
grid([[hood(a,1)-V((sin(a),-cos(a),0))*(9+20*t)-Z*(9+46*t) for a in circle(100)] for t in steps(10)],plum)
tube(trim,[hood(a,1) for a in circle(100)+[tau]],4.5,12,1)
tube(stitch,[hood(a,.88)+V((sin(a),-cos(a),0))*.48 for a in circle(100)+[tau]],1.44,8,1)
tube(trim,[hood(pi,t)+Y*.8 for t in steps(36)],1.09,8,1)
for s in [-1,1]:
    a=s*.42
    p=hood(a,.88)-Y*1.9
    sphere(nickel,p,(4.2,2.1,4.7))
    pts=[p-Y*1.2]+[V((18+s*23+.8*sin(t*4),-96+6*t,p.z-111*t-(4*t if s<0 else 0))) for t in steps(9)[1:]]
    tube(plum,pts,2.84,10)
    tube(cord,[p-Y*1.02 for p in pts],2.33,10)
    tube(nickel,[pts[-1]+Z*7,pts[-1]-Z*6],2.71,12,1)
end()

group('03  /  Gathered sleeves')
def wrist(s):return V((21+s*76,-153,505+(1 if s>0 else -2)))
def arm(s):
    w=wrist(s)
    elbow=V((13+s*110,-38,504))
    armAxis=(w-elbow).normalized()
    mid=w-54*armAxis
    path=[(16+s*52,-27,638,23),(16+s*76,-27,638,38),(16+s*92,-26,620,37),(15+s*102,-25,583,35),(14+s*108,-24,552,38),(14+s*111,-25,539,42),(14+s*112,-27,527,37),(13+s*113,-30,512,44),(13+s*113,-39,502,40),(13+s*111,-50,499,43),(13+s*109,-65,501,37),(*mid,34),(*(w-41*armAxis),27)]
    station=curve(path,6)
    rings=[]
    for i,c in enumerate(station):
        p=V(c[:3]);r=c[3];t=i/(len(station)-1)
        d=(V(station[min(len(station)-1,i+3)][:3])-V(station[max(0,i-3)][:3])).normalized()
        u=d.cross(Y).normalized() if i==0 else (u-d*d.dot(u)).normalized()
        v=d.cross(u)
        def section(a):
            phase=6*a+t*10+s*1.26
            fold=(1.4*sin(phase)+.85*sin(phase*2.1)+3.19*sin(3*a+34*t)*gauss((t-.63)/.24))
            return p+(u*cos(a)+v*sin(a))*(r+fold)+d*3.7*sin(a*2+11*t)*gauss((t-.5)/.37)
        rings.append([section(a) for a in circle(76)])
    begin('Pleated sleeve '+str(s))
    grid(rings,dye,True,True)
    dyed()
    begin('Sleeve • cuff and stitching '+str(s))
    tube(trim,[(*(w-d*armAxis),r) for d,r in [(47,24),(41,28),(36,26),(24,24.4),(18,23),(16,21)]],n=48)
    u=armAxis.cross(Z).normalized();v=armAxis.cross(u)
    for a in circle(66):
        tube(cord,[w-d*armAxis+r*(u*cos(a)+v*sin(a)) for d,r in [(40,27.9),(31,25.5),(23,24.3),(17,22.1)]],.57,5,2)
    tube(plum,[w-18*armAxis+21*(u*cos(a)+v*sin(a)) for a in circle(60)+[tau]],1.12,6,1)
    tube(trim,[rings[11][i] for i in range(76)]+[rings[11][0]],1.1,7,1)
    tube(stitch,[rings[12][i] for i in range(76)]+[rings[12][0]],.63,6,1)
    end()
for s in (-1,1):arm(s)
group('04  /  Open hands')
def open_hand(s):
    w=wrist(s);root=V((13+s*110,-38,504))
    direction=V((-s*.485,-.693,-.526 if s>0 else -.488)).normalized()
    lateral=V((s*.805,-.561,-.138))
    lateral=(lateral-direction*direction.dot(lateral)).normalized()
    normal=direction.cross(lateral)*s
    def pt(u,v,h):
        return w+u*direction+v*lateral+h*normal
    def place(frm):
        return [(*pt(u,v,h),r) for u,v,h,r in frm]
    side='Left' if s>0 else 'Right'
    begin(side+' • carpus and metacarpals')
    tube(skin,[(*(w.lerp(root,.34)),18),(*(w.lerp(root,.21)),17.6),(*w,12.34),(*pt(12,0,0),8.7)],n=26,s=5)
    # layered hand: darker back, warm inner palm and sculpted thenar pad
    palm_shape=[(-9,11,8,-1),(1,17.3,13.7,0),(10,21.1,13.5,.1),(23,23.6,11,0),(34,23.5,9.2,.31),(43,22.6,8.4,1.5),(47,17.4,5.7,1.3),(49,8,2.1,1),(50,1,.31,1)]
    def hand(a,r):
        u,width,depth,z=r
        v=width*cos(a)
        return pt(u,v,z+depth*sin(a)+sin(pi*max(0,u)/50)*(2.5*abs(cos(a))**2-2.1*sin(a)**2))
    for half,m in [(0,palm),(1,skin)]:
        grid([[hand((half+t)*pi,r) for t in steps(34)] for r in curve(palm_shape,5)],m,False,reverse=s<0)
    def hill(c,rad,m,angle):
        frame=Matrix((direction,lateral,normal)).transposed()
        if s<0:frame=frame@Matrix.Diagonal((1,-1,1))
        sphere(m,pt(*c),rad,frame@rot('Z',angle*s),n=25,h=14)
    hill((16,8.6,6.1),(16,11.1,7.6),palm,.42)
    hill((23,-13.5,4.6),(18.4,7.5,5.8),palm,-.2)
    for j,path in enumerate([[(4,-3,11.8,.13),(11,-1.6,11.9,.54),(21,.2,11.8,.68),(28,6,11.1,.56),(32,14,9.5,.1)],[(29,-19,8.1,.06),(31,-13,9.6,.51),(33,-5,9.4,.49),(34,3,9.39,.46),(35,12,9.1,.05)],[(15,-17,8.1,.05),(18,-9,9.5,.35),(24,-2,10.6,.43),(33,6,9.4,.05)]]):
        tube(line,place([(u,v,h-.85,r*.8) for u,v,h,r in path]),n=7,s=4)
    end()
    begin(side+' • opposable thumb, pad and nail')
    thumb=[(10,6,1,7.1),(12,13,7,10.3),(13,20,14,9.1),(16,25,22,8.47),(19,27,30,8.15),(22,27,34,7.2),(24,27,36.7,5.16),(25,27,38.3,2.1),(25.2,27,38.68,.35)]
    tube(palm,place(thumb),n=20,s=5)
    hill((21.5,33.6,32),(4.5,1.51,5.46),nail,.18)
    tube(line,place([(22.8,18,23,.07),(24.4,21,22,.39),(24.1,25,22,.11)]),n=7)
    end()
    for j,(base,length,spread,rad) in enumerate([(16.25,39,5.6,6.09),(5.3,46,1.42,5.89),(-5.64,40,-1.75,5.57),(-16,32,-5.27,4.94)]):
        begin(side+' • '+['Index','Middle','Ring','Little'][j])
        def ph(t):
            return (40+length*t,base+spread*t,1.61+(2.4 if j!=1 else 1.3)*t+7.09*t*t*t+1.1*abs(j-1))
        nodes=[(*ph(-.132),rad*.15),(*ph(-.08),rad*.9)]+[(*ph(t),rad*k) for t,k in [(0,1.19),(.18,1.07),(.38,.97),(.47,1.02),(.61,.9),(.76,.93),(.89,.92),(.971,.65),(1.,.32),(1.012,.009)]]
        # Separate tonal transitions on the volar pads and dorsal sides.
        def pad(a,r):
            u,v,h,w=r
            return pt(u,v+cos(a)*w,h+sin(a)*w)
        for half,m in [(0,palm),(1,warm)]:
            grid([[pad((pi-.64)*t+.32,p) if half==0 else pad(pi-.32+(pi+.64)*t,p) for t in steps(14)] for p in curve(nodes,4)],m,False,reverse=s<0)
        for junc in [0,-1]:
            ring=[pad((pi-.64)*t+.32,nodes[junc]) for t in steps(14)[:-1]]+[pad(pi-.32+(pi+.64)*t,nodes[junc]) for t in steps(14)[:-1]]
            first=len(verts)
            verts.extend(tuple((xf@p)*U) for p in ring)
            face=tuple(range(first,len(verts)))
            faces.append(face[::-1] if (junc==0)==(s==1) else face)
            ids.append(idx(warm))
        for t in (.25,.55):
            u,v,h=ph(t)
            tube(line,place([(u+.62,v-rad*.75,h+.58*rad,.14),(u-.52,v,h+rad*.97,.38),(u+.42,v+rad*.78,h+.58*rad,.09)]),n=6)
        # Nail follows the opposite face of the curved distal phalanx.
        def nailplate(a,t):
            u,v,h,w=blend(nodes,6.82+1.99*t)
            theta=(2*a-1)*.755*(.75+.22*sin(pi*t))
            delta=.34*sin(pi*t)*sin(pi*a)-.09
            return pt(u,v+(w+delta)*sin(theta),h-(w+delta)*cos(theta))
        grid([[nailplate(i,t) for i in steps(8)] for t in steps(7)],nail,False,reverse=s<0)
        end()
for s in [-1,1]:open_hand(s)

# One continuous spatial field shared by the wrist, the palm and its
# overlapping pads. Units here are the original hand construction units.
def smooth(lo,hi,value):
    a=min(1.,max(0.,(value-lo)/(hi-lo)))
    return a*a*(3-2*a)

def tone_hand(s):
    w=wrist(s)
    direction=V((-s*.485,-.693,-.526 if s>0 else -.488)).normalized()
    lateral=V((s*.805,-.561,-.138))
    lateral=(lateral-direction*direction.dot(lateral)).normalized()
    normal=direction.cross(lateral)*s
    side='Left' if s>0 else 'Right'
    back,light=color('5e3625'),color('a46643')
    patches=[]
    lengths={'Index':(39,2.4,0),'Middle':(46,1.3,1.1),
             'Ring':(40,2.4,1.1),'Little':(32,2.4,2.2)}
    for obj in batches.objects:
        if not obj.name.startswith(side+' • '):continue
        part=obj.name.split(' • ')[1]
        me=obj.data
        # Keep nail and crease surfaces unchanged. Share a single material
        # across both halves, rather than tinting Umber on face and neck.
        old=list(me.materials)
        slots=[p.material_index for p in me.polygons]
        used=[]
        remap=[]
        for m in old:
            m=palm if m in (skin,palm,warm) else m
            if m not in used:used.append(m)
            remap.append(used.index(m))
        me.materials.clear()
        for m in used:me.materials.append(m)
        me.polygons.foreach_set('material_index',[remap[i] for i in slots])
        attr=me.color_attributes.new(name='HandTone',type='FLOAT_COLOR',domain='POINT')
        shades=[]
        for point in me.vertices:
            d=point.co/U-w
            u,v,h=d.dot(direction),d.dot(lateral),d.dot(normal)
            # Cambered outer edge, warm thenar, fade toward dorsal wrist.
            plane=1.15+1.8*(v/23.)**2+1.1*smooth(27,46,u)
            volar=smooth(-8.,9.5,h-plane)*smooth(-9.,13.,u)
            # Opposition turns the volar side of the thumb toward the index.
            # Blend only after leaving the shared thenar pad.
            roll=smooth(10.,24.,h)*smooth(8.,19.,v)
            inner=smooth(-7.,8.,.82*(25.6-v)+.57*(u-18.))
            val=volar*(1-roll)+(.075+.91*inner)*roll
            if part in lengths:
                length,tilt,lift=lengths[part]
                t=min(1.,max(0.,(u-40.)/length))
                axis=1.61+tilt*t+7.09*t**3+lift
                radius=5.8-1.05*t
                cushion=smooth(-1.,.94,(h-axis)/radius)
                finger=.08+.12*t+.79*cushion
                fade=smooth(37.,52.,u)
                val=val*(1-fade)+finger*fade
            shades.extend([a+(z-a)*val for a,z in zip(back,light)]+[1.])
        attr.data.foreach_set('color',shades)
        # Coincident seam vertices from the two parametric half rings get
        # the same shading normal. No welding, no change in geometry.
        pairs={}
        for pt in me.vertices:
            key=tuple(round(x*1000000) for x in pt.co)
            pairs.setdefault(key,[]).append(pt.index)
        normals=[v.normal.copy() for v in me.vertices]
        for ids0 in pairs.values():
            if len(ids0)!=2:continue
            i,j=ids0
            if normals[i].dot(normals[j])>.8:
                normals[i]=normals[j]=(normals[i]+normals[j]).normalized()
        bare=set(i for p in me.polygons if me.materials[p.material_index]==palm for i in p.vertices)
        other=set(i for p in me.polygons if me.materials[p.material_index]!=palm for i in p.vertices)
        assert not (bare & other)
        # A GLB exporter can attach COLOR_0 to every primitive in the same
        # mesh. Multiplying by white preserves nails and crease base factors.
        for i in other:attr.data[i].color=(1.,1.,1.,1.)
        patches.append((me,normals,bare))
    # The original wrist, thenar mound, thumb and finger roots use separate
    # intersecting shells. Blend only their lighting normals in a narrow
    # band, never the nail plates, crease tubes, cuff, or vertex positions.
    from mathutils.kdtree import KDTree
    points=[]
    for me,normals,bare in patches:
        for i in sorted(bare):
            d=me.vertices[i].co/U-w
            u,h=d.dot(direction),d.dot(normal)
            if u>53 or h>26 or u < -17:continue
            weight=1-smooth(37,48,u)
            weight*=smooth(-16,-6,u)*(1-smooth(14,23,h))
            points.append((d,normals[i],weight,normals,i))
    kd=KDTree(len(points))
    for j,(d,*_) in enumerate(points):kd.insert(d,j)
    kd.balance()
    for d,n,weight,normals,i in points:
        if weight<.01:continue
        blended=V((0,0,0))
        for _,j,r in kd.find_range(d,6.8):
            other=points[j][1]
            blended+=other*((1-(r/6.8)**2)**2*smooth(-.15,.64,other.dot(n)))
        if blended.length>.1:
            normals[i]=n.lerp(blended.normalized(),.94*weight).normalized()
    for me,normals,bare in patches:
        me.normals_split_custom_set_from_vertices(normals)
        me.update()

for s in (-1,1):tone_hand(s)
palmtree=palm.node_tree
tone=palmtree.nodes.new('ShaderNodeVertexColor')
tone.layer_name='HandTone'
palmtree.links.new(tone.outputs['Color'],palmtree.nodes['Principled BSDF'].inputs['Base Color'])

group('05  /  Black denim')
begin('Five-pocket jeans • waistband and fly')
lathe(jeans,[(335,0,-1,6,27),(339,0,0,33,36),(347,0,0,68,42),(361,0,0,82,47),(380,0,0,76,43),(394,0,0,72,40)],n=72)
tube(seam,[(0,-30,337),(0,-42,345),(0,-47,361),(0,-43,374)],2)
tube(thread,[(2,-36,339),(2,-46,351),(2,-48,365),(2,-44,373)],.48)
tube(thread,[(3,-48,355),(11,-48,358),(17,-47,367),(17,-47,379)],.59)
end()
for s in [-1,1]:
    begin('Trouser • '+str(s))
    leg=[(42,80,0,30,36),(48,80,0,31,36),(57,80,2,30,33),(66,79,1,32,31),(73,80,2,30,29),(87,80,0,32,32),(107,78,0,34,33),(136,77,-3,34,34),(174,77,-6,32,32),(197,78,-12,31,32),(215,77,-13,35,35),(232,73,-13,34,36),(263,68,-10,35,37),(312,54,-4,40,40),(339,44,0,43,42),(358,40,0,42,42),(374,37,0,39,37),(391,34,0,38,36)]
    def pant(z,x,y,w,d,a,t=0):
        cave=gauss((z-73)/32);knee=gauss((z-195)/34);groin=gauss((z-319)/24)
        k=3.73*cave*min(1,max(0,(z-52)/10))*sin(z*.32+2.6*sin(2*a)+s*.8)+3.84*knee*sin(z*.15+3*sin(a+.44))+1.92*groin*sin(z*.31+2.2*cos(a+.9))
        k+=(1.21*sin(a*6+z*.04)+.83*cos(a*10-z*.03))
        return V((s*x-7*(1-z/365)+(w+k)*sin(a),y-(d+k)*cos(a),z+1.7*cave*sin(3*a+.1*z)+2.5*knee*sin(a)))
    lathe(jeans,leg,68,6,pant)
    def legpt(z,a,d=0):
        _,x,y,w,h=pick(leg,z)
        return pant(z,x,y,w,h,a)+V((d*sin(a),-d*cos(a),0))
    for a in [s*1.53,-s*1.48]:
        top=376 if a*s>0 else 330
        tube(seam,[legpt(48+(top-48)*t,a,.13) for t in steps(112)],1.47,7,1)
        tube(thread,[legpt(48+(top-48)*t,a+.049,.87) for t in steps(112)],.42,5,1)
    for z,w,m in [(44,1.71,seam),(50,.65,thread)]:
        tube(m,[legpt(z,a,.77) for a in circle(55)+[tau]],w,7,1)
    tube(thread,[legpt(368-15*sin(t*pi*.64),s*(.23+t*1.25),1.35) for t in steps(16)],.65,6,1)
    # two back patch pockets with double stitching
    def pocket(t,v,d=2):
        pt=legpt(322+8*abs(t*2-1)+v*(51-7*abs(2*t-1)),pi+s*(t-.45)*1.13,d)
        pt.y=max(pt.y,44+d-9*(t-.69)**2-10*(1-v)**2)
        return pt
    grid([[pocket(t,v) for t in steps(20)] for v in steps(16)],seam,False,reverse=s<0)
    for side in [0,1]:
        grid([[pocket(side,t)-Y*14*u for u in steps(3)] for t in steps(18)],seam,False,reverse=bool(side))
        grid([[pocket(t,side)-Y*14*u for t in steps(18)] for u in steps(3)],seam,False,reverse=bool(side))
    for v in [0,.062]:
        tube(thread,[pocket(t,v,2.76) for t in steps(20)],.49,6,1)
    for t in [.04,.96]:tube(thread,[pocket(t,v,2.8) for v in steps(20)],.51,6,1)
    tube(thread,[pocket(t,.72-.19*sin(t*pi),2.7) for t in steps(18)],.64,6,1)
    end()
group('06  /  White sneakers')
for s in [-1,1]:
    xf=pose((s*80-6,0,0),('Z',s*(.35 if s<0 else .77)))
    begin('Leather and rubber • '+str(s))
    def shoe(z,x,y,w,d,a,t=0):
        return (x+w*math.copysign(abs(sin(a))**.73,sin(a))*(1+.086*cos(a)),y-d*math.copysign(abs(cos(a))**.84,cos(a)),z)
    lathe(gum,[(0,0,-20,25,55),(1,0,-20,28,58),(4,0,-20,28,58)],64,3,shoe)
    lathe(sole,[(2,0,-20,28,58),(4,0,-20,29,59),(12,0,-20,29,59),(15,0,-20,28,58),(16,0,-20,27,57)],64,3,shoe)
    for z,m,r in [(6,canvas,.84),(13,gum,.48)]:
        tube(m,[shoe(z,0,-20,29.2,59.2,a) for a in circle(64)+[tau]],r,7,1)
    upper=[(13,0,-20,28,57),(18,0,-19,28,56),(25,0,-15,27,51),(31,0,-7,26,42),(42,0,-1,23,29),(55,0,1,21,25)]
    lathe(canvas,upper,60,5,shoe)
    cap=[]
    for v in steps(12):
        row=[]
        for i in steps(30):
            a=2*i-1
            row.append((26*a,-49-28.4*sqrt(max(.001,1-a*a))*cos(v*1.47),14+17*sqrt(max(.001,1-a*a))*sin(v*1.47)))
        cap.append(row)
    grid(cap,canvas,False)
    for q in [-1,1]:
        tube(sole,[(q*24,-48,15),(q*26,-37,24),(q*25,-19,35),(q*22,-8,48)],1.3)
        tube(gum,[shoe(z,0,y,w+.27,d,q*a) for z,y,w,d,a in [(16,-20,28,56,1.13),(18,-19,28,56,1.46),(25,-15,27,51,1.82),(30,-8,26,44,2.13)]],.58)
    for j in range(4):
        y=-47+j*6.55;z=30+j*4.4
        for q in [-1,1]:
            x=q*(14-.83*j)
            sphere(zipper,(x,y,z),(3.6,3.1,2.1),n=12,h=8)
            sphere(gum,(x,y-1,z+1.1),(2.45,2,1.31),n=12,h=6)
        sign=(-1)**j
        tube(tape,[(sign*(16-.82*j),y,z),(.5*sign*16,y-2,z+4),(0,y-.3,z+5),(-sign*(16-.82*j),y+2,z+1)],1.96,9,4)
    end()
xf=I

# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=5 if final else 3
sc.cycles.device='CPU'
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.denoising_use_gpu=False
sc.render.use_stamp=False
for option in sc.render.bl_rna.properties.keys():
    if option.startswith('use_stamp_'):setattr(sc.render,option,False)
sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.85,.78,.87,1);nw[1].default_value=.31
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'Khaby.glb'),export_format='GLB',export_yup=True,export_texcoords=False,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
for m,g in fabrics:
    tree=m.node_tree; nodes=tree.nodes; link=tree.links.new
    p=nodes['Principled BSDF'].inputs
    v=nodes.new('ShaderNodeTexCoord').outputs['Object']
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=189 if m!=skin else 240
    noise.inputs['Detail'].default_value=3.5;link(v,noise.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB');link(noise.outputs['Fac'],mix.inputs[0])
    for k,mul in [(1,1-.84*g),(2,1+1.15*g)]:mix.inputs[k].default_value=tuple(c*mul for c in m.diffuse_color[:3])+(1,)
    link(mix.outputs[0],p['Base Color'])
    if m==palm:
        # Grain modulates the same colour as the exported vertex data.
        for k,mul in [(1,1-.84*g),(2,1+1.15*g)]:mix.inputs[k].default_value=(mul,mul,mul,1.)
        mod=nodes.new('ShaderNodeMixRGB');mod.blend_type='MULTIPLY';mod.inputs[0].default_value=1.
        link(tone.outputs[0],mod.inputs[1]);link(mix.outputs[0],mod.inputs[2])
        link(mod.outputs[0],p['Base Color'])
    grain=nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=580;grain.inputs['Detail'].default_value=2;link(v,grain.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.29*g;bump.inputs['Distance'].default_value=.00055
    link(grain.outputs['Fac'],bump.inputs['Height']);link(bump.outputs[0],p['Normal'])
dye.diffuse_color=(*color('785680'),1)
tree=dye.node_tree
no=tree.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=127;no.inputs['Detail'].default_value=5
tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['Object'],no.inputs['Vector'])
mix=tree.nodes.new('ShaderNodeMixRGB');mix.blend_type='OVERLAY';mix.inputs[0].default_value=.42
tree.links.new(vertex.outputs[0],mix.inputs[1]);tree.links.new(no.outputs[0],mix.inputs[2])
tree.links.new(mix.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
studio=b.data.collections.new('90    /    Photography • excluded from GLB');sc.collection.children.link(studio)
def add(label,data,loc):
    o=b.data.objects.new(label,data);studio.objects.link(o);o.location=loc;return o
def aim(o,target):
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,loc,pow,size,c):
    data=b.data.lights.new(name,'AREA');o=add(name,data,loc)
    data.energy=pow;data.shape='DISK';data.size=size;data.color=c
    aim(o,(0,0,1.06))
lamp('Key',(2.4,-3.3,4.4),364,2.62,(1,.84,.72))
lamp('Fill',(-2,-3,1.55),90,2.55,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),352,1.67,(1,.54,.26))
lamp('Crown',(1.8,2.3,3.6),205,2.5,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','d3acaa',.87))
add('Seamless',floor,(0,0,-.00035))
cam=add('Portrait',b.data.cameras.new('Lens'),(0,0,0));sc.camera=cam;cam.data.type='ORTHO'
def portable_ui():
    # Stock startup screens may retain a local Documents directory in an
    # inactive file selector. Clear only that directory string in the
    # 4.5.18 uncompressed FileSelectParams block; keep offsets and size.
    import struct, re
    path=D/'Khaby.blend'
    blob=bytearray(path.read_bytes())
    assert blob[:9]==b'BLENDER-v'
    offset=12
    while offset+24<=len(blob):
        tag,size=struct.unpack_from('<4sI',blob,offset)
        start=offset+24
        if tag==b'DATA' and size==2088 and blob[start:start+20]==b'Save As Blender File':
            at=start+96
            if re.match(rb'[A-Za-z]:[\\/]',blob[at:at+3]):
                stop=blob.index(0,at,at+1024)
                blob[at:stop]=b'//'.ljust(stop-at,b'\0')
        offset=start+size
    assert offset==len(blob)
    assert not re.search(rb'(?i)[a-z]:[\\/]users[\\/]',blob)
    path.write_bytes(blob)
def view(name,deg,high,center,scale,w,h,save=False):
    a=math.radians(deg);tar=V(center)*U
    cam.location=tar+V((8*sin(a),-8*cos(a),high));aim(cam,tar)
    cam.data.ortho_scale=scale*U
    sc.render.resolution_x=w;sc.render.resolution_y=h
    folder=D if final else D/'studies'
    folder.mkdir(exist_ok=True)
    sc.render.filepath=str(folder/(name+'.png'))
    if save:
        for screen in b.data.screens:
            for ar in screen.areas:
                if ar.type=='VIEW_3D':
                    ar.spaces.active.region_3d.view_perspective='CAMERA'
                    ar.spaces.active.overlay.show_overlays=False
                    ar.spaces.active.shading.color_type='MATERIAL'
        sc.render.filepath='//Studio.png'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Khaby.blend'))
        portable_ui()
        sc.render.filepath=str(D/(name+'.png'))
    if MODE!='model':b.ops.render.render(write_still=True)
if MODE=='head':
    view('study_face',8,.59,(36,-64,736),190,520,520)
    view('study_profile',74,.3,(36,-64,736),205,390,390)
elif MODE=='hands':
    view('study_bust',10,.79,(18,-101,615),431,585,686)
    view('study_hands',-5,2.1,(19,-185,480),287,710,394)
    view('study_back',-152,.62,(10,-20,586),506,428,530)
elif MODE=='fit':
    view('study_full',10,.73,(6,-55,411),908,560,868)
    view('study_hand2',3,1.2,(19,-175,492),285,640,365)
    view('study_left',89,.29,(0,-73,411),913,498,764)
    view('study_rear',180,.6,(0,0,411),924,482,728)
elif MODE=='finish':
    view('study_final',10,.71,(7,-68,412),903,670,1030)
    view('study_grip',-38,1.1,(21,-175,498),302,534,305)
    view('study_hem',146,1.41,(0,0,242),535,420,640)
elif MODE=='digits':
    view('study_digits',90,.17,(17,-177,487),190,566,352)
    view('study_palms',16,.93,(20,-170,492),270,598,332)
elif MODE=='check_side':
    sc.cycles.samples=4
    view('SideCheck',90,.17,(17,-177,487),190,700,434)
elif MODE=='hands8':
    sc.cycles.samples=7
    view('SideHands',90,.17,(17,-177,487),190,940,584)
    view('OpenHands',16,.93,(20,-170,492),270,1024,566)
    view('ObliqueHands',-38,1.1,(21,-175,498),302,930,534)
elif final:
    view('Studio',10,.71,(7,-68,412),903,1000,1500,True)
    view('Portrait',5,.82,(19,-88,622),472,1152,1056)
    sc.cycles.samples=4
    view('Front',0,.4,(8,-65,412),904,840,1260)
    view('Profile',90,.36,(0,-75,412),910,840,1260)
    view('Back',180,.5,(4,-12,412),910,840,1260)
else:
    raise ValueError('Use -- final, head, hands, fit, digits or finish')
