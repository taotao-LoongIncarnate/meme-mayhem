"""OATH / heavy express. All design coordinates in mm. Blender 4.5 LTS."""
import sys, os, math, bpy, bmesh, random, json
from pathlib import Path
from math import sin,cos,pi,tau,sqrt,atan2,exp,copysign
from mathutils import Vector as V, Matrix, Quaternion, Euler
import numpy as np
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
ARGS=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
sys.dont_write_bytecode=True
sys.path.insert(0,os.environ.get("FIGHTER_RIG",str(Path(__file__).resolve().parent / "inputs")))
import fighter_rig as rig
P=rig.anchors("oath")
B=rig.bones("oath")
A={k:V(v)*1000 for k,v in P.items()}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
arm=rig.create_armature('oath')
scene=bpy.context.scene
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
I=Matrix.Identity(3)
def sp(x,k):return copysign(abs(x)**k,x)
def clamp(x):return min(1,max(0,x))
def sm(x):return rig.smooth(x)
def lerp(a,b,t):return a+(b-a)*t
def mix(a,b,t):return {a:1-clamp(t),b:clamp(t)}
def side(s):return '.L' if s>0 else '.R'
def rot(x=0,y=0,z=0):return Euler((x,y,z)).to_matrix()
def frame(a,b,c):return Matrix((a,b,c)).transposed()
def cat(rows,n=2):
    if n==1:return rows
    out=[]
    for i in range(len(rows)-1):
        a,b,c,d=rows[max(i-1,0)],rows[i],rows[i+1],rows[min(i+2,len(rows)-1)]
        for j in range(n):
            t=j/n
            out.append([v+0.5*t*((w-u)+t*((2*u-5*v+4*w-x)+t*(3*(v-w)+x-u))) for u,v,w,x in zip(a,b,c,d)])
    return out+[rows[-1]]
def rgb(c):
    if not isinstance(c,str):return c
    return tuple(((v/255+.055)/1.055)**2.4 if v>10 else v/3294.6 for v in bytes.fromhex(c))
def tint(c,t):return tuple(min(1,x*t) for x in rgb(c))
def dye(c,d,t):return tuple(lerp(x,y,clamp(t)) for x,y in zip(rgb(c),rgb(d)))
# sRGB paint swatches
SK='E1976E';CHEEK='DE795A';SC='A74A35';LIP='B45441';INK='301417';CAV='411620'
WHITE='FFFAE9';HA='592114';HL='A94722';HD='3A1716';HONEY='BF622D'
CO='E86211';CO2='FF8521';FOLD='AF3D13';ST='FFAD51';TAN='D99251'
LE='38282D';ED='72463A';BK='231E29';SOLE='211B20';GD='FEB72C';SIL='C7B9AD';IRON='524B54'
RD='C32B30';RS='751D25';RL='E44A41'
SKIN,CLOTH,LEATHER,METAL,GLOSS,LOCKS=range(6)
parts={}
def group(name,bone,mat):
    global obj,weight,material
    obj=parts.setdefault(name,[[],[],[],[],[]]);weight=bone;material=mat
def bind(w):
    global weight
    weight=w
def mat(m):
    global material
    material=m
def vert(p,c,w=None):
    p=V(p)
    if w is None:w=weight
    obj[0].append(tuple(p*.001));obj[2].append(rgb(c));obj[3].append(w(p) if callable(w) else w)
    return len(obj[0])-1
def face(ids,m=None,flip=False):
    obj[1].append(list(reversed(ids)) if flip else list(ids));obj[4].append(material if m is None else m)
def join(a,b,loop=True,flip=False):
    for i in range(len(a)-(not loop)):
        j=(i+1)%len(a)
        face((a[i],a[j],b[j],b[i]),flip=flip)
def surface(rows,c,loop=True,cap=True,flip=False,paint=None):
    rings=[]
    for j,row in enumerate(rows):
        r=[vert(p,paint(p,i,j) if paint else c) for i,p in enumerate(row)]
        if rings:join(rings[-1],r,loop,flip)
        rings.append(r)
    if cap:
        face(rings[0],flip=not flip);face(rings[-1],flip=flip)
    return rings
def tube(path,c,n=8,steps=2,ref=Y,k=1,paint=None,cap=True):
    # variable section, parallel transported first transverse axis
    r=cat(path,steps)
    rows=[];u=V(ref)
    for j,v in enumerate(r):
        p=V(v[:3]);d=(V(r[min(len(r)-1,j+1)][:3])-V(r[max(0,j-1)][:3])).normalized()
        u=(u-d*d.dot(u)).normalized() if abs(u.dot(d))<.9999 else d.orthogonal().normalized()
        a=max(.04,v[3]);b=max(.04,v[-1])
        h=d.cross(u)
        rows.append([p+u*(a*sp(cos(t*tau/n),k))+h*(b*sp(sin(t*tau/n),k)) for t in range(n)])
    return surface(rows,c,paint=paint,cap=cap)
def line(path,r,c,n=6,steps=1):return tube([(*p,r) for p in path],c,n,steps)
def loft(profile,c,n=20,sub=1,o=(0,0,0),M=I,k=1,warp=None,paint=None,cap=True):
    # h, cx, cy, rx, ry, optional superellipse exponent
    rows=[]
    for j,row in enumerate(cat(profile,sub)):
        z,x,y,a,b,*etc=row
        e=etc[0] if etc else k
        pts=[]
        for i in range(n):
            t=tau*i/n
            v=V((x+max(.05,a)*sp(sin(t),e),y-max(.05,b)*sp(cos(t),e),z))
            if warp:v=warp(v,t,j)
            pts.append(V(o)+M@v)
        rows.append(pts)
    return surface(rows,c,cap=cap,paint=paint,flip=M.determinant()<0)
def oval(p,r,c,m=I,n=12,l=7,k=1):
    return loft([(r[2]*sp(sin(t),k),0,0,r[0]*sp(cos(t),k),r[1]*sp(cos(t),k)) for t in [pi*(i/l-.5)*.973 for i in range(l+1)]],c,n,o=p,M=m,k=k)
def compact_box(p,size,c,b,m):
    h=V(size)/2
    b=min(b,min(h)*.79)
    ids={}
    for i in (-1,1):
        for j in (-1,1):
            for k in (-1,1):
                corner=(i,j,k)
                for a in range(3):
                    d=V([corner[q]*(h[q]-(0 if q==a else b)) for q in range(3)])
                    ids[corner,a]=vert(V(p)+m@d,c)
                face([ids[corner,a] for a in range(3)])
    for a in range(3):
        for s in (-1,1):
            pts=[]
            for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                key=[s,i,j]
                pts.append(ids[tuple(key[-a:]+key[:-a]),a])
            face(pts)
            for t in (-1,1):
                pts=[]
                for u,r in [(-1,a),(-1,(a+1)%3),(1,(a+1)%3),(1,a)]:
                    key=[s,t,u]
                    pts.append(ids[tuple(key[-a:]+key[:-a]),r])
                face(pts)
def box(p,size,c,b=2,m=I):
    if obj is not parts['01 | Mandible - malar - vault'] and (min(size)<18 or size[2]==36):
        return compact_box(p,size,c,b,m)
    h=V(size)/2;b=min(b,min(h)*.93)
    ids={}
    def point(a):
        key=tuple(a)
        if key not in ids:
            u=V([copysign(h[i]-b,q) for i,q in enumerate(a)])
            v=V([copysign(1,q) if abs(q)==2 else 0 for q in a]).normalized()
            ids[key]=vert(V(p)+m@(u+v*b),c)
        return ids[key]
    for i in range(3):
        for s in [-1,1]:
            t=[-2,-1,1,2];prev=None
            for y in t:
                row=[point(([2*s,x,y]*2)[(3-i):(6-i)]) for x in t]
                if prev:join(prev,row,False,(s<0)^(m.determinant()<0))
                prev=row
def detail(path,width,c,depth=.8,n=6):
    tube([(*v,max(.1,width*sin(pi*(i+.15)/(len(path)-.7))**.55*depth),max(.1,width*sin(pi*(i+.15)/(len(path)-.7))**.55)) for i,v in enumerate(path)],c,n,2)
def mirrored(path,s):return [(x*s,*v) for x,*v in path]
def execute(filename):exec(compile((ROOT/filename).read_text(encoding='utf-8-sig'),filename,'exec'),globals())
execute('portrait.py')
if 'portrait' not in ARGS:
    execute('tailor.py')
    execute('gear.py')
execute('studio.py')
