"""14 | Portrait in red. Original static sculpture. Blender 4.5.18 LTS -b -t 1."""
import os
if os.name=='nt':
    import ctypes as ct
    k32=ct.windll.kernel32
    this=ct.c_void_p(-1)
    current,system=ct.c_size_t(),ct.c_size_t()
    if k32.GetProcessAffinityMask(this,ct.byref(current),ct.byref(system)):
        allowed=[1<<i for i in range(64) if current.value & (1<<i)]
        mask=sum(allowed[-1:])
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
U=.00231
rng=random.Random(1407)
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
    if rough>.6:p['Specular IOR Level'].default_value=.145
    if grain: fabrics.append((m,grain))
    return m


# Pigments and finishes
skin=paint('Sunlit terracotta','b26b40',.465,0,.152)
rosy=paint('Warm contour','b96949',.54)
shade=paint('Crease','92492d',.61)
ink=paint('Nostril','47231c',.74)
mouth=paint('Mouth interior','2a0a0b',.82)
upper=paint('Upper lip','a75039',.56)
lower=paint('Vermilion','c86a52',.48)
tongue=paint('Tongue','9a4044',.61)
ivory=paint('Enamel','fff4de',.35)
white=paint('Warm ivory','f8e8d6',.4)
brown=paint('Chocolate','65321c',.4)
black=paint('Pupil','100909',.32)
glow=paint('Pinpoint','ffffff',.23)
hair=paint('Espresso','211512',.59)
tuft=paint('Walnut','352018',.556)
light=paint('Chestnut','4b2c1b',.617)
fade=paint('Temple shadow','543323',.74,0,.4)
scarlet=paint('Scarlet jersey','ae0917',.76,0,.28)
darkred=paint('Knit rib','a10e18',.69,0,.37)
band=paint('Collar','fff8ed',.7,0,.32)
short=paint('Ivory twill','f5f0e8',.82,0,.34)
seam=paint('Edge piping','dfd8cf',.74,0,.3)
seven=paint('Black seven','131318',.63)
sock=paint('Graphite rib','221f23',.83,0,.63)
leather=paint('Pearl leather','fcfaf2',.42,0,.14)
welt=paint('Welt','dbd5ce',.54)
sole=paint('Stud plate','c9c4bc',.41,.1)
nail=paint('Nails','db9471',.49)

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
        caps0=[tuple(range(start+n-1,start-1,-1)),tuple(range(len(verts)-n,len(verts)))]
        faces.extend([loop[::-1] if reverse else loop for loop in caps0])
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
        a=(t-.5)*(pi-.064)
        rows.append([V(pos)+rot@V((r[0]*cos(a)*sin(u),-r[1]*cos(a)*cos(u),r[2]*sin(a))) for u in circle(n)])
    grid(rows,m,True,True)
def tube(m,pts,r=1,n=9,s=3,axis=None,flat=1):
    p=curve([(*x[:3],x[3] if len(x)>3 else r) for x in pts],s)
    rows=[];v=V(axis) if axis else None
    for i,c in enumerate(p):
        z=(V(p[min(len(p)-1,i+1)][:3])-V(p[max(0,i-1)][:3])).normalized()
        if v is None or abs(v.dot(z))>.998:v=Y if abs(z.y)<.96 else X
        v=(v-z*v.dot(z)).normalized();w=z.cross(v)
        rows.append([V(c[:3])+max(.055,c[3])*(v*flat*cos(a)+w*sin(a)) for a in circle(n)])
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


def sat(t):return max(0.,min(1.,t))
def ease(a,b,x):
    t=sat((x-a)/(b-a));return t*t*(3-2*t)
def sp(x,p):return math.copysign(abs(x)**p,x)
def val(seq,z):
    # Hermite interpolation of a cross section at a physical height
    if z<=seq[0][0]:return seq[0][1:]
    for i,(a,*v) in enumerate(seq[:-1]):
        if z<=seq[i+1][0]:
            b0,*w=seq[i+1];f=(z-a)/(b0-a)
            aa=seq[max(0,i-1)];bb=seq[min(len(seq)-1,i+2)]
            return [x+(y-x)*f*f*(3-2*f)+(b0-a)*f*(1-f)*((1-f)*(y-aa[j+1])/(b0-aa[0])-f*(bb[j+1]-x)/(bb[0]-a)) for j,(x,y) in enumerate(zip(v,w))]
    return seq[-1][1:]
def sweep(m,fn,lo,hi,n,h):
    grid([[fn(lo+(hi-lo)*t,a) for a in circle(n)] for t in steps(h)],m,True,True)
def trace(m,fn,r,n=40,size=7):
    tube(m,[tuple(fn(a)) for a in circle(n)+[tau]],r,size,1)
def line(m,fn,r,n=16,size=8):
    tube(m,[(*fn(t),r(t) if callable(r) else r) for t in steps(n)],1,size,1)
def rounded(m,center,radii,orient=Matrix.Identity(3),p=.5,n=16):
    rows=[]
    for t in steps(10):
        u=(t-.5)*(pi-.016)
        rows.append([V(center)+orient@V((radii[0]*sp(cos(u)*sin(a),p),-radii[1]*sp(cos(u)*cos(a),p),radii[2]*sp(sin(u),p))) for a in circle(n)])
    grid(rows,m,True,True)
def side(s):return 'Right' if s<0 else 'Left'


# Head, all coordinates relative to the tragus. The profile, lid curves and
# mouth are drawn directly for the lifted, open-jawed portrait on sheet 14.
group('01   /   Victory portrait')
xf=pose((0,-8,738.5),('Z',.239),('X',-.267),('Y',-.018))
# z, half-width, central facial plane, occiput
sk=[(-55,3,-33,-26),(-54,9,-42,-22),(-51,16,-45,-8),(-45,22,-44,5),
    (-37,29,-42,17),(-29,32,-42,28),(-20,33.4,-42,35),(-10,37,-41,39),
    (0,38,-40,41),(10,37.6,-40,42),(21,37.5,-40,42),(33,36,-37,40),
    (43,30,-30,35),(50,22,-21,27),(55,11,-11,16),(56.6,2,0,5)]
def planes(x,z):
    a=abs(x)
    def bump(u,v,w,h):return exp(-((a-u)/w)**2-((z-v)/h)**2)
    ridge=10.24*bump(0,-3,5.74,12)+6.03*bump(0,-7.4,6.68,4.64)+7.1*bump(5.9,-8.4,3.65,3.5)
    philtrum=1.16*bump(2.6,-14,1.6,4)-.67*bump(0,-15,1.6,3)
    eyes=-5.7*bump(15,4,10.2,6.3)+5.9*bump(15.5,12+.11*a,13,4.3)+1.9*bump(3,11,5,7)
    bone=7.26*bump(23,-4.5+.22*(a-20),8.6,5.8)+2.6*bump(13,-7,9,5)-4.6*bump(23,-18,8,9)
    jaw=3.3*bump(25,-32,6,9)+4.28*bump(0,-45.5,12,5.2)-1.06*bump(0,-45,2.1,4.1)-1.7*bump(0,-39,8,3)
    laugh=1.55*bump(13-.45*(z+16),-17,3,7)-1.5*bump(11-.48*(z+16),-17,1.85,8)
    muzzle=4.1*bump(0,-21,16.5,11)+2.3*bump(13,-26,4.5,10)
    cavity=-5.2*bump(0,-26,9,8)
    d=sqrt((x/12.8)**2+((z+26.45)/10.85)**2)
    cushion=(3.5+1.0*ease(-23,-34,z))*gauss((d-1.03)/.265)
    forehead=1.32*bump(4,16,2.8,5)-.72*bump(1.7,17,1.15,5)
    return ridge+philtrum+eyes+bone+jaw+laugh+muzzle+cavity+cushion+forehead
def headxyz(z,a):
    w,front,back=val(sk,z);x=w*sin(a);f=cos(a)
    flatten=.86-.18*gauss((z+24)/25)
    y=(front+back)/2-(back-front)/2*sp(f,flatten if f>0 else 1.)
    if f>0:y-=planes(x,z)*ease(.08,.53,f)**.8
    return V((x,y,z))
def fy(x,z):
    w=val(sk,z)[0]
    return headxyz(z,math.asin(min(.99999,abs(x)/w))).y
begin('01.1  Cheek planes and angular mandible')
sweep(skin,headxyz,-55,56.6,184,149)
face=end()
# Delicate baked complexion variation across the continuous facial surface.
complexion=paint('Complexion','ffffff',.51)
face.data.materials[0]=complexion
attr=face.data.color_attributes.new(name='Complexion',type='FLOAT_COLOR',domain='POINT')
tone=complexion.node_tree.nodes.new('ShaderNodeVertexColor')
tone.layer_name='Complexion'
complexion.node_tree.links.new(tone.outputs[0],complexion.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
local=xf.inverted()
for i,v in enumerate(face.data.vertices):
    x,y,z=local@(v.co/U);a=abs(x)
    def tint(X,Z,W,H):return exp(-((a-X)/W)**2-((z-Z)/H)**2)*ease(3,-25,y)
    flushing=.48*tint(21,-8,11,8)+.21*tint(2,-9,7,4)
    shadow=.36*tint(15,5,10,7)+.34*tint(22,-22,7,10)+.29*tint(0,-40,30,13)
    attr.data[i].color=tuple((1-shadow)*(c*(1-flushing)+d*flushing) for c,d in zip(color('b26b40'),color('cb6044')))+(1,)
for s in (-1,1):
    begin('01.2  '+side(s)+' ear and concha')
    sphere(skin,(38*s,0,-6),(6.8,5.4,11.8),rot('Y',.19*s),26,17)
    sphere(rosy,(39.7*s,-4,-5),(4.8,1.84,7.7),rot('Y',.23*s),22)
    sphere(shade,(39.6*s,-5.35,-5.3),(2.8,1,4.7))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(36,-3,1,1),(38,-4,4.6,1.7),(42,-4.6,4.3,1.85),(44,-4,-.5,1.6),(43,-4,-8,1.4),(40,-3.7,-14.5,1.7),(37,-3,-14,1)]],n=11)
    tube(skin,[(s*x,-6,z,r) for x,z,r in [(37,-8,1.4),(39,-5,1.25),(39,-2,1.3),(42,0,.5)]])
    end()
begin('01.3  Nasal wings and nares')
for s in (-1,1):
    sphere(ink,(s*5.23,fy(5.23,-10.23)+.08,-10.23),(2.83,1.12,1.24),rot('Y',.28*s)@rot('X',.47),22)
    line(rosy,lambda t:(s*(7.4+2.1*sin(t*pi)),fy(7.4+2.1*sin(t*pi),-11.2+5*t),-11.2+5*t),lambda t:.1+.34*sin(t*pi),14)
end()
for s in (-1,1):
    begin('01.4  '+side(s)+' eye, iris and lids')
    def eyeX(t):return s*(15.35+9.63*t)
    def ez(t):return 3.25+1.34*t
    def cap(t):return max(.001,1-t*t)**.7
    def eyeY(x,z):
        t=(abs(x)-15.35)/9.63
        return fy(x,z)-.41-4.75*max(0,1-t*t-((z-ez(t))/5.6)**2)
    # Elliptic white curved toward the cornea, embedded rim.
    def eyep(t,h):
        x=eyeX(t);z=ez(t)+cap(t)*h
        return V((x,eyeY(x,z),z))
    rows=[]
    for t in steps(38):
        u=(t*2-1)*.994
        rows.append([eyep(u,.55+3.64*sin(v))+V((0,1.32*(1-cos(v)),0)) for v in circle(28)])
    grid(rows,white,True,True,s>0)
    def lens(mat,r,out,dx=0,dz=0):
        # Front face projects directly onto the eye curve, back buried.
        def pt(h,a):
            x=s*15.05+dx+r*cos(h)*sin(a)
            z=4.6+dz-r*cos(h)*cos(a)
            return (x,eyeY(x,z)+.42-(out+.42)*sin(h),z)
        sweep(mat,pt,-1.49,1.49,26,12)
    lens(ink,4.19,.27);lens(brown,3.77,.47);lens(black,2.55,.75)
    lens(glow,.86,1.02,1.04,1.26)
    lens(glow,.33,.88,-1.33,-1.24)
    for top in [True,False]:
        def lid(t):
            u=1.98*t-.99
            return eyep(u,4.26 if top else -3.15)
        line(skin if top else rosy,lid,lambda t:.49+(1.22 if top else .84)*sin(t*pi),32,10)
        if top:
            line(hair,lambda t:lid(t)+V((0,-.71,-.95)),lambda t:.115+.438*sin(t*pi)**.45,30)
            def crease(t):
                u=1.72*t-.87;x=eyeX(u);z=ez(u)+cap(u)*5.58+1.14
                return (x,fy(x,z),z)
            line(shade,crease,lambda t:.08+.365*sin(pi*t),24)
        else:
            def undereye(t):
                u=t*1.59-.68;x=eyeX(u);z=ez(u)-5.94*cap(u)
                return (x,fy(x,z),z)
            line(rosy,undereye,lambda t:.08+.29*sin(pi*t),18)
    end()
    begin('01.5  '+side(s)+' angled brow')
    def brow(t):
        a=4.3+23*t;z=11.22+3.2*sin(2.7*t)-1.27*t+1.16*t*t-.36*s
        return (s*a,fy(a,z)-.64,z)
    tube(hair,[(*brow(t),.25+2.97*(1-t**3)*ease(0,.13,t)**.45) for t in steps(26)],n=12,s=1,axis=Y,flat=.57)
    for j in range(16):
        t0=j/18.
        line(tuft,lambda t:V(brow(t0+.073*t))+V((0,-1.02,(t-.5)*3.9*(1-t0**3))),lambda t:.08+.14*sin(pi*t),4,6)
    end()
# Rounded shout. A dark oral vault occupies the indented muzzle.
begin('01.6  Oral vault')
def front(x,z):return -47.71+.024*x*x+.012*(z+23)**2
def vault(h,a):
    x=11.82*sp(cos(h)*sin(a),.88);z=-26.25-9.89*sp(cos(h)*cos(a),.85)
    return (x,front(x,z)+2-2.18*sin(h),z)
sweep(mouth,vault,-1.55,1.55,54,23)
sphere(tongue,(0,-46.23,-32.77),(7.52,.93,2.47),None,32,16)
end()
begin('01.7  Incisors, canines and lower teeth')
for s in (-1,1):
    for x,r in [(2.16,2.15),(6.14,1.79),(9.18,1.28)]:
        z=-17.95-.019*x*x
        rounded(ivory,(s*x,front(x,z)-.24,z),(r,1.05,2.25-.011*x*x),rot('Z',s*.042*x)@rot('Y',.043*s*x),.43)
    for x in [1.54,4.60]:
        z=-34.88+.015*x*x
        rounded(ivory,(s*x,front(x,z)-.38,z),(1.54,.74,1.52),rot('Z',s*.041*x)@rot('Y',-.045*s*x),.48)
end()
begin('01.8  Cupid bow and lower lip')
for sign in [-1,1]:
    def lip(t):
        u=2*t-1;x=12.28*u
        h=(1-u*u)**.59
        z=-26.7+sign*h*(10.31 if sign==1 else 9.45)+(.86*gauss((abs(x)-3.6)/2.25) if sign==1 else 0)
        return (x,front(x,z)-1.36+1.45*u*u,z)
    tube(upper if sign==1 else lower,[(*lip(t),.56+(1.44 if sign==1 else 1.84)*sin(pi*t)**.63) for t in steps(52)],n=14,s=1,axis=Y,flat=1.16)
for s in [-1,1]:
    def cheek(t):
        x=8+6*t+1.9*sin(pi*t);z=-11-17*t
        return (s*x,fy(x,z)+.02,z)
    line(rosy,cheek,lambda t:.085+.39*sin(pi*t),24)
end()

# Tapered temples, graduated nape, swept curls. Hair follows the skull.
group('02   /   Short curls')
begin('02.1  Taper')
def root(a):
    c=cos(a)
    return -26+28*ease(-1,0,c)+13*ease(-.20,.34,c)+18*ease(.54,.762,c)-3*ease(.76,1,c)-12*gauss((c-.234)/.075)
def hairpos(a,t,h=0):
    c=cos(a);z=root(a)+(56.53-root(a))*t
    p=headxyz(z,a);v=V((sin(a),-c,0))
    k=ease(30,56.6,z);w=ease(.06,.49,t)
    puff=1.1+w*(2.55+4*ease(.24,.86,c))+.56*sin(a*11+4*t)*w
    return p+(puff+h)*((1-k)*v+k*Z)+V((-3*k,0,1.65*k))
sweep(fade,lambda t,a:hairpos(a,t,-.34),0,1,94,32)
end()
begin('02.2  Hairline and crown')
def darkroot(a):return .028+.29*(1-ease(.45,.86,cos(a)))
sweep(hair,lambda t,a:hairpos(a,darkroot(a)+(1-darkroot(a))*t,0),0,1,110,27)
for j,a in enumerate(circle(82)):
    t0=darkroot(a)
    tt=.26+R(-.05,.05)
    line(tuft if j%3 else hair,lambda t:hairpos(a+t*.134,t0+tt*t,.25),lambda t:.09+.67*sin(t*pi),9,6)
    if t0>.16:
        for k in range(2):
            line(tuft,lambda t:hairpos(a+k*.038+t*.051,R(.02,.06)+t*.32,-.32),lambda t:.07+.29*t,6,5)
end()
begin('02.3  Swept espresso locks')
for j,a in enumerate(circle(43)):
    rootT=darkroot(a)+R(.012,.054)
    wav=R(.058,.16)
    def strand(t,off=0,alt=0):
        tt=rootT+(.96-rootT)*t
        alpha=a-.28*t+.058*sin(3*pi*t+j*.7)+wav*sin(1.6*t*pi)+off
        return hairpos(alpha,tt,.12+1.76*sin(t*pi)**.65+alt)
    line(hair if j%3 else tuft,strand,lambda t:.21+2.53*sin(t*pi)**.53,21,10)
    for k in (-1,1):
        line(tuft if j%4 else light,lambda t:strand(t,.029*k,2.24*sin(pi*t)**.6),lambda t:.08+.51*sin(pi*t),21,6)
for i in range(16):
    x=-30+1.45*sin(3*i)+i*3.97;z=29.4+.12*abs(x)+R(-.94,.94)
    y=fy(x,z)+1.36
    crest=R(18,22)-.009*(x+7)**2
    bend=R(4.6,10)
    def roll(t,offset=0):
        return V((x*(1-.38*t)-bend*sin(pi*t)*.8+19*t*t+offset+2.56*sin(pi*t*1.95+.23*i)*sin(pi*t),y-5.1*sin(t*2*pi)+31*t*t,z+crest*sin(t*2.34)+8.45*t+1.14*sin(t*pi*4+i*.35)))
    line(tuft if i%4==0 else hair,roll,lambda t:.48+3.14*sin(t*pi)**.63,26,11)
    for k in (-1,0,1):
        line(light if k==1 and i%3==1 else tuft,lambda t:roll(t,k*1.43)+V((0,-cos(t*3.4),sin(t*3.4)))*(3.31-.14*abs(k))*sin(t*pi)**.83,lambda t:.094+.53*sin(t*pi),24,6)
end()

# HAIR
xf=I
group('01b   /   Neck')
begin('01.9  Throat and sternomastoid')
def throat(z,a):
    y,w,d=val([(635,5,28,23),(660,3,29,28),(685,0,27.4,28),(705,-3,28,26),(729,-4,30,24)],z)
    c=abs(sin(a))
    tendon=2.25*gauss((c-.32-.008*(z-657))/.126)*ease(0,.45,cos(a))
    return ((w+tendon)*sin(a),y-(d+tendon+2.8*gauss((z-677)/6)*gauss(c/.32))*cos(a),z)
sweep(skin,throat,635,729,76,38)
end()

# HEAD

# The textile surfaces are sculpted around the final torso, not an armature.
group('03   /   Scarlet match shirt')
torso=[(395,78,54,3),(400,78.6,54,3),(409,76,51,3),(421,70,47,2),
       (435,67,44,2),(447,64,43,2),(472,63,44,3),(498,64,45,3),
       (531,71,48,3),(555,77,52,4),(583,86,54,5),(604,93,52,7),
       (620,90,47,8),(635,76,40,7),(645,55,36,6),(657,35,30,3),(660,28,25,3)]
def shirt(z,a,d=0):
    w,breadth,c=val(torso,z);u,v=sin(a),cos(a)
    x=w*u;y=c-breadth*v
    side=abs(u)
    def g(q,h):return gauss((z-q)/h)
    relief=0.
    if v>0:
        relief+=7.6*g(586+4*side,28)*gauss((abs(x)-39)/35)
        relief-=2.5*g(558+14*side,7)*gauss((abs(x)-50)/32)
        relief+=3.1*g(548+41*side,9)*side
        relief+=2.4*g(518+43*side,7)*side**2
        relief+=2.75*g(510,63)*gauss((abs(x)-23)/20)
    else:
        relief+=4.2*g(591,36)*gauss((abs(x)-46)/31)
        relief-=2.35*g(575,74)*gauss(x/10)
    # Compression wrinkles and radiating fabric tension under each arm.
    for axis,sl,slope,amp,width in [(411,5,19,3.6,5.4),(426,-1,-13,3.2,6),(444,-4,16,4,6.4),(466,13,19,2.2,7.2),(487,-7,-21,2.6,8),(533,9,37,2.3,7)]:
        mid=axis+sl*sin(a*3+.03*axis)+slope*u
        relief+=1.29*amp*(g(mid,width)-.63*g(mid+width*1.19,width*.73))*(.38+side*.65)
    relief+=g(465,69)*(sin(10*a+.04*z)+.6*sin(17*a+.024*z)+.6*cos(24*a-.041*z))
    relief+=.25*cos(46*a+.3*sin(.033*z))
    # Dip the collar in front and tip the hem toward one hip.
    drop=ease(626,658,z)*(8.65*v+1.52*cos(2*a))
    hem=ease(438,398,z)*(2.44*sin(2*a+.47)+1.63*sin(a))
    return V((x+u*(relief*(1-.57*side**5)+d),y-v*(relief+d),z-drop+hem))
begin('03.1  Knitted body, draped hem and ribs')
sweep(scarlet,shirt,395,660,144,112)
trace(darkred,lambda a:shirt(399,a,.18),.58,118,6)
trace(scarlet,lambda a:shirt(397,a,.17),.37,118,6)
for s in [-1,1]:
    line(darkred,lambda t:shirt(399+195*t,s*(1.51+.055*sin(t*5)),.19),.53,77,6)
end()
# Narrow tonal pinstripes raised on the jersey surface.
begin('03.2  Woven channels')
for a in circle(44):
    line(darkred,lambda t:shirt(402+t*246,a+.008*sin(t*6+a*4),.11),.24,89,5)
end()
begin('03.3  Crew rib and inner binding')
def neckband(t,a):
    t=sat(t)
    p=shirt(654+6*t,a,.66+.61*sin(t*pi))
    return p+V((0,0,1.65*t))
sweep(band,neckband,0,1,80,10)
trace(darkred,lambda a:neckband(.048,a),.8,77)
trace(seam,lambda a:neckband(.21,a),.34,77)
end()
# A close conforming raised seven. Each row is a closed thin print ribbon.
def number(mat,fn):
    def stroke(u0,v0,u1,v1,w0,w1):
        dx=u1-u0;dz=v1-v0;norm=math.hypot(dx,dz)
        rows=[]
        for t in steps(25):
            row=[]
            for i in range(16):
                a=i*pi/8
                q=(w0+(w1-w0)*t)*.5*sp(sin(a),.68)
                row.append(fn(u0+dx*t-dz*q/norm,v0+dz*t+dx*q/norm,.66-.68*sp(cos(a),.26)))
            rows.append(row)
        grid(rows,mat,True,True)
    stroke(-.29,.419,.288,.419,.163,.163)
    stroke(.205,.38,-.17,-.5,.178,.164)
begin('03.4  White seven | back')
number(band,lambda u,v,d:shirt(564+v*102,pi+u*1.14,d+.15))
end()
group('04   /   Sleeves and bare arms')
handskin=paint('Hands and arms','ffffff',.48)
tone=handskin.node_tree.nodes.new('ShaderNodeVertexColor')
tone.layer_name='Sunset'
handskin.node_tree.links.new(tone.outputs[0],handskin.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
for s in [-1,1]:
    begin('04.1  '+side(s)+' sleeve and cuff')
    def sleeve(z,a,offset=0):
        x,y,w,h=val([(543,113,18,28.5,28.6),(550,110,17,28.6,28.72),(567,105,15,27.9,30.5),
        (589,98,12,29.6,32.4),(605,91,10,29.4,31),(620,84,8,26.6,26),(632,76,6,19,17),(637,70,5,9,10),(638,67,5,2,4)],z)
        u=sin(a);v=cos(a)
        f=ease(595,550,z)
        q=f*(.77*sin(7*a+.06*z)+.44*sin(12*a-.04*z))+.95*gauss((z-563-8*s*u)/4)
        return V((s*x+(w+q+offset)*u,y-(h+q+offset)*v,z-10*s*u*f-2.2*f*v))
    sweep(scarlet,sleeve,543,638,66,40)
    sweep(band,lambda z,a:sleeve(z,a,.76),543,548,68,5)
    trace(darkred,lambda a:sleeve(550.1,a,.67),.67,68)
    trace(seam,lambda a:sleeve(543.4,a,.91),.44,68)
    line(darkred,lambda t:shirt(608+42*t,s*(.88-.18*t),.3),.68,25)
    end()
    begin('04.2  '+side(s)+' arm | triceps, elbow and tendons')
    def arm(z,a):
        x,y,w,h=val([(391,191,42,12.35,9.9),(403,185,40,12.15,10.8),(413,178,38,13.28,11.63),
            (431,166,37,15.89,13.17),(453,152,35,20.13,17.8),(471,141,33,20.76,19.2),
            (484,134,31,18.87,18.9),(495,129,30,18.28,20.15),(503,125,27,18.87,19.6),
            (522,118,21,23.47,23.5),(535,113,18,23.52,23.28),(544,109,17,22.36,22.16),(555,104,15,20.2,20.6),(571,100,14,17.5,18.4)],z)
        u=s*sin(a);v=cos(a)
        relief=4.22*gauss((z-528)/16)*max(v,0)**3+2.94*gauss((z-525)/22)*max(-v,0)**2
        relief-=1.7*gauss((z-497-9*u)/2.8)*max(v,0)**3
        relief+=2.05*gauss((z-462)/23)*sin(3*a*s+.051*z)
        relief+=1.06*gauss((z-440)/28)*sin(4*a*s-.049*z)
        relief+=.87*gauss((z-418)/18)*sin(7*a+.027*z)
        return V((s*(x+(w+relief)*u),y-(h+relief)*v,z))
    sweep(skin,arm,391,571,56,65)
    for j in range(2):
        line(skin,lambda t:arm(417+57*t,-s*(.2+.49*j-.4*t)) + V((0,.24,0)),lambda t:.2+.63*sin(t*pi),21,7)
    # Palm, thenar and five splayed fingers in the wrist's local frame.
    origin=V((s*185,40,403))
    forward=V((s*.515,.075,-.854)).normalized()
    lateral=V((s*.855,0,.515)).normalized()
    volar=forward.cross(lateral).normalized()*s
    def hand(u,v,h):
        return origin+forward*u+lateral*v+volar*h
    def pad(t,a):
        w,d,y=val([(-5,8,7,0),(3,11.7,10.4,0),(13,15,11,0),(24,18.7,9.5,0),(32,19.6,8.4,0),(39,18,6.4,.2),(42,14,4,0),(43,6,2,0)],t)
        v=w*sp(sin(a),.8)
        h=-s*d*sp(cos(a),.85)+y+.009*v*v
        if h>0:h-=2.9*gauss((t-25)/10)*gauss(v/8.3)
        return hand(t+v*.097,v,h)
    sweep(skin,pad,-5,43,40,26)
    def digit(ctrl):
        pts=curve(ctrl,4)
        tube(skin,[(*hand(x,y,z),r) for x,y,z,r in pts],n=16,s=1,axis=volar,flat=.937)
    digit([(6,6,2,6),(14,10,5,9.3),(21,14,5,8.4),(24,20,5,6.59),(26,24,5.63,5.93),(26.6,29.3,7,5.2),(26,35,8,5.31),(25.3,38.4,8.15,4.25),(25.2,40.2,8.13,2.4),(25.2,40.97,8.11,.62)])
    # t length, knuckle offset, fan angle, pad width
    tips=[]
    for i,(length,start,drift,r) in enumerate([(36,13.97,12,5.03),(41,4.33,3.1,5.11),(38,-5.4,-9.25,4.85),(31,-14,-18,4.21)]):
        startU=[40,40.7,39,35.2][i]
        def digitpt(t,k):
            return (startU+length*t,start+drift*t+.37*sin(pi*t),.91+1.24*gauss((t-.19)/.38)+3.63*t**3+i*.23,k*r)
        digit([digitpt(t,k) for t,k in [(-.26,1.16),(-.01,1.02),(.18,.94),(.36,.91),(.44,.955),(.55,.86),(.69,.865),(.76,.82),(.858,.814),(.939,.71),(.986,.4),(1,.14)]])
        tips.append(digitpt(.858,1))
    bare=end()
    # Fuse intersecting pieces once into one editable, continuous arm and hand.
    b.context.view_layer.objects.active=bare
    bare.select_set(True)
    bare.data.remesh_voxel_size=.86*U
    bare.data.use_remesh_preserve_volume=True
    b.ops.object.voxel_remesh()
    def bake(kind,**kw):
        mod=bare.modifiers.new('Form',kind)
        for k,v in kw.items():setattr(mod,k,v)
        b.ops.object.modifier_apply(modifier=mod.name)
    bake('SMOOTH',factor=.72,iterations=5)
    bake('DECIMATE',ratio=.34)
    bare.data.polygons.foreach_set('use_smooth',[True]*len(bare.data.polygons))
    bare.select_set(False)
    bare.data.materials.clear()
    bare.data.materials.append(handskin)
    col=bare.data.color_attributes.new(name='Sunset',type='FLOAT_COLOR',domain='POINT')
    for i,vertex in enumerate(bare.data.vertices):
        local=vertex.co/U-origin
        u,v,h=local.dot(forward),local.dot(lateral),local.dot(volar)
        warmth=ease(-2,26,u)*ease(-5,5,h)
        fold=gauss((u-33-.16*v-.008*v*v)/.79)*gauss((v+5)/11)
        fold+=gauss((v-2-.047*(u-18)**2)/.97)*gauss((u-21)/9.2)
        fold*=ease(2,5,h)
        col.data[i].color=tuple((c+(d-c)*warmth)*(1-.25*fold) for c,d in zip(color('b26b40'),color('ca7d52')))+(1.,)
    def nailpos(u,v):
        ok,pt,nrm,idx0=bare.ray_cast(hand(u,v,-20)*U,volar)
        assert ok
        return pt/U+volar*.235
    begin('04.3  '+side(s)+' hand | nail plates and palmar folds')
    for i,(u,v,h,r) in enumerate(tips):
        direction=(forward+lateral*[.333,.075,-.244,-.58][i]+volar*.2).normalized()
        other=volar.cross(direction).normalized()
        plane=Matrix((direction,other,direction.cross(other))).transposed()
        sphere(nail,nailpos(u,v),(r*.77,r*.575,.55),plane,16,9)
    sphere(nail,nailpos(26,34.8),(3.81,2.98,.68),Matrix((lateral,forward,volar*s)).transposed(),16,9)
    end()


group('05   /   Tapered ivory shorts')
# Each hem is normal to the thigh. A soft inner seam and a higher outer edge.
for s in [-1,1]:
    def shorts(z,a,d=0):
        x,y,w,h=val([(292,76,-3,45.2,46.8),(299,74,-3,45,46.75),(326,64,-2,44,47),
            (347,53,2,43.6,49),(363,43,4,44.6,50.4),(382,36.5,4,44.3,47.6),
            (398,27,3,36,39),(411,25,3,35,35),(418,22,3,32,33)],z)
        u=s*sin(a);v=cos(a)
        k=ease(352,293,z)
        q=.86*sin(5*a+.039*z)+.67*cos(7*a-.057*z)+.43*cos(11*a+.063*z)
        q+=1.82*gauss((z-381-16*u)/6)-1.77*gauss((z-373-19*u)/5)
        q+=1.47*gauss((z-351-24*u)/7)
        q-=2.68*gauss((u+.48)/.18)*v*gauss((z-368)/28)
        inner=ease(324,374,z)*ease(-.09,-.85,u)
        x=(x+(w+q+d)*sp(u,.89))*(1-.86*inner)+inner*.48
        y-=(h+q+d)*sp(v,.85)
        y-=ease(346,389,z)*max(0,-u)*v*14
        return V((s*x,y,z+k*(13.4*u+1.65*sin(3*a))))
    begin('05.1  '+side(s)+' shorts | pressed fold and turned hem')
    sweep(short,shorts,292,418,80,54)
    trace(seam,lambda a:shorts(295.1,a,.42),.39,78)
    trace(band,lambda a:shorts(299.4,a,.21),.39,78)
    for off in [-.024,.024]:
        line(seam,lambda t:shorts(293+113*t,s*(1.47+off),.21),.46,42)
    end()
    if s<0:
        begin('05.2  Black seven | right front')
        number(seven,lambda u,v,d:shorts(323+v*30,-.22+.686*u,d+.2))
        end()
begin('05.3  Saddle seam')
lathe(short,[(347,0,3,2.4,8),(355,0,4,13,29),(371,0,4,29,42),(391,0,3,41,46.2),(406,0,3,39,41),(413,0,3,30,35)],50,4)
end()
group('06   /   Legs and match socks')
for s in [-1,1]:
    begin('06.1  '+side(s)+' knee and quadriceps')
    def thigh(z,a):
        x,y,w,h=val([(183,129,2,17,16),(199,123,-1.6,20.8,21),(210,119,-3.5,23.4,23.8),(222,114,-6,25,25.7),
        (235,109,-9,25.9,27),(250,102,-11,25.95,28.64),(268,96,-10,28,29.3),
        (285,89,-8,30.35,32),(306,80,-5,33.6,35.6),(327,72,-2,36,37),(341,65,-1,33,31)],z)
        u=sin(a)*s;v=cos(a)
        k=5.7*gauss((z-257)/13)*gauss(u/.53)*max(0,v)
        k+=4.75*gauss((z-278+11*u)/15)*gauss((u+.48)/.38)
        k+=3.06*gauss((z-263)/9)*gauss((u-.8)/.31)
        k+=2.87*gauss((z-248)/15)*gauss((u+.84)/.3)
        k-=1.5*gauss((z-241+5*u)/2.9)*max(v,0)
        k-=2.7*gauss((z-252+5*u)/4)*max(-v,0)
        k+=2.34*gauss((z-212)/21)*gauss((u-.45)/.26)-1.74*gauss((z-268-9*u)/5)*gauss((u-.58)/.28)
        return V((s*(x+(w+k)*u),y-(h+k)*v,z))
    sweep(skin,thigh,183,341,55,51)
    end()
    begin('06.2  '+side(s)+' rib knit | black, white, red')
    def shin(z,a,d=0):
        x,y,w,h=val([(30,178,3,14.1,15),(50,175,3,16.7,18.21),(61,172,4,17,18.7),
            (76,167,4,16.31,18.1),(101,159,5,18.9,21.35),(127,149,6,23,26.18),(156,138,6,28,29.78),
            (173,132,3,28.6,29.75),(193,125,0,27.85,28.62),(207,120,-3,29.5,30.12),(214,117,-4,29.7,30.36)],z)
        u=s*sin(a);v=cos(a)
        k=1.77*gauss((z-154)/34)*gauss((u-.5)/.48)*max(0,-v)
        k+=1.68*gauss((z-168)/39)*gauss((u+.74)/.45)
        k+=.63*sin(1.23*z+2*u)*gauss((z-72)/15)
        k+=.23*sin(26*a+.02*z)
        return V((s*(x+(w+d+k)*u),y-(h+k+d)*v,z+9.4*u*ease(146,198,z)))
    sweep(sock,shin,30,214,80,66)
    for lo,hi,mat,d in [(187,214,sock,.61),(195,209,band,1.02),(197,207,scarlet,1.32)]:
        sweep(mat,lambda z,a:shin(z,a,d),lo,hi,80,9)
    trace(sock,lambda a:shin(213.46,a,.5),.8,78)
    end()


group('07   /   Pearl white studded boots')
for s in [-1,1]:
    xf=pose((s*176,4,0),('Z',s*.416))
    begin('07.1  '+side(s)+' boot | cap, instep and heel')
    # Longitudinal sections progress toe to heel on +Y.
    boot=[(-91,2,14,18,-3),(-89,10,10,23,-3),(-84,17,9,27,-2),
        (-74,21.6,7.8,30,-1),(-61,23,7.1,32,0),(-48,22.45,7.9,36,0),
        (-35,20.74,9.4,45,-.27),(-22,19,10.05,54.3,-.32),(-13,19.2,9.54,53,-.93),
        (0,19.36,7.7,47.8,-1.94),(12,19,7,49,-1.9),(21,17,7.25,51.75,-1.43),
        (27,11.27,8.5,48.6,-1.6),(29.5,5,12,40,-1.46),(30,2,18,28,-1.5)]
    def shoe(y,a,d=0):
        w,bottom,top,off=val(boot,y)
        u=sin(a);v=cos(a)
        w*=1-.061*v
        z=(bottom+top)*.5+((top-bottom)*.5+d)*sp(v,.72)
        z+=.49*gauss((y+59)/9)*sin(.84*y+3*u)*max(v,0)
        return V((s*off+(w+d)*sp(u,.863),y,z))
    sweep(leather,shoe,-91,30,54,72)
    def plate(y,a):
        w,bottom,top,off=val(boot,y)
        return V((s*off+(w+.32)*sp(sin(a),.77),y,bottom+1.54+3.13*sp(cos(a),.49)))
    sweep(sole,plate,-91,30,48,55)
    for k in [-1,1]:
        line(welt,lambda t:plate(-88+114*t,k*1.43),.86,39,8)
        for start in [-76,-69,-62]:
            line(welt,lambda t:shoe(start-6*t,t*k*1.6,.12),.31,19,6)
        line(welt,lambda t:shoe(-50+74*t,k*(.65+.9*t-.37*sin(t*2*pi)),.19),.47,38,7)
        line(welt,lambda t:shoe(-21+43*t,k*(1.92-1.25*t),.15),.54,26,7)
    trace(leather,lambda a:(-2*s+17.36*sin(a),3-20.36*cos(a),49.8+4.48*cos(2*a)-1.41*cos(a)),2.28,47,10)
    end()
    begin('07.2  '+side(s)+' boot | laces')
    for i in range(6):
        y=-53+6.08*i
        for k in [-1,1]:
            def lace(t):
                return shoe(y+4.84*t,k*(.49-t*.98),.68+1.08*sin(pi*t)+.77*k)
            line(band,lace,1.06,14)
            sphere(welt,shoe(y,k*.49,.78),(1.48,1.58,1),None,10,7)
    end()
    begin('07.3  '+side(s)+' boot | eleven studs')
    for x,y in [(-10,16),(8,16),(-11,-2),(9,-2),(-13,-40),(13,-40),(-14,-58),(14,-58),(-10,-75),(8,-75),(0,-53)]:
        z=val(boot,y)[1]
        lathe(sole,[(0,x,y,3.56,3.69),(1.32,x,y,4.03,4.11),(z-2.6,x,y,4.66,4.77),(z-.06,x,y,5.7,5.7),(z+2,x,y,5.97,6.48)],14,2)
    end()
    xf=I

# BODY
xf=I

def preflight():
    import numpy as np
    objects=[o for o in sc.objects if o.type=='MESH']
    for ob in objects:
        mesh=ob.data
        assert not mesh.validate(verbose=True,clean_customdata=False),ob.name
        assert not ob.modifiers and not ob.animation_data
        coords=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get('co',coords)
        p=coords.reshape((-1,3))
        assert np.isfinite(p).all() and p[:,2].min()>-.000001,ob.name
        if ob.name.startswith('07.3'):
            assert (p[:,2]==0).sum()==154
        if ob.name.startswith('04.2'):
            assert abs(p[:,0]).max()>.53 and p[:,2].min()<.77
    assert len([o for o in objects if o.name.startswith('07.3')])==2
    assert not b.data.actions and not b.data.armatures and not b.data.sounds
    print('Preflight passed:',len(objects),'meshes',flush=True)
if final:preflight()

# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=6 if final else 3
sc.cycles.device='CPU'
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.denoising_use_gpu=False
sc.render.use_stamp=False
for option in sc.render.bl_rna.properties.keys():
    if option.startswith('use_stamp_'):setattr(sc.render,option,False)
sc.cycles.use_denoising=True;sc.cycles.max_bounces=2;sc.render.threads_mode='FIXED';sc.render.threads=1
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.87,.78,.81,1);nw[1].default_value=.145
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'Ronaldo.glb'),export_format='GLB',export_yup=True,export_texcoords=False,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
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
lamp('Key',(2.45,-3.51,4.59),320,1.97,(1,.84,.72))
lamp('Fill',(-2,-3,1.85),63,2.48,(.9,.93,1))
lamp('Silk',(-2.1,1.52,2.67),291,1.65,(1,.54,.26))
lamp('Crown',(1.8,2.3,3.6),160,2.36,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','e8b1b3',.87))
add('Seamless',floor,(0,0,0.0))
cam=add('Portrait',b.data.cameras.new('Lens'),(0,0,0));sc.camera=cam;cam.data.type='ORTHO'
def portable_ui():
    # Stock startup screens may retain a local Documents directory in an
    # inactive file selector. Clear only that directory string in the
    # 4.5.18 uncompressed FileSelectParams block; keep offsets and size.
    import struct, re
    path=D/'Ronaldo.blend'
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


def shot(name,angle,z,target,span,w,h,samples,save=False):
    target=V(target)*U
    ang=math.radians(angle)
    cam.location=target+V((8*sin(ang),-8*cos(ang),z))
    aim(cam,target)
    cam.data.ortho_scale=span*U
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.cycles.samples=samples
    if save:
        for screen in b.data.screens:
            for ar in screen.areas:
                if ar.type=='VIEW_3D':
                    ar.spaces.active.region_3d.view_perspective='CAMERA'
                    ar.spaces.active.overlay.show_overlays=False
                    ar.spaces.active.shading.color_type='MATERIAL'
        sc.render.filepath='//Ronaldo_Studio.png'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Ronaldo.blend'))
        portable_ui()
    if MODE=='model':return
    sc.render.filepath=str(D/(name+'.png'))
    b.ops.render.render(write_still=True)
def views(draft=False):
    # Three transforms of the identical mesh, sharing data, in a temporary
    # photo setup only. Native file and GLB are saved before these copies.
    for ob in list(sc.objects):
        if ob.type!='MESH' or ob.name=='Seamless':continue
        for x,degrees in [(-417,0),(417,180)]:
            extra=ob.copy()
            studio.objects.link(extra)
            extra.matrix_world=pose((x*U,0,0),('Z',math.radians(degrees)))
        ob.matrix_world=pose((15*U,0,0),('Z',-pi/2))
    shot('_work/tri' if draft else 'Ronaldo_Views',0,.26,(0,0,402),1430,920 if draft else 1480,570 if draft else 918,3 if draft else 4)
if MODE=='pre':
    shot('_work/portrait',-13,.48,(0,-10,695),301,444,385,3)
    views(True)
elif MODE=='head':
    shot('_work/face',-8,.62,(0,-4,736),168,460,510,3)
    shot('_work/side',78,.5,(0,-4,735),177,380,390,3)
elif MODE=='fit':
    shot('_work/fit',-9,.72,(0,0,401),884,524,672,3)
    shot('_work/profile',90,.45,(0,-14,402),885,214,628,3)
    shot('_work/recheck',180,.52,(0,0,393),501,384,432,3)
elif MODE=='test':
    shot('_work/full',-9,.75,(0,0,404),883,496,634,3)
    shot('_work/rear',180,.6,(0,0,404),882,386,492,3)
    shot('_work/palm',0,.15,(-213,34,364),134,320,300,3)
elif final:
    shot('Ronaldo_Studio',-9,.65,(0,0,402),893,960,1240,5,True)
    if MODE=='final':
        shot('Ronaldo_Detail',-13,.48,(0,-10,693),302,864,752,6)
        views()
else:raise ValueError('Use -- head, test, model or final')

