"""CPU depth comparison from two evaluated .blend scenes with identical matrices."""
import sys,json,zlib,struct,bpy as b,numpy as np,math
from pathlib import Path
A=Path(__file__).resolve().parent
P=A.parents[2];sys.path.insert(0,str(A))
from forms import rot,pack
k='04';D=A/k/'revised'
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
                gray[pix[draw]]=np.clip(99+138*val[draw],44,241)
    return gray.reshape(H,W).astype('uint8')

def draw(fn):
    b.ops.wm.open_mainfile(filepath=str(fn),load_ui=False)
    dg=b.context.evaluated_depsgraph_get()
    m={};zero={};regions={}
    for ob in b.context.scene.objects:
        if ob.type!='MESH' or ob.name=='Seamless':continue
        ev=ob.evaluated_get(dg);mesh=ev.data
        p=np.empty((len(mesh.vertices),3),'f4');mesh.vertices.foreach_get('co',p.ravel())
        tr=np.empty((len(mesh.loop_triangles),3),'i4');mesh.loop_triangles.foreach_get('vertices',tr.ravel())
        x,y,z=p[tr].transpose(1,0,2)
        null=(np.cross(y-x,z-x)==0).all(1)
        if null.any():
            mat=np.empty(len(tr),'i4');mesh.loop_triangles.foreach_get('material_index',mat)
            zero[ob.name]={mesh.materials[i].name:int(sum(null&(mat==i))) for i in np.unique(mat[null])}
        group=int(ob.name[:2])
        if group not in (15,17,19,20,21,10,11,22,23):continue
        n=np.empty_like(p);mesh.vertices.foreach_get('normal',n.ravel())
        m.setdefault(group,[]).append((p[:,[0,2,1]]*[1,1,-1],n[:,[0,2,1]]*[1,1,-1],tr,ob.name))
        if group in (15,17,19,20,21):
            edges=np.sort(np.concatenate([tr[:,[i,(i+1)%3]] for i in range(3)]),axis=1)
            ec=len(np.unique(edges[:,0].astype('i8')*len(p)+edges[:,1]))
            regions[ob.name]={'vertices':len(p),'euler':len(p)-ec+len(tr),'min_z':float(p[:,2].min())}
    def shot(indices,deg,center,span,w,h):
        return raster([obj for group in indices for obj in m[group]],rot('Y',math.radians(deg)),(w,h),pack(np.array([center]))[0],span*.00238)
    upper=np.hstack([shot([15],3,(-32,-78,606),124,518,340),shot([17],123,(94,70,582),182,340,340),shot([10,11,21,22,23,19,20],-135,(-6,15,410),178,506,340)])
    lower=np.hstack([shot([20],-6,(-186,35,215),200,536,352),shot([20],147,(-169,34,212),218,422,352),shot([19],0,(183,-37,292),217,406,352)])
    return upper,lower,dict(original_or_candidate=fn.name,zero_area=zero,topology=regions)
o,l,stats=draw(P/'art/maquettes/bolt/Bolt.blend')
n,r,result=draw(D/'Bolt.blend')
assert stats['zero_area']==result['zero_area']
for key in stats['topology']:
    for tag in ['vertices','euler']:assert stats['topology'][key][tag]==result['topology'][key][tag]
(D/'baseline.json').write_text(json.dumps(dict(original=stats,candidate=result),ensure_ascii=False,indent=2),'utf8')
for name,old,new in [('shoulder_hip',o,n),('knees_calves',l,r)]:
    assert old.std()>10 and new.std()>10 and np.any(old!=new)
    save(D/(name+'.png'),np.vstack([old,np.full((5,old.shape[1]),155,'u1'),new]))
print(stats)
