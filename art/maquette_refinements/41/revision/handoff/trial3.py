"""41 stationary hands. Analytic metacarpal arch, four flexor paths and a side-opposed thumb.
Coordinates in the two mirrored local frames recorded in probe.json. No remesh or union.
"""
from pathlib import Path
from math import cos as c, sin as s, pi, sqrt, exp, atan2
import numpy as np
def ring(w,h):
    return ([(i,0) for i in range(w)] + [(w,j) for j in range(h)] +
            [(i,h) for i in range(w,0,-1)] + [(0,j) for j in range(h,0,-1)])
def unit(v):return v/np.linalg.norm(v)
def G(t):return exp(-t*t)
def build(reach):
    P=[];F=[];labels=[]
    def pt(p,tag):
        P.append(tuple(p));labels.append(tag);return len(P)-1
    def join(A,B):
        for i in range(len(A)):F.append((A[i-1],A[i],B[i],B[i-1]))
    def quad(grid,i,j):
        F.append(tuple(grid[x] for x in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))))
    # Four distal outlets on the dorsal lip. Thumb has a wide base on the radial heel.
    grid={}
    def palm(i,j):
        k=min(i//4,3);t=i/4-k
        def lerp(row):return row[k]*(1-t)+row[k+1]*t
        x=lerp([-23.8,-13.2,-.65,11.9,24.1]);pad=s(pi*t)
        h=lerp([3.7,1.6,.05,-.45,1.45])
        if j<=4:
            a=j/4
            front=lerp([-9.4,-14.6,-17.7,-17.1,-12.7])-1.25*pad
            back=lerp([-1.1,-3.4,-4.1,-4,-1.8])+.53*pad
            y=front*(1-a)+back*a
            z=h+.65-1.5*s(a*pi)+1.2*pad-.6*a
        else:
            y=lerp([-1.1,-3.4,-4.1,-4,-1.8])*(1-(j-4)/7)+lerp([8.5,11.1,13.7,16.8,14.7])*(j-4)/7
            if i>=12 and j>=7:y=[3.9,7.2,10.4,13.7,16.9][j-7]-.9*t*t
            z=h+.6-3.5*s((j-4)/7*pi)+1.5*G((x+4)/12)-1.0*G((x-17)/7)
            if i>=12 and j>=7:z=1.85+.38*(j-7)+.8*t
            if i<4:x+=1.55*((j-4)/7)**2*(1-t)
            if i==16:x+=.95*s((j-4)/7*pi)
        return (x,y,z)
    for i in range(17):
        for j in range(12):
            if (0<j<4 and i%4) or (12<i<16 and 7<j<11):continue
            grid[i,j]=pt(palm(i,j),0)
    for i in range(16):
        for j in range(4,11):
            if not (i>=12 and j>=7):quad(grid,i,j)
    loop=[grid[q] for q in ring(16,11)]
    # Provisional transition row. Terminal loop is fitted to each original palm at the join.
    top=[]
    for i,j in ring(16,11):
        x,y,z=palm(i,j)
        x=x*.98-1.38
        y=y*.98+.89+1.8*G((x+14)/12)*j/11
        top.append(pt((x,y,6.7),0))
    join(loop,top)
    # index through little; actual phalanges, not equal arcs. The middle and end clear the palm.
    # y,z control points on dorsal, PIP, pad, DIP and distal return.
    rays=[
     [(-10.3,-2.4),(-11.2,-7),(-11.6,-12),(-11.1,-16.7),(-9.5,-19.8),(-6.4,-21.4),(-1.1,-22.0),(4.3,-21.4),(8.4,-19.7),(10.5,-16.7),(11.2,-12.1),(10.9,-8.3),(10.6,-6.7),(10.2,-6.0)],
     [(-11.4,-2.9),(-12.6,-7.8),(-13.1,-13.1),(-12.2,-18.0),(-10.4,-21.1),(-6.6,-22.65),(-1.0,-23.0),(4.6,-22.1),(8.0,-19.9),(9.25,-16.2),(9.65,-11.5),(9.25,-7.9),(8.9,-6.1),(8.6,-5.35)],
     [(-10.8,-2.15),(-11.95,-7.3),(-12.05,-12.6),(-11.25,-17.1),(-9.55,-20.1),(-6.2,-21.45),(-.75,-21.65),(4.7,-21.15),(8.5,-19.4),(10.55,-16.55),(11.05,-12.3),(10.8,-8.15),(10.5,-6.6),(10.15,-5.85)],
     [(-7.53,-1),(-8.4,-5.6),(-8.95,-10.35),(-8.6,-14.8),(-7,-17.65),(-4,-19.1),(.8,-19.55),(5.5,-18.85),(9.6,-17.4),(11.8,-14.6),(12.5,-10.75),(12.4,-8.3),(12.15,-6.7),(11.95,-6.12)]]
    def ray(tag,idx,jdy,coords,width,depth,thumb=False):
        root=[grid[idx+i,jdy+j] for i,j in ring(4,4)]
        cc=np.array(coords);prev=cc[0]*0
        if thumb:
            for j in range(len(cc)):
                cc[j,0]+=reach*[.8,1.9,2.7,2.8,2.1,1.22,.42,.07,0,0,0,0][j]
                cc[j,1]+=reach*[0,.25,.7,1.3,2.25,2.39,2.24,1.86,1.18,.84,.63,.58][j]
        for k,p in enumerate(cc):
            T=unit(cc[min(len(cc)-1,k+1)]-cc[max(0,k-1)])
            if not thumb:
                W=unit(np.array([1.,0,0])-T*T[0])
                H=np.cross(W,T)
            else:
                # Parallel transport a flattened thumb from radial column around the bent index.
                ref=np.array([1.,0,0]) if k==0 else prev
                W=unit(ref-T*np.dot(ref,T));H=np.cross(W,T);prev=W
            a=([0,.06,.13,.21,.26,.32,.41,.49,.54,.57,.59,.60][k] if thumb else (.032*(tag-2)))
            W,H=W*c(a)+H*s(a),H*c(a)-W*s(a)
            row=[]
            for i,j in ring(4,4):
                x=i/2-1; y=j/2-1
                if not j or j==4:
                    u=.79*x;v=y*(1-(.245 if j==0 else .29)*x*x)
                else:u=1.041*x*(1-.102*y*y);v=.84*y
                # Planar sidewall, shallow dorsal ridge, soft pad on flexor side.
                dy=v*depth[k]
                if j==0 and k in ((3,7) if not thumb else (5,)):dy-=.48*(1-x*x)
                if j==4 and k in (4,8):dy-=.4*(1-x*x)
                row.append(pt(p+W*(u*width[k])+H*dy,tag))
            join(root,row);root=row
        cap=dict(zip(ring(4,4),root))
        for i in range(1,4):
            for j in range(1,4):
                cap[i,j]=pt(cc[-1]+W*(i-2)*.58+H*(j-2)*.56+T*.38*(1-((i-2)**2+(j-2)**2)/3),tag)
        for i in range(4):
            for j in range(4):quad(cap,i,j)
    for i,path in enumerate(rays):
        pts=[]
        for k,(y,z) in enumerate(path):
            x=[18.55,5.55,-6.86,-18.38][i]+[.52,.32,.38,.48][i]*s(min(k/7,1)*pi)
            x-=[2.01,1.41,.98,.73][i]*(.5-.5*c(min(max((k-3)/8,0),1)*pi))
            if i==1:y+=1.26*G((k-10)/2.4)
            if i==0:
                y-=.88*G((k-10)/3)
                z-=1.12*G((k-13)/2.8)
            if i==3:
                x+=.5*G((k-8)/3)
                z+=.9*G((k-3)/3)
            pts.append((x,y,z))
        w=np.array([.946,.912,.972,.987,.954,.896,.863,.943,.889,.836,.788,.67,.454,.229])*[5.94,6.06,5.86,5.08][i]
        h=np.array([.998,.968,.935,.952,.941,.885,.883,.914,.876,.805,.738,.67,.459,.219])*[6.41,6.77,6.34,5.54][i]
        ray(i+1,12-i*4,0,pts,w,h)
    ray(5,12,7,[(20.6,10.3,-.94),(23.6,11.86,-3.78),(25.86,13.53,-7.2),(26.21,15.63,-10.76),
        (24.64,18.41,-14.1),(21.6,20.63,-16.32),(18.2,21.55,-17.6),(14.54,21.82,-18.34),
        (10.53,21.45,-18.96),(7.64,21.04,-18.98),(6.05,20.62,-18.85),(5.25,20.27,-18.69)],
        [6.51,6.19,5.95,5.74,5.92,6.02,5.95,5.7,5.46,4.71,3.13,1.45],
        [6.28,6.18,5.95,5.59,5.56,5.48,5.18,4.99,4.62,3.98,2.96,1.46],True)
    return np.array(P),np.array(F),np.array(labels),np.array(top)
def refine(V,F,L):
    # Catmull-Clark on one open boundary; keep labels for intersection evidence.
    N=len(V);M=len(F);fc=V[F].mean(axis=1)
    edge=np.stack((F,np.roll(F,-1,1)),axis=-1).reshape((-1,2))
    E,I,num=np.unique(np.sort(edge,axis=1),axis=0,return_counts=True,return_inverse=True)
    I=I.reshape(-1)
    assert max(num)==2
    mid=V[E].mean(1)
    sm=np.zeros_like(mid);np.add.at(sm,I,np.repeat(fc,4,axis=0))
    ep=(2*mid+sm)/4;ep[num==1]=mid[num==1]
    n=np.bincount(E.ravel())[:,None]
    A=np.zeros_like(V);np.add.at(A,F.ravel(),np.repeat(fc,4,axis=0));np.add.at(A,E.ravel(),np.repeat(mid*2,2,axis=0))
    corner=(A/n+(n-3)*V)/n
    bd=E[num==1];idx=np.unique(bd)
    corner[idx]=.75*V[idx];np.add.at(corner,bd.ravel(),V[bd[:,::-1].ravel()]/8)
    Y=I.reshape((-1,4))+N+M
    faces=np.stack((F,Y,np.tile(np.arange(M)[:,None]+N,(1,4)),np.roll(Y,1,1)),axis=-1).reshape((-1,4))
    return np.vstack((corner,fc,ep)),faces,np.hstack((L,L[F].max(1),L[E].max(1)))
import os,math,json,hashlib
assert os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')
from array import array
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parent
OUT=D/Path(__file__).stem
assert not OUT.exists()
OUT.mkdir()
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return tuple(x/math.sqrt(max(dot(a,a),1e-25)) for x in a)

def view(V,T,eye):
    W=380
    f=norm(eye); u=norm(cross((0,0,1),f)); v=cross(f,u)
    P=[(W/2+4.18*dot(p,u),W/2-4.18*dot(p,v),dot(p,f)) for p in V]
    out=Image.new('RGB',(W,W),'#1c2937');pix=out.load()
    Z=array('f',[-1000])*(W*W)
    for a,b,c in T:
        x,y,z=P[a];dx,dy,dz=sub(P[b],P[a]);ex,ey,ez=sub(P[c],P[a])
        h=dx*ey-ex*dy
        if abs(h)<1e-7:continue
        nx,ny,nz=norm(cross((dx,dy,dz),(ex,ey,ez)))
        light=(-.36*nx-.55*ny+.73*nz)*(1 if h>0 else -1)
        g=int(58+165*max(light,0)+20*abs(nz))
        for j in range(math.ceil(y+min(0,dy,ey)),math.floor(y+max(0,dy,ey))+1):
            if not 0<=j<W:continue
            for i in range(math.ceil(x+min(0,dx,ex)),math.floor(x+max(0,dx,ex))+1):
                if not 0<=i<W:continue
                r=((i-x)*ey-(j-y)*ex)/h;s=(dx*(j-y)-dy*(i-x))/h
                if r<0 or s<0 or r+s>1:continue
                d=z+r*dz+s*ez
                if d>Z[j*W+i]:
                    Z[j*W+i]=d;pix[i,j]=(g,g,g)
    return out
def section(V,T,k,t):
    # Exact plane / triangle intersections. X across fingers, vertical is the remaining axis.
    lines=[]
    for n,(i,j,l) in enumerate(T):
        a,b,c=V[i],V[j],V[l]
        if min(a[k],b[k],c[k])>t or max(a[k],b[k],c[k])<=t:continue
        pts=[]
        for p,q in ((a,b),(b,c),(c,a)):
            if (p[k]>t)!=(q[k]>t):
                u=(t-p[k])/(q[k]-p[k])
                pts.append(tuple(p[h]+u*(q[h]-p[h]) for h in (0,3-k)))
        lines.append((*pts,n))
    return lines
def cuts(lines,y):
    a=sorted((x+(y-v)*(u-x)/(w-v),n) for (x,v),(u,w),n in lines if (v>y)!=(w>y))
    assert len(a)%2==0
    return [(round(x,5),n) for x,n in a]
def outline(lines,x):
    a=sorted(v+(x-i)*(w-v)/(j-i) for (i,v),(j,w),_ in lines if (i>x)!=(j>x))
    return [round(h,4) for h in a]
def record(lines,probe,centers):
    out=[]
    for d in [-1.5,0,1.5]:
        y=probe+d
        hits=cuts(lines,y)
        intervals=[(a[0],b[0]) for a,b in zip(hits[::2],hits[1::2])]
        inside=[next((i for i,(l,h) in enumerate(intervals) if l<x<h),None) for x in centers]
        out.append(dict(row=y,x_triangle=hits,material_interval=inside,
                 shared=[None if x is None or z is None else x==z for x,z in zip(inside,inside[1:])]))
    return out

def solve(reach):
    V,F,L,B=build(reach)
    for _ in range(2):V,F,L=refine(V,F,L)
    T=np.vstack((F[:,[0,1,2]],F[:,[0,2,3]]))
    
    # Noncoplanar triangle edge vs triangle for diagnosis. Full check in Blender later.
    P=V[T];lo=P.min(1);hi=P.max(1)
    from collections import defaultdict
    cells=defaultdict(list)
    for i,xyz in enumerate(np.floor(P.mean(1)/3).astype(int)):cells[tuple(xyz)].append(i)
    hits=defaultdict(list)
    for cell,ii in cells.items():
        x,y,z=cell;nn=[]
        for a in [-1,0,1]:
            for b in [-1,0,1]:
                for c1 in [-1,0,1]:nn.extend(cells.get((x+a,y+b,z+c1),()))
        aa=np.asarray(ii);bb=np.asarray(nn)
        mask=aa[:,None]<bb
        for j in range(3):
            mask&=(lo[aa,j,None]<=hi[bb,j])&(hi[aa,j,None]>=lo[bb,j])
        ia,ib=np.nonzero(mask);A=aa[ia];B=bb[ib]
        m=~(T[A,:,None]==T[B,None,:]).any((1,2))
        if not m.any():continue
        A=A[m];B=B[m]
        for u,v in [(A,B),(B,A)]:
            orig=P[u];edge=np.roll(orig,-1,1)-orig
            Q=P[v];e=Q[:,1]-Q[:,0];g=Q[:,2]-Q[:,0]
            h=np.cross(edge,g[:,None,:]);det=(e[:,None,:]*h).sum(2)
            with np.errstate(divide='ignore',invalid='ignore'):
                off=orig-Q[:,0,None,:];q=np.cross(off,e[:,None,:])
                d=(g[:,None,:]*q).sum(2)/det
                r=(off*h).sum(2)/det;t=(edge*q).sum(2)/det
                for i,j in zip(*np.nonzero((d>0)&(d<1)&(r>=0)&(t>=0)&(r+t<=1))):
                    key=str(sorted([int(L[T[u[i]]].max()),int(L[T[v[i]]].max())]))
                    hits[key].append((orig[i,j]+edge[i,j]*d[i,j]).round(2).tolist())
        return V,F,L,T,hits
history=[]
for reach in [.5,.75,1.,1.25,1.50,1.75,2.]:
    V,F,L,T,hits=solve(reach)
    history.append([reach,{k:len(v) for k,v in hits.items()}])
    print('contact',history[-1],flush=True)
    if not hits:break
np.savez(OUT/'surface.npz',v=V,f=F,tag=L)
print(len(V),len(T),{k:(len(a),a[0]) for k,a in hits.items()},flush=True)
vv=V.tolist();tt=T.tolist()
out=Image.new('RGB',(1140,760))
for j,eye in enumerate([(-.32,-1,-.38),(.22,.14,-1),(.54,1,-.5),(1,.14,-.34),(-1,.25,-.18),(0,1,.01)]):
    out.paste(view(vv,tt,eye),(380*(j%3),380*(j//3)))
out.save(OUT/'views.png')
report={}
for key,k,mid,probe,center in [('front',2,-10.37,-10.3,18.6),('middle',1,-.23,-20.6,16.3),('return',2,-12.63,12.8,15.8)]:
    centers=[round(center-j*12.11,4) for j in range(4)]
    rows=[]
    for dt in [-3,-1.5,0,1.5,3]:
        ls=section(vv,tt,k,round(mid+dt,4));rows+=record(ls,probe,centers)
    print(key,rows[7],flush=True)
    report[key]=rows
(OUT/'trial.json').write_text(json.dumps(dict(hits=hits,probes=report,history=history),indent=1))
