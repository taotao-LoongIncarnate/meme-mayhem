"""香 · static collectible. Blender 4.5 LTS, background process only.
Usage: blender -b -t 9 --factory-startup --python-exit-code 1 -P sculpt.py -- draft
Replace draft with final to save native model, GLB and studio plates.
"""
import bpy as b, math, random, sys, os, json
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix, Quaternion as Q
from pathlib import Path
D=Path(__file__).resolve().parent
MODE=sys.argv[-1]
final=MODE=='final'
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
skin=paint('Honey skin','d4835d',.51,1*0,.09)
warm=paint('Blush','cd7154',.55)
crease=paint('Soft contour','ab573c')
ear=paint('Concha','b6533b')
nail=paint('Nails','efaa88')
lip=paint('Vermilion','b54942')
lip2=paint('Lower lip','d76a60',.37)
tongue=paint('Tongue','bc4d58')
mouth=paint('Mouth','390f1b',.85)
teeth=paint('Enamel','fff2d8',.28)
sclera=paint('Ivory','ffefdf')
iris=paint('Iris','512b1b',.24)
ink=paint('Lashes','231217')
pupil=paint('Jet','120d0f',.23)
hair=paint('Black tea','1d1619',.56)
lock=paint('Walnut','291e1f',.56)
glint=paint('Hair lustre','412d28',.53)
jacket=paint('Charcoal knit','302c32',.78,0,.52)
trim=paint('Ribbing','2a252c',.75,0,.68)
binding=paint('Binding','49424a',.79,0,.5)
tape=paint('Ivory tape','f1dfc6',.62,0,.4)
shirt=paint('Undershirt','a39898',.7,0,.48)
zipper=paint('Antique nickel','c8bbaa',.32,.69)
jeans=paint('Washed denim','434a59',.79,0,.51)
seam=paint('Denim seam','3a404c',.75,0,.37)
thread=paint('Topstitch','947250',.7)
canvas=paint('Canvas','343745',.72,0,.7)
sole=paint('Natural rubber','edddc5')
gum=paint('Gum sole','976e54')
china=paint('Porcelain','f7f0db',.21)
cobalt=paint('Cobalt','366091',.25)
wood=paint('Chopsticks','874526',.33)
rice=[paint('Rice '+str(k),h,.35) for k,h in enumerate(['fff2be','fdd475','f6a52c','fff1d5','e57c1e','83a23a'])]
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

# Skull, shaped over an oval section with raised cheekbones, orbital cavities and a nose.
group('01    /    Portrait')
head=pose((21,-38,715),('Z',-.075),('Y',.195),('X',-.065))
xf=head
begin('Face • continuous cheek and nose surface')
skull=[(-80,1,-33,1),(-78,10,-32,13),(-72,20,-27,23),(-61,29,-17,34),(-47,38,-9,43),(-30,45,-4,50),(-13,50,-1,54),(4,52,1,55),(22,53,2,55),(42,50,3,51),(58,40,4,43),(68,25,4,28),(73,2,4,2)]
def relief(x,z):
    ax=abs(x)
    def f(c,h,w,d): return gauss((ax-c)/w)*gauss((z-h)/d)
    return (4.2*f(26,-9,15,14)-3.7*f(21,12,14,9)+3.0*f(19,27,18,7)+
            7*f(0,4,6.7,19)+14*f(0,-6,9,7)+6.4*f(9,-8,4.3,4.4)+
            4.6*f(0,-25,21,14)+2.5*f(0,-62,16,10)-2.1*f(0,-48,12,5)-
            1.35*f(19+(.4*(-z-13)),-18,2.4,9)-1.2*f(4,32,1.7,6))
def fy(x,z):
    _,w,cy,d=pick(skull,z);c=sqrt(max(0,1-(x/w)**2))
    return cy-d*c-relief(x,z)*c*c
rows=[]
for t in steps(175):
    z=-80+153*t
    _,w,cy,d=pick(skull,z)
    rows.append([(w*sin(a),cy-d*cos(a)-relief(w*sin(a),z)*max(0,cos(a))**2,z) for a in circle(208)])
grid(rows,skin,True,True)
end()
def trace(m,data,offset=.5,n=9,flat=.72,s=4):
    tube(m,[(x,fy(x,z)-offset,z,r) for x,z,r in data],n=n,s=s,axis=Y,flat=flat)
def patch(m,fn,u=28,v=9):
    grid([[fn(i,j) for i in steps(u)] for j in steps(v)],m,False)
begin('Expression • lower lids / brows / ears')
for s in [-1,1]:
    # Ears have a rolled outer rim and bifurcated internal fold.
    sphere(skin,(s*50,-.5,-23),(14,9,20),rot('Y',s*.37),32,20)
    sphere(ear,(s*53,-8,-22),(8,2.4,12),rot('Y',s*.42))
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(43,-7,-16,2),(49,-8,-8,3),(58,-7,-6,3.1),(64,-6,-12,3),(64,-6,-22,2.6),(60,-6,-30,2.5),(53,-7,-37,2.8),(47,-6,-35,2)]],n=12)
    tube(skin,[(s*x,y,z,r) for x,y,z,r in [(48,-11,-30,2.5),(53,-11,-25,2),(53,-11,-18,1.8),(57,-10,-15,.3)]])
    sphere(skin,(s*47,-11,-22),(3.8,2.6,4))
    # arched squint; each layer follows the facial relief.
    def eye(t,k,d=0):
        x=s*(9+26*t)
        mid=10+2.8*sin(pi*t)-1.2*t
        z=mid+(k-.5)*(4.3 if s<0 else 4)*sin(pi*t)**.71
        return (x,fy(x,z)-.75-1.3*sin(pi*t)*sin(pi*k)-d,z)
    patch(sclera,lambda i,j:eye(i if s>0 else 1-i,j))
    for m,w,d in [(iris,.217,.32),(pupil,.14,.57)]:
        patch(m,lambda i,j:eye(.45+s*(2*i-1)*w*sqrt(1-.15*(2*j-1)**2),j,d),16,6)
    a=eye(.42,.63,.88); sphere(teeth,a,(.83,.48,.83),n=10,h=7)
    for k,m,r,d in [(0,crease,.52,.55),(1,ink,1.18,.8)]:
        tube(m,[(*eye(t,k,d),.1+r*sin(pi*t)**.55) for t in steps(18)],n=8,s=1)
    trace(skin,[(s*8,9,.1),(s*16,7,1.4),(s*24,6.4,1.9),(s*32,7,1.2),(s*37,8,.1)],.32)
    trace(warm,[(s*11,7,.05),(s*20,4,.53),(s*29,4.4,.42),(s*35,6,.05)],.26)
    trace(crease,[(s*9,13,.1),(s*17,18,.55),(s*26,17,.64),(s*35,11,.1)],.35)
    trace(crease,[(s*6,35,.05),(s*4.3,29,.75),(s*7,24,.44),(s*10,23,.03)],.23)
    trace(hair,[(s*6.7,30,.25),(s*8,26,2),(s*14,25,3.1),(s*23,27,3.6),(s*29,28,2.7),(s*36,25,.24)],1.55,12,.64)
    for j in range(8):
        x=9+2.75*j;z=25+2.4*gauss((x-27)/7)
        trace(lock,[(s*(x-2),z+3,.07),(s*x,z,.51),(s*(x+4),z-1,.05)],3.1,6)
    trace(crease,[(s*13,-10,.04),(s*17,-13,.53),(s*21,-19,.74),(s*22,-25,.38),(s*20,-28,.05)],.36)
    trace(ink,[(s*4,-10,.1),(s*6,-9.4,1.36),(s*8,-9.6,1.51),(s*10,-10.8,.2)],.74,10)
    trace(warm,[(s*11,-5,.05),(s*13,-9,.48),(s*10,-12,.27),(s*7,-12,.07)],.4)
    for j in range(13):
        x=s*R(25,38);z=R(-18,-5)
        sphere(warm,(x,fy(x,z)-.08,z),R(.13,.35),n=6,h=4)
end()
begin('Laugh • sculpted cupid bow / incisors / tongue')
def smile(t,k,depth=0):
    x=18.5*t;w=max(0,1-t*t)**.68
    top=-24+5.4*w-1.2*gauss(t/.22)
    bottom=-24-17.9*w*w
    z=bottom*(1-k)+top*k
    return (x,fy(x,z)-1.5-depth,z)
patch(mouth,lambda i,j:smile(i*2-1,j),52,15)
for k,m,r in [(1,lip,3.9),(0,lip2,4.0)]:
    pts=[]
    for i in steps(40):
        t=2*i-1;x,y,z=smile(t,k,1.5)
        pts.append((x,y,z+(1 if k else -1)*1.6*(1-t*t),.5+r*(1-t*t)**.72))
    tube(m,pts,s=1,n=14,axis=Y,flat=1.04)
for s in [-1,1]:
    for x,w,h,z in [(3.52,3.42,4.8,-23.8),(10,2.82,4,-23.7),(14.8,1.78,2.85,-23.9)]:
        # rounded squarish incisors
        def pw(v):return math.copysign(abs(v)**.59,v)
        grid([[(s*x+w*pw(sin(u))*pw(cos(a)),fy(s*x+w*pw(sin(u))*pw(cos(a)),z)-2.35-1.85*pw(cos(u))*pw(cos(a)),z+h*pw(sin(a))) for u in circle(18)] for a in [(t-.5)*3.13 for t in steps(14)]],teeth,True,True)
patch(tongue,lambda i,j:smile((2*i-1)*.57,.28*j*sin(pi*i)**.55,.55),24,8)
trace(crease,[(-8,-48,.02),(0,-49,.46),(8,-48,.02)],.33)
end()

begin('Crop • crown / temple / nape')
def scalp(a,t,r=0):
    front=max(0,cos(a))
    low=-.94+1.67*front**1.14+.88*gauss((abs(atan2(sin(a),cos(a)))-1.63)/.52)
    v=low+(pi/2-low)*t
    return V(((60+r)*sin(a)*cos(v),4-(66+r)*cos(a)*cos(v),6+(69+r)*sin(v)))
grid([[scalp(a,t) for a in circle(96)] for t in steps(28)],hair,True,True)
for s in [-1,1]:
    tube(hair,[(s*50,-14,27,6),(s*53,-15,7,6),(s*48,-15,-13,.4)],n=12)
end()
begin('Crop • overlapping locks')
for layer,num in [(0,91),(.22,69),(.45,56),(.67,41),(.83,25)]:
    for j in range(num):
        a=tau*(j+R(-.33,.33))/num
        off=layer+R(-.077,.064)
        if layer==0:off-=.065
        turn=R(-.22,.15)-.12*cos(a)
        m=rng.choice([hair,hair,lock])
        def tuft(t,delta=0,extra=0):
            q=off+(.45 if layer<.54 else .32)*t
            return scalp(a+turn*t+.044*sin(pi*t)+delta,min(q,1),extra+(2.4 if layer==0 else 3.25)*sin(pi*t)+.66)
        w=R(2.15,3.99)
        tube(m,[(*tuft(t),.095+w*sin(pi*t)**.76*(.85+.3*t)) for t in steps(9)],s=1,n=9,axis=V(tuft(.5))-V((0,4,6)),flat=.68)
        if j%3!=1:
            tube(glint if j%3==0 else lock,[(*tuft(t,.012, .72*w*sin(pi*t)**.8+.15),.035+.34*sin(pi*t)) for t in steps(8)],s=1,n=5)
for j in range(49):
    a=R(-.83,.83)
    tube(rng.choice([hair,lock]),[(*scalp(a+.19*t,-.235+.073*abs(a)+R(-.016,.016)+t*.55,1.2+4*sin(pi*t)),.055+R(1.95,2.85)*sin(pi*t)**.65) for t in steps(10)],s=1,n=7)
for j in range(144):
    a=R(-pi,pi)
    low=R(-.16,-.06)
    turn=R(-.24,.22)
    tube(glint if j%4==0 else lock,[(*scalp(a+turn*t+.08*sin(t*pi),low+t*.86,3.2+3*sin(pi*t)),.03+R(.22,.59)*sin(pi*t)) for t in steps(14)],s=1,n=5)
for j in range(27):
    a=R(0,tau)
    tube(lock,[(*scalp(a+.23*t,.68+.32*t,3+6*sin(pi*t)),.05+.88*(1-t)) for t in steps(7)],s=1,n=6)
end()
xf=I

group('02    /    Track jacket')
begin('Neck and T shirt')
lathe(skin,[(563,3,-15,26,26),(594,6,-15,30,29),(630,9,-17,26,26),(666,14,-24,27,26),(688,18,-26,30,27)])
def tee(a,t):
    l=1-t
    return V((5+(32-14*l)*sin(a),-16-(32+1*l)*cos(a),566+t*(47-21*max(0,cos(a))**3)))
grid([[tee(a,t) for a in circle(64)] for t in steps(11)],shirt)
tube(shirt,[tee(a,1) for a in circle(64)+[tau]],2.05,10,1)
end()
begin('Body • gussets / welt pockets / zipper')
body=[(375,0,0,69,41),(388,0,0,76,46),(395,0,1,81,48),(402,-2,1,78,46),(414,-3,0,85,50),(433,0,0,79,47),(453,0,1,75,44),(498,1,0,75,48),(539,3,-2,78,51),(578,5,-4,84,50),(601,5,-5,83,46),(616,5,-7,73,42),(630,5,-10,41,37),(642,5,-10,36,34)]
def torso(z,x,y,w,d,a,t=0):
    q=max(0,cos(a));f=max(0,(z-539)/103)
    wave=(3*sin(a*8+z*.052)+2*sin(13*a-z*.025))*gauss((z-434)/65)+3.5*sin(10*a+z*.049)*gauss((z-558)/51)
    return V((x+(w+wave)*sin(a),y-(d+wave)*cos(a),z-80*f**1.1*q**13 +3*sin(a*5+.06*z)*gauss((z-422)/43)))
lathe(jacket,body,104,5,torso)
def coat(z,a):
    _,x,y,w,d=pick(body,z)
    return torso(z,x,y,w,d,a)
lathe(trim,[(360,0,0,70,42),(363,0,0,74,46),(381,0,0,72,45),(388,0,0,74,45),(390,0,0,70,42)])
for a in circle(128):
    tube(jacket,[(w*sin(a),-d*cos(a),z) for z,w,d in [(363,73.6,46),(373,73,45.5),(386,73.3,45)]],.64,n=5,s=2)
for s in [-1,1]:
    pp=[coat(402+46*t,s*(1.06-.51*t))+V((s*1.4,-1.8,0)) for t in steps(12)]
    tube(trim,pp,6,10,1,axis=V((s*.64,-.8,0)),flat=.46)
    tube(binding,[p+V((s,-1,.4)) for p in pp],4.6,9,1,axis=V((s*.64,-.8,0)),flat=.45)
    tube(trim,[p+V((s*-3,-4,0)) for p in pp],.75,6,1)
# Collar rises above the shoulder, opening into a shallow V.
def collar(a,t):
    q=max(0,cos(a)); base=coat(623,a)
    top=V((5+38*sin(a),-12-34*cos(a),648-85*q**8))
    return base.lerp(top,t)+V((3*sin(a),-4*cos(a),1))*sin(pi*t)
grid([[collar(a,t) for a in circle(96)] for t in steps(12)],trim)
tube(binding,[collar(a,1) for a in circle(96)+[tau]],1.6,8,1)
for a in circle(109):
    tube(jacket,[collar(a,t) for t in steps(4)],.49,5,1)
zipline=[V((0,-46,361)),V((0,-47,379))]+[coat(388+254*t,0)-Y*2 for t in steps(70)]
tube(trim,zipline,4.6,10,1)
for s in [-1,1]:
    tube(binding,[p+V((s*4,-1,0)) for p in zipline],1.3,7,1)
    tube(zipper,[p+V((s*1.28,-4,0)) for p in zipline],.67,6,1)
    for i in range(54):
        p=V(blend(zipline,1+69*i/54))
        tube(zipper,[p+V((s*.1,-4.4,s*.28)),p+V((s*2.2,-4.4,s*.28))],.75,5,1)
for s in [-1,1]:
    def facing(v,u):
        x,y,z=blend([(0,-56,563),(8,-54,575),(19,-50,594),(29,-41,609),(35,-34,625),(36,-28,642)],5*v)
        return V((5+s*(x+18*u),y+13*u*u+4*u,z-12*u))
    grid([[facing(t,i) for i in steps(10)] for t in steps(30)],jacket,False,reverse=s<0)
    pp=[(5+s*x,y,z) for x,y,z in [(0,-56,563),(8,-54,575),(19,-50,594),(29,-41,609),(35,-34,625),(36,-28,642)]]
    tube(trim,pp,4.35,10,4)
    tube(zipper,[(x,y-4.07,z) for x,y,z in pp],.91,7,4)
p=zipline[-1]-Y*5
sphere(zipper,p,(4,2,4))
tube(zipper,[p+V((x,-2,z)) for x,z in [(0,0),(-2,-3),(-2,-10),(2,-10),(2,-3),(0,0)]],1.15)
end()
for s in [-1,1]:
    begin('Gathered sleeve '+str(s))
    bottom=495 if s==-1 else 463
    def sleeve(t,a):
        # t increases from elbow to shoulder, a=0 lies at the outside of the sleeve
        x=s*(113-45*t**1.55)+(0 if s<0 else 5)
        y=-41*(1-t)**2-5
        z=bottom+(617-bottom)*t
        phase=31*t+1.7*sin(2*a+.52)+.72*sin(3*a+.7)
        r=29+3.1*sin(pi*t)+5.1*sin(phase)*gauss((t-.235)/.24)+2.3*sin(6*a+12*t)*sin(pi*t)
        u=max(0,(t-.77)/.23)
        x-=s*36*u
        turn=1.57*sin(u*pi*.5)
        z+=(605-617)*u**1.5
        r+=6*u
        return V((x+s*r*cos(a)*cos(turn),y+s*r*sin(a),z+r*cos(a)*sin(turn)+4*cos(a)*sin(pi*t)))
    def gather(a,u):
        p=sleeve(0,a)
        q=V((-116 if s<0 else 113,-51 if s<0 else -47,bottom-9))
        return q+(p-q)*sin(u*pi/2)-Z*6*sin(u*pi)
    grid([[gather(a,t) for a in circle(64)] for t in steps(8)[:-1]]+[[sleeve(t,a) for a in circle(64)] for t in steps(68)],jacket,True,True)
    for da in [-.265,0,.265]:
        # tape travels over gathered cloth to collar
        def tapept(t,k):
            a=da+s*(-.48+.42*t**4)+k*.167
            u=max(0,(t-.77)/.23)
            turn=1.57*sin(u*pi*.5)
            return sleeve(t,a)+V((s*cos(a)*cos(turn),s*sin(a),cos(a)*sin(turn)))*1.16
        grid([[tapept(t,k-.5) for k in steps(4)] for t in steps(84)],tape,False)
    end()

group('03    /    Hands and porcelain')
def forearm(n,pts):
    begin(n)
    p=[V(x[:3]) for x in pts]
    a=p[0];v=(p[1]-a).normalized()
    tube(trim,[(*(a+v*d),r) for d,r in [(-13,24),(-4,27),(9,25),(15,24),(17,21)]],n=36)
    u=v.cross(X).normalized();w=v.cross(u)
    for t in circle(48):
        tube(jacket,[a+v*d+(u*cos(t)+w*sin(t))*r for d,r in [(-6,26),(5,26),(15,24)]],.62,5,2)
    tube(skin,pts,n=24,s=6)
    end()
forearm('Right • forearm and cuff',[(-116,-51,500,21),(-118,-82,518,20),(-112,-109,542,18),(-98,-144,574,13),(-89,-161,592,14)])
forearm('Left • forearm and cuff',[(113,-47,467,21),(98,-72,474,20),(79,-96,486,17),(55,-127,500,12),(44,-141,501,14)])
def finger(points,polish=True):
    tube(skin,points,n=12,s=4)
    p=V(points[-1][:3]);r=points[-1][3]
    sphere(skin,p,r,n=12,h=8)
    if polish:
        d=(p-V(points[-2][:3])).normalized()
        sphere(nail,p-Y*(r*.86)-d*.8,(r*.73,r*.24,r*.67),rot('Y',atan2(d.x,d.z)),n=12,h=7)
begin('Left • palm cupping the foot ring')
tube(skin,[(55,-127,500,12),(40,-146,501,14),(24,-155,498,13),(6,-154,500,9)],n=20,axis=Z,flat=.78)
sphere(skin,(26,-150,500),(24,18,10))
for j in range(4):
    y=-174+j*11
    finger([(34,-154+j*3,498,6),(20,y+6,493,5.5),(5-j*3,y,496,4.8),(-6-j*3,y+1,505+j*.7,4.4),(-10-j*3,y+3,512+j,3.8)],j==0)
finger([(39,-149,500,10),(49,-157,506,8.1),(52,-162,518,6.8),(49,-163,527,5.7)])
end()
begin('Right • grip and individual fingers')
sphere(skin,(-82,-163,606),(20,13,22),rot('Y',.43))
tube(skin,[(-93,-156,584,13),(-90,-160,597,16),(-78,-163,611,17)],n=18)
finger([(-83,-161,602,9),(-73,-155,614,7),(-76,-157,627,6),(-70,-163,633,5.5)])
for j in range(4):
    x=-99+1.3*j;z=617-j*8.8
    finger([(x+5,-164,z-7,6.5),(x,-173,z,6.2),(x+16,-182,z+9-j*.7,5.9),(x+30-j*1.5,-183,z+8-j*.6,5.15),(x+40-j*2.6,-179,z+3-j*.45,4.55)])
end()
begin('Pair • walnut chopsticks')
for j in [0,1]:
    a=V((-118,-165-j*7,639-12*j));c=V((2,-184+j*6,612-3*j))
    tube(wood,[(*a,3.15),(*a.lerp(c,.18),2.9),(*a.lerp(c,.83),1.96),(*c,1.58)],n=14,s=4)
    for v in [.046,.076]:
        tube(gum,[a.lerp(c,v),a.lerp(c,v+.009)],3.23,12,1)
end()
xf=pose((12,-144,505))
begin('Rice bowl • fired foot, glaze and rolled rim')
profile(china,[(0,12),(.2,17),(1,18),(4,18),(6,21),(11,27),(19,33),(28,38),(39,42),(41,42.6),(42.4,41.4),(41,39.7),(35,38.5),(26,35),(17,28),(10,17),(9,.3)],84)
for z,r,w in [(3,18,.46),(38,41.89,.62),(40.8,42.5,.44),(14,29.75,.37)]:ring(cobalt,z,r,w,80)
end()
begin('Underglaze • blossom sprigs')
def motif(a,z):
    r=38+.466*(z-28)-.012*(z-28)**2+.67
    return V((r*sin(a),-r*cos(a),z))
for i in range(8):
    a=tau*i/8
    tube(cobalt,[(*motif(a+t*.59-.3,25+2.55*sin(t*6)),.18+.56*sin(pi*t)) for t in steps(13)],s=1,n=6)
    for h in [-1,1]:
        u=a+h*.12;z=27+h*2.7
        tube(cobalt,[motif(a,24.5),motif(u,z)],.48,6,1)
        for k in circle(5):
            tube(cobalt,[(*motif(u+.076*t*cos(k),z+2.75*t*sin(k)),.14+.84*sin(pi*t)) for t in steps(4)],s=1,n=6)
        tube(cobalt,[(*motif(a+h*(.17+.103*t),23+5*t),.07+1.08*sin(pi*t)) for t in steps(5)],s=1,n=6)
end()
begin('Fried rice • grains, scallions and egg')
sphere(rice[1],(0,0,40),(39.9,39.9,14),n=40,h=18)
for j in range(532):
    a=R(0,tau);r=39*sqrt(R(0,1))
    z=41.1+15*sqrt(1-(r/40)**2)+R(-.36,1.82)
    k=rng.choices(range(6),weights=[32,19,14,22,5,8])[0]
    sphere(rice[k],(r*sin(a),r*cos(a),z),(R(1.64,2.7),1.28,R(1.12,1.84)),rot('Z',R(0,tau))@rot('X',R(-.7,.7)),n=7,h=5)
xf=I
for j in range(71):
    a=R(0,tau);r=R(0,8)
    sphere(rng.choice(rice[:5]),(-8+r*cos(a),-180+r*sin(a),615+(8-r)*R(.1,1.19)),(2.3,1.3,1.4),rot('Z',a)@rot('Y',R(-.8,.8)),n=8,h=5)
end()

group('04    /    Denim')
begin('Five-pocket jeans • waistband and fly')
lathe(jeans,[(318,0,-1,42,27),(327,0,0,62,39),(347,0,0,73,42),(367,0,0,69,41),(374,0,0,62,38)],n=72)
tube(seam,[(0,-34,321),(0,-40,331),(0,-43,347),(0,-43,369)],2)
tube(thread,[(2,-36,324),(2,-42,338),(2,-43,350),(2,-43,364)],.47)
tube(thread,[(3,-43,340),(11,-43,344),(15,-42,351),(15,-42,366)],.52)
end()
for s in [-1,1]:
    begin('Trouser • '+str(s))
    leg=[(42,87,0,24,27),(48,87,0,26,28),(55,86,1,25,27),(65,85,1,28,28),(75,86,0,26,26),(86,87,0,30,29),(101,86,0,27,26),(120,82,1,27,27),(153,83,-2,29,28),(173,85,-7,27,27),(194,83,-11,30,29),(209,81,-13,31,32),(229,76,-10,32,33),(264,65,-5,34,34),(304,49,0,38,36),(330,39,0,39,39),(351,34,0,38,40),(366,34,0,34,38)]
    def pant(z,x,y,w,d,a,t=0):
        cave=gauss((z-73)/32);knee=gauss((z-195)/34);groin=gauss((z-319)/24)
        k=3.8*cave*sin(z*.32+2.6*sin(2*a)+s*.8)+4.55*knee*sin(z*.15+3*sin(a+.44))+2.6*groin*sin(z*.31+2.2*cos(a+.9))
        k+=(1.21*sin(a*6+z*.04)+.83*cos(a*10-z*.03))
        return V((s*x+(w+k)*sin(a),y-(d+k)*cos(a),z+2.2*cave*sin(3*a+.1*z)+2.5*knee*sin(a)))
    lathe(jeans,leg,68,6,pant)
    def legpt(z,a,d=0):
        _,x,y,w,h=pick(leg,z)
        return pant(z,x,y,w,h,a)+V((d*sin(a),-d*cos(a),0))
    for a in [s*1.53,-s*1.48]:
        top=361 if a*s>0 else 314
        tube(seam,[legpt(48+(top-48)*t,a,.13) for t in steps(112)],1.47,7,1)
        tube(thread,[legpt(48+(top-48)*t,a+.049,.87) for t in steps(112)],.42,5,1)
    for z,w,m in [(47,2.1,seam),(51,.61,thread)]:
        tube(m,[legpt(z,a,.77) for a in circle(55)+[tau]],w,7,1)
    tube(thread,[legpt(362-16*sin(t*pi*.64),s*(.23+t*1.25),1.35) for t in steps(16)],.65,6,1)
    # two back patch pockets with double stitching
    def pocket(t,v,d=2):
        pt=legpt(305+8*abs(t*2-1)+v*(51-7*abs(2*t-1)),pi+s*(t-.45)*1.13,d)
        pt.y=max(pt.y,39.5+d-8*(t-.37)**2)
        return pt
    grid([[pocket(t,v) for t in steps(20)] for v in steps(16)],seam,False,reverse=s<0)
    for v in [0,.062]:
        tube(thread,[pocket(t,v,2.76) for t in steps(20)],.49,6,1)
    for t in [.04,.96]:tube(thread,[pocket(t,v,2.8) for v in steps(20)],.51,6,1)
    tube(thread,[pocket(t,.72-.19*sin(t*pi),2.7) for t in steps(18)],.64,6,1)
    end()
group('05    /    Canvas sneakers')
for s in [-1,1]:
    xf=pose((s*87,0,0),('Z',s*(.44 if s<0 else .61)))
    begin('Foxing and high top • '+str(s))
    def shoe(z,x,y,w,d,a,t=0):
        return (x+w*math.copysign(abs(sin(a))**.73,sin(a))*(1+.086*cos(a)),y-d*math.copysign(abs(cos(a))**.84,cos(a)),z)
    lathe(gum,[(0,0,-20,25,55),(1,0,-20,28,58),(4,0,-20,28,58)],64,3,shoe)
    lathe(sole,[(2,0,-20,28,58),(4,0,-20,29,59),(12,0,-20,29,59),(15,0,-20,28,58),(16,0,-20,27,57)],64,3,shoe)
    for z,m,r in [(6,canvas,.84),(13,gum,.48)]:
        tube(m,[shoe(z,0,-20,29.2,59.2,a) for a in circle(64)+[tau]],r,7,1)
    upper=[(13,0,-20,28,57),(18,0,-19,28,56),(25,0,-15,27,51),(31,0,-7,26,42),(42,0,-1,25,33),(55,0,1,24,29)]
    lathe(canvas,upper,60,5,shoe)
    cap=[]
    for v in steps(12):
        row=[]
        for i in steps(30):
            a=2*i-1
            row.append((26*a,-49-28.4*sqrt(max(.001,1-a*a))*cos(v*1.47),14+17*sqrt(max(.001,1-a*a))*sin(v*1.47)))
        cap.append(row)
    grid(cap,sole,False)
    for q in [-1,1]:
        tube(seam,[(q*24,-48,15),(q*26,-37,24),(q*25,-19,35),(q*22,-8,48)],1.3)
        tube(thread,[shoe(z,0,y,w+.27,d,q*a) for z,y,w,d,a in [(16,-20,28,56,1.13),(18,-19,28,56,1.46),(25,-15,27,51,1.82),(30,-8,26,44,2.13)]],.58)
    for j in range(5):
        y=-47+j*6.55;z=30+j*4.4
        for q in [-1,1]:
            x=q*(16-.76*j)
            sphere(zipper,(x,y,z),(3.6,3.1,2.1),n=12,h=8)
            sphere(trim,(x,y-1,z+1.1),(2.45,2,1.31),n=12,h=6)
        sign=(-1)**j
        tube(tape,[(sign*(16-.82*j),y,z),(.5*sign*16,y-2,z+4),(0,y-.3,z+5),(-sign*(16-.82*j),y+2,z+1)],1.67,9,4)
    for q in [-1,1]:
        tube(tape,[(0,-23,48),(q*9,-25,54),(q*18,-25,51),(q*12,-26,47),(0,-25,49),(q*10,-32,44),(q*17,-36,37)],1.61,8,4)
    end()
xf=I

# Studio and publish
sc.render.engine='CYCLES';sc.cycles.samples=10 if final else 4
sc.cycles.use_denoising=True;sc.cycles.max_bounces=4
sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Peach studio');sc.world.use_nodes=True
nw=sc.world.node_tree.nodes['Background'].inputs
nw[0].default_value=(.76,.68,.73,1);nw[1].default_value=.32
b.context.view_layer.update()
if final:
    b.ops.export_scene.gltf(filepath=str(D/'Zhenxiang.glb'),export_format='GLB',export_yup=True,export_texcoords=False,export_cameras=False,export_lights=False,export_animations=False)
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
lamp('Key',(2.4,-3.3,4.4),337,2.9,(1,.84,.72))
lamp('Fill',(-2,-3,1.55),88,2.3,(.82,.88,1))
lamp('Silk',(-1.8,1.35,2.6),459,1.65,(1,.54,.26))
lamp('Crown',(1.8,2.3,3.6),205,2.5,(1,.87,.86))
floor=b.data.meshes.new('Seamless')
floor.from_pydata([(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[],[(0,1,2,3)])
floor.materials.append(paint('Rosewater','cba8a3',.87))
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
        b.ops.wm.save_as_mainfile(filepath=str(D/'Zhenxiang.blend'))
    b.ops.render.render(write_still=True)
if MODE=='head':
    view('study',0,.34,(20,-38,712),217,640,640)
elif MODE=='fit':
    view('fit',-157,.83,(0,0,405),900,570,900)
    view('fitFront',7,.55,(0,-65,550),386,710,690)
elif MODE=='bust':
    view('upper',0,.55,(0,-68,604),453,790,960)
    view('upperSide',-59,.72,(0,-68,604),469,680,790)
elif final:
    view('Front',0,.55,(0,-38,405),897,1080,1620,True)
    view('ThreeQuarter',35,1.05,(3,-44,405),910,960,1440)
    view('Back',-152,.83,(0,0,405),909,960,1440)
    view('Portrait',-15,.65,(7,-92,634),476,1200,1080)
else:
    view('draft',0,.55,(0,-38,405),880,690,1100)
    view('side',50,.88,(0,-60,429),930,620,960)
