"""14 | Fourth study. Portrait in red. Original static sculpture. Blender 4.5.18 LTS -b -t 2."""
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
assert os.getenv("NEXT_FIGHTERS_SERIAL_ACTIVE") and b.app.background and b.app.version == (4,5,18)
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix, Quaternion as Q
from pathlib import Path
D=Path(__file__).resolve().parent
MODE=sys.argv[-1]
final=MODE in ('final','model')
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
(D/'studies').mkdir(exist_ok=True)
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
    if rough>.53:p['Specular IOR Level'].default_value=.145
    if grain: fabrics.append((m,grain))
    return m


# Pigments and finishes
skin=paint('Sunlit terracotta','bc7950',.63,0,.152)
rosy=paint('Warm contour','b96949',.54)
shade=paint('Crease','92492d',.61)
ink=paint('Nostril','47231c',.74)
mouth=paint('Mouth interior','310e13',.82)
upper=paint('Upper lip','88422e',.56)
lower=paint('Vermilion','b46148',.48)
tongue=paint('Tongue','9a4044',.61)
ivory=paint('Enamel','fff4de',.35)
white=paint('Warm ivory','e3ceb7',.4)
brown=paint('Chocolate','65321c',.4)
black=paint('Pupil','100909',.32)
glow=paint('Pinpoint','ffffff',.23)
hair=paint('Espresso','1e1412',.59)
tuft=paint('Walnut','352018',.556)
light=paint('Chestnut','4b2c1b',.617)
fade=paint('Temple shadow','543323',.74,0,.4)
scarlet=paint('Scarlet jersey','9d1020',.76,0,.28)
darkred=paint('Knit rib','780d1b',.69,0,.37)
band=paint('Collar','fff8ed',.7,0,.32)
short=paint('Ivory twill','e2d9ce',.82,0,.34)
seam=paint('Edge piping','c4b6a8',.74,0,.3)
seven=paint('Black seven','131318',.63)
sock=paint('Graphite rib','221f23',.83,0,.63)
leather=paint('Pearl leather','fcfaf2',.42,0,.14)
welt=paint('Welt','dbd5ce',.54)
sole=paint('Stud plate','c9c4bc',.41,.1)
nail=paint('Nails','cf906d',.49)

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

xf=pose((0,-9.1,733.5),('Z',.29),('X',-.347),('Y',-.034))
# A straighter gonial turn and a wider jaw base below the masseter.
sk=[(-57,3,-33,-26),(-56,12,-42,-19),(-54,18,-45,-11),(-50,22.6,-45,2),
    (-42,28.1,-42,16),(-35,31.53,-41.4,23),(-29,33.2,-42,29),(-20,35.75,-42,35),(-10,37.65,-41,39),
    (0,38.4,-40,41),(10,37.6,-40,42),(21,37.5,-40,42),(33,36,-37,40),
    (43,30,-30,35),(50,22,-21,27),(55,11,-11,16),(56.6,2,0,5)]
def planes(x,z):
    a=abs(x)
    def g(u,v,w,h):return exp(-((a-u)/w)**2-((z-v)/h)**2)
    nose=11.5*g(0,-1,5.54,13)+7.22*g(0,-7.66,6.37,4.6)+8.4*g(6.7,-8.8,3.63,3.44)
    nose+=1.68*g(0,-11.2,2.28,2.35)-1.12*g(10,-10,1.73,3.45)
    brow=7.18*g(13,8.17+.27*a,13,4.38)+2.1*g(4,10,3.1,7)-1.66*g(1.82+.19*(z-14),14,1.05,6)
    orbital=-6.04*g(16,4,10.8,6.53)+2.21*g(14,-1.53,8.8,2.24)-.91*g(15,-3+.207*(a-15),8.27,1.21)
    # Let the cheek turn round the masseter instead of digging a pocket below the crest.
    zygoma=5.63*g(22,-5+.20*(a-22),12.55,9.4)+2.7*g(13,-9,9,7.2)
    zygoma+=1.85*g(21,-18+.23*(a-22),9.1,13.3)+1.44*g(28,-24,6.4,13.5)
    zygoma-=1.17*g(24,-21+.35*(a-24),7.3,8.4)
    chin=2.8*g(24,-32,7.65,11.6)+4.06*g(0,-47,14,6.64)-1.5*g(0,-47,2.14,4.7)-2.1*g(0,-40,11,2.7)
    cheek=2.68*g(16.4-.45*(z+18),-17,4.32,10.8)-1.6*g(12.45-.424*(z+18),-18,1.86,9.4)
    p=4.47*g(0,-19,18,11)+1.16*g(3,-14,1.84,5)-.99*g(0,-15,1.44,4)-1.92*g(12.46,-28,3,4)
    return nose+brow+orbital+zygoma+chin+cheek+p-.6*g(0,24-.004*x*x,18,1.21)
def headxyz(z,a):
    w,front,back=val(sk,z);x=w*sin(a);f=cos(a)
    flatten=.86-.31*gauss((z+28)/24)
    y=(front+back)/2-(back-front)/2*sp(f,flatten if f>0 else 1.)
    if f>0:y-=planes(x,z)*ease(.07,.55,f)**.8
    return V((x,y,z))
def fy(x,z):
    w=val(sk,z)[0]
    return headxyz(z,math.asin(min(.99999,abs(x)/w))).y
def jaw(z,a):
    p=headxyz(z,a);x=p.x
    if cos(a)>0:
        d=(abs(x/11.97)**2.52+abs((z+26.83+.51*x/15.4)/10.39)**2.3)**.43
        p.y+=11.51*ease(1.12,.81,d)
    p.z+=ease(-31,-57,z)*ease(-46,8,p.y)*8.3
    return p
begin('01.1  Cheek planes and angular mandible')
sweep(skin,jaw,-57,56.6,204,158)
face=end()
# Delicate baked complexion variation across the continuous facial surface.
complexion=paint('Complexion','ffffff',.635)
face.data.materials[0]=complexion
attr=face.data.color_attributes.new(name='Complexion',type='FLOAT_COLOR',domain='POINT')
tone=complexion.node_tree.nodes.new('ShaderNodeVertexColor')
tone.layer_name='Complexion'
complexion.node_tree.links.new(tone.outputs[0],complexion.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
local=xf.inverted()
for i,v in enumerate(face.data.vertices):
    x,y,z=local@(v.co/U);a=abs(x)
    def tint(X,Z,W,H):return exp(-((a-X)/W)**2-((z-Z)/H)**2)*ease(3,-25,y)

    flush=.29*tint(21,-8,11,8)+.24*tint(2,-9,7,4)
    shadow=.52*tint(15,5,11,7)+.09*tint(23,-22,9,12)+.12*tint(0,-39,30,13)+.22*tint(15,-26,3,6)
    rgb=V(color('bc7950')).lerp(V(color('ca6041')),flush)*(1-shadow)
    stubble=ease(-21+.27*a,-40+.42*a,z)*ease(0,-22,y)
    stubble+=.56*tint(6,-15,7,2.2)
    rgb=rgb.lerp(V(color('553e36')),stubble*(.18+.19*math.sin(x*16.6+z*56+y*19)**12))
    attr.data[i].color=(*rgb,1)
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
    sphere(ink,(s*5.23,fy(5.23,-10.66)+.08,-10.66),(2.83,1.12,1.24),rot('Y',.28*s)@rot('X',.47),22)
    line(rosy,lambda t:(s*(7.4+2.1*sin(t*pi)),fy(7.4+2.1*sin(t*pi),-11.2+5*t),-11.2+5*t),lambda t:.1+.34*sin(t*pi),14)
end()

# Closed patches. Sample the rim from the actual sculpt, then return below the skin.
def shell(mat,fn,n,m,depth,flip=False):
    k=idx(mat);offset=len(verts);r=(m+1)*(n+1)
    for layer in [0,1]:
        for v in steps(m):
            for u in steps(n):
                p=fn(u,v)+Y*(depth*layer)
                verts.append(tuple((xf@p)*U))
    def poly(a,b,c,d):
        faces.append(tuple(offset+i for i in ((a,d,c,b) if flip else (a,b,c,d))))
        ids.append(k)
    for j in range(m):
        for i in range(n):
            a=j*(n+1)+i
            poly(a,a+1,a+n+2,a+n+1)
            poly(a+r,a+r+n+1,a+r+n+2,a+r+1)
    rim=[*range(n),*(i*(n+1)+n for i in range(m)),*(r-1-i for i in range(n)),*((m-i)*(n+1) for i in range(m))]
    for a,b in zip(rim,rim[1:]+rim[:1]):poly(a,a+r,b+r,b)
def scar(mat,pts,d=.22):
    tube(mat,[(x,fy(x,z)-d,z,r) for x,z,r in curve(pts,5)],axis=Y,flat=.58,n=7,s=1)

for s in (-1,1):
    begin('01.4  '+side(s)+' eye, iris and lids')
    def eye(t,v):
        x=s*(6.14+19.74*t)
        k=.021+max(0,sin(t*pi))**.69
        z=2.87+.97*t+.37*s+k*(v*(4.12+.12*s) if v>=0 else v*2.25)
        return V((x,fy(x,z)-.48-k*(4.91-2.4*v*v),z))
    shell(white,lambda t,v:eye(t,2*v-1),39,13,4.21,s<0)
    for e in [-1,1]:
        def eyelid(t,v):
            p=eye(t,e);k=.024+sin(pi*t)**.7
            z=p.z+v*e*k*(4.5 if e<0 else 3.74)
            return V((p.x,fy(p.x,z)-(.66+2.42*k)*(1-v)-1.69*k*sin(pi*v)+.11*v,z))
        shell(skin,eyelid,37,8,2.98,e*s<0)
        line(hair if e>0 else shade,lambda t:eye(t,e)-Y*.27,lambda t:.044+(.63 if e>0 else .28)*sin(t*pi)**.64,32,7)
    scar(shade,[(s*8,.5,.03),(s*13,-2.57,.32),(s*19,-2.51,.23),(s*25,1.67,.02)])
    scar(shade,[(s*7,6.5,.03),(s*15,8.23,.46),(s*23,7.9,.24),(s*27,4.2,.03)])
    for j in range(2):scar(rosy,[(s*25,3-j*.7,.026),(s*28,3.2-j*2.5,.22),(s*32,4.4-j*3.86,.03)])
    cx=15.83+1.16*s;cz=5.46+.37*s
    def spot(x,z,k):
        t=(x-6.14)/19.74
        lo,mid,hi=[eye(t,u).z for u in [-1,0,1]]
        return eye(t,(z-mid)/((hi-mid) if z>mid else (mid-lo)))-Y*k
    for m,r,d in [(ink,4.12,.14),(brown,3.54,.24),(black,2.31,.36)]:
        def pupil(u,v):
            x=cx+.985*r*(2*u-1)
            y=sqrt(r*r-(x-cx)**2)
            t=(x-6.14)/19.74
            lo=max(cz-y,eye(t,-1).z+.066);hi=min(cz+y,eye(t,1).z-.055)
            return spot(x,lo+(hi-lo)*v,d)
        shell(m,pupil,31,11,.47,s<0)
    sphere(glow,spot(cx+s*1.48,cz+.68,.52),(.64,.32,.56),None,14,8)
    sphere(glow,spot(cx-s*1.05,cz-1.35,.49),.24,None,10,6)
    end()
    begin('01.5  '+side(s)+' angled brow')
    def brow(t):
        x=4.25+24*t;z=6.64+6.1*sin(t*2.78)+.78*t+.36*s
        return V((s*x,fy(x,z)-.94,z))
    tube(hair,[(*brow(t),.21+2.98*(1-t**3)*ease(0,.09,t)**.45) for t in steps(35)],n=12,s=1,axis=Y,flat=.51)
    for j in range(44):
        t=(j+.35)/46
        x,y,z=brow(t);r=2.58*(1-t**3)
        scar(tuft if j%3==0 else hair,[(x,z-r+.23*cos(7*j),.034),(x+s*.82,z+.49*sin(4*j),.36),(x+s*(2.05+.64*sin(j*4)),z+r+.46*sin(j*2.3),.024)],1.04+.48*r)
    scar(shade,[(s*3.13,7.14,.04),(s*2.75,12.94,.24),(s*4.7,18.5,.04)])
    end()
begin('01.6  Oral vault')
def cry(t,v):
    x=11.85*t
    k=.029+max(0,1-abs(t)**2.28)**.57
    upper_edge=9.35+.61*gauss((abs(t)-.27)/.19)-.63*gauss(t/.14)
    z=-26.48-.64*t-.72*t*t+k*v*(upper_edge if v>0 else 10.42-1.41*t*t)
    y=-45.6+3.72*t*t-3.14*v+5.8*k*(1-v*v)
    return V((x,y,z))
shell(mouth,lambda t,v:cry(t*2-1,2*v-1),65,25,7)
shell(tongue,lambda t,v:cry((t-.5)*1.36,-.955+(.018+sin(pi*t)**.62)*v*.32)-Y*.34,31,11,2)
end()
begin('01.7  Incisors, canines and lower teeth')
for s in [-1,1]:
    for i,(x,r) in enumerate([(1.89,1.88),(5.24,1.49),(7.88,1.12),(9.73,.84)]):
        p=cry(x*s/11.85,1)
        rounded(ivory,(s*x,p.y+1.44+.27*i,p.z-.85+.31*i),(r,1.24,2.54-.24*i),rot('Z',s*.039*x)@rot('Y',.021*s*x),.42)
    for i,x in enumerate([1.58,4.72,7.73]):
        p=cry(x*s/11.85,-1)
        rounded(ivory,(s*x,p.y+1.58,p.z-.16),(1.56,.8,1.23),rot('Z',s*.04*x),.47)
end()
begin('01.8  Labial roll and compressed commissures')
for e in [-1,1]:
    def lip(t,v):
        t=t*2-1;p=cry(t,e)
        w=.069+max(0,1-t*t)**.64
        z=p.z+e*w*v*((3.24+.7*gauss((abs(t)-.34)/.21)) if e>0 else 3.82)
        x=p.x+2.14*t*v
        y=(p.y-1.09+1.67*t**6)*(1-v)+fy(x,z)*v-w*(2.13 if e>0 else 3.38)*sin(pi*v)
        return V((x,y-.13-.32*t*t,z))
    shell(upper if e>0 else lower,lip,65,13,3,e<0)
for s in [-1,1]:
    scar(ink,[(s*11.3,-24.45,.044),(s*11.94,-27.37,.59),(s*13.71,-30.17,.035)])
    scar(shade,[(s*9.89,-10.2,.022),(s*12.92,-15.1,.31),(s*15.7,-21.32,.38),(s*17.18,-27.8,.04)])
    scar(rosy,[(s*18.5,-23.6,.05),(s*21.1,-28.9,.22),(s*20.6,-33,.03)])
end()
# Tapered temples, graduated nape, swept curls. Hair follows the skull.
group('02   /   Short curls')
begin('02.1  Taper')
def root(a):
    c=cos(a)
    return -22+.84*sin(29*a)+24*ease(-1,0,c)+13*ease(-.20,.34,c)+18*ease(.54,.762,c)-3*ease(.76,1,c)-12*gauss((c-.234)/.075)
def hairpos(a,t,h=0):
    c=cos(a);z=root(a)+(56.53-root(a))*t
    p=headxyz(z,a);v=V((sin(a),-c,0))
    k=ease(30,56.6,z);w=ease(.06,.49,t)
    puff=.53+w*(2.11+3.37*ease(.24,.86,c))+.56*sin(a*11+4*t)*w
    return p+(puff+h)*((1-k)*v+k*Z)+V((-3*k,0,1.65*k))
sweep(fade,lambda t,a:hairpos(a,t,-.34),0,1,94,32)
end()
begin('02.2  Hairline and crown')
def darkroot(a):return .028+.21*(1-ease(.45,.86,cos(a)))
sweep(hair,lambda t,a:hairpos(a,darkroot(a)+(1-darkroot(a))*t,0),0,1,110,27)
for j,a in enumerate(circle(82)):
    t0=darkroot(a)
    tt=.26+R(-.05,.05)
    line(tuft if j%3 else hair,lambda t:hairpos(a+t*.134,t0+tt*t,.25),lambda t:.09+.67*sin(t*pi),9,6)
    if t0>.16:
        for k in range(2):
            line(tuft,lambda t:hairpos(a+k*.038+t*.091,R(.02,.13)+t*.19,-.38),lambda t:.07+.29*t,6,5)
end()
begin('02.3  Swept espresso locks')
for j,a in enumerate(circle(43)):
    rootT=darkroot(a)+R(.012,.054)
    wav=R(.047,.114)
    def strand(t,off=0,alt=0):
        tt=rootT+(.96-rootT)*t
        alpha=a-.53*t+.037*sin(3*pi*t+j*.7)+wav*sin(1.6*t*pi)+off
        return hairpos(alpha,tt,.12+1.23*sin(t*pi)**.65+alt)
    line(hair if j%3 else tuft,strand,lambda t:.21+2.22*sin(t*pi)**.53,21,10)
    for k in (-1,1):
        line(tuft if j%4 else light,lambda t:strand(t,.029*k,2.24*sin(pi*t)**.6),lambda t:.08+.51*sin(pi*t),21,6)
for i in range(16):
    x=-29+1.45*sin(3*i)+i*3.77;z=29.4+.12*abs(x)+R(-.94,.94)
    y=fy(x,z)+1.36
    crest=R(18,22)-.006*(x+7)**2
    bend=R(4.6,10)
    def roll(t,offset=0):
        return V((x*(1-.38*t)-bend*sin(pi*t)*1.12+19*t*t+offset+1.45*sin(pi*t*1.95+.23*i)*sin(pi*t),y-5.1*sin(t*2*pi)+31*t*t,z+crest*sin(t*2.34)+8.45*t+0.56*sin(t*pi*4+i*.35)))
    line(tuft if i%4==0 else hair,roll,lambda t:.48+2.59*sin(t*pi)**.63,26,11)
    for k in (-1,0,1):
        line(light if k==1 and i%3==1 else tuft,lambda t:roll(t,k*1.23)+V((0,-cos(t*3.4),sin(t*3.4)))*(2.72-.14*abs(k))*sin(t*pi)**.83,lambda t:.094+.53*sin(t*pi),24,6)
end()

# HAIR
xf=I
group('01b   /   Neck')
begin('01.9  Throat and sternomastoid')

def throat(z,a):
    # Narrow under the jaw, a turned larynx, oblique tendons merging into a wider nape.
    y,w,d=val([(632,5,39,30),(651,3.8,29.5,25.7),(659,3.6,28.45,24.6),
        (666,3.2,26.9,23.8),(677,1.75,24.5,23.2),(687,-.65,24.55,23.35),
        (699,-3.95,26.5,25.5),(710,-5.7,29.8,26.6),(720,-6.3,30.7,26.2)],z)
    sn=sin(a);v=cos(a);f=max(0,v)
    phi=math.atan2(sn,v)-.248*ease(650,706,z)
    u=abs(phi)
    side=1 if phi>0 else -1
    path=.23+.0183*(z-651)+side*.068
    k=((4.94+.89*side)*gauss((u-path)/.177)-1.5*gauss((u-path+.27)/.159))*gauss((z-680)/27)
    k+=2.36*gauss((u-path-.263)/.224)*gauss((z-675)/17)
    k+=4.65*gauss((z-679+2.6*side*u)/5.65)*gauss(u/.26)+1.97*gauss(u/.23)*gauss((z-683)/17)
    k-=2.62*gauss(u/.35)*gauss((z-657)/5.44)
    k+=2.8*gauss((z-694)/7)*gauss(u/.39)
    k+=3.87*gauss((z-666)/14)*gauss((u-1.98)/.54)
    k-=1.15*gauss((u-2.99)/.24)*gauss((z-681)/27)
    k*=ease(648,658,z)
    return ((w+k)*sn+2.23*sin((z-664)*.056)*ease(652,668,z),y-(d+k)*v,z)
sweep(skin,throat,632,720,92,55)
end()
# The textile surfaces are sculpted around the final torso, not an armature.
group('03   /   Scarlet match shirt')
torso=[(395,76,51,3),(400,76.6,51,3),(409,74.9,50,3),(421,72,47,2),
       (435,67,44,2),(447,64,43,2),(472,65,45,3),(498,67,46,3),
       (531,74,49,3),(555,80,53,4),(583,90.5,55.3,5),(604,94,54.4,7),
       (620,94,49.5,8),(630,89.5,45.4,7),(635,82.2,43.3,7),(645,62.1,38.8,6),(657,35.4,31.7,3),(660,28,27,3)]
def shirt(z,a,d=0):
    w,breadth,c=val(torso,z);u,v=sin(a),cos(a)
    x=w*u;y=c-breadth*v
    side=abs(u)
    def g(q,h):return gauss((z-q)/h)
    relief=0.
    if v>0:
        relief+=6.18*g(589+3*side,31.1)*gauss((sqrt(x*x+38)-32)/45)
        relief-=4.62*g(559+10*side**2+1.7*sin(.071*x),8.46)*gauss((sqrt(x*x+55)-36)/40)
        relief+=5.1*g(515+53*side,6.08)*side**1.6
        relief+=2.7*g(496+55*side,9)*side**2
        relief+=2.75*g(510,63)*gauss((abs(x)-23)/20)
    else:
        relief+=5.03*g(597+6*u,34)*gauss((abs(x)-46)/33)
        relief-=2.35*g(575,74)*gauss(x/10)
    # Compression wrinkles and radiating fabric tension under each arm.
    for axis,sl,slope,amp,width in [(411,5,19,3.6,5.4),(426,-1,-13,3.2,6),(444,-4,16,4,6.4),(466,13,19,2.2,7.2),(487,-7,-21,2.6,8),(533,9,37,2.3,7)]:
        mid=axis+sl*sin(a*3+.03*axis)+slope*u
        relief+=(.97-.61*max(0,v))*amp*(g(mid,width)-.63*g(mid+width*1.19,width*.73))*(.24+side*.72)
    relief+=.48*g(465,69)*(sin(10*a+.04*z)+.6*sin(17*a+.024*z)+.6*cos(24*a-.041*z))
    # Fabric keeps a shallow valley below each diagonal tension ridge.
    if v>0:
        ax=abs(x)
        # Run fabric diagonally from the compressed left hip to the loaded underarm.
        for pivot,centre,tilt,arch,width,run,height in [
                (4,416,-.078,.0046,5.87,54,5.13),
                (-27,431,-.46,.0047,5.18,42,7.17),
                (-48,457,.72,.0038,5.83,34,8.87),
                (-41,486,1.07,.0059,8.73,29,5.32),
                (-58,534,-.63,.0018,4.67,24,4.1),
                (-60,548,-.29,-.0026,4.84,24,3.91),
                (51,452,.46,.0051,5.72,18,5.28),
                (48,495,.96,.0041,8.37,23,4.61),
                (54,534,.62,-.0018,5.61,25,5.24)]:
            dx=x-pivot
            mid=centre+tilt*dx+arch*dx*dx+1.19*sin(.094*dx)
            relief+=height*gauss(dx/run)*(g(mid,width)-.78*g(mid-1.13*width,width*.67))*ease(.04,.49,v)
        relief-=1.71*gauss(x/8)*g(578,35)
        relief+=3.54*gauss((ax-37)/34)*g(617-.31*ax,19)
        relief-=1.99*g(637-.26*ax,5.3)*gauss((ax-32)/24)
        relief+=2.13*g(636-.2*ax+.038*x,6.3)*gauss((ax-38)/27)
        relief-=1.78*g(636,11)*gauss(x/10)
        relief+=2.35*g(590+.53*(ax-60),6.8)*gauss((ax-66)/18)*ease(0,.39,v)
    relief+=.041*cos(46*a+.3*sin(.033*z))
    # Dip the collar in front and tip the hem toward one hip.
    drop=ease(626,658,z)*(8.65*v+1.52*cos(2*a))
    hem=ease(438,398,z)*(2.44*sin(2*a+.47)+1.63*sin(a))
    return V((x+u*(relief*(1-.33*side**5)+d),y-v*(relief+d),z-drop+hem+4.21*g(646,18)+2.81*g(639,15)*v*v))
begin('03.1  Knitted body, draped hem and ribs')
sweep(scarlet,shirt,395,660,148,137)
trace(darkred,lambda a:shirt(399,a,.18),.58,118,6)
trace(scarlet,lambda a:shirt(397,a,.17),.37,118,6)
for s in [-1,1]:
    line(darkred,lambda t:shirt(399+195*t,s*(1.51+.055*sin(t*5)),.19),.53,77,6)
end()
# Twin-needle accent along the shoulder seam, with the knit pattern carried by the UVs.
begin('03.2  Raglan piping')
for s in [-1,1]:
    for j in (0,1):
        line(darkred,lambda t:shirt(586+67*t,s*(1.07-.39*t+.044*j),.12),.28,51,6)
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
handskin=paint('Hands and arms','ffffff',.61)
tone=handskin.node_tree.nodes.new('ShaderNodeVertexColor')
tone.layer_name='Sunset'
handskin.node_tree.links.new(tone.outputs[0],handskin.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
for s in [-1,1]:
    begin('04.1  '+side(s)+' sleeve and cuff')
    def sleeve(z,a,offset=0):
        x,y,w,h=val([(543,111,16,26.6,27.2),(550,109,15,26.9,27.3),(567,104,14,28.7,30.7),
        (589,96.8,11,30.8,34.4),(605,88.5,9,31.3,34.8),(618,82,7,27.8,30.6),(628,75.7,6,22.34,24.4),(635,68,6,18.0,19.2),(641,59.8,5.4,13.8,13.8),(646,54.25,5,7.65,8.3),(649,49.7,4,2.75,3.6)],z)
        u=sin(a);v=cos(a)
        f=ease(595,550,z)
        q=f*(.77*sin(7*a+.06*z)+.44*sin(12*a-.04*z))+.95*gauss((z-563-8*s*u)/4)
        q+=gauss((z-575)/29)*(.89*cos(6*a+.038*z)+.59*sin(12*a-.089*z))
        q+=gauss((z-570+9*s*u)/8)*(1.94+sin(4*a))-1.28*gauss((z-562+9*s*u)/4.27)
        ax=s*u
        q+=max(0,v)**2*(2.22*gauss((z-578-22*ax)/5.92)-1.45*gauss((z-586-24*ax)/5.2))*gauss((ax+.24)/.71)
        q+=1.84*gauss((z-590)/24)*gauss((ax+.28)/.58)*max(0,-v)
        return V((s*x+(w+q+offset)*u,y-(h+q+offset)*v,z-10*s*u*f-2.2*f*v))
    sweep(scarlet,sleeve,543,649,82,53)
    for k in [-.08,.08]:
        line(darkred,lambda t:sleeve(549+82*t,s*(.17-.53*t+k),.13),.21,39,5)
    sweep(band,lambda z,a:sleeve(z,a,.76),543,548,68,5)
    trace(darkred,lambda a:sleeve(550.1,a,.67),.67,68)
    trace(seam,lambda a:sleeve(543.4,a,.91),.44,68)
    line(darkred,lambda t:shirt(608+42*t,s*(.88-.18*t),.2),.29,25)
    end()
    begin('04.2  '+side(s)+' arm | triceps, elbow and tendons')

    def arm(z,a):
        x,y,w,h=val([(391,191,42,12.35,9.9),(403,185,40,12.15,10.8),(413,178,38,13.28,11.63),
            (431,166,37,17.68,15.19),(451,153,34,22.77,19.4),(468,143,31,24.54,21.75),
            (484,134,31,21.46,19.2),(495,129,30,18.28,20.15),(503,125,27,20.47,19.6),
            (522,118,21,25.19,24.3),(535,113,18,23.52,23.28),(544,109,17,22.36,22.16),(555,104,15,20.2,20.6),(571,100,14,17.5,18.4)],z)
        u=s*sin(a);v=cos(a)

        front=max(v,0);back=max(-v,0)
        def bulge(height,r,axis,width):
            return gauss((z-height)/r)*gauss((u-axis)/width)
        relief=6.39*bulge(529,20,-.18,.51)*front+3.81*bulge(523,20,.62,.45)*back
        relief+=3.14*bulge(506,12,-.77,.36)+1.94*bulge(495,8,.89,.26)
        relief-=2.37*gauss((z-497-8*u)/3.16)*front**2
        relief-=1.48*bulge(502,9,.21,.15)*front
        relief+=5.65*bulge(464,26,.58+.012*(z-469),.32)*front
        relief+=4.18*bulge(471,18,-.46,.36)*front
        relief-=2.75*bulge(463,24,.08+.012*(z-462),.143)*front
        relief+=3.45*bulge(491,11,0,.51)*back
        relief+=2.37*bulge(452,31,-.27,.28)*back
        relief+=1.24*bulge(424,26,.22,.13)*front+.92*bulge(426,27,-.18,.125)*front
        relief+=1.5*bulge(411,6,-.91,.32)-1.16*bulge(404,4,.07,.71)*front
        relief+=1.92*bulge(443,17,.95,.21)
        relief-=2.89*bulge(511,20,.43-.008*(z-514),.14)*front
        relief+=1.31*bulge(431,26,.097+.013*(z-447),.091)*front
        return V((s*(x+(w+relief)*u),y-(h+relief)*v,z))
    sweep(skin,arm,391,571,60,73)
    # Palm, thenar and five splayed fingers in the wrist's local frame.
    origin=V((s*185,40,403))
    forward=V((s*.515,.075,-.854)).normalized()
    lateral=V((s*.855,0,.515)).normalized()
    volar=forward.cross(lateral).normalized()*s
    def hand(u,v,h):
        return origin+forward*u+lateral*v+volar*h

    def pad(t,a):
        w,d,y=val([(-8,8,7,0),(3,12.64,10.62,0),(14,17.21,11.6,0),(25,20.6,9.9,0),(33,21.7,8.9,0),(39,19,6.94,0),(43,15,4.1,0),(45,6,2,0)],t)
        v=w*sp(sin(a),.8)
        h=-s*d*sp(cos(a),.85)+y+.0135*v*v*ease(2,23,t)-.076*v*gauss((t-29)/14)
        if h>0:
            h+=4.11*gauss((v-10)/7)*gauss((t-18)/10)-4.06*gauss((t-25)/9.4)*gauss(v/7.6)
            h+=2.28*gauss((v+12)/6.6)*gauss((t-19)/12)
        else:
            h-=sum(1.49*gauss((v-j*(.51+.49*t/38))/2.01)*gauss((t-28)/10.1) for j in (-15,-5,5,15))
        return hand(t+v*.137,v,h)
    sweep(skin,pad,-8,45,48,31)
    def digit(ctrl):
        tube(skin,[(*hand(x,y,z),r) for x,y,z,r in curve(ctrl,5)],n=18,s=1,axis=volar,flat=.944)
    digit([(4,5,2,6.48),(13,10,5,10.86),(19,14,6,9.01),(22,20,6,7.59),(23.4,24,6.23,6.16),(24.3,29.3,7,5.18),(23.7,34.9,9,5.39),(22.4,38,11.6,4.27),(21.16,40.22,12.8,2.46),(21.12,40.93,13.51,.88)])
    # Variable taper, knuckles and curled terminal segments.
    tips=[]; flex=[]
    for i,(length,start,drift,r) in enumerate([(37.85,15.51,14.71,5.4),(43.8,5.46,1.04,5.66),(39.87,-5.14,-8.06,5.14),(31.14,-15.4,-19.3,4.23)]):
        startU=[41,41.6,39.35,35.6][i]
        def digitpt(t,k):
            curl=[12.7,8.67,14.83,17.7][i]+s*[1.03,-1.3,.96,-1.96][i]
            bend=max(0,t-.37);distal=max(0,t-.68)
            curl_v=[-3.28,2.03,2.92,4.8][i]+.79*s
            return (startU+length*t-curl*(.22*bend+.82*distal),start+drift*t-curl_v*sin(pi*t)*.61+curl_v*distal*1.92,1.65+1.24*t+curl*(bend*.88+distal*1.21)+i*.24+.0101*start*start*gauss(t/.48),k*r)
        digit([digitpt(t,k) for t,k in [(-.27,1.31),(-.015,1.17),(.15,1.025),(.329,.86),(.409,1.006),(.50,.822),(.603,.737),(.689,.82),(.757,.676),(.852,.71),(.925,.604),(.976,.401),(1,.098)]])
        tips.append(digitpt(.855,1))
        flex.extend([digitpt(t,1) for t in [.4,.694]])
    bare=end()
    # Fuse intersecting pieces once into one editable, continuous arm and hand.
    b.context.view_layer.objects.active=bare
    bare.select_set(True)
    bare.data.remesh_voxel_size=.81*U
    bare.data.use_remesh_preserve_volume=True
    b.ops.object.voxel_remesh()
    def bake(kind,**kw):
        mod=bare.modifiers.new('Form',kind)
        for k,v in kw.items():setattr(mod,k,v)
        b.ops.object.modifier_apply(modifier=mod.name)
    bake('SMOOTH',factor=.72,iterations=4)
    bake('DECIMATE',ratio=.42)
    bare.data.polygons.foreach_set('use_smooth',[True]*len(bare.data.polygons))
    bare.select_set(False)
    bare.data.materials.clear()
    bare.data.materials.append(handskin)
    col=bare.data.color_attributes.new(name='Sunset',type='FLOAT_COLOR',domain='POINT')
    for i,vertex in enumerate(bare.data.vertices):
        local=vertex.co/U-origin
        u,v,h=local.dot(forward),local.dot(lateral),local.dot(volar)
        warmth=ease(-2,26,u)*ease(0,6,h)
        relief=0;fold=0
        if u>0:
            fold=gauss((u-33-.22*v-.006*v*v)/.73)*gauss((v+4)/13)
            fold+=gauss((u-25+.16*v+.009*v*v)/.76)*gauss((v+1)/10.1)
            fold+=gauss((v-2-.04*(u-18)**2)/.82)*gauss((u-21)/10.25)
            fold+=gauss((u-3+.16*v)/.71)*gauss(v/9)
            fold+=gauss((v-27.8+.28*(u-25))/.69)*gauss((u-25)/4.56)
            for a0,c0,h0,r0 in flex:
                fold+=gauss((u-a0+.017*c0*(v-c0))/.83)*gauss((v-c0)/(r0*.72))
            fold*=ease(3.5,7.2,h)
            relief=sum(2.64*gauss((u-37-.195*k)/5.56)*gauss((v-k)/4.3) for k in [-14,-5,5,15])*ease(2.9,6.11,h)
            if u>39:
                for a0,c0,h0,r0 in tips:
                    rr=((u-a0)**2+(v-c0)**2)/r0**2
                    relief+=1.36*gauss(rr/.78)*ease(h0,h0+2.67,h)
            vertex.co+=volar*(U*(relief-.72*fold))
        elif h>0:
            fold=.28*gauss((u+109+.28*v)/2.26)*gauss(v/12)
        # Local occlusion and warm bony landmarks, carried into COLOR_0.
        xw,yw,zw=vertex.co/U
        ax=s*xw-(185-.617*(zw-403)+.00169*(zw-403)**2)
        f=ease(34,11,yw)
        shadow=.36*gauss((zw-498-.49*ax)/4.34)*gauss((ax+8)/14)
        shadow+=.37*gauss((ax+6.5-.203*(zw-462))/4.21)*gauss((zw-464)/23)
        shadow+=.28*gauss((ax-6.2+.28*(zw-519))/4.81)*gauss((zw-519)/14)
        shadow+=.34*gauss((zw-542+.32*ax)/7.76)
        shadow+=.23*gauss((ax+14)/8.67)*gauss((zw-462)/42)
        shine=.125*gauss((ax-4-.18*(zw-461))/5.4)*gauss((zw-467)/27)
        factor=(1-.34*fold)*(1+f*(shine-shadow))*(1-.115*ease(409,452,zw))
        col.data[i].color=tuple(max(.01,(c+(d-c)*warmth)*factor) for c,d in zip(color('b9774e'),color('d2895c')))+(1.,)
    bare.data.update()
    def nailpos(u,v):
        ok,pt,nrm,idx0=bare.ray_cast(hand(u,v,-20)*U,volar)
        assert ok
        return pt/U+nrm*.066,nrm
    begin('04.3  '+side(s)+' hand | nail plates and palmar folds')
    for i,(u,v,h,r) in enumerate(tips):
        point,normal=nailpos(u,v)
        direction=forward+lateral*[.21,.11,-.067,-.47][i]
        axis=(direction-normal*direction.dot(normal)).normalized()
        other=normal.cross(axis).normalized()
        sphere(nail,point,(r*.57,r*.423,.45),Matrix((axis,other,normal)).transposed(),16,9)
    point,normal=nailpos(23.74,34.8)
    sphere(nail,point,(3.46,2.69,.58),Z.rotation_difference(normal).to_matrix(),16,9)
    end()



group('05   /   Tapered ivory shorts')
# Each hem is normal to the thigh. A soft inner seam and a higher outer edge.
for s in [-1,1]:
    def shorts(z,a,d=0):
        x,y,w,h=val([(292,76,-3,45.2,46.8),(299,74,-3,45,46.75),(326,64,-2,44,47),
            (347,53,2,43.6,47),(363,44.8,3,44.73,47.8),(382,40.1,3,40.4,46.4),
            (398,36.8,3,36.9,44.6),(411,25,3,35,35),(418,22,3,32,33)],z)
        u=s*sin(a);v=cos(a)
        k=ease(352,293,z)
        q=.86*sin(5*a+.039*z)+.67*cos(7*a-.057*z)+.43*cos(11*a+.063*z)
        q+=1.48*gauss((z-374+20*u+3*s)/6)-1.51*gauss((z-366+21*u+3*s)/5)
        q+=1.61*gauss((z-349+29*u)/7)
        q+=max(0,v)**1.1*(4.92*gauss((z-363+23*u-4*s)/6.32)-3.83*gauss((z-355+22*u-4*s)/5.22)+3.7*gauss((z-338+18*u)/6.21)-1.23*gauss((z-331+19*u)/5.17))*(1-.49*u*u)
        q+=max(0,-v)**2*(3.46*gauss((z-347-22*u)/7.3)-2.75*gauss((z-339-21*u)/5.48))
        q+=1.29*gauss((z-309)/22)*sin(8*a+.036*z)
        q-=2.68*gauss((u+.48)/.18)*v*gauss((z-368)/28)
        inner=ease(324,374,z)*ease(-.09,-.85,u)
        x=(x+(w+q+d)*sp(u,.89))*(1-.86*inner)+inner*.48
        y-=(h+q+d)*sp(v,.85)
        y-=ease(346,389,z)*max(0,-u)*v*14
        pull=ease(342,391,z)
        frac=.473+.527*u
        gx=(76.33-.354*(z-391)-7.69*ease(397,411,z))*frac
        gy=3-math.copysign(sqrt(max(0,1-frac*frac)),v)*(46-.18*(z-391))
        x=x*(1-pull)+pull*(gx+(q+d)*max(0,u)*.55)
        y=y*(1-pull)+pull*(gy-(q+d)*v)
        return V((s*x,y,z+k*(13.4*u+1.65*sin(3*a))+s*3.2*gauss((z-316)/62)))
    begin('05.1  '+side(s)+' shorts | pressed fold and turned hem')
    sweep(short,shorts,292,418,94,70)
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
lathe(short,[(349,0,3,2.4,5),(355,0,4,10,22),(371,0,4,21,35),(391,0,3,36,38),(406,0,3,32,31),(413,0,3,26,25)],50,4)
end()
group('06   /   Legs and match socks')
for s in [-1,1]:
    begin('06.1  '+side(s)+' knee and quadriceps')
    def thigh(z,a):
        x,y,w,h=val([(183,129,2,17,16),(199,123,-1.6,20.8,21),(210,119,-3.5,25.8,26.4),(222,114,-6,27.3,28.7),
        (235,109,-8,26.81,28.6),(250,102,-10.1,27.72,29.36),(268,96,-10,30.68,31.36),
        (285,89,-8,34.95,36.4),(306,80,-5,33.6,35.6),(327,72,-2,36,37),(341,65,-1,33,31)],z)
        u=sin(a)*s;v=cos(a)
        f=max(0,v)
        z0=z+2.56*s-5.9*u
        x+=2.9*s*gauss((z-258)/43)
        y-=s*5.18*gauss((z-258)/45)
        # The patella narrows into the tibial tuberosity. The two legs bear
        # different loads, shifting the apex and the bulge of vastus medialis.
        z0+=s*2.1
        mid=.021+s*.068+.0057*(z0-254)
        half=.246+.14*ease(244,267,z0)
        k=(3.45+.42*s)*gauss((z0-257)/17.7)*gauss((u-mid)/half)*f
        k+=2.7*gauss((u-mid+.043)/.219)*gauss((z0-236)/18.1)*f
        k+=1.32*gauss((u+.072)/.17)*gauss((z0-219)/12.6)*f
        k-=1.55*gauss((u-.456-.0042*(z0-254))/.194)*gauss((z0-250)/13.2)*f
        k-=1.33*gauss((u+.384-.0041*(z0-251))/.166)*gauss((z0-251)/13)*f
        k+=3.12*gauss((u-.74)/.28)*gauss((z0-258)/10.3)*f
        k+=2.1*gauss((u+.61)/.37)*gauss((z0-247)/12.7)*f
        k-=.58*gauss((z0-269+u*6)/5.6)*gauss((u-.15)/.52)*f
        k-=.48*gauss((z0-242-7.1*u)/4.91)*gauss((u-.09)/.41)*f
        k+=4.11*gauss((z0-294)/26)*gauss((u-.33)/.51)*f
        k-=2.95*gauss((u+.29-.012*(z-279))/.123)*gauss((z-285)/14)*f
        k+=2.84*gauss((u+.54)/.23)*gauss((z0-277)/16)*f
        k+=(4.4+.57*s)*gauss((z-273+8*u-3*s)/17.8)*gauss((u+.47)/.39)
        k+=3.06*gauss((z-263)/9)*gauss((u-.8)/.31)
        k+=2.87*gauss((z-248)/15)*gauss((u+.84)/.3)
        k-=.88*gauss((z-241+5*u)/2.9)*max(v,0)
        k-=2.7*gauss((z-252+5*u)/4)*max(-v,0)
        k+=2.34*gauss((z-212)/21)*gauss((u-.45)/.26)-1.74*gauss((z-268-9*u)/5)*gauss((u-.58)/.28)
        p=V((s*(x+(w+k)*u),y-(h+k)*v,z))
        cuff=ease(236,216,z)
        if cuff:
            snug=V((s*(117-.354*(z-214)+23.16*u),-4-.161*(z-214)-24.51*v,z))
            p=p.lerp(snug,cuff)
        return p
    sweep(handskin,thigh,183,341,69,71)
    knee=end()
    shade_map=knee.data.color_attributes.new(name='Sunset',type='FLOAT_COLOR',domain='POINT')
    for i,pt in enumerate(knee.data.vertices):
        a=(i%69)*tau/69;u=s*sin(a);v=cos(a)
        z=pt.co.z/U+2.56*s-5.9*u
        def mask(x0,w,h0,h):return gauss((u-x0)/w)*gauss((z-h0)/h)
        occlusion=.183*mask(.49,.21,250-s*3,15)+.147*mask(-.407,.19,254,13)
        occlusion+=.09*mask(.11,.34,238+u*7,7.6)+.105*mask(.22,.47,269-6*u,7.8)
        occlusion+=.37*mask(-.23+.011*(z-279),.184,283,15)
        shade_value=1-max(v,0)*occlusion-.27*gauss((z-291-7*u)/8.32)-.28*gauss((z-218-3*u)/7.62)
        shade_value+=.095*mask(.06,.246,255,14)
        shade_map.data[i].color=(*[c*shade_value for c in color('ad6b45')],1)
    knee.data.update()
    begin('06.2  '+side(s)+' rib knit | black, white, red')
    def shin(z,a,d=0):
        x,y,w,h=val([(30,178,3,14.1,15),(48,175.1,3,16.33,17.6),(59,172.8,4,16.73,18.62),
            (75,167.52,4.73,15.18,17.05),(94,161.2,5.16,16.42,18.74),(109,155.5,6,18.93,21.07),
            (128,147.7,7.22,23.95,25.94),(151,139.6,7.24,28.21,30.07),(168,133.9,5,28.86,30.24),
            (181,128.6,1.81,27.46,28.91),(192,124.9,.17,26.91,28.32),(201,121.5,-1.51,28.34,29.47),
            (207,120,-3,29.4,30.12),(214,117,-4,28.6,29.45)],z)
        u=s*sin(a);v=cos(a)
        front=max(0,v);back=max(0,-v)
        def lump(centre,width,t,r):return gauss((z-centre)/width)*gauss((u-t)/r)
        # Broad lower medial head, higher lateral head, split down to Achilles.
        k=4.62*lump(143+2.8*s,29.3,-.70,.42)*(.58+.67*back)
        k+=3.95*lump(163+2.3*s,23,.74,.43)*(.72+.61*back)
        k+=2.58*lump(139,29,-.21,.32)*back-1.91*lump(154,31,.105,.14)*back
        k+=2.21*lump(105,31,.91,.29)+1.41*lump(119,23,-.89,.21)
        k+=2.12*lump(132,68,-.136+.0028*(z-148),.176)*front
        k+=1.98*lump(144,41,.34,.244)*front-1.18*lump(132,37,.02,.134)*front
        k+=2.24*lump(84,28,.023,.193)*back-1.14*lump(87,24,-.49,.244)*back
        k+=3.08*lump(58.54,6.98,.974,.224)+2.49*lump(65.7,6.7,-.96,.19)
        k+=gauss((z-71)/14)*(.46*sin(1.21*z+2*u)+.69*sin(.69*z+3.1*u))
        k+=.23*sin(33*a+.02*z)
        k*=ease(43,53,z)*ease(209,184,z)
        k+=.36*sin(30*a+.02*z)*ease(181,193,z)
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

# Transfer weight to the planted side while keeping stud contacts fixed.
for ob in sc.objects:
    if ob.type!='MESH':continue
    for pt in ob.data.vertices:
        x,y,z=pt.co/U
        h=ease(92,394,z)*ease(680,411,z)
        q=ease(86,262,z)*ease(432,313,z)
        pt.co+=V((7.41*h, -.048*x*q, .038*x*h))*U
    ob.data.update()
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
            print('CHECK palm spread and fingertip level',ob.name,abs(p[:,0]).max(),p[:,2].min(),flush=True)
            # Bent fingertips shorten the vertical reach. Check the palm envelope here,
            # and five separate terminal branches in verify.py.
            assert .515<abs(p[:,0]).max()<.64 and .695<p[:,2].min()<.815
    assert len([o for o in objects if o.name.startswith('07.3')])==2
    assert not b.data.actions and not b.data.armatures and not b.data.sounds
    print('Preflight passed:',len(objects),'meshes',flush=True)
if final:preflight()


# Develop the main drapes in surface coordinates. Each swatch is embedded in both files.
import numpy as np
def weave(base,title,scale,nthreads):
    mat=base.copy()
    mat.name=title
    size=256
    yy,xx=np.mgrid[:size,:size]/size
    yarn=np.cos(tau*(xx*nthreads+.24*np.sin(tau*yy*7)))
    loop=np.cos(tau*yy*14+.74*np.sin(tau*xx*nthreads))
    pin=np.cos(tau*xx)
    weight=1-.056*np.exp(-18*(1-pin))+.013*pin+.077*yarn+.099*loop+.067*np.sin(tau*(xx*6+yy*8))
    weight+=np.random.default_rng(71).normal(0,.053,weight.shape)
    rgba=np.ones((size,size,4),np.float32)
    if title=='Ivory diagonal':weight=1+.52*(weight-1)+.055*np.sin(6.283*(xx*10+yy*18))
    rgba[:,:,:3]=weight[:,:,None]*np.array(scale)[None,None,:]
    img=b.data.images.new(title,size,size,alpha=False)
    img.pixels.foreach_set(rgba.ravel());img.update();img.pack()
    nodes=mat.node_tree.nodes
    tex=nodes.new('ShaderNodeTexImage');tex.image=img
    mat.node_tree.links.new(tex.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
    return mat
jersey=weave(scarlet,'Carmine pique',(.57,.085,.126),10)
drill=weave(short,'Ivory diagonal',(.876,.84,.816),13)
def lay(obj,cols,rows,mat,repeat,length):
    obj.data.materials[0]=mat
    uv=obj.data.uv_layers.new(name='Tailoring')
    for j in range(rows):
        for i in range(cols):
            poly=obj.data.polygons[j*cols+i]
            for loop,dx,dy in zip(poly.loop_indices,(0,1,1,0),(0,0,1,1)):
                uv.data[loop].uv=((i+dx)*repeat/cols,(j+dy)*length/rows)
for obj in sc.objects:
    if obj.name.startswith('03.1'):lay(obj,148,137,jersey,44,26)
    if obj.name.startswith('04.1'):lay(obj,82,53,jersey,18,10)
    if obj.name.startswith('05.1'):lay(obj,94,70,drill,23,12)
# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=6 if final else 3
sc.cycles.device='CPU'
sc.cycles.denoiser='OPENIMAGEDENOISE'
sc.cycles.denoising_use_gpu=False
sc.render.use_stamp=False
for option in sc.render.bl_rna.properties.keys():
    if option.startswith('use_stamp_'):setattr(sc.render,option,False)
sc.cycles.use_denoising=True;sc.cycles.max_bounces=2;sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.87,.78,.81,1);nw[1].default_value=.145
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'Ronaldo.glb'),export_format='GLB',export_yup=True,export_texcoords=True,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
for m in [jersey,drill]:
    tree=m.node_tree
    bump=tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.18;bump.inputs['Distance'].default_value=.0012
    tree.links.new(tree.nodes['Image Texture'].outputs[0],bump.inputs['Height'])
    tree.links.new(bump.outputs[0],tree.nodes['Principled BSDF'].inputs['Normal'])
for m in (complexion,handskin,skin):
    p=m.node_tree.nodes['Principled BSDF'].inputs
    p['Specular IOR Level'].default_value=.21
    tree=m.node_tree
    grain=tree.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value=426
    grain.inputs['Detail'].default_value=2
    tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['Object'],grain.inputs['Vector'])
    bump=tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.17;bump.inputs['Distance'].default_value=.00061
    tree.links.new(grain.outputs['Fac'],bump.inputs['Height']);tree.links.new(bump.outputs[0],p['Normal'])
for m,g in fabrics:
    tree=m.node_tree; nodes=tree.nodes; link=tree.links.new
    p=nodes['Principled BSDF'].inputs
    v=nodes.new('ShaderNodeTexCoord').outputs['Object']
    noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=189 if m!=skin else 240
    noise.inputs['Detail'].default_value=3.5;link(v,noise.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB');link(noise.outputs['Fac'],mix.inputs[0])
    for k,mul in [(1,1-.84*g),(2,1+1.15*g)]:mix.inputs[k].default_value=tuple(c*mul for c in m.diffuse_color[:3])+(1,)
    link(mix.outputs[0],p['Base Color'])
    grain=nodes.new('ShaderNodeTexNoise');grain.inputs['Scale'].default_value=641;grain.inputs['Detail'].default_value=2;link(v,grain.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.59*g;bump.inputs['Distance'].default_value=.00055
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
    if MODE=='model' and save:return
    sc.render.filepath=str(D/(name+'.png'))
    b.ops.render.render(write_still=True)
    path=Path(sc.render.filepath)
    raw=path.read_bytes()
    out=bytearray(raw[:8]);i=8
    while i<len(raw):
        j=i+12+int.from_bytes(raw[i:i+4],'big')
        if raw[i+4:i+8] not in (b'tEXt',b'iTXt',b'zTXt',b'eXIf'):out.extend(raw[i:j])
        i=j
    assert i==len(raw)
    path.write_bytes(out)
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

if MODE=='head':
    shot('studies/profile',66,.32,(0,-4,721),192,410,457,4)
    shot('studies/mask',-9,.65,(0,-8,728),178,506,554,4)
    grey=paint('Limestone','bcb8b4',.74)
    for o in sc.objects:
        if o.type=='MESH' and o.name!='Seamless':
            for i,m in enumerate(o.data.materials):
                if m not in [ink,black,brown,mouth,white,glow]:o.data.materials[i]=grey
    shot('studies/plaster',-9,.65,(0,-8,723),187,446,450,3)
elif MODE=='test':
    shot('studies/full',-9,.65,(0,0,402),893,572,739,3)
    shot('studies/palm',-9,.28,(-208,34,369),151,365,379,3)
    shot('studies/pitch',-15,.54,(0,0,340),409,410,489,3)
    shot('studies/back',165,.4,(0,0,408),897,356,481,3)
elif MODE in ('model','final'):
    shot('Ronaldo_Studio',-9,.65,(0,0,402),893,960,1240,5,True)
    if MODE=='model':shot('studies/check',-9,.65,(0,0,402),893,610,788,3)
    if MODE=='model':shot('studies/pressure',-9,.28,(-208,34,369),151,380,400,3)
else:raise ValueError(MODE)
