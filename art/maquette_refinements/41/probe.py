"""Static 41. One forward scan, collecting only two hand skins, no scene import."""
import json, hashlib, math, struct
from pathlib import Path
from array import array
from PIL import Image, ImageDraw, ImageFont
D=Path(__file__).resolve().parent
SRC=D.parents[1]/'maquettes/psy/PSY.glb'
SHA='a00e4426734dc77f3b8bd246f49723d292f5e81efe897e1b6618c5c73112a09a'
UNIT=2.14
cos=1/math.sqrt(1.0049)
sin=.07*cos
def read():
    sha=hashlib.sha256()
    def take(n):
        a=f.read(n)
        assert len(a)==n
        sha.update(a)
        return a
    with SRC.open('rb') as f:
        magic,v,size,n,tag=struct.unpack('<4sIII4s',take(20))
        assert magic==b'glTF' and v==2 and n<2000000 and tag==b'JSON'
        doc=json.loads(take(n))
        length,kind=struct.unpack('<I4s',take(8))
        assert kind==b'BIN\0' and f.tell()+length==size
        blocks=[]; ids={}
        for i,node in enumerate(doc['nodes']):
            name=node.get('name','')
            if 'Closed fist and wrist' not in name:continue
            side=name[-1]
            assert side in 'RL' and side not in ids and not {'rotation','translation','scale','matrix'}&node.keys()
            assert i in doc['scenes'][doc.get('scene',0)]['nodes']
            m=node['mesh']; p,=doc['meshes'][m]['primitives']
            ids[side]=dict(mesh=m,node=i,name=name)
            for key,a in [('v',p['attributes']['POSITION']),('i',p['indices'])]:
                ac=doc['accessors'][a]; bv=doc['bufferViews'][ac['bufferView']]
                fmt='<'+{5126:'fff',5125:'I',5123:'H',5121:'B'}[ac['componentType']]
                step=struct.calcsize(fmt)
                assert bv.get('byteStride',step)==step and ac['count']<250000
                blocks.append((bv.get('byteOffset',0)+ac.get('byteOffset',0),ac['count']*step,side+key,fmt))
        assert len(ids)==2
        data={}; offset=0
        for start,n,key,fmt in sorted(blocks)+[(length,0,'','')]:
            assert start>=offset
            while start>offset:
                b=min(start-offset,262144);take(b);offset+=b
            if n:data[key]=(fmt,take(n));offset+=n
        assert sha.hexdigest()==SHA
        return data,ids

def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return tuple(x/math.sqrt(max(dot(a,a),1e-25)) for x in a)
def local(side,data,r):
    sign=1 if side=='R' else -1
    w=(-26,-213,544) if sign==1 else (-6,-186.63,514)
    axis=norm((.706,-.611,-.386) if sign==1 else (-.778,-.488,-.396))
    o=(w[0]+30*sign,w[1]-(27 if sign==1 else 23),w[2]-27)
    B=((cos*sign,0,sin),(0,1,0),(-sin*sign,0,cos))
    V=[]
    for x,z,my in struct.iter_unpack(*data[side+'v']):
        d=sub((1000*x/UNIT,-1000*my/UNIT,1000*z/UNIT),o)
        V.append(tuple(dot(d,b) for b in B))
    ix=struct.iter_unpack(*data[side+'i'])
    T=[(i,j,k) for (i,),(j,),(k,) in zip(ix,ix,ix)]
    r.update(wrist=w,forearm_axis=axis,origin=o,axes=B,vertices=len(V),triangles=len(T))
    return V,T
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
def main():
    assert not any((D/f).exists() for f in ['fists.png','cuts.png','probe.json'])
    data,report=read()
    gray=Image.new('RGB',(1152,836),'#1c2937')
    plate=Image.new('RGB',(1152,852),'#f2f5f9')
    gd=ImageDraw.Draw(gray);pd=ImageDraw.Draw(plate)
    font=ImageFont.load_default(size=16)
    for row,side in enumerate('RL'):
        r=report[side];V,T=local(side,data,r)
        for col,(label,eye) in enumerate([('dorsal',(-.32,-1,-.38)),('flexion',(.22,.14,-1)),('thumb',(.54,1,-.5))]):
            x=384*col;y=row*418
            gray.paste(view(V,T,eye),(x,y+32))
            gd.text((x+14,y+9),side+'    /    '+label,font=font,fill='#eef6fc')
        levels={}
        for col,(key,k,mid,probe,center) in enumerate([('front',2,-10.37,-10.3,18.6),('middle',1,-.23,-20.6,16.3),('return',2,-12.63,12.8,15.8)]):
            centers=[round(center-j*12.11,4) for j in range(4)]
            samples=[]
            for dt in [-3,-1.5,0,1.5,3]:
                t=round(mid+dt,4)
                ls=section(V,T,k,t)
                sample=dict(plane=t,rows=record(ls,probe,centers),wall=[outline(ls,x) for x in centers])
                samples.append(sample)
                if dt:continue
                x=384*col;y=row*426
                pd.text((x+13,y+10),f"{side}  /  {key}      {'YZ'[k-1]} = {t}",font=font,fill='#193348')
                def xy(a,b):return x+192+4.4*a,y+219-4.4*b
                for a,b,n in ls:
                    pd.line([xy(*a),xy(*b)],fill='#125272',width=2)
                for q in sample['rows']:
                    h=q['row']
                    pd.line([xy(-31,h),xy(31,h)],fill='#bdc8ce')
                    hits=q['x_triangle']
                    for (a,_),(b,_) in zip(hits[::2],hits[1::2]):
                        pd.line([xy(a,h),xy(b,h)],fill='#cc492c',width=2)
                for a in centers:
                    i,j=xy(a,probe)
                    pd.ellipse((i-3,j-3,i+3,j+3),fill='#1a2638')
                pd.text((x+15,y+399),'X > thumb     /    red = solid spans',font=font,fill='#193348')
            levels[key]=dict(normal='YZ'[k-1],x_index_to_little=centers,sections=samples)
        # Longitudinal profiles show where the returning centre lines run inside the palm.
        r['profiles']={}
        for a in [17.1,5.1,-7.0,-19.1]:
            ls=section([(p[1],p[0],p[2]) for p in V],T,1,a)
            r['profiles'][a]=[dict(z=z,y_triangle=cuts(ls,z)) for z in [-22.05,-18.05,-14.05,-10.05,-6.05]]
        r['levels']=levels
        print(side,len(V),len(T),flush=True)
        del V,T
    for name,img in [('fists',gray),('cuts',plate)]:
        with (D/(name+'.png')).open('xb') as output:img.save(output,'PNG')
    with (D/'probe.json').open('x',encoding='utf8') as f:
        json.dump(dict(glb_sha256=SHA,unit_mm=UNIT,pose='static crossed wrists',hands=report),f,indent=1)
if __name__=='__main__':main()
