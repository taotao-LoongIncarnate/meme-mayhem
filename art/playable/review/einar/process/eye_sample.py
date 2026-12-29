"""Small serial slot. Einar eye only. Read ~280 KiB of the head, one 224px panel."""
from array import array
from pathlib import Path
import json,struct,math,hashlib,zlib,os,sys
assert len(sys.argv)==1 and os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1'
root=Path('.runs/next_fighters/pro_reference/einar')
index=(root/'meshes.json').read_bytes()
assert hashlib.sha256(index).hexdigest()=='0ce181059480167d7c5f52f8804377723f5dedbf10b764e664a48ca5b4c801d0'
objects=json.loads(index)
size=224;span=.08525
depth=array('f',[-10])*(size**2)
img=bytearray(bytes((31,42,54))*(size**2))
def xyz(a,b,c):return (a,b,c)
def sub(a,b):return a[0]-b[0],a[1]-b[1],a[2]-b[2]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(v):
    l=max(1e-20,math.sqrt(sum(q*q for q in v)));return tuple(q/l for q in v)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
key=unit((-.62,.72,.66));rim=unit((.94,.43,-.30));half=unit((key[0],key[1],1+key[2]))
def render(stream,name):
    rec=objects[name];mat=rec['mat']
    def read(layer,fmt):
        p,z,_,count=rec['layers'][str(layer)];assert count*struct.calcsize(fmt)==z<=160000
        stream.seek(p);return struct.iter_unpack(fmt,stream.read(z))
    ca=math.cos(math.radians(-18));sa=math.sin(math.radians(-18))
    v=[];screen=[]
    for x,y,z in read(0,'<fff4x'):
        X,Y,Z=[x*mat[j]+y*mat[4+j]+z*mat[8+j]+mat[12+j] for j in range(3)]
        a,b,c=X+.031,Z-1.675,-Y-.12
        x,y,z=ca*a-sa*c,b,sa*a+ca*c
        v.append((x,y,z));screen.append((x*size/span+(size-1)/2,-y*size/span+(size-1)/2,z))
    loops=[i for i, in read(26,'<i4x')]
    normals=[[0.,0.,0.] for _ in v];chosen=[]
    for l,n in read(25,'<ii4x'):
        assert n<=4
        for j in range(2,n):
            i1,i2,i3=loops[l],loops[l+j-1],loops[l+j]
            nf=cross(sub(v[i2],v[i1]),sub(v[i3],v[i1]))
            for t in (i1,i2,i3):
                for dim in range(3):normals[t][dim]+=nf[dim]
            if any(abs(v[t][0])<span*.62 and abs(v[t][1])<span*.62 and abs(v[t][2])<.062 for t in (i1,i2,i3)):
                chosen.append((i1,i2,i3))
    normals=list(map(unit,normals))
    for i,j,k in chosen:
        p,q,r=screen[i],screen[j],screen[k];ax,ay,_=sub(q,p);bx,by,_=sub(r,p)
        den=ax*by-ay*bx
        if abs(den)<1e-10:continue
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
                img[3*dest:3*dest+3]=bytes([int(25+221*I),int(36+208*I),int(48+185*I)])
    print(name,len(v),len(chosen))
def chunk(k,b):return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
with (root/'einar.raw').open('rb') as f:
    assert f.read(12)==b'BLENDER-v305'
    for name in ['GEO-einar_head','GEO-eye.R']:render(f,name)
assert sum(z>-9 for z in depth)>size*size*.5
png=bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(bytes([0])+img[j*3:(j+size)*3] for j in range(0,size*size,size))))+chunk(b'IEND',b'')
(root/'eye_sample.png').write_bytes(png)
