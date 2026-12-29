import sys, json, struct, hashlib, math
from pathlib import Path
from PIL import Image, ImageFont, ImageDraw
import numpy as np
A=Path(__file__).resolve().parent
P=A.parents[2]
T=P/'.runs/next_fighters/maquette_faces'
cfg=json.loads((P/'design/角色交接配置.json').read_text('utf-8-sig'))
board=(P/'design/角色交接看板.md').read_text('utf-8-sig')
items={}
for k,r in cfg.items():
    if not r.get('手办目录'):continue
    assert r['路线']=='静态' and '/'+k+'/美术验收.json' in board
    path={'02':'art/maquette_refinements/02','14':'art/maquette_refinements/14/v3'}.get(k,r['手办目录'])
    names=r['正式文件']
    g=next(x for x in names if x.endswith('.glb'))
    f='YuTao_Portrait.png' if k=='02' else next(x for x in names if 'Portrait' in x or 'Detail' in x)
    items[k]=(P/path/g,P/path/f)
assert len(items)==18
def load(g):
    fp=g.open('rb')
    n=struct.unpack('<4sIII4s',fp.read(20))[3]
    d=json.loads(fp.read(n))
    return d,28+n


from PIL import ImageOps
def thumb(k):
    with Image.open(items[k][1]) as im:
        if k=='02': im=im.crop((0,0,600,628))
        return ImageOps.contain(im.convert('RGB'),(280,280))
if __name__=='__main__' and 'source' in sys.argv:
    out=Image.new('RGB',(1680,900),'#17212b')
    for i,k in enumerate(items):
        x=i%6*280;y=i//6*300
        out.paste(thumb(k),(x,y)); ImageDraw.Draw(out).text((x+12,y+282),k)
    out.save(T/'overview.png')

import re, time
def rot(axis,a):
    c,s=math.cos(a),math.sin(a)
    i,j={'X':(1,2),'Y':(2,0),'Z':(0,1)}[axis]
    m=np.eye(3)
    m[i,i]=m[j,j]=c;m[i,j]=-s;m[j,i]=s
    return m
def upright(g):
    s=(g.parent/'sculpt.py').read_text('utf-8-sig')
    line=next(x for x in s.splitlines() if x.strip().startswith(('head=pose(','xf=pose((0,-9.1,733.5)')))
    m=np.eye(3)
    for axis,a in re.findall(r"'([XYZ])',([.\d-]+)",line):
        m=m@rot(axis,float(a))
    assert abs(np.linalg.det(m)-1)<1e-6 and len(re.findall(r"'([XYZ])'",line))==3
    return np.array([[1,0,0],[0,0,1],[0,-1,0]])@m@np.array([[1,0,0],[0,0,-1],[0,1,0]]),line.strip()
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024**2),b''):h.update(block)
    return h.hexdigest()
# From each GLB, use exact position, normal and index accessors. No weld, smoothing or repair.
def read(g):
    d,base=load(g)
    buf=np.memmap(g,mode='r',dtype='u1')
    assert not d.get('skins') and not d.get('animations')
    assert sorted(d['scenes'][0]['nodes'])==list(range(len(d['meshes'])))
    def attr(i):
        a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
        width={'SCALAR':1,'VEC3':3}[a['type']]
        dt=np.dtype({5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        off=base+v.get('byteOffset',0)+a.get('byteOffset',0)
        return np.ndarray((a['count'],width),dt,buf,off,(v.get('byteStride',dt.itemsize*width),dt.itemsize))
    out=[]
    for node in sorted(d['nodes'],key=lambda x:x['mesh']):
        assert not set(node).intersection(['matrix','rotation','scale','children'])
        tr=np.array(node.get('translation',[0,0,0]),np.float32)
        m=d['meshes'][node['mesh']];pts=[];faces=[];norm=[];start=0
        for p in m['primitives']:
            assert p.get('mode',4)==4
            a=p['attributes']
            v=attr(a['POSITION'])+tr
            pts.append(v);norm.append(attr(a['NORMAL']))
            faces.append(attr(p['indices']).reshape(-1,3).astype('i4')+start)
            start+=len(v)
        out.append((np.concatenate(pts),np.concatenate(norm),np.concatenate(faces),node['name']))
    return out
def raster(meshes,R,sz,center,span,flat=False):
    # Orthographic single-sample Z buffer. Use both sides for diagnosis. No denoising.
    W,H=sz
    R=np.asarray(R,np.float32);ctr=np.asarray(center,np.float32)
    depth=np.full(W*H,-np.inf,np.float32); gray=np.zeros(W*H,np.float32)+36
    light=np.array([-.53,.64,.557],np.float32)
    for pts,norm,faces,name in meshes:
        scr=((pts-ctr)@R)*np.float32(H/span)
        x,y,z=scr.T
        x+=W/2-.5;y*=-1;y+=H/2-.5
        lum=(norm@R)@light
        for a in range(0,len(faces),24000):
            fs=faces[a:a+24000]
            u,v,w=fs.T
            x0=x[u];y0=y[u];x1=x[v];y1=y[v];x2=x[w];y2=y[w]
            lx=np.maximum(0,np.ceil(np.minimum(np.minimum(x0,x1),x2))).astype('i4')
            ly=np.maximum(0,np.ceil(np.minimum(np.minimum(y0,y1),y2))).astype('i4')
            nx=np.minimum(W-1,np.floor(np.maximum(np.maximum(x0,x1),x2))).astype('i4')+1-lx
            ny=np.minimum(H-1,np.floor(np.maximum(np.maximum(y0,y1),y2))).astype('i4')+1-ly
            dx=x1-x0;dy=y1-y0;ex=x2-x0;ey=y2-y0
            det=dx*ey-dy*ex
            cnt=np.where((nx>0)&(ny>0)&(abs(det)>1.e-10),nx*ny,0)
            ids=np.flatnonzero(cnt)
            if not len(ids):continue
            if flat:
                normals=np.cross(pts[v]-pts[u],pts[w]-pts[u])@R
                L=normals@light/np.maximum(1.e-18,np.linalg.norm(normals,axis=1))
            ends=np.cumsum(cnt)
            for batch in np.split(ids,np.flatnonzero(np.diff(ends[ids]//240000))+1):
                if not len(batch):continue
                count=cnt[batch]
                it=np.repeat(batch,count)
                idx=np.arange(len(it),dtype='i4')-np.repeat(np.cumsum(count,dtype='i4')-count,count)
                px=lx[it]+idx%nx[it];py=ly[it]+idx//nx[it]
                rx=px.astype('f4')-x0[it];ry=py.astype('f4')-y0[it]
                b=(rx*ey[it]-ry*ex[it])/det[it]
                c=(ry*dx[it]-rx*dy[it])/det[it]
                inside=(b>=-2e-6)&(c>=-2e-6)&(b+c<=1.000002)
                if not inside.any():continue
                pix=(py*W+px)[inside];it=it[inside];b=b[inside];c=c[inside]
                i,j,k=fs[it].T
                d=(1-b-c)*z[i]+b*z[j]+c*z[k]
                np.maximum.at(depth,pix,d)
                draw=(depth[pix]==d)
                val=L[it] if flat else (1-b-c)*lum[i]+b*lum[j]+c*lum[k]
                gray[pix[draw]]=np.clip(99+138*val[draw],44,241)
    return Image.fromarray(gray.reshape(H,W).astype('uint8')).convert('RGB'),depth.reshape(H,W)*span/H
def bounds(ms):
    lo=np.min([m[0].min(0) for m in ms],axis=0)
    hi=np.max([m[0].max(0) for m in ms],axis=0)
    return (hi+lo)/2,hi-lo
def topo(mesh):
    pts,n,faces,label=mesh
    edges=np.sort(np.concatenate([faces[:,[i,(i+1)%3]] for i in range(3)]),axis=1)
    _,count=np.unique(edges[:,0].astype('i8')*len(pts)+edges[:,1],return_counts=True)
    p,q,r=pts[faces].transpose(1,0,2)
    ns=np.cross(q-p,r-p)
    return dict(vertices=len(pts),triangles=len(faces),boundary_edges=int(sum(count==1)),overused_edges=int(sum(count>2)),
          zero_area=int(sum((ns==0).all(1))),euler=len(pts)-len(count)+len(faces))
def row(ims):
    o=Image.new('RGB',(sum(i.width for i in ims),max(i.height for i in ims)), '#242424')
    x=0
    for i in ims:o.paste(i,(x,0));x+=i.width
    return o
def shoes(m):
    return {str(i)+' '+s:round(float(1000*p[:,1].min()),3) for i,(p,n,f,s) in enumerate(m)}


ends=dict(zip(items,[5,6,7,8,14,8,9,14,10,11,17,9,11,12,17,13,19,15]))
def inspect(k):
    t0=time.monotonic()
    g,p=items[k]; dest=A/k;dest.mkdir(exist_ok=True)
    m=read(g);R,pose=upright(g)
    center,size=bounds(m);half=m[:ends[k]];face=m[:1]
    fctr,fsize=bounds(face);span=np.max(fsize)*1.18
    angles=(0,-39,90,180)
    # Keep magnification constant across the four projections; only recenter X.
    w,h=340,450
    scales=[]; cams=[]
    for angle in angles:
        B=rot('Y',math.radians(angle));bx=B[:,0].astype('f4')
        xs=[(v-center)@bx for v,n,f,s in m]
        x0=min(x.min() for x in xs);x1=max(x.max() for x in xs)
        scales.append(max(size[1],(x1-x0)*h/w)*1.06);cams.append((B,center+bx*(x0+x1)*.5))
    body=row([raster(m,B,(w,h),c,max(scales))[0] for B,c in cams])
    body.save(dest/'body.png')
    print(k,'body',round(time.monotonic()-t0,2),flush=True)
    panes=[]
    for i,(parts,a,flat) in enumerate([(half,0,False),(half,-39,False),(half,90,False),(face,0,True),(face,39,True)]):
        panel,depth=raster(parts,R@rot('Y',math.radians(a)),(272,272),fctr,span,flat)
        panes.append(panel)
        if i==3:np.save(T/(k+'-face.npy'),depth)
    row(panes).save(dest/'head.png')
    orig=[g,p,g.parent/'sculpt.py']
    art=[]
    for name in cfg[k]['正式文件']:
        if name.endswith(('Views.png','Studio.png')) or name in ('Front.png','Back.png','ThreeQuarter.png','Profile.png'):
            q=g.parent/name;orig.append(q)
            with Image.open(q) as im:art.append(ImageOps.contain(im.convert('RGB'),(896,434)))
    row(art).save(dest/'source.png')
    result=dict(source=g.relative_to(P).as_posix(),name=cfg[k]['姓名'],pose=pose,face=topo(m[0]),height_mm=round(float(size[1]*1000),2),face_span_mm=round(float(span*1000),3),
        head_parts=[o[3] for o in half],minimum_y_mm=shoes(m),sha256={i.name:sha(i) for i in orig})
    result['hash_in_original_report']=result['sha256'][g.name] in (g.parent/cfg[k]['校验报告']).read_text('utf-8-sig').lower()
    (dest/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
    print(k,'done',round(time.monotonic()-t0,2),result['face'],flush=True)
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k in items:inspect(k)
