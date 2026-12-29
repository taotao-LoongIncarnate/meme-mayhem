"""Clothed review only. From project root via the reviewed serial runner."""
from pathlib import Path
import os,sys,struct,json,zlib,hashlib,math,gc
assert __debug__ and os.environ.get("NEXT_FIGHTERS_SERIAL_ACTIVE")=="1"
for k in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","OMP_NUM_THREADS","BLIS_NUM_THREADS"):os.environ[k]="1"
import numpy as np

D=Path(__file__).resolve().parents[1]
P=D.parents[3]
G=P/'candidates/2b866e6d/game'
S=P/'.runs/next_fighters/motion/strike_5414d48c/.new'
C=P/'.runs/next_fighters/skill-forward-art/pro-reference'
H={'oath':'406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797',
'echo':'30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d',
'rain':'6a59cae831511d330d6ad8784358ebb2b41addfd8a37e3127e30d0deebfca7f0',
'ellie':'02bb24ff593a77ac19ae7083034ddd62fab0b089a161ead3d5eed38c6d8dba10',
'motion':'5414d48c195f79f7c9a03d9d85c72d817430bb0a97d35a7216adabb33df13c01'}
BASE={'894':'trajectory.tsv.894.0.json','594':'trajectory.tsv.594.0.json','1089':'trajectory.tsv.1089.0.json','wall':'final.tsv.wall_0_0.10.json'}
log={'source':{},'samples':{},'views':{}}
def read(path,key=None):
    data=path.read_bytes()
    h=hashlib.sha256(data).hexdigest()
    if key:assert h==H[key]
    log['source'][path.relative_to(P).as_posix()]=h
    return data
def matrix(a):return np.vstack([np.asarray(a).reshape(3,4),[0.,0.,0.,1.]])
def load(role):
    raw=read(G/'fighters'/(role+'.glb'),role)
    end=20+struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:end]);skin=g['skins'][0]
    bones=[g['nodes'][i]['name'] for i in skin['joints']]
    def arr(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v and 'sparse' not in a
        ar=np.frombuffer(raw,{5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*{'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']],end+8+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
        return ar/np.iinfo(ar.dtype).max if a.get('normalized') else ar
    ibm=arr(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).copy()
    cols=[[] for _ in range(6)];b=0;names=[]
    for i,p in enumerate(g['meshes'][0]['primitives']):
        a=p['attributes'];assert 'JOINTS_1' not in a and 'targets' not in p
        pos,n,j,w=[arr(a[k]) for k in ['POSITION','NORMAL','JOINTS_0','WEIGHTS_0']]
        tri=arr(p['indices']).astype('i4').reshape(-1,3)+b;b+=len(pos)
        for c,z in zip(cols,[pos,n,j,w,tri,np.full(len(tri),i,'i2')]):c.append(z)
        names.append(g['materials'][p['material']]['name'])
    x,n,j,w,t,mat=map(np.concatenate,cols)
    assert abs(w.sum(1)-1).max()<1e-4 and len(bones)==45
    return x.astype(float),n.astype(float),j,w,t,mat,bones,names,ibm

def skin(model,a):
    x,n,j,w,t,mat,bones,names,ibm=model
    world=matrix(a['skeleton_to_world'])
    assert len(set(a['names']))==45 and set(a['names'])==set(bones)
    m=np.stack([matrix(a['m'][a['names'].index(k)]) for k in bones])
    local=np.linalg.inv(world)@m
    err=abs(local-np.array([matrix(a['pose'][k]) for k in bones])@ibm).max()
    assert err<1e-4
    out=np.empty_like(x);nn=np.empty_like(n)
    for i in range(0,len(x),4096):
        z=slice(i,i+4096)
        a0=np.einsum('ijkl,ij->ikl',local[j[z],:3],w[z])
        lin=a0[:,:,:3]
        out[z]=np.einsum('ijk,ik->ij',lin,x[z])+a0[:,:,3]
        cof=np.cross(lin[:,:,[1,2,0]],lin[:,:,[2,0,1]],axis=1)
        nn[z]=unit(np.einsum('ijk,ik->ij',cof,n[z]))
    return out,nn,world,float(err)

def professional(role):
    import io
    source=C/role/'assembly.npz'
    def xyz(a):return a[:,[0,2,1]]*np.array([1,1,-1],'f4')
    with np.load(io.BytesIO(read(source,role)),allow_pickle=False) as z:
        keys=sorted(int(s[1:]) for s in z.files if s.startswith('v') and s[1:].isdigit())
        assert keys and keys==list(range(len(keys)))
        return [(xyz(z[f'v{i}']),xyz(z[f'n{i}']),z[f'f{i}']) for i in keys]

def views(tag,parts,bones,H0,full=True):
    neck,pelvis,knee,foot=[np.array(bones[k]) for k in ['neck','pelvis','shin.R','foot.R']]
    mid=(neck+pelvis)*.5
    def tile(key,center,scale,angle,elev=0):
        s=H0*scale;t=math.radians(angle);p=math.radians(elev)
        z=np.array([math.sin(t)*math.cos(p),math.sin(p),math.cos(t)*math.cos(p)])
        x=np.array([math.cos(t),0,-math.sin(t)])
        axes=np.stack([x,np.cross(z,x),z],axis=1);size=816
        depth=np.full(size*size,-np.inf);norm=np.zeros((size*size,3))
        for v,n,f in parts:
            for i in range(0,len(f),4200):draw_block(v,n,f[i:i+4200],center,axes,s,20,size,depth,norm,None)
        rgb=finish(depth,norm,None,s,size)
        name=tag+'-'+key+'.png'
        log['views'][name]=dict(center=center.tolist(),span=s,axes=axes.tolist(),actual_sha256=save(outdir/name,rgb))
    tile('front',mid+np.array([0,.090,0])*H0,.83,-27,4)
    tile('back',mid+np.array([0,.07,0])*H0,.79,-149,8)
    tile('leg',pelvis*.48+foot*.52,.82,-61,4)
    tile('boot',foot*.68+knee*.32,.47,-82,2)
    tile('hip',pelvis*.62+knee*.38,.615,-137,-3)
    if full:
        v=parts[0][0];lo=v.min(0);hi=v.max(0)
        tile('all',(lo+hi)/2,1.59,-41,3)
    print('completed',tag,flush=True)

def unit(x):return x/np.maximum(1e-10,np.linalg.norm(x,axis=-1,keepdims=True))
def chunk(s,b):return struct.pack('>I',len(b))+s+b+struct.pack('>I',zlib.crc32(s+b))
def save(f,rgb):
    n=len(rgb);assert rgb.shape==(n,n,3)
    h=hashlib.sha256()
    with f.open('xb') as fp:
        def emit(data):
            count=fp.write(data)
            assert count==len(data)
            h.update(data)
        emit(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0)))
        emit(chunk(b'IDAT',zlib.compress(b''.join(bytes([0])+a.tobytes() for a in rgb),3))+chunk(b'IEND',b''))
    return h.hexdigest()
def draw_block(pos,norm,tri,center,axes,span,clip,size,D,N,A):
    ids,idx=np.unique(tri.ravel(),return_inverse=True);ix=idx.reshape(-1,3)
    cam=(pos[ids]-center)@axes
    ok=(abs(cam[:,:2])<span*.62).all(1)&(abs(cam[:,2])<clip)
    take=ok[ix].any(1)
    if not take.any():return
    ix=ix[take];tri=tri[take]
    xy=cam[:,:2]*[size/span,-size/span]+(size-1)*.5
    lo=np.maximum(np.ceil(xy[ix].min(1)).astype(int),0)
    hi=np.minimum(np.floor(xy[ix].max(1)).astype(int),size-1)
    wh=np.maximum(0,hi-lo+1);count=wh.prod(1);ends=count.cumsum()
    for start in range(0,int(ends[-1]),12000):
        off=np.arange(start,min(start+12000,ends[-1]))
        i=ends.searchsorted(off,side='right');offset=off-ends[i]+count[i]
        u,v=lo[i].T;u+=offset%wh[i,0];v+=offset//wh[i,0]
        p,q,r=xy[ix[i]].transpose(1,2,0);ax,ay=q-p;bx,by=r-p;den=ax*by-ay*bx
        u0=u-p[0];v0=v-p[1];good=abs(den)>1e-10;den[~good]=1
        l=(u0*by-v0*bx)/den;h=(ax*v0-ay*u0)/den
        ok=good&(l>=-1e-8)&(h>=-1e-8)&(l+h<=1+1e-8)
        pix=(u+size*v)[ok];bc=np.stack((1-l-h,l,h),1)[ok];i=i[ok]
        z=(bc*cam[ix[i],2]).sum(1)
        np.maximum.at(D,pix,z);win=D[pix]==z
        pix=pix[win];i=i[win];bc=bc[win]
        if len(pix)==0:continue
        N[pix]=unit(np.einsum('ij,ijk->ik',bc,norm[tri[i]]))@axes
        if A is not None:
            corners=xy[ix[i]];sides=corners[:,[1,2,0]]-corners[:,[2,0,1]]
            double=abs(sides[:,0,0]*sides[:,1,1]-sides[:,0,1]*sides[:,1,0])
            dist=bc*double[:,None]/np.maximum(1.e-9,np.linalg.norm(sides,axis=2))
            A[pix]=np.clip(1.34-dist.min(1),0,.78)
def finish(D,N,A,span,size):
    D=D.reshape(size,size);oc=np.zeros(D.shape,np.float32)
    with np.errstate(invalid='ignore'):
        for factor in (.008,.024,.052):
            rad=max(2,round(factor*size))
            for dy,dx in [(0,1),(1,0),(-1,0),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
                y,x=rad*dy,rad*dx
                for k in range(max(-y,0),min(size,size-y),32):
                    j=min(k+32,size,size-y)
                    a=slice(k+y,j+y),slice(max(x,0),min(x+size,size))
                    b=slice(k,j),slice(max(-x,0),min(-x+size,size))
                    d=(D[a]-D[b])/(factor*span)
                    oc[b]+=np.where((d>.12)&(d<4),np.minimum(d-.12,1)*(1-d/4),0)/24
    rgb=np.full((size*size,3),[31,42,54],np.uint8)
    light=unit([-.62,.72,.66]);assert np.isfinite(D).any()
    for start in range(0,size*size,16000):
        ids=start+np.flatnonzero(np.isfinite(D.ravel()[start:start+16000]))
        normal=N[ids];normal*=np.where(normal[:,2:3]<0,-1.,1.)
        key=np.maximum(0.,(normal@light+.20)/1.2)
        rim=np.maximum(0.,normal@unit([.94,.43,-.30]))**2
        spec=np.maximum(0.,normal@unit(light+[0,0,1]))**22
        intensity=np.clip((.16+.66*key+.17*rim+.08*spec)*(1-1.38*oc.ravel()[ids]).clip(.35,1),0,1)**.65
        col=np.array([25,36,48])+intensity[:,None]*[221,208,185]
        if A is not None:col=col*(1-A[ids,None])+[11.,52.,61.]*A[ids,None]
        rgb[ids]=np.clip(col,0,255).astype('u1')
    return rgb.reshape(size//2,2,size//2,2,3).mean((1,3)).astype('u1')

def norms(a):return np.linalg.norm(a,axis=-1)
def geom(x,t):
    a,b,c=x[t].transpose(1,0,2);g=np.cross(b-a,c-a)
    return unit(g),norms(g)/2,np.stack([norms(b-a),norms(c-b),norms(a-c)],1)
def xyzmm(a):return (np.asarray(a)*1000).round(3).tolist()
def segment(s,e,tri):
    a,b,c=tri.transpose(1,0,2)
    dot=lambda a,b:np.einsum('ij,ij->i',a,b)
    d=e-s;v=c-a;u=b-a;h=np.cross(d,v);det=dot(u,h)
    valid=abs(det)>1e-14;det=np.where(valid,det,1.)
    q=np.cross(s-a,u);beta=dot(s-a,h)/det;gamma=dot(d,q)/det;lam=dot(v,q)/det
    margin=np.minimum.reduce([beta,gamma,1-beta-gamma,lam,1-lam])
    return valid&(margin>1e-5),s+lam[:,None]*d
def cut(x,t,l,r=None):
    same=r is None
    if same:r=l
    a=x[t[l]];b=x[t[r]]
    lo=a.min(1);hi=a.max(1);low=b.min(1);high=b.max(1)
    ia=np.flatnonzero(((hi>=low.min(0))&(lo<=high.max(0))).all(1))
    ib=np.flatnonzero(((high>=lo.min(0))&(low<=hi.max(0))).all(1))
    if not len(ia) or not len(ib):return {}
    out={};order=ib[low[ib,1].argsort()];ia=ia[hi[ia,1].argsort()]
    for i in range(0,len(ia),32):
        rows=ia[i:i+32]
        cols=order[:np.searchsorted(low[order,1],hi[rows,1].max(),side='right')]
        cols=cols[high[cols,1]>=lo[rows,1].min()]
        for j in range(0,len(cols),512):
            k=cols[j:j+512]
            u,v=np.where(((hi[rows,None]>=low[k])&(lo[rows,None]<=high[k])).all(2))
            u=rows[u];v=k[v]
            good=~(t[l[u],:,None]==t[r[v],None,:]).any((1,2))
            if same:good&=l[u]<r[v]
            u=u[good];v=v[good]
            if not len(u):continue
            for f,g in ((a[u],b[v]),(b[v],a[u])):
                for k0 in range(3):
                    hit,xyz=segment(f[:,k0],f[:,(k0+1)%3],g)
                    for h in np.flatnonzero(hit):
                        out[int(l[u[h]]),int(r[v[h]])]=xyz[h]
    return out

def audit(model,y,nn,world,b,role,rest):
    x,n,j,w,t,mat,bones,names,ibm=model
    dom=np.array(bones)[j[np.arange(len(j)),w.argmax(1)]]
    def weight(k):
        return (w*(j==bones.index(k))).sum(1)
    info={'bands':{},'support':{},'cross':{}}
    if y is not x:
        for k in ['shin.R','shin.L','thigh.R','thigh.L','upper_arm.R','forearm.R','neck','pelvis','upper_arm.L','forearm.L']:
            band=(weight(k)>.05)&(weight(k)<.95)
            ids=np.where(band[t].any(1))[0]
            if not len(ids):continue
            f=t[ids];g0,a0,e0=geom(x,f);g,a,e=geom(y,f)
            scale=(e/np.maximum(e0,1e-10)).max(1);ratio=np.divide(a,a0,out=np.ones_like(a),where=a0>=1e-14)
            opp=(g*unit(nn[f].mean(1))).sum(1)<-.15
            worst=int(np.argmin(ratio));ii=int(ids[worst])
            info['bands'][k]=dict(vertices=int(band.sum()),faces=len(ids),stretch=int((scale>1.8).sum()),pinch=int((ratio<.45).sum()),opposed=int(opp.sum()),areaP05=round(float(np.quantile(ratio,.05)),5),restPinchShare=round(float(a0[ratio<.45].sum()/a0.sum()),5),worst=dict(id=ii,mat=names[mat[ii]],rest_area_mm2=float(a0[worst]*1e6),area_mm2=float(a[worst]*1e6),center_mm=xyzmm(y[t[ii]].mean(0))))
    for side in ['R','L']:
        hip,knee,ankle=[b[k+'.'+side] for k in ['thigh','shin','foot']]
        flex=180-np.rad2deg(np.arccos(np.clip(unit(hip-knee)@unit(ankle-knee),-1,1)))
        shoe=np.isin(dom,['foot.'+side,'toe.'+side])
        floor=x[shoe,1].min();sole=y[shoe&(x[:,1]<floor+.006)]
        sw=sole@world[:3,:3].T+world[:3,3]
        info['support'][side]=dict(flex_deg=round(float(flex),2),sole_vertices=len(sole),sole_min_max_world_y_mm=xyzmm([sw[:,1].min(),sw[:,1].max()]),lowest_all_world_mm=xyzmm((y[shoe]@world[1,:3]+world[1,3]).min()),sole_mid_xz=xyzmm((sw.min(0)+sw.max(0))[[0,2]]/2))
    info['pelvis_world_mm']=xyzmm(world[:3,:3]@b['pelvis']+world[:3,3])
    cloth=4 if role=='oath' else 5
    for side in ['R','L']:
        belt=np.isin(dom,['thigh.'+side,'shin.'+side,'foot.'+side])
        ids=np.where((mat==cloth)&belt[t].any(1))[0]
        # Largest component by GLB indices within this mask; disconnected trims excluded.
        parent=np.arange(len(x));f=t[ids]
        while True:
            q=parent[f];v=q.min(1)
            if (q==v[:,None]).all():break
            np.minimum.at(parent,q,v[:,None]);parent=parent[parent]
        group=parent[f[:,0]]
        main=ids[group==np.bincount(group).argmax()]
        hits=cut(y,t,main)
        if y is x:rest[side]=set(hits)
        new=[p for p in hits if p not in rest[side]]
        note=dict(faces=len(main),selected=len(ids),strict=len(hits),absent_at_rest=len(new))
        if new:
            z=np.array([hits[p] for p in new])
            note.update(box_mm=xyzmm([z.min(0),z.max(0)]),samples=[(p,xyzmm(hits[p])) for p in new[:4]])
        info['cross'][side]=note
    if role=='echo':
        hand=np.isin(dom,['hand.R','fingers.R','thumb.R']);leg=np.isin(dom,['thigh.R','shin.R'])
        l=np.flatnonzero((mat==0)&hand[t].all(1));r=np.flatnonzero((mat==5)&leg[t].all(1))
        info['handVsThigh']=[len(l),len(r),len(cut(y,t,l,r))]
    return info

def run():
    read(G/'visual/fighter_motion.gd','motion')
    poses={k:json.loads(read(S/file)) for k,file in BASE.items()}
    outdir.mkdir(exist_ok=False)
    for role,b in [('rain',[[0,1.291,.015],[0,.821,.019],[-.076,.468,.025],[-.066,.077,.004]]),('ellie',[[0,.942,-.002],[0,.667,-.001],[-.047,.376,0],[-.047,.086,-.006]])]:
        views(role,professional(role),dict(zip(['neck','pelvis','shin.R','foot.R'],b)),b[0][1],False);gc.collect()
    for role,steps in [('oath',['894','wall']),('echo',['594','1089'])]:
        model=load(role);x,n,j,w,t,mat,bones,names,ibm=model
        rest={};base={k:a[:3,3] for k,a in zip(bones,np.linalg.inv(ibm))}
        for step in ['rest',*steps]:
            tag=role+'-'+step
            if step=='rest':
                y,nn,world,b,rec=x,n,np.eye(4),base,{}
            else:
                z=poses[step];a=z[role];assert z['oath_seat']==0 and a['role']==role
                y,nn,world,err=skin(model,a);b={k:matrix(v)[:3,3] for k,v in a['pose'].items()}
                rec=dict(step=z['step'],state=a['state'],face=a['face'],frame=a['frame'],freeze=z['freeze'],bind_err=err,source=BASE[step])
            rec.update(audit(model,y,nn,world,b,role,rest))
            log['samples'][tag]=rec
            views(tag,[(y,nn,t)],b,float(base['neck'][1]))
            del y,nn
            gc.collect()
        del model,x,n,j,w,t,mat,bones,ibm
        gc.collect()
    with (outdir/'report.json').open('x',encoding='utf-8') as f:json.dump(log,f,ensure_ascii=False,indent=1)
outdir=D/'tiles'
if __name__=='__main__':run()
