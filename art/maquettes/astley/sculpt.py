"""Astley / Caught. Original static maquette. Common ring, tube and studio utilities from the project workshop."""
import os
if os.name=='nt':
    import ctypes as ct
    k32=ct.windll.kernel32
    this=ct.c_void_p(-1)
    current,system=ct.c_size_t(),ct.c_size_t()
    if k32.GetProcessAffinityMask(this,ct.byref(current),ct.byref(system)):
        allowed=[1<<i for i in range(64) if current.value & (1<<i)]
        mask=sum(allowed[-4::2] if len(allowed)>3 else allowed[:2])
        if not k32.SetProcessAffinityMask(this,ct.c_size_t(mask)): raise RuntimeError('CPU limit failed')
        if not k32.SetPriorityClass(this,64): raise RuntimeError('Priority limit failed')
        print('Blender idle priority, affinity',hex(mask),flush=True)
import bpy as b, math, random, sys, os, json
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix, Quaternion as Q
from pathlib import Path
D=Path(__file__).resolve().parent
MODE=sys.argv[-1]
final=MODE in ('final','geometry','studio','triptych','portrait','plates')
b.ops.wm.read_factory_settings(use_empty=True)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene
sc.unit_settings.system='METRIC'
U=.00220
rng=random.Random(4343)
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
    p['Specular IOR Level'].default_value=.215
    m.diffuse_color=p['Base Color'].default_value=(*color(h),1)
    p['Roughness'].default_value=rough
    p['Metallic'].default_value=metal
    if grain: fabrics.append((m,grain))
    return m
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

def clamp(t):return min(1,max(t,0))
def smooth(t):return clamp(t)**2*(3-2*clamp(t))
def G(x,z,w,h):return exp(-((x/w)**2+(z/h)**2))
def oval(m,p,w,h,r=.65,n=36):
    tube(m,[(p[0]+w*sin(a),p[1]+h*cos(a),p[2]) for a in circle(n)+[tau]],r,7,1)
def aim(o,target):o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
if MODE!='plates':
    skin=paint('Biscuit','de966b',.52,0,.08)
    faceMat=rampmat('Peaches and cream','efad83')
    rose=paint('Vermilion','bc6650',.5)
    flush=paint('Earlobes','e09166',.57)
    fold=paint('Smile crease','b46545',.65)
    lid=paint('Warm eyelid','da8a63',.6)
    umber=paint('Warm occlusion','743c29',.61)
    ink=paint('Sepia','44221b',.54)
    nail=paint('Shell','f1b19a',.45)
    hair=paint('Auburn','572311',.5)
    root=paint('Cinnamon shadow','522316',.61)
    russet=paint('Chestnut','67270f',.51)
    honey=paint('Copper','8f4117',.5)
    brow=paint('Sienna','532512',.59)
    ivory=paint('Cornea','fff2dd',.29)
    iris=paint('Blue-grey','547379',.39)
    dark=paint('Iris rim','26373b',.33)
    pupil=paint('Pupil','100c0e',.415)
    shine=paint('Glint','ffffff',.17)
    shine.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,1,1,1)
    shine.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.65
    lip=paint('Rosewood','d78064',.42)
    navy=paint('Midnight herringbone','232335',.78,0,.40)
    silk=paint('Notched lapels','29293a',.65,0,.31)
    thread=paint('Blue seam','333243',.78)
    shadow=paint('Lining','151522',.72)
    wool=paint('Worsted','edd6b7',.77,0,.29)
    seam=paint('Twill seam','cda986',.76)
    cotton=paint('Cream piqué','fae7cb',.7,0,.27)
    stripe=paint('Ink stripe','252332',.73,0,.18)
    sock=paint('Stocking','211c29',.83,0,.4)
    sole=paint('Stacked leather','251719',.45)
    shoe=paint('Chestnut calf','4b2922',.32,0,.12)
    strap=paint('Burnished saddle','693b29',.36,0,.1)
    welt=paint('Welt','9c6841',.47)
    gold=paint('Brushed brass','bb8951',.29,.77)
    button=paint('Horn','503126',.34,.21)
    pearl=paint('Shell buttons','e4cba3',.29,.1)
    chrome=paint('Satin nickel','c6c4c4',.24,.81)
    polish=paint('Polished grille','eeebe6',.19,.82)
    gauze=paint('Steel gauze','66606a',.38,.68)
    rubber=paint('Acoustic felt','17151c',.74)
    # Portrait in chin coordinates. A signed relief sculpted over a changing jaw line.
    group('01   /   A knowing smile')
    head=pose((-12,-13,674),('Z',-.135),('Y',-.283),('X',.024))
    xf=head
    skull=[(-1,2,-27,3.4),(0,8.5,-26,10),(3.3,15,-20,20.8),(7.5,21,-14.4,27.5),(13,26,-8.5,32.5),(20,28.8,-4,37.9),(30,33,-1,41),(41,37,1,43.6),(51,38.6,1.9,44),(61,38,2,44.5),(73,37.7,2.5,45.4),(87,37.5,3,44.4),(98,33,4,39),(109,23,4,25),(114,7,4,10),(115,1,4,2)]
    def relief(x,z):
        t=abs(x);q=x/19
        smile=22.5+4.15*q*q+.95*q
        v=4.1*G(t,z-12,13,7)-1.4*G(t,z-17,9,2.7)
        v+=3.7*G(t,z-26,18,10)+1.2*G(t-2.4,z-28,1.7,3.4)
        v+=6.5*G(t-22,z-38-.05*x,10.9,9)-2.9*G(t-30,z-24,6,8)
        v-=2.2*G(t-19,z-smile-1,2.5,3.1)+1.05*G(t-18,z-21,3.8,5)
        v-=1.2*G(t-15+(z-31)*.74,z-31,2.0,5)
        v-=4.65*G(t-16,z-54,11,6.2)
        v+=4.1*G(t-15,z-62+.09*t,12,4.5)+1.3*G(t,z-61,4,7)
        v+=7.5*G(t,z-47,4.9,13.4)+10.9*G(t,z-38,6.1,5.3)
        v+=4.85*G(t-6,z-36,3.65,3.6)-1.3*G(t-5,z-33.1,3,1.35)
        v+=1.8*G(t,z-34,2.9,2.8)
        v-=.41*G(t-3.2,z-65,1.25,5)
        return v
    def facey(x,z):
        _,w,cy,d=pick(skull,z)
        c=sqrt(max(0,1-(x/w)**2))
        return cy-d*c-relief(x,z)*smooth(c*1.9)
    def vertex(a,z):
        _,w,cy,d=pick(skull,z)
        x=w*sin(a)
        return (x,cy-d*cos(a)-relief(x,z)*smooth(cos(a)*1.9),z)
    begin('Head | planes, cheeks and nose')
    rows=[];colors=[]
    for z in [-1,-.5,0,.6,1.2,2]+[3+i*.7 for i in range(101)]+[74+i*1.2 for i in range(33)]+[113.5,114,114.6,115]:
        row=[]
        for a in [i*2.48/128-1.24 for i in range(128)]+[1.24+i*(tau-2.48)/46 for i in range(46)]:
            x,y,z=vertex(a,z)
            row.append((x,y,z));t=abs(x)
            ch=(.48*G(t-23,z-38,12,9)+.42*G(t,z-37,9,6)+.26*G(t,z-22,14,4))*smooth(2*cos(a))
            shade=(.71*G(t-16,z-56,12,6)+.26*G(t-18,z-26,5,4)+.5*G(t,z-33,8,2))*smooth(2*cos(a))
            col=V(color('da9364')).lerp(V(color('d96a4b')),ch).lerp(V(color('aa5938')),shade)
            colors.extend((*col,1))
        rows.append(row)
    grid(rows,faceMat,True,True)
    ramp(end(),colors)
    def line(m,pts,off=.17,n=7,sub=3):
        tube(m,[(x,facey(x,z)-off,z,r) for x,z,r in curve(pts,sub)],1,n,1,Y,.69)
    begin('Nose | alae and cupid bow')
    for s in [-1,1]:
        line(umber,[(2.55*s,34,.16),(4.55*s,33.95,.82),(6*s,34.5,.75),(7*s,35,.1)],.37)
        line(fold,[(7*s,33.7,.07),(9*s,35.2,.32),(9*s,37.5,.08)],.2)
        line(lid,[(10*s,35,.06),(14*s,32,.32),(18*s,27.5+s,.39),(19.2*s,24+s,.11)],.18)
    end()
    begin('Lips | closed rising corners')
    def mouth(t,u):
        x=t*19
        z=22.25+4.5*t*t+1.12*t+.42*exp(-((t+.1)*6)**2)
        amp=max(.03,1-t*t)
        dz=u*amp*(2.1+.65*gauss((abs(x)-3)/2.6) if u>=0 else 3.15)
        z+=dz
        amount=amp*(1.51*(1-u*u)+(.94 if u<0 else .6)*sin(pi*abs(u)))
        return (x,facey(x,z)-amount-.075,z)
    for m,sign in [(rose,1),(lip,-1)]:
        grid([[mouth(t*2-1,u*sign) for t in steps(54)] for u in steps(8)],m,False,False,sign<0)
    tube(umber,[(*(V(mouth(t*2-1,0))+V((0,-.15,0))),.25+.34*sin(pi*t)**.5) for t in steps(56)],1,8,1)
    for s in [-1,1]:
        line(fold,[(18*s,26+s,.35),(19*s,27+s,.61),(20.5*s,29.5+s,.14)],.17)
    end()
    for s in [-1,1]:
        begin('Eyes | '+('right' if s<0 else 'left'))
        def eyept(t,u):
            x=s*(16.3+9.55*t)
            z=52.4+.72*t+.14*s+(.22 if s<0 else 0)+u*(1.003-t*t)**.71*(3.39+.32*s if u>0 else 2.03)
            y=facey(x,z)-.34-(1-t*t)*(1.3+1.48*(1-u*u))
            return V((x,y,z))
        def eyey(x,z):
            t=x*s/9.55-16.3/9.55
            dz=z-52.4-.72*t-.14*s-(.22 if s<0 else 0)
            u=dz/((1.003-t*t)**.71*(3.39+.32*s if dz>0 else 2.03))
            return facey(x,z)-.34-(1-t*t)*(1.3+1.48*(1-u*u))
        grid([[eyept(t*2-1,u*2-1) for t in steps(36)] for u in steps(18)],ivory,False,False,s<0)
        # Clip nested iris discs to the actual eyelid opening.
        for radius,m,off in [(3.82,dark,.102),(3.24,iris,.175),(2.31,pupil,.286)]:
            ar=[]
            for q in steps(13):
                row=[]
                for v in steps(28):
                    t=v*2-1
                    x=s*15.76+t*radius+.25
                    mid=53.49
                    top=radius*sqrt(max(.0001,1-t*t))
                    btm=eyept((s*x-16.3)/9.55,-1).z
                    hi=eyept((s*x-16.3)/9.55,1).z
                    z=max(mid-top,btm)*(1-q)+min(mid+top,hi)*q
                    row.append((x,eyey(x,z)-off,z))
                ar.append(row)
            grid(ar,m,False)
        for dx,dz,r in [(-1.04,.52,.71),(1.1,-.97,.24)]:
            x=s*15.76+dx;z=53.7+dz
            sphere(shine,(x,eyey(x,z)-.38,z),r,None,12,7)
        for u,m,r in [(1,lid,1.25),(-1,skin,.99),(1,ink,.49)]:
            path=[]
            for t in steps(32):
                p=eyept(t*2-1,u)
                p.z+=u*(.95 if m==lid else .61 if m==skin else -.05)*sin(pi*t)
                p.y-=.29 if m==ink else -.13
                path.append((*p,.14+r*sin(pi*t)**.6))
            tube(m,path,1,9,1)
        line(fold,[(s*7,56,.07),(s*12,58.4,.31),(s*18,58.7,.32),(s*24,56.4,.1)])
        line(lid,[(s*10,49,.05),(s*16,47.6,.31),(s*23,48.6,.34),(s*27,51,.09)])
        line(fold,[(s*25,53,.16),(s*28,53.8,.3),(s*31,54.7,.06)])
        pts=[(6*s,61.3+s,1.15),(10*s,62.8+s,2.25),(18*s,63.9+s,2.06),(24*s,63.5+s,1.5),(30*s,60.5+s,.16)]
        line(brow,pts,.54,11,5)
        for i in range(3):
            line(hair,[(x,z+i*.41,r*.17) for x,z,r in pts],1.68+i*.025)
        end()
        begin('Ears | '+str(s))
        sphere(skin,(s*38,-.5,40.2),(8.7,6.6,14.6),rot('Y',s*.23),28,16)
        sphere(flush,(s*40,-6,41.4),(5.8,1.3,10.15),rot('Y',s*.23))
        sphere(fold,(s*39,-7,40.9),(3.3,.9,5.8))
        tube(skin,[(s*x,y,z,r) for x,y,z,r in [(35,-5,46,.85),(38,-6.9,51,1.6),(44,-6.1,52,1.97),(46,-4.5,47,1.9),(44,-5,39,1.65),(40,-6,32,1.53),(38,-6,31,.76)]],1,10,4)
        tube(skin,[(s*36,-7,36,1.1),(s*41,-8.1,43,1.18),(s*41,-7.2,47,.45)],1,9,4)
        sphere(skin,(s*36,-7,39),(2.35,1.9,3.65))
        end()

    # Hair. The low temple and swept rolls use separate flow lines.
    group('02   /   Copper waves')
    capshape=[(12,18,6,33),(32,35,4,44),(52,40.2,4,48),(68,41.4,3,49),(84,42.7,1,50),(96,41,1,48),(109,36,1,40),(119,26,0,31),(125,10,0,14),(126,2,0,2)]
    def edge(a):
        return pick([(0,87),(.45,89),(.78,90),(.98,82),(1.1,65),(1.24,53),(1.55,51),(1.77,47),(2.14,27),(2.68,19),(pi,17)],abs(a))[1]+1.6*sin(a*5+.1)
    def crown(a,z,offset=0):
        _,w,y,d=pick(capshape,z)
        return V(((w+offset)*sin(a),y-(d+offset)*cos(a),z))
    begin('Coiffure | brushed undercut')
    grid([[crown(a,edge(a)+(126-edge(a))*t) for a in [i-pi for i in circle(80)]] for t in steps(23)],hair,True,True)
    # Fill the hairline with a flange turning inwards.
    grid([[crown(a,edge(a)+t*1.9,-t*7.5) for a in [i-pi for i in circle(80)]] for t in steps(4)],root,True,False,True)
    end()
    def lock(m,pts,axis=(0,-1,0),flat=.72,thick=True):
        pts=curve(pts,4 if thick else 2)
        rows=[];n=V(axis).normalized()
        phase=R(0,pi)
        strand=[]; filaments=[[] for _ in range(7)]
        for i,(x,y,z,r) in enumerate(pts):
            tangent=section_axis(pts,i)
            if abs(tangent.dot(n))>.995:n=X if abs(tangent.x)<.8 else Y
            n=(n-tangent*n.dot(tangent)).normalized()
            h=tangent.cross(n)
            t=i/(len(pts)-1)
            def knot(a):
                bias=1+.093*cos(6*a+phase+1.6*t)+.043*cos(10*a-1.9*t)
                return V((x,y,z))+(n*flat*cos(a)+h*sin(a))*max(.15,r)*bias
            rows.append([knot(a) for a in circle(30 if thick else 12)])
            if thick:
                for j,arc in enumerate(filaments):
                    angle=(j-3)*.46+.156*sin(pi*t+phase)-.13*t
                    pos=knot(angle)
                    arc.append((*pos,.07+sin(pi*t)**.43*(.27 if j%2 else .395)))
            if thick:
                strand.append((*knot(.31+.19*sin(t*pi+phase)),.11+sin(pi*t)*.44))
        grid(rows,m,True,True)
        if thick:
            for j,arc in enumerate(filaments):
                tube([root,honey,hair,russet,root,honey,hair][j],arc,1,6,1)
    begin('Wave | brushed temples')
    for s in (-1,1):
        for i in range(12):
            z0=55+i*4.1
            path=[]
            for t in steps(5):
                a=s*(1.24-.036*i+t*(1.12+.026*i))
                z=max(edge(a)+1,z0+6*sin(t*pi)-t*(22+i*.27))
                path.append((*crown(a,z,-.7),.45+(4.8+.08*i)*sin(pi*t)**.52))
            lock([hair,russet,hair,root,hair][i%5],path,(s,-.22,.22),.64,i%4==1)
        tube(hair,[(s*36.7,-17.3,49.2,1.35),(s*37,-19,56,4.2),(s*36.5,-21,70,5),(s*32,-27,83,5)],1,13,3)
    end()
    begin('Wave | nape and crown')
    for i in range(-8,9):
        A=pi+i*.137
        path=[]
        for t in steps(7):
            a=A+.135*sin(2.1*pi*t+i*.34)
            z=116-(116-edge(math.acos(cos(a))))*t
            path.append((*crown(a,z,-.62),.32+6.8*sin(t*pi)**.55))
        lock([root,hair,russet,hair][i%4],path,(-sin(i*.137),1,.2),.56,False)
    for i in range(-5,6):
        x=i*6.8
        lock(hair if i%2==0 else russet,[(x-5,-24,104-abs(i),4),(x-4,0,124-abs(i)**1.65,8),(x+3,24,116-abs(i)**1.72,8.6),(x+1,37-abs(i)*1.9,92,6.1),(x,42-abs(i)*2,71,1)],(0,0,1),.74,False)
    end()
    begin('Wave | sculpted pompadour')
    rolls=[
    [(-28,-26,73,1),(-36,-31,88,8),(-37,-26,104,10),(-29,-20,113,12),(-14,-13,115,3)],
    [(-23,-40,83,1),(-35,-40,93,9),(-31,-42,107,12),(-18,-37,116,11),(-12,-24,114,4)],
    [(3,-41,88,2),(-14,-48,91,10),(-24,-49,103,12),(-20,-45,114,12),(-8,-35,118,11),(4,-26,109,3)],
    [(6,-44,87,2),(-6,-53,92,9),(-11,-55,104,11),(-2,-51,116,11),(8,-43,116,8),(12,-40,110,2)],
    [(11,-41,89,3),(4,-52,95,8),(5,-57,107,10),(14,-52,122,12),(15,-30,126,12),(4,-13,118,7)],
    [(17,-41,87,2),(19,-49,98,10),(25,-43,114,11),(23,-25,121,12),(12,-6,118,6)],
    [(25,-35,84,2),(32,-37,96,7),(34,-27,104,8),(29,-10,113,9),(16,2,115,4)],
    [(-34,-29,89,1),(-39,-19,106,6),(-29,-8,120,7),(-15,15,114,2)],
    [(-4,-47,96,2),(-7,-56,106,4),(-1,-53,111,4.9),(3,-50,109,2),(5,-48,105,.5)]]
    for i,pts in enumerate(rolls):
        lock([hair,russet,hair,russet,hair,russet,hair,hair,root][i],pts,(0,-1,.25),.9)
    end()
    xf=I
    # Broad shoulders recede to a single back seam. Form the striped shell first.
    group('03   /   Breton and blazer')
    begin('Neck | throat')
    lathe(skin,[(621,-10,2,40,33),(644,-11,1,31,29),(660,-14,1,24,23),(676,-16,0,23,23),(691,-19,-2,24.5,25),(705,-20,-1,20,22)],48,4)
    end()
    def upright(x,z):return (x+12-.113*(z-477),z+.128*x)
    def suit(t,z,q=0):
        w,d=pick(shape,z)[1:]
        x=w*spow(sin(t),.83)
        y=-d*spow(cos(t),.84)
        x1,z1=upright(x,z)
        return V((x1,y+q,z1))
    shape=[(448,62,45),(480,64,46),(518,65,45),(570,73,48),(600,78,52),(620,73,43),(637,57,36),(649,34,28),(658,21,21)]
    def chest(x,z):
        _,w,d=pick(shape,z)
        a=math.asin(spow(max(-.999,min(.999,x/w)),1/.83))
        p=suit(a,z)
        p.x,p.z=upright(x,z)
        return p
    def button_at(m,pos,r,face=0):
        x,y,z=pos
        sphere(m,pos,(r,1.22,r),None,18,8)
        for s in (-1,1):
            sphere(umber,(x+r*s*.29,y-1.15,z),(.33,.16,.31),None,8,5)
    begin('Polo | woven stripes')
    zs=sorted(set([470,478,480,510,538,575,600,620,630,639,644,650,658]+[482+i*4.5 for i in range(39)]))
    for z,z2 in zip(zs,zs[1:]):
        m=stripe if int(((z+z2)*.5-482)/4.5)%2 else cotton
        if z>631:m=cotton
        def knit(a,z):
            p=suit(a,z)
            p.z-=22*smooth((z-623)/34)*max(0,cos(a))**5
            return p
        grid([[knit(a,q) for a in circle(52)] for q in (z,z2)],m)
    end()
    begin('Polo | placket and point collar')
    for x in [-5,6]:
        tube(seam,[(*chest(x,z),.4) for z in range(568,635,4)],1,6,1)
    for z in (582,601,620,633):
        button_at(pearl,chest(.4,z)+V((0,-.64,0)),2.38)
    def cloth(m,rows,depth=1.7):
        # Closed tailored panel with rounded edges.
        grid(rows,m,False)
        back=[[V(v)+V((0,depth,0)) for v in row] for row in rows]
        grid(back,m,False,False,True)
        loop=rows[0]+[r[-1] for r in rows[1:]]+rows[-1][-2::-1]+[r[0] for r in rows[-2:0:-1]]
        grid([loop,[V(v)+V((0,depth,0)) for v in loop]],m,True,False,True)
    for s in (-1,1):
        rows=[]
        for x1,z1,x2,z2 in curve([(1.2,633,22,617),(5,639,29,635),(16,651,29,646),(22,660,27,657)],5):
            row=[]
            for t in steps(9):
                x=(x1*(1-t)+x2*t)*s
                z=z1*(1-t)+z2*t
                row.append(V((*upright(x,z)[:1],-46+19*smooth((z-623)/38)-3.5*sin(pi*t),upright(x,z)[1])))
            rows.append(row if s==1 else row[::-1])
        cloth(cotton,rows,4.7)
    end()
    # Outer shell with a front aperture contour; rear vent and subtle tailoring pulls.
    jprofile=[(344,108,75,73),(348,110,76,66),(360,109,77,57),(394,105,75,44),(441,99,69,31),(475,86,59,25),(507,77,53,23),(552,82,56,24),(596,95,60,26),(613,104,57,27),(624,105,53,28),(630,97,50,29),(642,68,43,29),(652,42,38,26),(658,30,31,23)]
    def jacket(z,t,dd=0):
        _,w,d,a=pick(jprofile,z)
        edge=math.asin(spow(a/w,1/.8))
        phi=edge+t*(tau-edge*2)
        wrinkle=1.3*sin(z*.047+3*phi)+1.66*sin(12*phi+z*.017)
        wrinkle+=4.7*G(z-447-14*sin(4*phi),cos(phi)-.65,8,.26)-3.3*G(z-456-14*sin(4*phi),cos(phi)-.65,6,.25)
        x=(w+wrinkle+dd)*spow(sin(phi),.8)
        y=-(d+wrinkle+dd)*spow(cos(phi),.81)
        x1,z1=upright(x,z)
        return V((x1-16*smooth((491-z)/123),y,z1))
    begin('Blazer | canvas and vents')
    jz=[z for z in range(344,658,4)]+[658]
    grid([[jacket(z,t) for t in steps(76)] for z in jz],navy,False)
    grid([[jacket(z,t,-3.1) for t in steps(76)] for z in jz],shadow,False,False,True)
    for z in [344,658]:
        grid([[jacket(z,t,d) for t in steps(76)] for d in [-3.1,0]],navy,False,False,z==658)
    for side in [0,1]:
        grid([[jacket(z,side,d) for d in [-3.1,0]] for z in jz],navy,False,False,side==1)
        tube(thread,[(*jacket(z,side,.05),.58) for z in jz],1,6,1)
    tube(shadow,[(*jacket(z,.5,.14),.57) for z in jz],1,6,1)
    end()
    def outer(s,z,u,dd=0):
        return jacket(z,u if s>0 else 1-u,dd)
    begin('Blazer | notch, roll and fell')
    for s in [-1,1]:
        for linepts in [[(485,.001,486,.004),(524,-.003,526,.029),(568,-.005,579,.060),(602,-.007,598,.073),(624,-.005,608,.039)],[(618,-.005,609,.04),(628,-.006,614,.063),(643,-.005,640,.043),(657,-.01,656,.035)]]:
            rows=[]
            for a,u,c,v in curve(linepts,6):
                row=[outer(s,a+(c-a)*t,u+(v-u)*t,2.0+sin(pi*t)*3.3) for t in steps(10)]
                rows.append(row if s>0 else row[::-1])
            cloth(silk,rows,3.2)
            tube(thread,[(*r[-1 if s>0 else 0],.6) for r in rows],1,7,1)
        for q in [.12,.39]:
            tube(shadow,[(*outer(s,z,q,.05),.45) for z in range(347,623,5)],1,6,1)
        rows=[[outer(s,z,t+u,2.8+sin(t*72)*.75) for t in [i*.007 for i in range(13)]] for z,u in [(414,.071),(416,.068),(434,.064),(437,.065)]]
        cloth(silk,[r if s>0 else r[::-1] for r in rows],3.8)
        tube(shadow,[(*pt,.96) for pt in rows[-1]],1,7,1)
    for z in [424,464]:
        p=outer(-1,z,.019,1)
        button_at(button,p,4.9)
        tube(gold,[(p.x+3.25*sin(t),p.y-1,p.z+3.25*cos(t)) for t in circle(18)+[tau]],.42,6,1)
    tube(thread,[(*outer(1,566+29*t,.057+t*.075,1.8),1.06) for t in steps(13)],1,8,1)
    end()

    # Elbows and sleeve heads use moving cross sections. Keep a dark inset at each opening.
    def sleeve(data,side):
        pts=curve(data,6)
        rows=[]
        tangent0=Y
        for i,(x,y,z,rad) in enumerate(pts):
            d=section_axis(pts,i)
            tangent0=(tangent0-d*d.dot(tangent0)).normalized()
            tangent1=d.cross(tangent0)
            row=[]
            t=i/(len(pts)-1)
            for a in circle(36):
                r=rad+(.78*sin(5*a+t*12)+.51*sin(8*a-t*5))*sin(t*pi)**.41
                r+=gauss((t-.60)/.17)*(.84+cos(a+1.3))*2.1*sin(71*t+3.45*sin(a))
                axial=(.95+cos(a+1.1))*gauss((t-.61)/.17)*1.75*sin(74*t+2.5*cos(a))
                row.append(V((x,y,z))+r*(tangent0*cos(a)*1.04+tangent1*sin(a))+axial*d)
            rows.append(row)
        grid(rows,navy,True,False)
        c=V(data[-1][:3])
        def rim(offset,sz,angle=0):
            return c+offset*d+(tangent0*cos(angle)+tangent1*sin(angle))*sz
        r=data[-1][-1]
        grid([rows[-1]]+[[rim(z,w,a) for a in circle(36)] for z,w in [(1,r-1),(1.6,r-2.1),(-.2,r-3),(-9,r-3.7)]],shadow,True,False)
        tube(thread,[(*rim(.32,r-.17,a),.48) for a in circle(36)+[tau]],1,7,1)
        grid([[rim(z,r-3.72,a) for a in circle(32)] for z in [-5,2.4]],cotton,True,True)
        return c,d
    def smooth_hand(o):
        # The skin is fused; keep fingertip creases as separate detail geometry.
        b.context.view_layer.objects.active=o
        o.select_set(True)
        o.data.remesh_voxel_size=1.08*U
        o.data.remesh_voxel_adaptivity=0
        b.ops.object.voxel_remesh()
        import bmesh
        bm=bmesh.new()
        bm.from_mesh(o.data)
        left=set(bm.verts);components=[]
        while left:
            connected=[left.pop()]
            for v in connected:
                for e in v.link_edges:
                    n=e.other_vert(v)
                    if n in left:left.remove(n);connected.append(n)
            components.append(connected)
        if len(components)>1:
            components.sort(key=len,reverse=True)
            bmesh.ops.delete(bm,geom=[v for island in components[1:] for v in island],context='VERTS')
            bm.to_mesh(o.data)
        bm.free()
        mod=o.modifiers.new('Palm polish','SMOOTH')
        mod.factor=.81;mod.iterations=8
        b.ops.object.modifier_apply(modifier=mod.name)
        o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
        o.select_set(False)
    group('04   /   Sleeves and gestures')
    arms=[
    [(-68,4,605,14),(-85,2,599,28.2),(-95,-1,580,30),(-93,-1,545,24),(-98,2,508,23),(-104,-3,491,24.5),(-104,-16,483,25),(-98,-40,479,24),(-90,-63,473,22.3),(-80,-83,470,21.4),(-77,-88,470,21.8)],
    [(60,6,625,18),(76,4,618,30),(84,4,595,28),(87,-2,566,25),(94,-4,541,24),(99,-14,525,24.5),(100,-33,520,24),(96,-54,521,24.3),(85,-72,527,23.2),(76,-87,536,22),(73,-91,538,22.3)]]
    for i,side in enumerate(['Right','Left']):
        begin('Sleeve | '+side)
        c,d=sleeve(arms[i],i)
        end()
        begin('Buttons | '+side)
        for j in range(3):
            # Re-seat the hardware on the camera side of the turned-back wrist.
            q=c-d*(4+8.4*j)
            u=V((.83 if i else -.82,-.63,-.58))
            u=(u-d*u.dot(d)).normalized()
            p=q+u*(21.8+.22*j)
            sphere(button,p,(3.72,2.7,3.72),None,15,9)
            tube(gold,[(p.x+2.8*sin(t),p.y-2,p.z+2.8*cos(t)) for t in circle(16)+[tau]],.43,6,1)
        end()
        begin('Hand | '+side)
        cx,cy,cz=[(-53,-109,469),(63,-111,563)][i]
        S=1 if i==0 else -1
        def hp(x,y,z):return V((cx+S*x,cy+y,cz+z))
        wrist=c+d*9
        tube(skin,[(*(c-d*5),12.5),(*wrist,13.7),(*hp(-8,4,-3 if i==0 else -11),14.4),(*hp(0,1,0),13)],1,21,4)
        sphere(skin,hp(0,0,0),(17,13,18.3 if i else 17.4),rot('Y',.08),24,16)
        if i:sphere(skin,hp(-6,2,-10),(13.3,12.6,13.4))
        tip_poses=[]
        for j in range(4):
            z0=[13.65,4.85,-4.2,-12.7][j]
            k=[.95,1,.92,.76][j]
            r=[5,5.12,4.91,4.45][j]
            down=(9 if not i else -4)*k
            run=(30 if not i else 22)*k
            p=[(-5,-6,z0*.82,r*1.34),(3,-10.6,z0,r*1.08),(run*.46,-13,z0-down*.22,r),(run*.86,-11.9,z0-down*.72,r*.94),(run,-8.8,z0-down*.93,r*.91),(run-.3,-3,z0-down,r*.84),(run-4,2.8,z0-down+.5,r*.76)]
            tube(skin,[(*hp(x,y,z),w) for x,y,z,w in p],1,13,4)
            sphere(skin,hp(*p[-1][:3]),r*.77)
            tip_poses.append((z0,r,run,down))
        if i:
            thumb=[(6,5,-2,9),(12,-1,9,7.9),(15,-6,18,6.25),(14,-9,25,5.35),(10,-10,28,4.44)]
        else:
            thumb=[(-7,1,6,9),(2,-1,15,7),(13,-4,18,6),(24,-7,16.3,5.15),(31,-9,14.25,4.55)]
        tube(skin,[(*hp(x,y,z),w) for x,y,z,w in thumb],1,15,4)
        thumbtip=hp(*thumb[-1][:3])
        sphere(skin,thumbtip,4.6)
        hand=end()
        smooth_hand(hand)
        begin('Knuckle lines | '+side)
        for z0,r,run,down in tip_poses:
            tube(lid,[(*hp(run*.53+q*.83,-13-r*.945+.48*q*q,z0-down*.31+q*r*.48),.12 if q else .245) for q in [-1,0,1]],1,6,2)
        from mathutils.bvhtree import BVHTree
        surface=BVHTree.FromPolygons([v.co/U for v in hand.data.vertices],[tuple(f.vertices) for f in hand.data.polygons])
        def palmcast(px,z):
            return surface.ray_cast(hp(px,-55,z),Y)[0]
        for j in range(3):
            z0,r,run,drop=tip_poses[j]
            path=[]
            for t in steps(16):
                along=.014+t*.935
                pos=palmcast(run*along,z0-4.48-drop*smooth(along*.94))
                if pos is not None:
                    path.append((pos.x,pos.y+.04,pos.z,.083+.38*sin(t*pi)**.56))
            if len(path)>3:tube(fold,path,1,7,1)
        npos=palmcast(10 if i else 30,28 if i else 14.3)
        if npos is not None:sphere(nail,npos+V((0,-.01,0)),(2.88,.51,3.24),rot('Y',-.7 if i else 1.36),18,9)
        end()
    # Pleated high rise and leather belt.
    group('05   /   Double pleats')
    begin('Trouser | waistband and seat')
    lathe(wool,[(362,4,2,11,13),(378,8,0,42,33),(406,11,1,70,47),(438,12,0,74,51),(461,12,0,68,47),(480,11,0,63,43)],56,4)
    end()
    begin('Belt | burnished brass')
    lathe(shoe,[(468,11,0,67,49),(469,11,0,68,50),(477,11,0,68.4,50.2),(483,11,0,67,49),(485,11,0,65,48)],60,2)
    for z in (470,483):oval(strap,(11,0,z),67.8,50,.55)
    tube(gold,[(0,-51,469),(0,-51.5,482),(2,-52,484),(20,-52,484),(22,-51,482),(22,-51,470),(20,-51,468),(2,-52,468),(0,-51,469)],1.68,10,1)
    tube(gold,[(22,-51,476),(19,-54,476),(11,-52,476)],.86)
    for dx in (-27,27):
        tube(strap,[(11+dx,-45,468),(11+dx,-47,476),(11+dx,-45,484)],2.4)
    end()
    trousers=[
    [(65,-100,0,20,22),(80,-98,1,22.9,25),(99,-98,3,25.7,27.8),(142,-88,5,29,31.5),(198,-75,1,33,34),(233,-67,-4,32,34.5),(262,-57,-5,30.7,33.6),(306,-50,-3,36.8,38),(355,-45,0,40.7,43),(394,-37,1,44.9,47),(431,-31,0,44,49),(455,-28,1,41,44),(468,-28,1,37,39)],
    [(65,-2,3,20,22),(77,0,1,24,26),(105,2,3,25,29),(149,8,6,30,31.7),(192,16,3,33,34.8),(224,23,-6,33.5,35),(260,29,-8,32.4,35.6),(299,34,-7,36,38),(348,41,-3,39.8,42),(389,46,0,42.3,46),(428,49,2,43.2,48),(454,50,2,40,44),(468,50,1,37,38)]]
    def slacks(n,z,a,dd=0):
        _,x,y,w,d=pick(trousers[n],z);s=1 if n else -1
        k=cos(a)
        pleat=1.32*cos(7*a+.009*z)+.68*cos(10*a-.007*z)
        pleat+=3*G(sin(a),k-1,.105,.2)
        pleat-=3.2*G(sin(a)-.35*s,z-421,.089,54)*max(k,0)
        ripple=z+13*sin(a)*s+5*cos(2*a)
        for h,amp,wd in [(102,2.75,16),(236,3.1,29),(377,1.5,19)]:
            pleat+=amp*gauss((z-h)/wd)*sin(.184*(ripple-h))
        pleat*=smooth((z-63)/30)
        return V((x+(w+pleat+dd)*sin(a),y-(d+pleat+dd)*cos(a),z-.104*w*sin(a)))
    for n,name in enumerate(['Right','Left']):
        begin('Pleats | '+name)
        grid([[slacks(n,z,a) for a in circle(44)] for z in list(range(66,468,4))+[468]],wool,True,True)
        tube(seam,[(*slacks(n,z,(1 if n else -1)*1.52,.1),.47) for z in range(74,429,5)],1,6,1)
        grid([[slacks(n,z,a,d) for a in circle(44)] for z,d in [(65,.2),(65,3.5),(67,4.4),(79,3.4),(83,3),(84,-.6)]],wool,True,True)
        end()
        begin('Socks | '+name)
        x=-101 if not n else -3
        lathe(sock,[(22,x,1,16,16),(37,x,2,17,18),(60,x,3,18,19),(78,x+3,4,19.8,20)],32,3)
        end()
    begin('Trouser | fly')
    tube(seam,[(12,-47,467),(12,-51,440),(11,-48,410),(10,-46,391),(13,-45,387),(22,-44,397)],.64,7,4)
    end()
    group('06   /   Penny loafers')
    for n,name in enumerate(['Right','Left']):
        xf=pose(((-102 if not n else -4),2,0),('Z',(-.118 if n==0 else .824)))
        begin('Loafer | '+name)
        def last(z,x,y,w,d,a,i):
            c=cos(a);u=sin(a)
            return (w*spow(u,.81)*(1+.114*c),y-d*spow(c,.8),z+max(0,c)**4*2.25*min(1,d/47))
        lathe(sole,[(0,0,5,19,19),(1,0,5,20.8,19.7),(8,0,5,20.8,19.7),(10,0,5,20,19)],34,1)
        lathe(sole,[(0,0,-49,22.3,23),(2,0,-48,24,32),(5,0,-48,24,33),(7,0,-47,23,34)],40,1)
        lathe(sole,[(5,0,-28,24,52),(6,0,-28,24.8,53.7),(9,0,-28,24.8,54),(10,0,-28,24.2,53.6)],48,1,last)
        lathe(welt,[(9,0,-28,24.5,53.4),(10,0,-28,24.8,54),(11.6,0,-28,24.3,53.6)],48,1,last)
        start=len(verts);fstart=len(faces)
        lathe(shoe,[(10,0,-28,23.8,53),(18,0,-28,23.6,52),(24,0,-26,22.5,50),(28,0,-20,21.9,44),(34,0,-10,21.1,34),(40,0,-4,19.9,27),(43,0,-2,18,22)],48,3,last)
        # Saddle and moccasin piping wrap the instep.
        local=xf.inverted()
        upper=BVHTree.FromPolygons([local@(V(v)/U) for v in verts[start:]],[tuple(q-start for q in f) for f in faces[fstart:]])
        def wrap(a,t,extra):
            ray=V((sin(a),0,cos(a)))
            pos=upper.ray_cast(V((0,-52+18*t+2*cos(a),18)),ray)[0]
            return pos+ray*extra
        grid([[wrap(pi*(v-.5),t,1.35) for v in steps(30)] for t in steps(8)],strap,False)
        for t in [.04,.96]:
            tube(welt,[wrap(pi*(v-.5),t,1.53) for v in steps(32)],.64,7,1)
        tube(sole,[wrap(.72*(v-.5),.5,1.38) for v in steps(12)],1.31,8,1)
        path=[]
        for v in steps(42):
            a=(v-.5)*pi
            pos=upper.ray_cast(V((20.46*sin(a),-38-38*cos(a),50)),-Z)[0]
            if pos is not None:path.append(pos)
        tube(strap,path,1.1,8,1)
        oval(strap,(0,-2,42),19.7,24.2,1.52)
        end()
    xf=I
    # One self-contained prop, all grille details are meshes.
    group('07   /   Silver ribbon microphone')
    xf=pose((-244,-32,0))
    begin('Mic | weight')
    profile(rubber,[(0,51),(1,53),(3,53)],64,1)
    profile(chrome,[(2,53),(3,55),(6,55),(10,54.8),(11,52),(13,50),(15,50),(17,49),(18,44),(20,40),(21.5,40),(22,33),(24,24),(25,12),(28,10)],64,1)
    for z,r in [(3,54.5),(11,52.4),(17,48),(21.5,38)]:ring(polish,z,r,.71)
    profile(polish,[(24,11),(25,11),(26,8.5),(37,8.5),(38,7),(39,6)],48,1)
    ring(gauze,37,8.4,.75)
    end()
    begin('Mic | telescoping tube')
    profile(chrome,[(28,5),(555,5),(556,5.6),(564,5.6),(565,4.7),(586,4.7)],32,1)
    for z,r in [(39,5),(553,5),(562,5.4)]:ring(polish,z,r,.76,32)
    profile(chrome,[(563,9),(564,10),(569,10),(589,8.2),(591,7.1),(596,6.5),(600,8),(606,8)],36,2)
    for z,r in [(563,10),(565,9.9),(588,8.6),(595,7.4)]:ring(polish,z,r,.72,32)
    sphere(rubber,(0,-9.3,573),(1.78,.8,3.7))
    sphere(polish,(0,-9.8,574),(1.32,.85,1.82))
    sphere(chrome,(0,0,603),(9.2,9.2,9.2))
    for s in [-1,1]:
        sphere(gauze,(s*8,0,603),(2,6.5,6.5),None,16,10)
        sphere(polish,(s*9.7,0,603),(1.87,5,5),None,16,10)
    end()
    xf=xf@pose((0,0,603),('Z',.37),('Y',.084),('X',.075))
    begin('Mic | mount')
    profile(polish,[(0,5),(5,6),(8,6),(10,9),(16,9)],32,1)
    end()
    grille=[(9,4),(10,10),(12,14),(16,17.8),(21,19.1),(27,19.5),(53,19.5),(61,19),(66,17),(70,14),(72,9),(73,3)]
    def grillepoint(z,a,dd=0):
        r=pick(grille,z)[1]+dd
        return V((r*spow(sin(a),.7),-r*.81*spow(cos(a),.7),z))
    def grilleband(m,zs,dd,n=44):
        grid([[grillepoint(z,a,dd) for a in circle(n)] for z in zs],m,True,True)
    begin('Mic | black capsule')
    grilleband(rubber,[9+i*2 for i in range(33)],-.95)
    end()
    begin('Mic | fine woven screen')
    for i in range(38):
        a=(i/37-.5)*2.54
        tube(gauze,[(*grillepoint(z,a,-.31),.185) for z in [16,20,24,32,42,52,58,63,66]],1,5,1)
    for i in range(31):
        z=17+i*1.57
        tube(gauze,[(*grillepoint(z,a,-.13),.146) for a in [(t-.5)*2.69 for t in steps(22)]],1,5,1)
    end()
    begin('Mic | grille louvres')
    for i in range(8):
        z=22.4+i*5.35
        grid([[grillepoint(z+v,a,d) for a in circle(42)] for v,d in [(-1.38,-.58),(-1.34,.65),(-.78,1.25),(.78,1.25),(1.34,.65),(1.38,-.58)]],polish)
    for a in [0,pi,-1.44,1.44]:
        tube(chrome,[(*grillepoint(z,a,.34),2.24) for z in range(15,69,2)],1,10,1)
    for z in [18.5,63]:grilleband(chrome,[z-1.48,z-1,z+1,z+1.48],1.03)
    for sign in [1,-1]:
        for i in range(12):
            a=i*tau/12
            pp=[(z if sign==1 else 82-z) for z in (62,65,68,70,72,73)]
            tube(polish,[(*grillepoint(z,a,1),2.16-.19*j) for j,z in enumerate(pp)],1,9,2)
        grilleband(chrome,[71.9,73.1] if sign==1 else [9.1,10.2],1)
    end()
    xf=I
    # All work stays in this folder. The GLB contains geometry and portable PBR only.
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.use_denoising=True
    sc.cycles.denoiser='OPENIMAGEDENOISE'
    if hasattr(sc.cycles,'denoising_quality'):sc.cycles.denoising_quality='BALANCED'
    if hasattr(sc.cycles,'denoising_use_gpu'):sc.cycles.denoising_use_gpu=False
    sc.cycles.max_bounces=3
    sc.cycles.diffuse_bounces=2
    sc.cycles.glossy_bounces=2
    sc.cycles.sample_clamp_indirect=3.5
    sc.render.threads_mode='FIXED';sc.render.threads=1
    sc.render.resolution_percentage=100
    sc.render.use_stamp=False
    for prop in sc.render.bl_rna.properties:
        if prop.identifier.startswith('use_stamp_') and prop.type=='BOOLEAN' and not prop.is_readonly:setattr(sc.render,prop.identifier,False)
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.film_transparent=False
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.world=b.data.worlds.new('Rose bounce')
    sc.world.use_nodes=True
    nw=sc.world.node_tree.nodes['Background'].inputs
    nw[0].default_value=(.81,.75,.84,1);nw[1].default_value=.19
    b.context.view_layer.update()
    if MODE in ('final','geometry'):
        print('Mesh count',len(sc.objects),'triangles',sum(len(o.data.loop_triangles) for o in sc.objects),flush=True)
        b.ops.export_scene.gltf(filepath=str(D/'Astley.glb'),export_format='GLB',export_yup=True,export_texcoords=False,export_vertex_color='MATERIAL',export_cameras=False,export_lights=False,export_animations=False)
    # Physical yarn bump and a bias weave. No image textures.
    for m,g in fabrics:
        nodes=m.node_tree.nodes;link=m.node_tree.links.new
        shader=nodes.get('Principled BSDF').inputs
        tc=nodes.new('ShaderNodeTexCoord').outputs['Object']
        fuzz=nodes.new('ShaderNodeTexNoise')
        fuzz.inputs['Scale'].default_value=218
        fuzz.inputs['Detail'].default_value=2.4
        link(tc,fuzz.inputs['Vector'])
        mix=nodes.new('ShaderNodeMixRGB')
        link(fuzz.outputs['Fac'],mix.inputs[0])
        for k,fac in [(1,1-g),(2,1+g)]:mix.inputs[k].default_value=(*[v*fac for v in m.diffuse_color[:3]],1)
        link(mix.outputs[0],shader['Base Color'])
        bump=nodes.new('ShaderNodeBump')
        bump.inputs['Distance'].default_value=.00046
        bump.inputs['Strength'].default_value=.36*g
        if m in (navy,silk,wool):
            wave=nodes.new('ShaderNodeTexWave')
            wave.bands_direction='DIAGONAL'
            wave.inputs['Scale'].default_value=187
            wave.inputs['Distortion'].default_value=2
            link(tc,wave.inputs['Vector']);link(wave.outputs['Fac'],bump.inputs['Height'])
            shader['Sheen Weight'].default_value=.085
        else:link(fuzz.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs[0],shader['Normal'])
    studio=b.data.collections.new('90   /   Daylight studio')
    sc.collection.children.link(studio)
    def add(label,data,loc):
        o=b.data.objects.new(label,data);studio.objects.link(o);o.location=loc;return o
    def lamp(name,loc,watts,size,rgb):
        light=b.data.lights.new(name,'AREA');o=add(name,light,loc)
        light.energy=watts;light.shape='DISK';light.size=size;light.color=rgb;aim(o,(0,0,1.02))
    lamp('Key',(2.3,-3.2,4),243,1.95,(1,.87,.78))
    lamp('Fill',(-2,-3.2,1.9),72,2.5,(.82,.89,1))
    lamp('Copper edge',(-2.4,1.25,2.6),335,1.2,(1,.59,.31))
    lamp('Crown',(1.2,1.7,3.8),180,1.9,(1,.81,.75))
    floor=b.data.meshes.new('Seamless')
    floor.from_pydata([(-100,-100,0),(100,-100,0),(100,100,0),(-100,100,0)],[],[(0,1,2,3)])
    floor.materials.append(paint('Tea rose','a96266',.88))
    bs=floor.materials[0].node_tree.nodes.get('Principled BSDF').inputs
    bs['Emission Color'].default_value=(.85,.41,.43,1)
    # Keep the far field pink without washing out contact shadows.
    tree=floor.materials[0].node_tree
    pos=tree.nodes.new('ShaderNodeNewGeometry')
    axis=tree.nodes.new('ShaderNodeSeparateXYZ')
    fade=tree.nodes.new('ShaderNodeMapRange')
    for k,val in [('From Min',.25),('From Max',3.),('To Min',.034),('To Max',.60)]:
        fade.inputs[k].default_value=val
    tree.links.new(pos.outputs['Position'],axis.inputs[0])
    tree.links.new(axis.outputs[1],fade.inputs[0])
    tree.links.new(fade.outputs[0],bs['Emission Strength'])
    add('Seamless',floor,(0,0,0))
    cam=add('Portrait',b.data.cameras.new('Lens'),(0,0,0));sc.camera=cam;cam.data.type='ORTHO'
def clean_plate(path):
    # Remove ancillary metadata only. Leave the PNG raster stream untouched.
    import struct,zlib
    src=path.read_bytes()
    assert src[:8]==bytes.fromhex('89504e470d0a1a0a')
    dst=bytearray(src[:8]);i=8
    while i<len(src):
        n,kind=struct.unpack_from('>I4s',src,i)
        assert zlib.crc32(src[i+4:i+8+n])==struct.unpack_from('>I',src,i+8+n)[0]
        if kind not in (b'tEXt',b'zTXt',b'iTXt',b'eXIf'):
            dst.extend(src[i:i+12+n])
        i+=n+12
    assert i==len(src) and kind==b'IEND'
    if dst!=src:
        temp=path.with_suffix('.png.part')
        temp.write_bytes(dst)
        temp.replace(path)
def view(name,deg,high,center,scale,w,h,samples,save=False):
    a=math.radians(deg);tar=V(center)*U
    cam.location=tar+V((8*sin(a),-8*cos(a),high));aim(cam,tar)
    cam.data.ortho_scale=scale*U
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.cycles.samples=samples
    sc.render.filepath='//Astley_Studio.png'
    b.context.view_layer.update()
    if save:
        for screen in b.data.screens:
            for ar in screen.areas:
                for space in ar.spaces:
                    if space.type=='FILE_BROWSER' and space.params:
                        space.params.directory=b'//'
                if ar.type=='VIEW_3D':
                    ar.spaces.active.region_3d.view_perspective='CAMERA'
                    ar.spaces.active.overlay.show_overlays=False
                    ar.spaces.active.shading.color_type='MATERIAL'
        b.ops.wm.save_as_mainfile(filepath=str(D/'Astley.blend'),compress=True)
    if MODE=='geometry':return
    dst=D if final else D/'.runs'
    dst.mkdir(exist_ok=True)
    sc.render.filepath=str(dst/(name+'.png'))
    print('EXPOSURE',name,w,h,samples,flush=True)
    b.ops.render.render(write_still=True)
    clean_plate(Path(sc.render.filepath))
def sheet(preview=False):
    items=[o for o in sc.objects if o.type=='MESH' and o.name!='Seamless' and not o.name.startswith('Mic |')]
    for ob in sc.objects:
        if ob.name.startswith('Mic |'):ob.hide_render=True
    for index,(ang,x) in enumerate([(-pi/2,0),(pi,337),(0,-337)]):
        turn=rot('Z',ang)
        pts=[turn@V(pt) for o in items for pt in o.bound_box]
        mid=(min(p.x for p in pts)+max(p.x for p in pts))*.5
        for o in items:
            item=o if index==2 else o.copy()
            if index!=2:studio.objects.link(item)
            item.matrix_world=Matrix.Translation((x*U-mid,0,0))@turn.to_4x4()
    if preview:view('sides',0,.48,(0,-16,402),1020,738,644,2)
    else:view('Astley_Views',0,.48,(0,-16,402),1020,1584,1382,5)
def reopen():
    global sc,studio,cam
    b.ops.wm.open_mainfile(filepath=str(D/'Astley.blend'),load_ui=False)
    sc=b.context.scene
    studio=b.data.collections['90   /   Daylight studio']
    cam=sc.camera
    sc.cycles.device='CPU'
    sc.render.threads_mode='FIXED'
    sc.render.threads=2 if MODE=='plates' else 1
    assert not getattr(sc.cycles,'denoising_use_gpu',False)
    print('STATIC PLATE CPU',sc.render.threads,'threads',flush=True)
if final:
    if MODE in ('studio','triptych','portrait','plates'):reopen()
    if MODE in ('geometry','final','studio','plates'):
        view('Astley_Studio',-7,.76,(-83,-32,399),906,990,1434,6,MODE not in ('studio','plates'))
    if MODE in ('triptych','final','plates'):sheet()
    if MODE in ('final','plates'):reopen()
    if MODE in ('portrait','final','plates'):view('Astley_Detail',-9,.53,(-23,-47,669),318,1000,1072,7)
elif MODE=='check':
    view('face',-8,.47,(-34,-40,741),177,436,450,3)
    view('main',-7,.76,(-83,-32,399),906,456,664,3)
elif MODE=='face':
    view('face',-8,.47,(-34,-40,741),177,436,450,3)
    view('profile',-87,.45,(-30,-29,727),209,442,461,3)
elif MODE=='views':
    view('hands',-8,.61,(0,-85,526),279,476,324,3)
    sheet(True)
elif MODE=='hands':
    view('hands',-8,.61,(0,-85,526),279,592,398,4)
    view('shoes',-7,.88,(-57,-48,62),291,516,280,3)
elif MODE=='mic':
    view('grille',-7,.7,(-241,-33,625),129,277,368,3)
    view('hands',-8,.61,(0,-85,526),279,407,282,3)
    view('shoes',-7,.88,(-57,-48,62),291,373,212,3)
elif MODE=='fit':
    view('fit',-7,.76,(-83,-32,399),906,392,568,2)
elif MODE=='preview':
    view('main',-7,.76,(-83,-32,399),906,590,855,4)
    sheet(True)

