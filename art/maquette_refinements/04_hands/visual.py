import sys,struct,json,numpy as np,math,zlib
from pathlib import Path
B=Path(__file__).resolve().parent
old=B.parent/'face_audit'/'04'
T=B.parents[2]/'.runs/next_fighters/maquette_faces'
def read(fn):
    buf=fn.read_bytes();size=struct.unpack_from('<I',buf,12)[0];base=28+size
    d=json.loads(buf[20:20+size])
    def attr(i):
        a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
        dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        assert 'byteStride' not in v
        return np.ndarray((a['count'],3) if a['type']=='VEC3' else (a['count']//3,3),dt,buf,base+v.get('byteOffset',0)+a.get('byteOffset',0))
    return d,attr
def unpack(v):return v[:,[0,2,1]]*[1/.00238,-1/.00238,1/.00238]
def packed(v):return v[:,[0,2,1]]*[1,1,-1]
def obj(fn):
    d,attr=read(fn);m={0:[],1:[]}
    for node in d['nodes']:
        if node['name'][:2] not in ['15','16','17','18']:continue
        h=int(node['name'][:2])>=17
        for pr in d['meshes'][node['mesh']]['primitives']:
            p=attr(pr['attributes']['POSITION'])/.00238;n=attr(pr['attributes']['NORMAL']);t=attr(pr['indices'])
            t=t[(((p[:,0]>118)&(p[:,1]>565)) if h else (p[:,1]<502))[t].any(1)]
            m[h].append((p,n,t,'skin'))
    return m

def save(path,arr):
    h,w=arr.shape
    def chunk(tag,data):return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
    stream=zlib.compress(b''.join(b'\x00'+bytes(line) for line in arr))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+chunk(b'IDAT',stream)+chunk(b'IEND',b''))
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
                d=((1-b-c)*z[i]+b*z[j]+c*z[k]).astype('f4')
                np.maximum.at(depth,pix,d)
                draw=(depth[pix]==d)
                val=L[it] if flat else (1-b-c)*lum[i]+b*lum[j]+c*lum[k]
                gray[pix[draw]]=np.clip(131+109*val[draw],36,244)
    return gray.reshape(H,W).astype('uint8')


def views(fn,out,w=460,height=566):
    data=obj(fn)
    for h in (0,1):
        ctr=np.array([155,622,-70]) if h else np.array([-155,439,111])
        def shot(deg):
            s,c=np.sin(np.deg2rad(deg)),np.cos(np.deg2rad(deg))
            return raster(data[h],[[c,0,s],[0,1,0],[-s,0,c]],(w,height),ctr,103 if h else 111)
        im=np.hstack([shot(a) for a in ([0,90,180,30,-90,-48] if h else [180,-90,0,145,90,-32])])
        save(out.with_name(out.name+('_L' if h else '_R')+'.png'),np.vstack([im[:,:3*w],im[:,3*w:]]))
if __name__=='__main__':
    if sys.argv[-1]=='old':views(old/'ready'/'Bolt.glb',B/'rejected',310,380)
    if sys.argv[-1]=='new':views(B/'Bolt.glb',B/'clay',650,790)
