"""Curry • Night night · static collectible. Blender 4.5 LTS, background process only.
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
U=.002365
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
skin=paint('Caramel','b76d42',.54,0,.13)
warm=paint('Cheek','ad5e40',.56)
crease=paint('Soft contour','80452f',.64)
deep=paint('Deep crease','482318',.61)
lip=paint('Upper lip','83402f',.52)
rose=paint('Lower lip','b75e4c',.44)
ink=paint('Lash','2c1916',.5)
hair=paint('Soft black','241715',.64)
lock=paint('Coffee','32201a',.59)
fade=paint('Temple','4b3325',.71)
beard=paint('Beard','30201b',.76,0,.4)
nail=paint('Nail','d99879',.51)
rim=paint('Piping','e0d9ce',.65,0,.11)
white=paint('Twill lettering','fcf6e8',.61,0,.13)
red=paint('Scarlet','c62232',.61,0,.21)
navy=paint('Midnight mesh','202441',.79,0,.34)
seam=paint('Seam','14162c',.78,0,.26)
rib=paint('Elastic','282942',.73,0,.21)
legging=paint('Stretch knit','222339',.66,0,.17)
flat=paint('Flatlock','34324a',.73)
sole=paint('Foam','f9eddb',.55)
gum=paint('Tread','c9b098',.76)
shoe=paint('Leather','f4eae1',.39)
panel=paint('Navy insert','29304d',.47)
accent=paint('Crimson insert','c42a2c',.38)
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
    if objname.startswith(('USA','Four','CURRY')):
        unique={};lut=[]
        for p in verts:lut.append(unique.setdefault(tuple(round(q,8) for q in p),len(unique)))
        mesh.from_pydata(list(unique),[],[tuple(lut[i] for i in f) for f in faces])
    elif objname.startswith(('Resting','Smile','Uppers')):
        # Collapse coincident edge endpoints at patch tips into triangle fans.
        unique={};lut=[]
        for p in verts:lut.append(unique.setdefault(p,len(unique)))
        polygons=[tuple(dict.fromkeys(lut[i] for i in f)) for f in faces]
        assert min(map(len,polygons))>=3
        mesh.from_pydata(list(unique),[],polygons)
    else:mesh.from_pydata(verts,[],faces)
    for m in mats: mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',ids)
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    mesh.update()
    o=b.data.objects.new(objname,mesh);batches.objects.link(o)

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

def patch(m,fn,u=26,v=9):
    grid([[fn(i,j) for i in steps(u)] for j in steps(v)],m,False)
def spow(x,e):return math.copysign(abs(x)**e,x)
def section_axis(points,i):
    return (V(points[min(len(points)-1,i+1)][:3])-V(points[max(0,i-1)][:3])).normalized()

# Head • local Z is the bridge of the nose, local -X is the resting cheek.
group('01   /   Expression')
head=pose((-51,-40,737),('Z',.075),('Y',-.488),('X',-.048))
xf=head
begin('Face • cheek and chin planes')
profileH=[(-54,3,-23,6),(-52,13,-22,16),(-47,23,-16,27),(-39,30,-9,35),(-27,36,-4,42),(-14,39,-1,45),(-3,40.6,.5,46),(10,40,2,46),(26,39,3,46),(36,36,4,44),(44,30,5,37),(51,18,5,23),(54,1,5,2)]
def relief(x,z):
    ax=abs(x)
    def f(c,h,w,d):return gauss((ax-c)/w)*gauss((z-h)/d)
    return (5.1*f(23,-12,13,11)-3.8*f(17,1,12,9)+3.5*f(16,11,16,6)
            +2.15*f(17,-1,9,3.7)+1.6*f(17,-5,11,3.4)
            +7.4*f(0,-3,5.2,16)+12.25*f(0,-14,8.25,6.3)+6.7*f(8.8,-15,4.26,4.3)
            +3.7*f(0,-25,17,10)+2*f(4,-20,2.7,4)-1.44*f(0,-37,9,2.3)
            +2.4*f(0,-43,14,6)-2*f(20,-21,3.7,3.3)
            -1.4*f(17-.61*(z+17),-17,1.43,6)
            -.61*sum(f(0,h-.004*x*x,22,.83) for h in (21,25,29)))
def fy(x,z):
    _,w,cy,d=pick(profileH,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
def facepoint(a,z,r=0):
    _,w,cy,d=pick(profileH,z)
    return V(((w+r)*sin(a),cy-(d+r)*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z))
grid([[facepoint(a,-54+108*t) for a in circle(166)] for t in steps(151)],skin,True,True)
end()
def trace(m,p,offset=.43,n=8,flat=.68,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(p,s)],s=1,n=n,axis=Y,flat=flat)
begin('Ears • raised helix')
for s in [-1,1]:
    sphere(skin,(s*40,0,-10),(8,6,14.2),rot('Y',s*.32),22,15)
    sphere(warm,(s*41,-5,-9),(5.8,1.97,10.4),rot('Y',s*.34))
    sphere(crease,(s*41.1,-6.8,-9.4),(3.49,1.12,5.45))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(36,-6,-4,1),(39,-6,2,1.87),(45,-5,3,2.1),(48,-4,-3,2.1),(47,-4,-12,1.88),(43,-4,-19,2.24),(38,-4,-20,1.65)]],n=10)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(39,-7,-15,2.1),(42,-8,-11,1.5),(41,-8,-6,1.2),(44,-8,-3,.2)]])
    sphere(skin,(s*37,-8.4,-11.5),(2.15,2.1,2.5))
end()
begin('Resting eyelids and lashes')
for s in [-1,1]:
    def lid(t,v=0):
        x=s*(6.8+21.4*t)
        z=.45+1.49*t-2.69*sin(t*pi)+v*sin(pi*t)**.71
        return (x,fy(x,z)-.5-sin(pi*t)**.8*(1.65+1.63*sin(v*.61)),z)
    patch(skin,lambda i,j:lid(i if s>0 else 1-i,5.13*j),27,9)
    tube(ink,[(*lid(t),.07+.77*sin(pi*t)**.51) for t in steps(25)],n=9,s=1)
    trace(skin,[(s*6.5,.37,.05),(s*13,-2.7,.92),(s*21,-2.42,1.11),(s*26,.06,.38),(s*29,2,.08)],.51)
    trace(warm,[(s*8,-.1,.02),(s*14,-4,.44),(s*21,-4.3,.4),(s*27,-1.55,.04)],.25)
    trace(crease,[(s*7.4,2.35,.1),(s*13,4.81,.34),(s*20,5.12,.49),(s*26,3.15,.12)],.26)
    for j in range(2):
        trace(warm,[(s*26,1.31,.05),(s*29,1.1-1.56*j,.28),(s*32,1.8-2.6*j,.03)],.25,6)
    trace(deep,[(s*4.5,-16.3,.06),(s*6.3,-16.06,.91),(s*8.3,-16.45,1.1),(s*10.1,-17.1,.08)],.67)
    trace(crease,[(s*11,-12,.08),(s*12.46,-15,.47),(s*11.21,-17.19,.32),(s*9.8,-18,.06)],.31)
    trace(crease,[(s*13,-12.3,.05),(s*17,-16,.45),(s*20.6,-20,.61),(s*21.7,-24,.05)],.38)
    trace(skin,[(s*14,-11,.05),(s*19,-15,.88),(s*22.5,-21,.78),(s*22.7,-23,.05)],.18)
    for j in range(6):
        x=s*R(23,29);z=R(-12,-6)
        sphere(warm,(x,fy(x,z)-.025,z),R(.09,.235),n=5,h=3)
end()
begin('Brows • tapered')
for s in [-1,1]:
    def brow(t):
        return blend([(7,11,.39),(10,12,2.45),(17,13.19,2.71),(23,12.57,2.24),(30,8.38,.1)],4*t)
    trace(lock,[(s*x,z,r) for x,z,r in [brow(t) for t in steps(21)]],1.13,10,.48,1)
    for j in range(22):
        x,z,r=brow(j/22);dz=R(-.51,.51)
        trace(hair,[(s*(x-1),z-r*.73+dz,.045),(s*x,z+.17+dz,.34),(s*(x+2.57),z+r*.74+dz,.05)],2.16,5,.61,2)
end()
begin('Smile • compressed lip contours')
def smile(t,v,high):
    x=t*19.5
    mid=-27.4+5.43*t*t+.57*sin(3.7*t)-.54*gauss(t/.19)
    w=(1-t*t)**.72
    z=mid+v*w*((3.82+.83*gauss((abs(t)-.31)/.24)) if high else -5.3)
    return V((x,fy(x,z)-w*(2.41*(1-v)+2.68*sin(pi*v)**.86)-.24,z))
for high,m in [(True,lip),(False,rose)]:
    patch(m,lambda i,j:smile(2*i-1,j if high else 1-j,high),46,11)
tube(deep,[(*(smile(i*2-1,0,True)-Y*.39),.18+.63*sin(pi*i)**.5) for i in steps(45)],n=8,s=1)
for s in [-1,1]:
    trace(deep,[(s*17,-22.53,.14),(s*19,-21.3,.94),(s*20,-22.28,.04)],.51)
end()

group('02   /   Hair and stubble')
def hairline(a):
    u=abs(atan2(sin(a),cos(a)))
    return pick([(0,38),(.48,37.3),(.86,32.5),(1,26),(1.25,13),(1.53,5),(1.86,4),(2.24,-4),(pi,-10)],u)[1]
def cap(a,t):
    z0=hairline(a); z=z0+(53.94-z0)*sin(t*pi/2)
    nr=V((sin(a),-cos(a),max(0,z-26)*.058)).normalized()
    return facepoint(a,z)+nr*(.41+min(1,t*3.1)*4.17+.61*sin(44*a+t*27)*sin(44*t))
begin('Crop • faded sides')
for m,lo,hi in [(fade,0,.072),(lock,.072,.18),(hair,.18,1)]:
    grid([[cap(a,lo+(hi-lo)*t) for a in circle(110)] for t in steps(16)],m)
end()
# Fade to the skin tone along the nape while preserving the front hairline.
fademat=paint('Nape • graduated fade','ffffff',.72)
fade_node=fademat.node_tree.nodes.new('ShaderNodeVertexColor')
fade_node.layer_name='Fade'
fademat.node_tree.links.new(fade_node.outputs[0],fademat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
fademat.diffuse_color=(*color('72432b'),1)
begin('Crop • nape gradient')
tones=[]
def nape(a,t):
    falloff=sin(pi*(a-1.34)/(tau-2.68))**2
    z=hairline(a)-(.076+11.3*falloff)*(1-t)
    tone=(1-(1-t)**2)*(.32+.68*min(1,falloff*6))
    rgb=V(color('b76d42')).lerp(V(color('442a1e')),tone)
    tones.extend((*rgb,1))
    return facepoint(a,z,.106+t*.41)
grid([[nape(1.34+i*(tau-2.68),t) for i in steps(77)] for t in steps(10)],fademat,False)
nape_object=end()
ramp=nape_object.data.color_attributes.new(name='Fade',type='FLOAT_COLOR',domain='POINT')
ramp.data.foreach_set('color',tones)
nape_object.data.update()
begin('Crop • short coiled waves')
for j in range(26):
    t=(j+.51)/23;num=max(5,int(66*cos(t*1.48)))
    for i in range(num):
        a=tau*(i+R(-.29,.29)+j*.41)/num; tt=max(.008,t+R(-.02,.02))
        p=cap(a,tt);r=R(1.57,2.3)*min(1,.34+tt*4.4)
        m=rng.choice([lock,hair,hair]) if tt>.148 else rng.choice([fade,lock])
        sphere(m,p,(r*1.43,r*.96,r*.87),rot('Z',a+.51)@rot('Y',.43),n=7,h=4)
        if i%3==0 and tt>.13:
            tube(m,[(*(p+rot('Z',a)@V((r*cos(k),-r*.67,r*sin(k)))),.47) for k in [v*4.48 for v in steps(6)]],s=1,n=5)
end()
def beardpoint(a,t,extra=0):
    u=abs(a)
    upper=pick([(0,-34.1),(.24,-35),(.48,-29.5),(.81,-24.9),(1.14,-18),(1.27,-10),(1.36,-3),(1.52,-18)],u)[1]
    lower=-53.9+u**3*6.2
    z=lower+t*(upper-lower)
    off=(1.72+2.2*gauss(a/.64))*(1-.93*t*t)+extra+.24*sin(32*a+t*3)*sin(pi*t)
    return facepoint(a,z,off)-Z*((3.65-1.39*u)*max(0,1-t)**1.8)
begin('Beard • taper and chin')
grid([[beardpoint(1.49*(2*i-1),t) for i in steps(102)] for t in steps(25)],beard,False)
for j in range(299):
    a=R(-1.44,1.44);v=R(.01,.96)
    q=R(-.073,.068)
    tube(rng.choice([lock,hair,beard,fade]),[(*beardpoint(a+q*t+.014*sin(t*6),v+(1.06-v)*t,.51*sin(pi*t)),.028+R(.22,.44)*sin(t*pi)) for t in steps(5)],s=1,n=5)
end()
begin('Moustache • fine strokes')
for s in [-1,1]:
    def st(t):
        x,z,r=blend([(1.04,-21.6,.41),(4,-20.95,1.7),(9.3,-20.88,1.88),(14,-20.25,1.42),(18,-20.35,.63),(20.4,-23.72,.77),(21,-26.4,.08)],6*t)
        return x*s,z,r
    trace(beard,[st(t) for t in steps(30)],1.36,9,.58,1)
    for i in range(29):
        x,z,r=st(i/29)
        trace(rng.choice([lock,hair,beard]),[(x-s*1.32,z+r,.035),(x,z,.29),(x+s*2.52,z-r,.05)],2.18,5,.67,2)
    trace(lock,[(s*1.6,-33.9,.15),(s*2.1,-35.56,1.67),(s*3,-38,.46)],1.47)
end()
xf=I

# Contact plane comes from the final surface of the right cheek.
portrait=list(sc.objects)
N=V((-.677,-.559,-.471)).normalized()
F=V((-.724,.173,.673));F=(F-N*N.dot(F)).normalized()
W=N.cross(F).normalized()
forehead=b.data.objects['Face • cheek and chin planes']
contact=max((v.co/U for v in forehead.data.vertices),key=lambda p:p.dot(N))
# Part the hairs in the pressure patch without disturbing the bare cheek.
for o in portrait:
    if o.name.startswith('Beard'):
        for vtx in o.data.vertices:
            above=(vtx.co/U-contact).dot(N)
            if above>-.52:
                vtx.co-=N*U*(above+.52-.42*(1-exp(-(above+.52)/.42)))
        o.data.update()
def plane(u,v,h):
    return contact+F*(u-32)+W*(v-1.5)+N*h
print('Check resting tangent',contact,'head local',head.inverted()@contact,'wrist',plane(0,0,7),flush=True)
group('03   /   Night night')
def hand(s):
    # +1 is the player's right hand. The left dorsum rests against the cheek.
    name='Right' if s==1 else 'Left'
    offset=14.37
    def pt(u,v,h):return plane(u,v,offset+s*h)
    begin(name+' • palm and wrist')
    # Palm extents towards the face taper to a smooth tangent at (33,4).
    shape=[(-13,7,4,7),(-8,11,8,9.7),(-2,12.4,8.23,9.2),(5,13.4,8.02,8.77),(14,16.11,7.66,7.84),(25,17.85,7.48,7.59),(32,17.81,7.48,7.59),(39,17.38,6.41,6.51),(43,14.68,4.9,5.14),(46,7,2.3,4.3),(47,1,.5,3.9)]
    def surface(r,a):
        u,w,d,h=r
        v=w*spow(cos(a),.76)
        level=h+d*spow(sin(a),.79)
        if sin(a)>0 and s<0:level=min(level,14.35-.003*(u-32)**2-.006*(v-1.5)**2)
        return pt(u,v,max(.021,level))
    grid([[surface(r,a) for a in circle(42)] for r in curve(shape,5)],skin,True,True,reverse=s<0)
    end()
    begin(name+' • thumb and pad')
    path=[(9,5,7,6.1),(15,11,7.2,6.63),(24,16,7.61,6.41),(31,18.67,6.97,5.31),(38,20,5.94,4.9),(43,19.81,5.35,4.43),(46,19.1,5.11,3.14),(47.2,19,5.2,.09)]
    tube(skin,[(*pt(u,v,h),r) for u,v,h,r in path],n=17,s=4)
    patch(nail,lambda i,j:pt(37.84+j*7.28,19.73+4.84*sqrt(1-((i-.5)*1.26)**2)-j*j*.94,5.7+(2*i-1)*2.88*(.77+.22*sin(pi*j))),9,8)
    end()
    for i,(v,length,w,spread) in enumerate([(12.84,33.8,4.66,.47),(4.09,38.41,4.65,.11),(-4.94,35.6,4.38,-.64),(-13,28.1,3.84,-.42)]):
        begin(name+' • '+['index','middle','ring','little'][i])
        joints=[(-.14,.76),(0,1.28),(.21,1.09),(.35,.986),(.46,1.04),(.57,.93),(.69,.963),(.77,.91),(.874,.952),(.945,.79),(.986,.47),(1.002,.05)]
        def finger(t,r,a,e=0):
            u=38+(length+s*.66)*t-abs(i-1)*.67
            b=v+spread*t+.25*sin(t*pi)*s
            h=w*r+.035+.24*sin(pi*t)**2
            return pt(u,b+(w*r+e)*cos(a),h+(w*r+e)*sin(a))
        grid([[finger(t,r,a) for a in circle(18)] for t,r in curve(joints,4)],skin,True,True,reverse=s<0)
        def plate(i,j):
            t,r=blend(joints,6.73+2.61*j)
            return finger(t,r,pi/2+(i*2-1)*(.59+.15*sin(pi*j)),.05+.26*sin(i*pi)*sin(j*pi))
        patch(nail,plate,9,9)
        for a0 in [3.81,5.63]:
            for k in range(2):
                t,r=blend(joints,a0+k*.27)
                tube(warm,[(*finger(t+.01*sin(i*pi),r,pi/2+(i-.5)*2.31,.023),.024+.114*sin(pi*i)) for i in steps(7)],n=5,s=1)
        end()
    return pt(-3,0,9.4)
wrists={s:hand(s) for s in [-1,1]}
print('Check wrists',wrists,flush=True)
def contact_check():
    from mathutils.bvhtree import BVHTree
    def make(objs):
        points=[];faces=[]
        for o in objs:
            k=len(points)
            points.extend([v.co.copy() for v in o.data.vertices])
            faces.extend([tuple(k+i for i in p.vertices) for p in o.data.polygons])
        return BVHTree.FromPolygons(points,faces),points
    face,_=make(portrait)
    palms={}
    for side in ('Right','Left'):
        obs=[o for o in sc.objects if o.name.startswith(side+' • ')]
        tree,pts=make(obs);palms[side]=tree
        dist=min(face.find_nearest(p)[-1] for p in pts)
        print('Check face and',side,'surface crossings',len(face.overlap(tree)),'minimum mm',dist*1000,flush=True)
    print('Check hands crossings',len(palms['Right'].overlap(palms['Left'])),flush=True)

group('04   /   Arms')
def arm(s):
    right=s==1
    wrist=wrists[s]
    shoulder=V((-73,-4,631) if right else (64,-6,645))
    elbow=V((-72,-85,548) if right else (33,-104,585))
    upper=(elbow-shoulder).normalized(); fore=(wrist-elbow).normalized()
    transverse=upper.cross(fore).normalized()
    biceps=transverse.cross(upper).normalized()
    side='Right' if right else 'Left'
    begin(side+' • deltoid through wrist')
    # Anatomical masses are fused and relaxed into a single continuous surface.
    def mass(c,d,h,w,r):
        sphere(skin,c,(w,r,h),Z.rotation_difference(d).to_matrix(),n=23,h=16)
    # A single taper runs from the posterior axillary fold to the clavicle.
    # The humeral head is buried under the long posterior and anterior fibres.
    side_x=-1 if right else 1
    def mantle(z,x,y,r,d,a,t):
        k=min(1,max(0,(z-592)/85))
        slope=-10.5*k if right else 10.5*k
        u=sin(a)*side_x
        bias=gauss((z-634)/28)
        if right:
            taper=gauss((z-596)/22)
            x+=6.2*taper; y-=2.4*taper; r-=3*taper; d-=4.4*taper
        px=x+side_x*(r+1.7*bias*cos(2*a))*u
        py=y-(d-1.18*sin(3*a)*bias)*cos(a)
        return (px,py,z+slope-6.4*u*bias)
    outline=[(573,50,-5,6,9),(585,50,-5,18,19),(596,51,-5,21,25),
             (610,52,-5,23,29.6),(623,53,-6,26.5,31.7),(637,54,-7,29,31),
             (648,54,-7,30.5,29.8),(658,52,-8,29.2,26.1),(666,48,-9,24,20.5),
             (671,44,-10,19,14.4),(674,39,-10,12,8),(675,36,-10,3,2)]
    shift=-8.2 if right else 0
    lathe(skin,[(z,side_x*x+shift,y,w,d) for z,x,y,w,d in outline],42,4,mantle)
    # The long axis inclines toward the elbow. The cap flattens into the scapula.
    tendon=V((shoulder.x+side_x*2.2,-20,shoulder.z-1))
    high=V((shoulder.x-side_x*11.5,-9,shoulder.z+17))
    sweep=[(*high,15.5),(*tendon,22.2)]
    for t,r in [(.37,22.8),(.52,22.2),(.7,20.6),(.86,17.6),(1,16.35)]:
        p=shoulder.lerp(elbow,t)+X*side_x*(2.01*sin(pi*t))
        sweep.append((*p,r))
    tube(skin,sweep,n=26,s=5)
    fibres=(shoulder.lerp(elbow,.57)-high).normalized()
    mass(shoulder.lerp(elbow,.205)+X*side_x*3.4,fibres,39.4,19.1,20.2)
    mass(shoulder.lerp(elbow,.54)+biceps*7,upper,36,19.7,17.73)
    mass(shoulder.lerp(elbow,.46)-biceps*8+X*(side_x*2),upper,43,18.26,18.05)
    mass(elbow,upper,18,16.83,16.85)
    # The ulna rises towards the upper edge of the wrist, the radius faces the thumb.
    tube(skin,[(*(elbow.lerp(wrist,t)+V((0,-5.5*sin(pi*t),0))),r) for t,r in [(0,16.46),(.105,19.7),(.25,20.22),(.46,17.9),(.7,13.05),(.91,10.24),(1,9.4)]],n=26,s=4)
    mass(elbow.lerp(wrist,.317)-Y*10+transverse*4,fore,38.5,14.55,15.24)
    # Stop at the carpus. Keep the two hands in independent, editable groups.
    mass(wrist-fore*2.1,fore,11,10.1,9.09)
    o=end()
    b.context.view_layer.objects.active=o;o.select_set(True)
    carpus=b.data.objects[side+' • palm and wrist']
    carpus.select_set(True)
    b.ops.object.join()
    o.data.remesh_voxel_size=U*1.55
    b.ops.object.voxel_remesh()
    mod=o.modifiers.new('Relax','SMOOTH');mod.iterations=8;mod.factor=.71
    b.ops.object.modifier_apply(modifier=mod.name)
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    # Preserve the contact planes after smoothing the arm-to-hand transition.
    for v in o.data.vertices:
        p=v.co/U-contact
        u=p.dot(F)+32; h=p.dot(N);w=p.dot(W)+1.5
        if u>-15 and abs(w)<24 and (v.co/U).y<-48:
            if right and h<14.39:v.co+=N*U*(14.39-h)
            if not right:
                if h>14.35:v.co+=N*U*(14.35-h)
                if u>19 and 0<h<2.15:
                    goal=.025+.0043*(u-32)**2+.006*(w-1.5)**2
                    v.co+=N*U*(goal-h)*max(0,1-h/2.15)**.44
        if not right and u>-25 and abs(w)<36 and (v.co/U).y<-46:
            actual=(v.co/U-contact).dot(N)
            if actual<.023:v.co+=N*U*(.023-actual)
    o.data.update()
    o.select_set(False)
    return o
arms=[arm(s) for s in (1,-1)]
contact_check()
begin('Neck')
lathe(skin,[(609,-3,-4,24,24),(637,-5,-5,25,23),(666,-12,-13,25,26),(688,-23,-21,25,27),(708,-36,-33,22,21),(719,-39,-35,18,17)],n=44,s=5)
end()

# Draped jersey with a shallow bias across the shoulders.
group('05   /   Team navy')
begin('Athletic jersey')
body=[(463,0,0,58,35),(470,0,0,65,41),(476,0,0,68,41),(483,0,1,67,41),(495,0,1,63,38),(511,1,0,62,37),(546,3,-1,65,38),(569,4,-3,69,40),(594,3,-4,74,43),(620,1,-5,72,44),(639,-2,-6,67,42),(657,-5,-7,60,37),(670,-7,-9,55,32),(677,-8,-11,42,30)]
def trunk(z,x,y,w,d,a,t=0):
    q=max(0,(z-592)/85)
    front=max(0,cos(a)); back=max(0,-cos(a))
    fold=(2.13*sin(8*a+.083*z)+1.74*sin(13*a-.053*z))*gauss((z-487)/36)+1.81*sin(9*a-.055*z)*gauss((z-551)/66)+1.63*sin(12*a+.033*z)*gauss((z-622)/39)
    w+=6.41*q**3*abs(sin(a))**4
    # Allow extra cloth over the pectoral insertion and the posterior axillary fold.
    shoulder=gauss((z-649)/29)*abs(sin(a))**2.8
    d+=shoulder*(29 if cos(a)>0 else 18)
    w+=3.9*shoulder
    underarm=gauss((z-601)/23)*max(0,-sin(a))**4
    w+=2.7*underarm;d+=7*underarm
    return V((x+(w+fold)*sin(a),y-(d+fold)*cos(a),z+sin(a)*11.3*q-37*q**1.25*front**5-6*q*back**5-5*q*abs(sin(a))**5+2.4*sin(a*5+z*.08)*gauss((z-478)/18)))
def jersey(z,a):
    _,x,y,w,d=pick(body,z)
    return trunk(z,x,y,w,d,a)
def wing(t):
    return (.74+.022*(1-t))*max(0,sin(pi*t))**.47
def bottom_to_top(u):
    return .5-.5*cos(pi*u)
def CUT(a,t):
    return jersey(588+t*89,a)
grid([[jersey(463+125*t,a) for a in circle(116)] for t in steps(44)],navy)
for f in [0,pi]:
    rows=[]
    for u in steps(62):
        t=bottom_to_top(u);arc=pi/2-wing(t)
        rows.append([CUT(f+(2*k-1)*arc,t) for k in steps(58)])
    grid(rows,navy,False)
def fabricpoint(z,x,front=True,depth=1):
    h=z
    ang=math.asin(max(-.91,min(.91,(x-3)/73)))
    for k in range(6):
        p=jersey(h,ang if front else pi-ang)
        h+=z-p.z
        ang+=(x-p.x)/(73*max(.31,cos(ang)))
    return V((x,p.y-depth if front else p.y+depth,z))
end()
begin('V neck • double rolled edge')
def neck(a,t):
    p=jersey(677,a)
    # inward to the base of the neck
    q=V((-8+27.5*sin(a),-11-28*cos(a),682+6*sin(a)-36*max(0,cos(a))**4))
    return p.lerp(q,t)+Z*1.12*sin(pi*t)
for m,l,h in [(navy,0,.86),(red,.86,1)]:
    grid([[neck(a,l+(h-l)*t) for a in circle(100)] for t in steps(8)],m)
tube(red,[neck(a,1) for a in circle(100)+[tau]],2.03,9,1)
tube(seam,[neck(a,.69) for a in circle(100)+[tau]],.86,7,1)
grid([[neck(a,1)-V((5*t*sin(a),-5*t*cos(a),8.5*t)) for a in circle(100)] for t in steps(4)],seam)
end()
for s in [-1,1]:
    begin('Armhole and flank '+str(s))
    # curved ribbons track the skin of the jersey
    def side(t,w):
        z=463+126*t
        a=s*(pi/2+w)
        return jersey(z,a)+V((sin(a),-cos(a),0))*1.03
    for m,lo,hi in [(rim,-.237,-.163),(red,-.163,.163),(rim,.163,.237)]:
        grid([[side(t,lo+i*(hi-lo)) for i in steps(5)] for t in steps(48)],m,False,reverse=s<0)
    # Bind the two halves of an actual arm opening. The rolled edge wraps inward
    # onto the axillary skin rather than closing the aperture with a navy wall.
    def edge(u,v):
        f=1 if u<.5 else -1
        t=bottom_to_top(2*u if f==1 else 2-2*u)
        a=s*(pi*.5-f*(wing(t)+.151*v*sin(pi*t)**.36))
        z=588+t*89-7.3*v*gauss(t/.106)
        q=jersey(z,a)
        if t>.856:
            factor=gauss((1-t)/.053)
            q=q.lerp(neck(a,.57*v),factor)
        normal=V((sin(a),-cos(a),.39*gauss((1-t)/.1))).normalized()
        return q+normal*(.7+.65*sin(pi*v))
    for m,lo,hi in [(red,0,.35),(white,.35,1)]:
        grid([[edge(t,lo+v*(hi-lo)) for v in steps(5)] for t in steps(124)],m,False,reverse=s>0)
    tube(red,[edge(t,.04) for t in steps(124)],.74,7,1)
    # inward-facing binding with a finite depth
    def lining(u,t):
        p=edge(u,0)
        return p.lerp(V((s*53-5,-8,622)),t*.18)
    grid([[lining(t,v) for v in steps(3)] for t in steps(124)],red,False,reverse=s<0)
    end()

# Custom varsity applique built as raised polygon lettering on both curved panels.
glyphs={
'U':[[(0,1),(.235,1),(.235,.21),(.31,.16),(.69,.16),(.765,.21),(.765,1),(1,1),(1,.13),(.82,0),(.18,0),(0,.13)]],
'S':[[(.18,1),(.84,1),(1,.89),(1,.69),(.753,.69),(.753,.8),(.68,.846),(.32,.846),(.25,.81),(.25,.63),(.33,.58),(.83,.58),(1,.46),(1,.12),(.82,0),(.17,0),(0,.12),(0,.31),(.25,.31),(.25,.2),(.32,.154),(.682,.154),(.75,.2),(.75,.38),(.69,.42),(.18,.42),(0,.55),(0,.88)]],
'A':[[(0,0),(.32,1),(.68,1),(1,0),(.746,0),(.503,.814),(.25,0)],[(.199,.21),(.22,.365),(.78,.365),(.801,.21)]],
'C':[[(.19,1),(.82,1),(1,.89),(1,.68),(.75,.68),(.75,.793),(.68,.84),(.32,.84),(.25,.787),(.25,.213),(.32,.16),(.68,.16),(.75,.207),(.75,.32),(1,.32),(1,.11),(.82,0),(.19,0),(0,.119),(0,.881)]],
'R':[[(0,0),(.245,0),(.245,1),(0,1)],[(.206,1),(.81,1),(1,.871),(1,.54),(.8,.408),(.206,.408),(.206,.56),(.674,.56),(.75,.616),(.75,.796),(.68,.84),(.206,.84)],[(.39,.51),(.695,.51),(1,0),(.72,0)]],
'Y':[[(0,1),(.28,1),(.5,.616),(.72,1),(1,1),(.638,.421),(.638,0),(.362,0),(.362,.421)]],
'4':[[(.6,1),(.88,1),(.88,0),(.604,0)],[(0,.352),(.6,1),(.686,.738),(.28,.353),(1,.353),(1,.202),(0,.202)]]}
from mathutils.geometry import tessellate_polygon
def lettering(name,word,x,z,w,h,gap,front,arch=0):
    begin(name)
    for j,ch in enumerate(word):
        center=x+(j-(len(word)-1)*.5)*(w+gap)
        def point(u,v,d):
            xx=center+(u-.5)*w
            zz=z+v*h-arch*((xx-x)/(len(word)*(w+gap)*.5))**2
            return fabricpoint(zz,xx if front else -xx,front,d)
        for ix,poly in enumerate(glyphs[ch]):
            polygon=[V((u,v,0)) for u,v in poly]
            for ids0 in tessellate_polygon([polygon]):
                a,c,d=[polygon[i] for i in ids0]
                count=max(1,int(max((a-c).length,(c-d).length,(d-a).length)*h/5.5))
                for row in range(count):
                    def dot(i,k):
                        v=a+(c-a)*i/count+(d-a)*k/count
                        return point(v.x,v.y,1.76+ix*.16)
                    for col in range(count-row):
                        def tri(p,q,r):
                            start=len(verts);verts.extend([tuple(v*U) for v in (p,q,r)])
                            faces.append((start,start+1,start+2));ids.append(idx(white))
                        tri(dot(col,row),dot(col+1,row),dot(col,row+1))
                        if col+row<count-1:tri(dot(col+1,row),dot(col+1,row+1),dot(col,row+1))
            if front and ch!='4':
                for k,(u,v) in enumerate(poly):
                    u1,v1=poly[(k+1)%len(poly)]
                    path=[point(u+(u1-u)*t,v+(v1-v)*t,.86) for t in steps(max(1,int(max(abs(v1-v)*h,abs(u1-u)*w)/4)))]
                    tube(red,path,1.23 if ch=='4' else 1.0,8,1)
        if ch=='4':
            for outline in [[(0,.352),(.6,1),(.88,1),(.88,.353),(1,.353),(1,.202),(.88,.202),(.88,0),(.604,0),(.604,.202),(0,.202),(0,.352)],[(.28,.353),(.604,.353),(.604,.66),(.28,.353)]]:
                line=[]
                for p,q in zip(outline,outline[1:]):
                    for t in steps(10)[:-1]:line.append(point(p[0]*(1-t)+q[0]*t,p[1]*(1-t)+q[1]*t,1.4))
                tube(red,line+[line[0]],1.12,8,1)
    end()
lettering('USA • front','USA',3,569,20.4,36,5.1,True,2.7)
lettering('Four • chest','4',3,510,33,53,0,True)
lettering('CURRY • back arc','CURRY',-2,614,12.46,23.18,3.1,False,7.75)
lettering('Four • back','4',-2,522,48,76,0,False)

group('06   /   Shorts')
begin('Waistband • elastic welt')
lathe(rib,[(452,-3,0,61,38),(455,-3,0,63,39),(467,-2,0,62,38),(472,-2,0,60,37)],70)
for z in (455,466):
    tube(seam,[(-2.7+62.6*sin(a),-39*cos(a),z) for a in circle(68)+[tau]],.9,6,1)
for a in circle(108):
    tube(flat,[(-2.8+62.43*sin(a),-38.74*cos(a),z) for z in (456,465)],.38,5,1)
end()
for s in [-1,1]:
    right=s==-1
    begin('Shorts • '+str(s))
    leg=[(300,-67,0,39.6,39.6),(307,-65,0,39.5,39.5),(323,-61,-1,39,40),(355,-54,-1,40,39),(384,-45,0,40,39),(416,-39,0,38,41),(439,-36,0,34,37),(454,-34,0,31,33)] if right else [(296,29,0,42,40.5),(303,29,0,42,40),(321,29,0,41,41),(364,28,1,42,41),(395,27,2,41,40),(429,28,2,38,39),(454,28,1,32,33)]
    def shorts(z,x,y,w,d,a,t=0):
        f=gauss((z-408)/46);q=gauss((z-446)/15)
        fold=1.37*sin(6*a+z*.023)+1.62*f*sin(z*.139+4.2*sin(a))+.97*q*sin(17*a+.024*z)
        p=V((x+(w+fold)*sin(a),y-(d+fold)*cos(a),z-(9.8*sin(a)*gauss((z-310)/62) if right else .7*sin(3*a))))
        if z>355:
            # Resolve the two legs into a nearly continuous waist, with an inset central seam.
            u=min(1,(z-355)/51)
            transition=u*u*(3-2*u)
            mid=-10+7*(z-355)/100
            outer=max(0,s*sin(a))
            inner=max(0,-s*sin(a))
            w0=69-7*gauss((z-455)/21)-2*gauss((z-387)/16)
            dst=mid+s*((.48+.52*outer)*w0 if outer>0 else (.481-.493*inner)*w0)
            rad=sqrt(max(.001,1-((dst-mid)/w0)**2))
            sign=math.copysign(1,cos(a))
            sy=-sign*rad*(44-5*gauss((z-456)/16)-gauss(inner/1.2)*.45)
            if abs(cos(a))<.001:sy=0
            gather=gauss((z-395)/24)*cos(z*.272+5*abs(sin(a)))+gauss((z-442)/13)*sin(a*20)*.68
            goal=V((dst+fold*outer*.73,sy+gather*cos(a)-.66*fold*cos(a),z))
            p=p.lerp(goal,transition)
        return p
    def suit(z,a,e=0):
        return shorts(z,*pick(leg,z)[1:],a)+e*V((sin(a),-cos(a),0))
    bottom=leg[0][0]
    grid([[shorts(*p,a) for a in circle(84)] for p in curve(leg,8)],navy)
    grid([[suit(bottom,a,-t*5)+Z*t*2 for a in circle(72)] for t in steps(3)],seam,reverse=True)
    for m,lo,hi in [(white,-.53,-.42),(red,-.42,.42),(white,.42,.53)]:
        grid([[suit(bottom+(454-bottom)*t,s*(pi*.5+lo+v*(hi-lo)),1.02) for v in steps(9)] for t in steps(42)],m,False,reverse=s<0)
    tube(seam,[suit(bottom+8,a,1.13) for a in circle(80)+[tau]],.43,6,1)
    for off in (-.029,.029):
        tube(accent,[suit(bottom+(454-bottom)*t,s*pi/2+off,1.27) for t in steps(56)],.36,5,1)
    grid([[V((-2.62+s*63*cos(a),39.35*sin(a),453+13*t)) for a in [i*.5-.25 for i in steps(8)]] for t in steps(4)],red,False,reverse=s<0)
    end()
group('07   /   Compression and socks')
for s in (-1,1):
    begin('Leg • '+str(s))
    leg=[(95,-146,0,15.3,15.5),(123,-141,1,16.2,17),(143,-135,3,17,18),(161,-129,3,18.7,20),(185,-121,3,22.7,23),(207,-112,-.4,24.6,24.4),(224,-104,-6,23,23),(242,-95,-14,22.4,23),(253,-89,-17,23.7,26.1),(269,-82,-13,25,25.7),(287,-77,-10,28,27.4),(317,-65,-5,31,31),(351,-53,0,32,33)] if s<0 else [(94,-5,0,16,16),(124,-1,0,16.3,16.5),(141,2,2,18,17.8),(166,6,3,20.5,21),(186,9,4,24.7,25),(205,12,1,24.5,25.2),(226,15,-6,22.1,23.9),(241,17,-14,22,24.6),(255,18,-18,23.9,26.9),(270,19,-15,24.8,25.3),(291,21,-10,27.1,28),(321,23,-5,31,32),(356,26,0,33,34)]
    def shin(h,a,r=0):
        _,x,y,w,d=pick(leg,h)
        k=gauss((h-247)/22)
        ripple=(1.18*sin(h*.55+2.5*sin(a))*max(0,-cos(a))**3+.67*sin(4*a+h*.25))*k+.57*sin(3*a+h*.02)
        return V((x+(w+r+ripple)*sin(a),y-(d+r+ripple+1.93*max(0,cos(a))**8*k)*cos(a),h-(5.26*sin(a) if s<0 else 1.72*sin(a))*gauss((h-143)/48)))
    grid([[shin(108+71*t,a,-1.0-3.9*max(0,1-t*5.4)) for a in circle(40)] for t in steps(20)],skin,True,True)
    grid([[shin(140+207*t,a,.41) for a in circle(52)] for t in steps(65)],legging,True,True)
    grid([[shin(139+8*t,a,1.17) for a in circle(48)] for t in steps(4)],seam)
    for h in (140,147):tube(flat,[shin(h,a,1.31) for a in circle(48)+[tau]],.58,6,1)
    tube(flat,[shin(148+179*t,s*1.78,.7) for t in steps(46)],.46,6,1)
    footx=-150 if s<0 else -8
    def sock(h,a,r=0):
        return V((footx+(h-74)*(.16 if s<0 else .073)+(17.5+2.7*gauss((h-73)/14)+r)*sin(a),-(17.3+r)*cos(a),h-(4*sin(a) if s<0 else 1.42*sin(a))))
    grid([[sock(42+76*t,a,.84*sin(t*24)*gauss((t-.57)/.36)) for a in circle(46)] for t in steps(30)],seam,True,True)
    grid([[sock(106+13*t,a,1.23) for a in circle(48)] for t in steps(4)],rib)
    grid([[sock(119-t*1.12,a,1.23-t*6) for a in circle(48)] for t in steps(4)],seam)
    for h in (106,118):tube(seam,[sock(h,a,1.43) for a in circle(48)+[tau]],1.07,7,1)
    end()

group('08   /   Court shoes')
for s in (-1,1):
    xf=pose(((-150 if s<0 else -8),0,0),('Z',-.18 if s<0 else .78))
    begin('Foam platform • '+str(s))
    def runner(z,x,y,w,d,a,t=0):
        c=cos(a)
        return V((x+w*spow(sin(a),.73)*(1+.098*c-.088*gauss((c+.17)/.28)),y-d*spow(c,.865),z+5.68*max(0,c)**8+2.76*max(0,-c)**6+2.8*gauss((c+.12)/.275)))
    lathe(gum,[(0,0,-22,25,59),(.6,0,-22,27.4,61),(3.3,0,-22,28.7,61.46)],64,3,runner)
    lathe(sole,[(2,0,-22,28.3,61),(5,0,-22,29.8,62),(11,0,-22,29.91,61.18),(16,0,-21,29.18,60),(18,0,-21,27.6,59)],64,4,runner)
    tube(rim,[runner(6,0,-22,29.93,62,a) for a in circle(64)+[tau]],.7,7,1)
    end()
    begin('Uppers • '+str(s))
    upper=[(12,0,-22,28.5,59.7),(19,0,-21,28.46,59.28),(25,0,-17,27.8,55.5),(32,0,-9,26.5,46.7),(42,0,-3,25.74,36),(53,0,0,24,31),(63,0,2,23.4,27.6),(68,0,3,22.5,25.6)]
    def boot(h,a,r=0):
        _,x,y,w,d=pick(upper,h)
        return runner(h,x,y,w,d,a)+V((sin(a)*r,-cos(a)*r,-10*abs(sin(a))**4*gauss((h-68)/11)))
    grid([[boot(12+56*t,a) for a in circle(64)] for t in steps(42)],shoe,True,True)
    tube(panel,[boot(68,a) for a in circle(64)+[tau]],2.27,9,1)
    sphere(shoe,(0,-21,60),(14.7,6.4,17.9),rot('X',-.13),n=22,h=14)
    for q in [-1,1]:
        # Sweep two tapered appliques around the actual shoe surface.
        def band(t,v,which):
            if which==0:
                a=q*(.205+t*1.71);lo=14.86+1.67*sin(t*pi)+6*t**3
                hi=lo+(.62+sin(pi*t)**.71*(7.3+12.7*t+3.4*sin(9*t)))
            elif which==1:
                a=q*(1.37+t*1.8);lo=16+5.13*sin(t*pi)
                hi=lo+26*sin(pi*.67*t)**.79
            else:
                a=q*(1.37+t*1.79);lo=12.36+1.91*t
                hi=lo+11.3*sin(t*pi*.79)**.66
            return boot(lo+v*(hi-lo),a,1.28 if which<2 else 2.29)
        for k,m in enumerate((panel,panel,accent)):
            grid([[band(t,v,k) for t in steps(34)] for v in steps(8)],m,False,reverse=q<0)
        tube(rim,[boot(26+t*28,q*(.84-.29*t),.85) for t in steps(12)],1.23,6,1)
    end()
    begin('Laces • '+str(s))
    def row(t,q):
        return boot(28+29*t,q*(.69-.19*t),2.36)
    for j in range(6):
        t=j/5
        for q in [-1,1]:
            p=row(t,q)
            sphere(rim,p,(2.94,2.14,2.51),n=9,h=6)
            sphere(panel,p-Y-Z*-.79,(1.89,1.6,1.68),n=8,h=5)
        for q in [-1,1]:
            p=row(t,q);r=row(min(1,t+.18),-q)
            h=(p+r)*.5+V((0,-8.45,6.87+q*1.07))
            tube(white,[p,p.lerp(h,.5)-Y*1.29,h,h.lerp(r,.5)-Y*1.29,r],1.32,n=8,s=3)
    for q in [-1,1]:
        tube(white,[(0,-32,61),(q*10,-33,69),(q*20,-31,68),(q*17,-33,63),(0,-33,62),(q*11,-39,57),(q*20,-38,46)],1.41,8,4)
    end()
xf=I

# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=6 if final else 3
sc.cycles.device='CPU';sc.cycles.use_denoising=True;sc.cycles.max_bounces=3;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.85,.78,.87,1);nw[1].default_value=.31
b.context.view_layer.update()
if final:
    print('Check total',len(sc.objects),'pieces',sum(len(o.data.loop_triangles) for o in sc.objects),'triangles',flush=True)
    b.ops.export_scene.gltf(filepath=str(D/'Curry.glb'),export_format='GLB',export_yup=True,export_texcoords=False,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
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
# Small diamond weave in the game jersey cloth.
for m in (navy,legging):
    tree=m.node_tree
    inp=tree.nodes['Principled BSDF'].inputs
    link=tree.links.new
    coord=tree.nodes.new('ShaderNodeTexCoord').outputs['Object']
    waves=[]
    for axis in (1,-1):
        mapping=tree.nodes.new('ShaderNodeMapping');link(coord,mapping.inputs[0])
        mapping.inputs['Rotation'].default_value=(.35,.69*axis,.48)
        wave=tree.nodes.new('ShaderNodeTexWave');wave.inputs['Scale'].default_value=86 if m==navy else 213
        link(mapping.outputs[0],wave.inputs[0]);waves.append(wave.outputs[0])
    mix=tree.nodes.new('ShaderNodeMath');mix.operation='MULTIPLY';link(waves[0],mix.inputs[0]);link(waves[1],mix.inputs[1])
    mul=tree.nodes.new('ShaderNodeMixRGB');mul.blend_type='MULTIPLY';mul.inputs[0].default_value=.48 if m==navy else .16
    link(inp['Base Color'].links[0].from_socket,mul.inputs[1]);link(mix.outputs[0],mul.inputs[2]);link(mul.outputs[0],inp['Base Color'])
    bump=tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.21;bump.inputs['Distance'].default_value=.00046
    link(mix.outputs[0],bump.inputs['Height']);link(bump.outputs[0],inp['Normal'])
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
lamp('Fill',(-2,-3,1.55),95,2.62,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),474,1.52,(1,.54,.26))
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
        sc.render.filepath='//Curry_Studio.png'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Curry.blend'))
        sc.render.filepath=str(D/(name+'.png'))
    if MODE!='geometry':b.ops.render.render(write_still=True)
if final:
    view('Curry_Studio',-5.5,.51,(-45,-33,407),888,968,1540,True)
    view('Curry_Detail',-9,.47,(-10,-53,678),315,1184,1110)
    # Only the plate below uses linked duplicates. Neither delivery contains them.
    items=[o for o in sc.objects if o.type=='MESH' and o.name!='Seamless']
    for p in studio.objects:
        if p.type=='LIGHT':
            p.location.x*=1.33; p.data.size*=1.26; p.data.energy*=1.32
    for index,(ang,x) in enumerate([(-pi/2,0),(pi,423),(0,-423)]):
        turn=rot('Z',ang)
        pts=[turn@V(pt) for o in items for pt in o.bound_box]
        mid=(min(p.x for p in pts)+max(p.x for p in pts))*.5
        for o in items:
            item=o if index==2 else o.copy()
            if index!=2:studio.objects.link(item)
            item.matrix_world=Matrix.Translation((x*U-mid,0,0))@turn.to_4x4()
    sc.cycles.samples=5
    view('Curry_Views',0,.35,(0,-25,406),1265,1760,1254)
elif MODE=='contact':
    view('check_fix',-5,.42,(-12,-48,631),380,479,580)
    view('check_fix2',161,.6,(-10,-31,602),300,410,470)
elif MODE=='head':
    view('check_face',-4,.37,(-51,-40,737),150,496,496)
    view('check_turn',46,.6,(-51,-40,737),168,395,395)
elif MODE=='hands':
    view('check_hands',-4,.32,(-54,-61,705),210,543,631)
    view('check_outer',-56,.37,(-54,-61,705),212,433,474)
elif MODE=='arm':
    view('check_arm',-5,.42,(-12,-48,668),304,535,615)
    view('check_right',-82,.42,(-10,-54,668),325,461,510)
    view('check_left',69,.5,(-10,-54,668),325,442,498)
elif MODE=='chest':
    view('check_chest',-5,.36,(-5,-54,631),383,600,745)
    view('check_back',173,.6,(-6,0,631),393,492,577)
    view('check_oblique',50,.54,(-9,-40,621),395,471,577)
elif MODE=='full':
    view('check_full',-6,.49,(-43,-31,408),881,520,1030)
    view('check_rear',165,.48,(-43,-20,408),899,458,825)
    view('check_side',-90,.5,(-45,-39,408),892,432,812)
    view('check_soles',26,.73,(-84,-24,82),342,682,333)
elif MODE=='review':
    view('check_body',-5,.4,(-26,-42,498),465,587,784)
    view('check_back2',146,.42,(-25,-38,502),474,502,689)
    view('check_right2',-83,.35,(-44,-45,512),464,476,610)
elif MODE=='tailoring':
    view('shoulder_back',180,.35,(-6,0,635),273,584,423)
    view('shoulder_side',90,.35,(0,-23,635),274,523,458)
    view('shoulder_front',-5.5,.51,(-8,-48,638),275,563,537)
    view('ankle',90,.35,(-4,0,105),151,380,284)
elif MODE=='fit2':
    view('back2',180,.35,(-6,0,658),294,599,571)
    view('side2',90,.35,(0,-23,635),274,523,458)
    view('front2',-5.5,.51,(-8,-48,638),275,563,537)
    view('oblique2',-132,.45,(-20,-38,646),304,523,510)
    view('legging2',84,.35,(-5,0,277),461,356,769)

elif MODE=='fit3':
    view('back3',180,.35,(-6,0,658),294,599,571)
    view('reverse3',-90,.35,(-35,-48,611),258,473,471)
    view('rear3',-135,.6,(-31,-18,631),224,448,402)
    view('side3',-90,.35,(-139,0,104),140,309,262)
