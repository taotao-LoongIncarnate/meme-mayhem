"""Nusret • A pinch of salt · static collectible. Blender 4.5 LTS, background process only.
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
    p['Specular IOR Level'].default_value=.32
    m.diffuse_color=p['Base Color'].default_value=(*color(h),1)
    p['Roughness'].default_value=rough
    p['Metallic'].default_value=metal
    if grain: fabrics.append((m,grain))
    return m
skin=paint('Sun bronze','c78051',.50,0,.14)
warm=paint('Cheek','b06b41',.56)
crease=paint('Soft contour','905032',.61)
deep=paint('Deep crease','3a1911',.62)
lip=paint('Upper lip','87422a',.52)
rose=paint('Lower lip','af5b40',.44)
hair=paint('Espresso','211819',.47)
lock=paint('Coffee','291d1c',.44)
fade=paint('Temple','4c3326',.68)
nail=paint('Nail','d69970',.48)
honey=paint('Chestnut','332321',.45)
light=paint('Filaments','46302a',.44)
low=paint('Root','1c1515',.57)
browmat=paint('Brow','30201c',.51)
beard=paint('Moustache','261817',.61)
frame=paint('Bronze','bd8e59',.22,.84)
lens=paint('Smoked glass','211919',.215,.26)
gold=paint('Gold','e6ad68',.21,.83)
cotton=paint('Jersey','f3eeee',.75,0,.27)
rib=paint('Collar','ebe3e3',.73,0,.35)
thread=paint('Thread','cfc4c0',.74)
wool=paint('Worsteds','332a29',.79,0,.25)
join=paint('Welt','201c1d',.74,0,.15)
line=paint('Trouser topstitch','443936',.81)
belt=paint('Bridle leather','563324',.47,0,.09)
nickel=paint('Brushed metal','ce9556',.24,.87)
shoe=paint('Polished black','312120',.295,0,.065)
panel=paint('Vamp','3a2825',.33,0,.12)
lace=paint('Cotton lace','19171b',.52)
sole=paint('Sole','161416',.52)
edge=paint('Stacked heel','342627',.43)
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

group('01   /   Concentration')
head=pose((-23,-31,739),('Z',-.089),('Y',.34),('X',.338))
xf=head
profileH=[(-59,3,-34,6),(-57,12,-27,18),(-53,17,-20,27),(-48,22,-13,34),(-39,29,-6,40),(-30,32,-3,44),(-18,34,-1,46),(-6,38.6,0,47),(6,39.8,1,47),(18,39,2,47),(33,38,3,45),(43,33,4,42),(52,24,6,34),(59,14,6,19),(61,3,6,4)]
def relief(x,z):
    ax=abs(x)
    def f(c,h,w,d):return gauss((ax-c)/w)*gauss((z-h)/d)
    return (5.92*f(23,-7,10,9)-2.29*f(27,-23,6,11)-4.52*f(18,9,12,7.7)+4.94*f(15,17,16,5.81)
            +1.52*f(18,2,10,4)+8.8*f(0,2,5.61,19)
            +12.73*f(0,-7,6.95,6.23)+6.8*f(7.85,-9.1,3.92,3.75)
            +2.16*f(0,-16,12,6)+1.26*f(3,-13,1.92,4)-1.52*f(0,-38,11,3.12)
            +3.57*f(0,-48,10.9,5.61)-1.9*f(18,-25,4.12,4)
            -1.14*f(15-.51*(z+14),-15,1.51,8.25)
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
    return V((x+r*sin(a),y-r*cos(a),z+(22.7*eased((y+42)/73))*eased((-z-31)/29)))

begin('Face • cheeks and chin')
porcelain=rampmat('Ochre and umber','ca8152')
tones=[]
def complexion(a,z):
    p=facepoint(a,z)
    x=p.x; v=abs(x)
    blush=(.58*gauss((v-25)/11)*gauss((z+8)/9)+.32*gauss(x/11)*gauss((z+9)/6))*max(0,cos(a))
    shadow=gauss((v-18)/12)*gauss((z-12)/8)*max(0,cos(a))
    rgb=V(color('c98153')).lerp(V(color('bd6037')),blush).lerp(V(color('683523')),.47*shadow)
    scalp=eased((p.y+16)/27)*eased((z-8+min(28,p.y*.46))/9)
    p.x*=1-.115*scalp
    p.y*=1-.12*scalp
    rgb=rgb.lerp(V(color('261a17')),scalp)
    tones.extend((*rgb,1))
    return p
grid([[complexion(a,-59+120*t) for a in circle(202)] for t in steps(154)],porcelain,True,True)
ramp(end(),tones)
def trace(m,p,offset=.43,n=8,flat=.68,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in curve(p,s)],s=1,n=n,axis=Y,flat=flat)
begin('Ears • raised helix')
for s in [-1,1]:
    sphere(skin,(s*39,0,-10),(8,6,14.2),rot('Y',s*.32),22,15)
    sphere(warm,(s*41,-5,-9),(5.8,1.97,10.4),rot('Y',s*.34))
    sphere(crease,(s*41.1,-6.8,-9.4),(3.49,1.12,5.45))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(36,-6,-4,1),(39,-6,2,1.87),(45,-5,3,2.1),(48,-4,-3,2.1),(47,-4,-12,1.88),(43,-4,-19,2.24),(38,-4,-20,1.65)]],n=10)
    tube(skin,[(s*(x+2),y,z,r) for x,y,z,r in [(39,-7,-15,2.1),(42,-8,-11,1.5),(41,-8,-6,1.2),(44,-8,-3,.2)]])
    sphere(skin,(s*39,-8.4,-11.5),(2.15,2.1,2.5))
end()



begin('Nose • nostrils and glabella')
for s in (-1,1):
    trace(deep,[(s*3.4,-10.61,.07),(s*5.3,-10.58,.85),(s*7.4,-10.25,.96),(s*9.7,-10.4,.06)],.63)
    trace(crease,[(s*10.1,-6.2,.05),(s*11.6,-9,.39),(s*10.31,-11.7,.27),(s*9.1,-12.3,.04)],.27)
    for j in range(1):
        trace(crease if j==0 else warm,[(s*(10.4+1.5*j),-5.5,.05),(s*(14.39+2.3*j),-12,.41),(s*(18.5+2*j),-19.1,.39),(s*(20.91+2*j),-25.3,.29),(s*(21.5+j),-34,.05)],.33)
    trace(warm,[(s*26,-19,.03),(s*26,-27,.29),(s*24,-33,.24),(s*19,-42,.05)],.25)
    trace(warm,[(s*3.5,16,.04),(s*4.6,22,.19),(s*7,26,.03)],.37)
end()
begin('Brows • arch')
for s in (-1,1):
    def brow(t):return blend([(5.3,15,.13),(10,16,2.28),(18,18.2,2.42),(25,18.1,1.93),(32,14,.05)],4*t)
    trace(browmat,[(s*x,z,r) for x,z,r in [brow(t) for t in steps(25)]],.72,10,.51,1)
    for j in range(23):
        x,z,r=brow(j/23)
        trace(low if j%3 else hair,[(s*(x-.93),z-r*.73,.04),(s*x,z+.12,.18),(s*(x+1.75),z+r*.64,.04)],1.87,5,.45,2)
end()

begin('Lips • pursed')
def smile(t,v,high):
    x=t*17.5
    mid=-27.4+-2.12*t*t+.31*sin(3.7*t)-.54*gauss(t/.19)
    w=.018+(1-t*t)**.72
    z=mid+v*w*((3.82+.83*gauss((abs(t)-.31)/.24)) if high else -4.41)
    return V((x,fy(x,z)-w*(2.41*(1-v)+2.68*sin(pi*v)**.86)-.24,z))
for high,m in [(True,lip),(False,rose)]:
    patch(m,lambda i,j:smile(2*i-1,j if high else 1-j,high),46,11)
tube(deep,[(*(smile(i*2-1,0,True)-Y*.39),.18+.63*sin(pi*i)**.5) for i in steps(45)],n=8,s=1)
end()
def beardpoint(a,t,extra=0):
    u=abs(a)
    upper=-46.6+12*gauss(a/.157)+1.54*sin(u*6)+6*eased((u-.63)/.45)
    lower=-58.81+u**3*3.65
    z=lower+t*(upper-lower)
    off=(1.84+3.88*gauss(a/.64))*(1-.91*t*t)+extra+.24*sin(32*a+t*3)*sin(pi*t)
    return facepoint(a,z,off)-Z*((7.37-1.39*u)*max(0,1-t)**1.34)
begin('Beard • taper and chin')
grid([[beardpoint(1.12*(2*i-1),t) for i in steps(102)] for t in steps(25)],beard,False)
grid([[beardpoint(1.12*(2*i-1),0).lerp(V((i*8-4,-29,-53)),t) for i in steps(102)] for t in steps(4)],beard,False,reverse=True)
for side in (-1,1):
    grid([[beardpoint(side*1.12,t).lerp(V((13*side,-20,-42)),u*.97) for u in steps(4)] for t in steps(25)],beard,False,reverse=side<0)
for j in range(237):
    a=R(-1.11,1.11);v=R(.01,.96)
    q=R(-.073,.068)
    tube(rng.choice([lock,hair,beard,fade]),[(*beardpoint(a+q*t+.014*sin(t*6),v+(1.06-v)*t,.51*sin(pi*t)),.028+R(.22,.44)*sin(t*pi)) for t in steps(5)],s=1,n=5)
end()
begin('Moustache • fine strokes')
for s in [-1,1]:
    def st(t):
        x,z,r=blend([(.3,-19.95,1.07),(4,-19.1,3.07),(9.3,-20.68,3.64),(14,-23.25,3.43),(18,-25.95,2.84),(20,-29.72,1.62),(19,-34.4,.08)],6*t)
        return x*s,z,r
    trace(beard,[st(t) for t in steps(30)],2.02,13,.69,1)
    for i in range(29):
        x,z,r=st(i/29)
        trace(rng.choice([lock,hair,beard]),[(x-s*1.32,z+r,.035),(x,z,.29),(x+s*1.64,z-r,.05)],3.34,5,.67,2)
    trace(lock,[(s*1.6,-33.9,.15),(s*2.1,-35.56,1.67),(s*3,-38,.46)],1.47)
end()


group('02   /   Round shades')
def framey(x):return -56.38+.00514*x*x
def ringpoint(s,t,u=1):
    a=t*tau
    x=s*(18.65+u*12.03*cos(a))
    return V((x,framey(x)-1.15*(1-u*u),5.64+u*11.68*sin(a)+.029*(abs(x)-18)))
begin('Glasses • rounded rims and bridge')
for s in (-1,1):
    tube(frame,[ringpoint(s,t) for t in steps(68)],.84,n=9,s=1)
    tube(gold,[ringpoint(s,t,1.049) for t in steps(68)],.35,n=6,s=1)
    sphere(frame,(s*32,framey(32),7.7),(2.36,1.34,1.46),n=16,h=9)
    sphere(gold,(s*32.1,framey(32)-1.14,7.7),(.64,.39,.53),n=10,h=7)
tube(frame,[(-7,-56.1,8.8),(-3.4,-57.6,11.2),(0,-58.1,11.72),(3.4,-57.6,11.2),(7,-56.1,8.8)],.98,n=10)
end()
begin('Glasses • nose pads')
for s in (-1,1):
    tube(gold,[(s*6.7,-55.95,6.8,.72),(s*6.76,-51.21,5.3,.78),(s*6.21,-50.95,3.2,1.12)],n=9)
    sphere(frame,(s*6.34,fy(6.34,4.1)-.23,4.1),(1.26,1.67,3.28),rot('Y',-s*.34))
end()
begin('Glasses • temples')
for s in [-1,1]:
    tube(frame,[(s*x,y,z,r) for x,y,z,r in [(32.5,-51.24,7.58,1.11),(35.1,-47.7,7.47,1.07),(40.2,-28,6.83,.87),(42.1,-12,5.95,.92),(43.36,-3,5.45,1.01),(43.8,4.82,3.9,1.05),(43,10.36,-6,1.35)]],n=10)
    tube(gold,[(s*34,-51,7.83),(s*36.5,-46,7.65),(s*37.41,-42.28,7.43)],.77)
end()
begin('Glasses • lenses')
for s in (-1,1):
    grid([[ringpoint(s,t,u) for t in steps(60)[:-1]] for u in [.015,.2,.4,.6,.8,1]],lens,True,True,reverse=s>0)
end()
group('03   /   Brushed back')
# Paired swept panels over the crown. Parameter u runs from the off-centre
# part to the temple. The low rows gather into the nape.
def comb(s,u,t,extra=0):
    a=(1.36*s-.112)*u+.112
    z=pick([(0,41),(.35,39.6),(.58,38),(.72,34),(.87,21),(1,5)],u)[1]
    p=facepoint(a,z,.21)
    q=u*pi*.5
    h=cos(q); m=sin(q)
    offset=6.3*(1-u)
    k=1.41 if s<0 else .78
    locks=[p,(offset+s*42*m,-32+24*m*m,8+48*h+6.1*k*h),(offset+s*43.7*m,-16+20*m*m,5+62*h+.91*k),(offset*.63+s*45.7*m,5+4*m*m,-6+75*h),
           (offset*.31+s*44*m,29-12*m*m,-19+80*h),(s*41*m,49-24*m*m,-28+72*h),
           (s*33*m,59-26*m*m,-34+56*h),(s*24*m,58-19*m*m,-37+39*h),
           (s*9.4*m,54.5-11*m*m,-34+13*h)]
    c=V(blend(locks,t*8))
    normal=V((s*m,-h*cos(t*pi*1.33),h*sin(t*pi*1.32)-.33*m**6)).normalized()
    wave=sin(23*u+5.2*t+1.13*sin(9*t))+1.1*sin(11.4*u+7*t)
    c+=normal*(extra+eased(t/.18)*sin(pi*t)**.6*(wave+1.83*gauss((u-.26)/.22)))
    c.x+=s*2.4*eased(u/.25)*sin(pi*t)*gauss((t-.17)/.23)*h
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
        tube(rng.choice([lock,lock,honey,hair]),[(*curl(t),.21+amp*(sin(pi*t)**.53*1.59+gauss((t-.15)/.13)*1.32)) for t in steps(27)],n=8,s=1)
        for j in range(2):
            off=R(-.023,.023)
            m=rng.choice([honey,light,lock,honey])
            tube(m,[(*curl(t,off,.11+amp*(sin(pi*t)**.53*1.63+gauss((t-.15)/.13)*1.38)),.051+R(.14,.35)*sin(pi*t)**.42) for t in steps(33)],n=5,s=1)
end()
xf=I
tie=head@V((0,52,-28))
begin('Tie • black velvet')
sphere(low,tie,(11,10,10),rot('X',.73),n=24,h=15)
end()
begin('Ponytail • low knot')
path=[(*tie,7),(*(tie+V((5,7,-4))),9),(*(tie+V((9,13,-8))),12),(*(tie+V((14,17,-15))),15),(*(tie+V((17,20,-22))),15),(*(tie+V((17,21,-28))),12),(*(tie+V((15,21,-34))),8),(*(tie+V((10,21,-38))),2)]
tube(hair,[(*p[:3],p[3]*.91) for p in path],n=31,s=5)
for j in range(28):
    a=tau*(j+.12)/28; phase=R(-.6,.6)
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


group('04   /   Anatomy')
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
    dec.ratio=.32
    b.ops.object.modifier_apply(modifier=dec.name)
    o.select_set(False)


hero=rot('Z',math.radians(23)).to_4x4()
elbow=V((-109,-145,619))
wrist=hero@V((-238,-109,747))
def mass(c,d,h,w,r):
    sphere(skin,c,(w,r,h),Z.rotation_difference(d.normalized()).to_matrix(),n=24,h=17)
def fingers(paths,local,tag):
    global xf
    for path in paths:
        tube(skin,path,n=18,s=4)
        p=path[-2]
        sphere(skin,p[:3],p[-1]*.99,n=12,h=7)
    xf=I
    o=end()
    remesh(o,.95)
    # Anatomical surface relief. The paired ridges diminish into the carpus.
    normals=[v.normal.copy() for v in o.data.vertices]
    for v,normal0 in zip(o.data.vertices,normals):
        p=v.co/U
        relief=0
        if tag=='Left' and 391<p.z<569:
            angle=atan2(p.x-143+.235*(p.z-391),-p.y-37+.28*(p.z-391))
            t=(p.z-391)/178
            relief=(1.12*sin(3*angle+3.4*t)+.59*cos(5*angle-2.2*t)+.46*gauss((angle-.76-1.3*t)/.14))*sin(pi*t)**1.5
        elif tag=='Right' and p.y<-85 and 612<p.z<745:
            c=elbow.lerp(wrist,(p.z-619)/128)
            angle=atan2(p.x-c.x,-p.y+c.y)
            t=(p.z-612)/133
            relief=(1.3*sin(3*angle+1.4*t)+.63*cos(5*angle-2.3*t)+.48*gauss((angle-.25-.5*t)/.16))*sin(pi*t)**1.5
        if relief:v.co+=normal0*relief*U
    o.data.update()
    surface=cast([o])
    begin(tag+' • nail plates and knuckles')
    for index,path in enumerate(paths):
        tip=local@V(path[-1][:3])
        root=local@V(path[-3][:3])
        tang=(tip-root).normalized()
        d=V((.84,.62,-.18)) if tag=='Right' and index==0 else -Y
        normal=local.to_3x3()@d
        normal=(normal-tang*normal.dot(tang)).normalized()
        across=tang.cross(normal).normalized()
        def place(p,lift):
            hit=surface.ray_cast(p+normal*13,-normal,22)[0]
            if hit is None:return p+normal*4
            return hit+normal*lift
        center=tip.lerp(root,.37 if index==0 else .35)
        r=path[-2][-1]
        def plate(i,j):
            a=(i-.5)*2;v=(j-.5)*2
            return place(center+tang*(v*r*.83*(1-.22*a*a))+across*(a*r*.65*(1-.14*v*v)),.17+.22*(1-a*a)*(1-v*v))
        patch(nail,plate,9,9)
        tube(warm,[plate(u,0) for u in steps(10)],.17,5,1)
        for k in ((2,) if index==0 else (2,3)):
            c=local@V(path[-k-1][:3])
            tube(warm,[(*place(c+across*(r*.48*(2*u-1))-tang*(.57*sin(pi*u)),.125),.025+.132*sin(pi*u)) for u in steps(10)],n=5,s=1)
    end()
    return o
begin('Right • arm and pinch')
shoulder=V((-88,-8,628))
upper=(elbow-shoulder).normalized()
fore=(wrist-elbow).normalized()
biceps=upper.cross(fore).cross(upper).normalized()
tube(skin,[(*(shoulder.lerp(elbow,t)-Z*(4*sin(pi*t))),r) for t,r in [(0,19),(.24,28),(.45,28.4),(.69,26.1),(.87,21.3),(1,18.3)]],n=32,s=5)
mass(shoulder.lerp(elbow,.52)+biceps*10,upper,53,23,22)
mass(shoulder.lerp(elbow,.44)-biceps*12,upper,61,23,22)
mass(elbow-Z*2,upper,21,19.1,19)
tube(skin,[(*(elbow.lerp(wrist,t)-Y*(5*sin(pi*t))),r) for t,r in [(0,18),(.1,21),(.25,22.5),(.44,20.3),(.68,15.6),(.88,12.55),(1,13.2)]],n=30,s=5)
mass(elbow.lerp(wrist,.32)+V((5,-8,3)),fore,49,16.7,17.6)
mass(elbow.lerp(wrist,.34)+V((-9,-5,-3)),fore,48,14.45,15.25)
mass(wrist-fore*3,fore,15,13.6,13.4)
# Pinching hand, in a plane perpendicular to the portrait camera.
xf=hero
def palm(z,x,y,w,d,a,t):
    return (x+w*sin(a),y-d*cos(a),z+.46*w*sin(a))
lathe(skin,[(738,-234,-108,8,10),(748,-238,-110,14,13),(758,-240,-113,19,14),(768,-241,-118,22.8,15),(777,-240,-124,22.6,14),(783,-239,-128,18.8,11),(788,-238,-131,12,7),(790,-237,-131,5,4)],36,4,palm)
mass(V((-226,-113,765)),V((.91,-.2,.31)),20,11,12)
pinch=[
[(-239,-111,759,6),(-223,-110,765,9.6),(-212,-116,764,8.3),(-205,-124,758,7.24),(-201,-133,750,6.12),(-204,-141,744,5.55),(-204,-143,742,3)],
[(-230,-123,779,8),(-222,-132,789,7.8),(-214,-140,783,6.82),(-207,-146,764,6.22),(-202,-150,746,5.52),(-202,-150,740,4.87),(-202.2,-150,737,2.68)],
[(-239,-127,777,8),(-235,-136,785,7.82),(-226,-145,776,7.16),(-217,-151,759,6.21),(-212,-153,745,5.61),(-211.3,-153,736,4.72),(-211.2,-152,733,2.78)],
[(-247,-125,772,7.6),(-247,-134,778,7.52),(-238,-145,768,6.7),(-229,-152,754,5.8),(-223,-154,742,5.23),(-221,-153,737,4.6),(-220,-152,734,2.4)],
[(-254,-122,764,6.64),(-257,-132,768,6),(-250,-144,759,5.57),(-241,-149,750,4.97),(-235,-151,744,4.31),(-231,-150,741,3.96),(-229,-149,740,2.23)]]
for k in (1,2,3,4):
    pinch[k]=[(x+(.56 if k==1 else -.81 if k==3 else 0)*eased(i/2),y-(1.11 if k==2 else 0),z,r*(1-(.081 if k in (2,3) else .059)*eased(i/2))) for i,(x,y,z,r) in enumerate(pinch[k])]
raised=fingers(pinch,hero,'Right')
proximity([raised],byprefix('Face'))
begin('Left • arm and resting fingers')
tube(skin,[(79,0,627,20),(92,1,592,24),(102,0,555,22.6),(113,-2,524,19.6),(119,-5,508,18.1),(124,-12,485,21.9),(131,-19,459,20.5),(137,-27,427,15.4),(142,-36,398,12.4),(144,-38,390,12.7)],n=33,s=4)
mass(V((103,-9,559)),V((.26,0,-1)),49,19.41,18)
mass(V((102,8,562)),V((.29,.04,-1)),55,17.4,17.9)
mass(V((134,-17,469)),V((.22,-.19,-1)),43,15.6,16.7)
mass(V((143,-37,393)),V((.16,-.21,-1)),19,12.74,12.82)
base=V((144,-38,390))
A=V((.121,-.124,-.988)).normalized()
B=V((-.863,.508,-.16)).normalized()
C=A.cross(B).normalized()*-1
B=A.cross(C).normalized()
local=Matrix((A,B,C)).transposed().to_4x4()
local.translation=base
xf=local

def palm(x,y,z,w,d,a,t):
    return V((x,y-d*cos(a)+1.22*sin(a)**2,z+w*sin(a)-3*gauss((x-41)/25)))
grip=[(-15,3,1,10,9),(-4,2,1,14,12),(7,1,0,16.6,12),(18,.6,.3,19.4,12.5),(27,.4,0,21.8,11.3),(36,1,-.45,22.4,10),(44,1,-.3,20,8.7),(50,1.2,2,13,6),(52,2,3,8,5)]
grip=[(x,y-1.1,z,w*.93,d*.94) for x,y,z,w,d in grip]
lathe(skin,grip,38,3,palm)
sphere(skin,(20,.65,12.8),(19.8,11.1,10.7),rot('Y',-.44),22,11)
tips=[[(9,0,7,6),(18,1,12.9,9),(23,3,16,8.8),(34,8,21,7.41),(44,14,22.6,6.1),(50,20,22.45,5.4),(52,23,22.2,2.9)],
              [(33,-1,10.5,7),(45,-1,11,6),(62,.1,12,5.74),(76,5,12.8,5.13),(81,12,12.7,4.48),(83,15,12.4,2.7)],
              [(35,-2,.3,7),(48,-2,.2,6.55),(66,-.9,-.5,5.77),(79,7.6,-1.1,5.42),(86,18.7,-1.4,4.62),(88,22,-1.7,2.8)],
              [(33,-1,-10,6.7),(47,-1.6,-11,6.13),(64,1,-13,5.58),(73,7,-13.5,4.85),(80,18,-14,4.3),(81,21,-14.2,2.45)],
              [(28,0,-17,6),(40,1,-20,5.1),(54,3,-24.1,4.65),(62,8.22,-25.3,4.3),(68.2,16.6,-26.3,3.87),(69.8,19.3,-26.7,2.45)]]
resting=fingers(tips,local,'Left')
group('05   /   White jersey')
begin('Neck • throat and sternomastoid')
def throat(z,x,y,w,d,a,t):
    flex=2.41*gauss((abs(a if a<pi else a-tau)-.34-(z-658)*.013)/.17)*gauss((z-685)/32)
    return (x+(w+flex)*sin(a),y-(d+flex+2.4*gauss((z-682)/6)*gauss(sin(a)/.28))*cos(a),z)
lathe(skin,[(641,-6,-6,36,28),(660,-8,-9,31,26),(676,-10,-11,27,26),(692,-13,-14,26,26),(705,-16,-16,28,27),(722,-18,-19,29,26),(734,-21,-24,26,24)],66,5,throat)
end()
shirt=[(464,0,1,63,42),(473,0,1,67,45),(479,0,1,71,48),(490,-1,1,70,48),(518,-3,0,67,47),(539,-4,0,68,49),(564,-7,-2,75,51),(584,-9,-4,83,55),(606,-11,-5,92,59),(627,-11,-4,97,56),(643,-10,-3,94,49),(655,-9,-4,81,43),(663,-9,-6,63,37),(673,-9,-9,34,31)]
def jersey(a,t,r=0):
    z,x,y,w,d=blend(shirt,13*t)
    u=sin(a);v=cos(a);h=abs(u)
    front=max(0,v); back=max(0,-v)
    cinch=eased((z-470)/10)*(1-eased((z-630)/38))
    fold=(.69*sin(7*a+z*.083)+.6*cos(13*a-.033*z)+.43*cos(19*a-.12*z))
    for level,slope,amount,span,center,spread in [(484,-6,2.3,4,-.2,.98),(501,-16,2.5,4,.5,.61),(511,21,2.6,4.2,-.45,.53),(524,-25,1.9,3.4,.29,.59),(537,26,1.73,4.5,-.54,.4),(556,-23,1.8,4,.59,.57),(577,13,1.45,4,.3,.5),(616,-34,1.83,5,-.57,.36)]:
        c=(z-level-slope*u+2.4*cos(7*a))/span
        fold+=amount*(gauss(c)-.79*gauss(c-1.45))*gauss((u-center)/spread)
    fold+=.99*sin(.215*z+u*8)*gauss((z-560)/64)*h**3
    b=1.52*cinch*fold+r
    chest=5.8*gauss((z-605)/24)*gauss((h-.49)/.31)*front**.5+2.85*gauss((z-618)/27)*gauss((h-.51)/.46)*back
    z+=u*9*eased((z-497)/155)-17*front**2*eased((z-628)/45)
    return V((x+(w+b)*u,y-(d+b+chest)*v,z))
begin('Shirt • fitted body')
grid([[jersey(a,t) for a in circle(108)] for t in steps(135)],cotton)
for s in (-1,1):
    tube(rib,[jersey(s*(pi/2+.09*sin(t*pi)),t,.39) for t in steps(92)[:-14]],.67,7,1)
    tube(thread,[jersey(s*1.61,.78+.213*t,.42) for t in steps(32)],.43,7,1)
end()
begin('Shirt • crew collar')
def neckband(a,t):
    v=jersey(a,1-.035*(1-t))
    return v+V((sin(a),-cos(a),.56))*(.56+1.55*sin(pi*t))
grid([[neckband(a,t) for a in circle(86)] for t in steps(9)],rib)
grid([[neckband(a,1)-V((sin(a),-cos(a),.63))*t*10 for a in circle(86)] for t in steps(6)],rib)
for t in [.017,.16,.97]:tube(thread if t==.16 else rib,[neckband(a,t) for a in circle(86)+[tau]],.36 if t==.16 else .86,7,1)
end()
# Construct the cuff contour from the actual arm surface, then loft back into the shoulder.
for right in (True,False):
    body=cast([raised if right else resting])
    tag='Right' if right else 'Left'
    c=V((-97,-62,622) if right else (93,0,588))
    axis=V((-.16,-1,-.12) if right else (.26,.025,-1)).normalized()
    across=axis.cross(Z if right else Y).normalized()
    side=axis.cross(across)
    def rim(a,t,r=0):
        h=across*cos(a)+side*sin(a)
        origin=c-axis*(9*t+1.06*cos(3*a))
        hit=body.ray_cast(origin+h*60,-h,60)[0]
        return hit+h*(1.03+r+.47*sin(pi*t))
    def sleeve(a,t):
        edge=rim(a,1)
        h=across*cos(a)+side*sin(a)
        if right:
            path=[edge,V((-95,-39,625))+h*35.4,V((-86,-22,624))+h*36.5,V((-77,-3,624))+h*34,V((-66,14,623))+h*28,V((-60,29,623))+h*17,V((-58,30,623))+h*10]
        else:
            path=[edge,V((90,0,606))+h*27.8,V((86,-1,622))+h*28.9,V((81,-1,636))+h*27,V((75,-1,648))+h*22,V((66,-2,655))+h*16,V((60,-2,659))+h*7]
        return V(blend(path,t*6))+h*(1.12*sin(7*a+4*t)+.93*sin(4*a-15*t))*(sin(pi*t)**1.4)
    begin(tag+' • sleeve and inset rib')
    grid([[sleeve(a,t) for a in circle(78)] for t in steps(44)],cotton,True,False,True)
    grid([[rim(a,t) for a in circle(78)] for t in steps(8)],rib,True,False,True)
    grid([[rim(a,0,-2.2*t) for a in circle(78)] for t in steps(3)],rib)
    for t in [.04,.88,1]:tube(thread if t==.88 else rib,[rim(a,t,.05) for a in circle(78)+[tau]],.29 if t==.88 else .65,7,1)
    tube(rib,[sleeve(a,.49) for a in circle(78)+[tau]],.71,7,1)
    end()
group('06   /   Tailoring')
xf=pose((0,0,16))@Matrix.Diagonal((.91,.94,1,1))
legs={}
for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    leg=[(34,-116,2,28,29),(50,-114,1,30,33),(73,-112,2,31,34),(115,-103,2,32,35),(171,-91,1,34,35.5),(215,-82,-2,34.6,36),(242,-76,-5,36,38),(275,-69,-3,38,39),(331,-56,-1,41,42),(370,-48,2,43,45),(394,-44,2,44,47),(425,-40,3,42,49),(450,-37,1,38,47)] if s<0 else [(34,54,2,29,30),(50,53,3,30,33),(72,52,4,32,34),(114,52,4,32.2,35),(171,53,2,34,37),(211,53,0,34.5,38),(242,52,-2,36,39),(273,50,1,37,40),(330,46,2,40,43),(367,44,3,42,46),(395,43,3,43,48),(425,41,2,41,49),(450,37,2,38,47)]
    def drape(z,a,r=0,leg=leg,s=s):
        _,x,y,w,d=pick(leg,z)
        if s<0:
            x-=44.2*(1-eased((z-39)/357))
            y+=5.5*(1-eased((z-80)/234))
        else:
            x-=30*(1-eased((z-82)/303))
        w-=4*(1-eased((z-50)/224))
        d-=4*(1-eased((z-50)/224))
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
    tube(line,[drape(46,a,.075) for a in circle(88)+[tau]],.29,6,1)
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

group('07   /   Penny loafers')
for s in (-1,1):
    tag='Right' if s<0 else 'Left'
    xf=pose((-145 if s<0 else 22,7 if s<0 else 2,0),('Z',.01 if s<0 else 1.29))@Matrix.Diagonal((.93,1,.87,1))
    # y along shoe from rounded toe to heel, width and top line last.
    last=[(-86,2,17),(-84,12,22),(-80,19.5,25.6),(-69,24.1,27.8),(-53,26,30),(-42,26.25,33.4),(-31,24.5,39),(-22,23,46),(-12,22.5,52),(4,22.5,45),(18,22,43),(27,19,42),(33,14.1,41),(36,7,37),(37,2,30)]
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
    begin(tag+' • apron and saddle')
    grid([[shoePoint(y,a) for a in circle(44)] for y in samples],shoe,True,True,True)

    def saddle(t,u,k):
        a=pi*(.11+.78*t)
        return shoePoint(-45-2.1*cos(t*tau)+14*u,a,k)
    def apron(t,k=1):
        x=cos(t*pi)
        return shoePoint(-33-44*sin(t*pi)**.58,pi/2-1.03*x,k)
    tube(panel,[apron(t) for t in steps(48)],1.31,8,1)
    tube(edge,[apron(t,2.23) for t in steps(48)],.35,6,1)
    grid([[saddle(t,u,1.9) for t in steps(42)] for u in steps(12)],panel,False,reverse=True)
    for y in (.02,.97):
        tube(lace,[saddle(t,y,1.91) for t in steps(40)],.72,7,1)
    tube(lace,[saddle(.369+.262*t,.54,2.12) for t in steps(18)],1.16,6,1)
    for i in (-1,1):
        tube(edge,[shoePoint(-26+56*t,pi*.5+i*(1.06-.53*t),.39) for t in steps(36)],.85,7,1)
    lathe(skin,[(27,0,0,16,17),(44,0,0,17,20),(61,0,0,17,19.4),(83,0,0,18,20)],32,3)
    lathe(panel,[(33,0,-23,16,7),(45,0,-23,16,6),(53,0,-21,15,5),(58,0,-20,12,4),(59,0,-19,5,3)],28,3)
    end()
xf=I
group('08   /   Salt • fixed geometry')
crystal=paint('Halite','fffefb',.26,.04)
p=crystal.node_tree.nodes['Principled BSDF'].inputs
p['Emission Color'].default_value=(1,.988,.93,1)
p['Emission Strength'].default_value=1.13
arm=cast([raised])
centers=[]
def flake(point,r):
    rad=r*1.55
    if arm.find_nearest(point)[3]<rad+.14:return
    if any((v-point).length<rad+k for v,k in centers):return
    centers.append((point,rad))
    q=rot('Y',R(-pi,pi))@rot('X',R(-pi,pi))@rot('Z',R(-pi,pi))
    scale=V((R(.72,1.11),R(.6,.88),R(.81,1.22)))
    rows=[]
    for z,w in [(-1,.56),(-.61,.89),(.53,.88),(.89,.55)]:
        rows.append([point+q@(scale*V((w*sin(a+.3),-w*cos(a+.3),z)))*r for a in circle(5)])
    grid(rows,crystal,True,True)
begin('Salt • suspended crystals')
inv=hero.inverted()
for i in range(210):
    t=R(0,1)
    x=-208+54*t+R(-5,5)*(1+t)*(1+.45*sin(t*17))+sin(15*t)*1.8
    z=728-128*t
    r=R(.56,1.91)
    direction=hero.to_3x3()@Y
    origin=hero@V((x,-275,z))
    hit=arm.ray_cast(origin,direction,205)[0]
    if hit is not None:
        point=hit-direction*(r*1.68+R(.51,6.61))
        if 595<point.z<704:point.y-=1.37
    else:point=hero@V((x,-151+R(-7,7),z))
    flake(point,r)
for i in range(86):
    t=R(0,1)**1.38
    x=-155+R(-1,1)*(7+13*t**.55)-2*t
    flake(hero@V((x,-120+R(-8,8)*(1+t),602-t*391)),R(1.04,2.65))
salt=end()
salt.data.polygons.foreach_set('use_smooth',[False]*len(salt.data.polygons))
print('Check crystals',len(centers),flush=True)
# Torso counterturn and raised hip, tapering to zero at foot, ribcage and elbow.
for o in sc.objects:
    if o.name.startswith(('Right • pressed','Left • pressed','Belt','Trousers','Shirt • fitted')):
        for v in o.data.vertices:
            x,y,z=v.co/U
            t=eased((z-220)/220)*(1-eased((z-492)/98))
            a=.406*t
            v.co=V((x*cos(a)-y*sin(a)+t*7.33,x*sin(a)+y*cos(a),z+.077*x*t))*U
        o.data.update()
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
    b.ops.export_scene.gltf(filepath=str(D/'Nusret.glb'),export_format='GLB',export_yup=True,export_texcoords=False,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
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
        sc.render.filepath='//Nusret_Studio.png'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Nusret.blend'))
        sc.render.filepath=str(D/(name+'.png'))
    if MODE!='geometry':b.ops.render.render(write_still=True)
if final:
    view('Nusret_Studio',23,.44,(-48,-57,406),891,930,1510,True)
    view('Nusret_Detail',23,.41,(-83,-95,696),389,1296,1040)
    # Only the plate below uses linked duplicates. Neither delivery contains them.
    items=[o for o in sc.objects if o.type=='MESH' and o.name!='Seamless']
    for p in studio.objects:
        if p.type=='LIGHT':
            p.location.x*=1.33; p.data.size*=1.26; p.data.energy*=1.32
    for index,(ang,x) in enumerate([(-pi/2,0),(pi,449),(0,-449)]):
        turn=rot('Z',ang)
        pts=[turn@V(pt) for o in items for pt in o.bound_box]
        mid=(min(p.x for p in pts)+max(p.x for p in pts))*.5
        for o in items:
            item=o if index==2 else o.copy()
            if index!=2:studio.objects.link(item)
            item.matrix_world=Matrix.Translation((x*U-mid,0,0))@turn.to_4x4()
    sc.cycles.samples=5
    view('Nusret_Views',0,.35,(0,-25,406),1352,1950,1300)
elif MODE=='detail':
    view('brow',23,.43,(-23,-31,739),175,530,555)
    view('side',87,.35,(-23,-31,739),172,372,390)
    view('bun',-156,.34,(-23,-31,739),196,335,359)
elif MODE=='pinch':
    view('gesture',23,.44,(-119,-93,702),372,690,530)
    view('digits',23,.41,hero@V((-229,-129,762)),114,480,460)
    view('thumb',-158,.45,hero@V((-229,-129,762)),117,415,390)
    view('rest',23,.41,(143,-38,352),137,340,449)
elif MODE=='torso':
    view('pecs',23,.44,(-48,-67,649),480,685,544)
    view('back',162,.68,(-10,-9,632),391,520,508)
    view('sleeve',-58,.44,(-89,-42,634),230,424,454)
elif MODE=='draft':
    view('full',23,.44,(-49,-57,406),890,560,932)
    view('crystal',23,.37,(-135,-117,695),244,513,537)
    view('tailor',23,.44,(-28,-5,257),540,416,642)
    view('sideAll',90,.35,(0,-72,406),888,392,800)
    view('backAll',180,.35,(-36,-8,406),886,414,770)
