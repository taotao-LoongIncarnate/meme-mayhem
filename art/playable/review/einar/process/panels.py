"""One serial CPU process. 21 fixed views, no scene execution. Store one mesh and one tile at a time."""
from array import array
from pathlib import Path
import json,struct,math,hashlib,zlib,os,sys
assert len(sys.argv)==1 and os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1'
root=Path('.runs/next_fighters/pro_reference/einar')
index=(root/'meshes.json').read_bytes()
assert hashlib.sha256(index).hexdigest()=='0ce181059480167d7c5f52f8804377723f5dedbf10b764e664a48ca5b4c801d0'
objects=json.loads(index)
folder=Path('art/playable/review/einar/images')
folder.mkdir(exist_ok=False,parents=False)
def read(stream,rec,layer,fmt):
    p,z,_,count=rec['layers'][str(layer)]
    assert count*struct.calcsize(fmt)==z<=1500000
    stream.seek(p);return struct.iter_unpack(fmt,stream.read(z))
def positions(stream,rec):
    mat=rec['mat']
    assert rec['layers']['0'][3]<=19000
    for x,y,z in read(stream,rec,0,'<fff4x'):
        X,Y,Z=[x*mat[j]+y*mat[4+j]+z*mat[8+j]+mat[12+j] for j in range(3)]
        yield (X,Z,-Y)
def sub(a,b):return a[0]-b[0],a[1]-b[1],a[2]-b[2]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(v):
    l=max(1e-20,math.sqrt(sum(q*q for q in v)));return tuple(q/l for q in v)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
key=unit((-.62,.72,.66));rim=unit((.94,.43,-.30));half=unit((key[0],key[1],1+key[2]))
def basis(r,u,n,angle):
    c=math.cos(math.radians(angle));s=math.sin(math.radians(angle))
    return tuple(c*a-s*b for a,b in zip(r,n)),u,tuple(s*a+c*b for a,b in zip(r,n))
def render(stream,name,size,span,axes,center,clip,wire,depth,img):
    rec=objects[name]
    v=[];screen=[]
    for pt in positions(stream,rec):
        d=sub(pt,center)
        x,y,z=dot(axes[0],d),dot(axes[1],d),dot(axes[2],d)
        v.append((x,y,z));screen.append((x*size/span+(size-1)/2,-y*size/span+(size-1)/2,z))
    loops=[i for i, in read(stream,rec,26,'<i4x')]
    normals=[[0.,0.,0.] for _ in v];chosen=[]
    for l,n in read(stream,rec,25,'<ii4x'):
        assert 3<=n<=36
        for j in range(2,n):
            i1,i2,i3=loops[l],loops[l+j-1],loops[l+j]
            nf=cross(sub(v[i2],v[i1]),sub(v[i3],v[i1]))
            for t in (i1,i2,i3):
                for dim in range(3):normals[t][dim]+=nf[dim]
            if any(abs(v[t][0])<span*.70 and abs(v[t][1])<span*.70 and abs(v[t][2])<clip for t in (i1,i2,i3)):
                chosen.append((i1,i2,i3,j==2,j==n-1))
    normals=list(map(unit,normals))
    for i,j,k,first,last in chosen:
        p,q,r=screen[i],screen[j],screen[k];ax,ay,_=sub(q,p);bx,by,_=sub(r,p)
        den=ax*by-ay*bx
        if abs(den)<1e-10:continue
        if wire:
            x0=abs(den)/max(1e-9,math.hypot(ax-bx,ay-by))
            x1=abs(den)/max(1e-9,math.hypot(bx,by))
            x2=abs(den)/max(1e-9,math.hypot(ax,ay))
        X,Y,_=zip(p,q,r)
        for y in range(max(0,math.ceil(min(Y))),min(size,math.floor(max(Y))+1)):
            for x in range(max(0,math.ceil(min(X))),min(size,math.floor(max(X))+1)):
                u=((x-p[0])*by-(y-p[1])*bx)/den;v0=(ax*(y-p[1])-ay*(x-p[0]))/den;w=1-u-v0
                if min(w,u,v0)<-1e-8:continue
                dest=y*size+x;z=p[2]*w+q[2]*u+r[2]*v0
                if depth[dest]>=z:continue
                depth[dest]=z
                nn=unit([a*w+b*u+c*v0 for a,b,c in zip(normals[i],normals[j],normals[k])])
                if nn[2]<0:nn=tuple(-q for q in nn)
                I=min(1,.16+.66*max(0,(dot(nn,key)+.2)/1.2)+.17*max(0,dot(nn,rim))**2+.08*max(0,dot(nn,half))**22)**.65
                color=(25+221*I,36+208*I,48+185*I)
                if wire:
                    d=min(x0*w,x1*u if last else 5,x2*v0 if first else 5)
                    k0=max(0,min(.88,1.04-d))
                    color=tuple((1-k0)*a+k0*b for a,b in zip(color,(8,34,40)))
                img[3*dest:3*dest+3]=bytes(map(int,color))
def chunk(k,b):return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
def tile(tag,c,span,axes,clip=5,wire=False):
    size=448 if wire else 408
    depth=array('f',[-10])*(size**2)
    img=bytearray(bytes((31,42,54))*(size**2))
    order=[]
    for name,(mid,rad) in bounds.items():
        d=sub(mid,c)
        if all(abs(dot(axis,d))<=limit+sum(abs(i*b) for i,b in zip(axis,rad)) for axis,limit in zip(axes,(span*.5,span*.5,clip))):
            order.append((dot(axes[2],d),name))
    for _,name in sorted(order,reverse=True):render(stream,name,size,span,axes,c,clip,wire,depth,img)
    assert sum(z>-9 for z in depth)>size*size*.004,tag
    png=bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(bytes([0])+img[j*3:(j+size)*3] for j in range(0,size*size,size))))+chunk(b'IEND',b'')
    (folder/('einar-'+tag+'.png')).write_bytes(png)
    views[tag]=dict(center=c,span=span,axes=axes,clip=clip,sha256=hashlib.sha256(png).hexdigest())
    print(tag,flush=True)
bounds={};views={};used={}
with (root/'einar.raw').open('rb') as stream:
    assert stream.read(12)==b'BLENDER-v305'
    for name,m in objects.items():
        if not name.startswith('GEO-') or any(w in name for w in ['blood','wrench','dart','surfdef','surfacedeform','head.base','eye.cornea','meniscus','broken','messy','proxy']):continue
        if not m['layers'].get('25') or not m['layers'].get('26'):continue
        coords=list(positions(stream,m))
        lo=list(map(min,zip(*coords)));hi=list(map(max,zip(*coords)))
        bounds[name]=([.5*(x+y) for x,y in zip(lo,hi)],[.5*(x-y) for x,y in zip(hi,lo)])
        used[name]=[m['layers'][t][3] for t in ['0','25','3']]
        del coords
    assert all('GEO-einar_'+k in used for k in ['head','jacket_main','sweater','pants_main','boot_main.L','boot_main.R','glove','fingers'])
    lo=[min(a[i]-b[i] for a,b in bounds.values()) for i in range(3)]
    hi=[max(a[i]+b[i] for a,b in bounds.values()) for i in range(3)]
    mid=[.5*(x+y) for x,y in zip(lo,hi)];H=hi[1]-lo[1]
    print(len(used),lo,hi,flush=True)
    W=.104;F=.155
    c=[-.437,.851,.085];u=unit([-.09,-1.,.12]);n0=unit([1.,-.1,.02]);r=unit(cross(u,n0));n0=unit(cross(r,u))
    for tag,degrees in [('palm',0),('back',180),('angle',42),('web',-57),('mesh',-57)]:
        close=tag in ('web','mesh')
        tile(tag,[a+W*(.19*b+(.21*d if close else 0)) for a,b,d in zip(c,u,r)],W*(1.03 if close else 2.64),basis(r,u,n0,degrees),1.34*W,tag=='mesh')
    r,u,n0=(1,0,0),(0,1,0),(0,0,1)
    front=[0,1.661,.045]
    for tag,angle,span,center in [('face',0,1.70,front),('profile',-90,1.70,front),('eye',-18,.55,[-.031,1.675,.12]),('wire',-18,.55,[-.031,1.675,.12]),('lip',18,.63,[0,1.616,.144]),('cheek',-53,1.14,[-.039,1.638,.094]),('jaw',-53,1.14,[-.039,1.638,.094])]:
        tile(tag,center,span*F,basis(r,u,n0,angle),F*1.2,tag in ('wire','jaw'))
    for tag,angle in [('front',0),('side',-90),('rear',180)]:
        tile(tag,mid,1.3*H,basis(r,u,n0,angle))
    for tag,angle,span,center in [('chest',-22,H*.51,[0,lo[1]+H*.676,mid[2]]),('knee',18,H*.53,[0,lo[1]+H*.36,mid[2]]),('socket',28,.455,[.169,1.421,.025]),('cuff',-42,.44,[-.356,1.055,.06]),('hinge',-20,.42,[.51,1.48,.0]),('sleeve',-22,.48,[-.201,1.41,.04])]:
        tile(tag,center,span,basis(r,u,n0,angle))
    (folder/'views.json').write_text(json.dumps(dict(views=views,parts=used,W=W,F=F,H=H),default=float,indent=1),encoding='utf8')
