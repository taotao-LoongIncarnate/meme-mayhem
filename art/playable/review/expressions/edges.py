"""Restricted follow-up. Classify returns, head-local elevation and camera coverage. No image output."""
from pathlib import Path
import os,sys,struct,json,hashlib,math
assert __debug__ and os.environ.get("NEXT_FIGHTERS_SERIAL_ACTIVE")=="1" and len(sys.argv)==1
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import numpy as np
D=Path(__file__).resolve().parent;P=D.parents[3]
assert D==P/'art/playable/review/expressions'
src=D/'inputs.json'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(src.read_bytes())=='a286a96f0d8238f2b03fbe8a156094b112d6d3dc9631ff75e1ce9b98a95e4508'
pins=json.loads(src.read_bytes())
def read(k):
    path,key=pins[k];p=P/path
    assert p.stat().st_size<6500000
    b=p.read_bytes();assert sha(b)==key
    return b
def M(a):return np.vstack((np.asarray(a).reshape(3,4),[0,0,0,1]))
def xyz(x,m):return x@m[:3,:3].T+m[:3,3]
def apply(x,j,w,mat):
    v=np.zeros_like(x,dtype=float)
    for i in range(4):
        ok=w[:,i]>0
        m=mat[j[ok,i]]
        v[ok]+=(np.einsum('ijk,ik->ij',m[:,:3,:3],x[ok])+m[:,:3,3])*w[ok,i,None]
    return v
def islands(t,n):
    ids=np.arange(n)
    for _ in range(48):
        k=ids[t].min(1);np.minimum.at(ids,t.ravel(),k.repeat(3));ids=ids[ids]
        if (ids[t]==ids[t[:,0],None]).all():break
    return ids[t[:,0]]
# Skin, sclera, iris, tooth, mouth, lens, rim, upper, lower, liner, other.
tags=['bg','skin','white','iris','tooth','mouth','lens','wire','upper','lower','liner','other']
def actor(role):
    data=read(role)
    n=struct.unpack_from('<I',data,12)[0];g=json.loads(data[20:20+n])
    s=g['skins'][0];names=[g['nodes'][i]['name'] for i in s['joints']]
    def arr(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v and 'sparse' not in a
        b=np.frombuffer(data,{5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*{'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']],n+28+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
        return b/np.iinfo(b.dtype).max if a.get('normalized') else b
    ib=arr(s['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float)
    chunks=[];num=0
    echo=role=='echo';base=1.50 if echo else 1.64
    for i,p in enumerate(g['meshes'][0]['primitives']):
        a=p['attributes'];x,j,w=[arr(a[k]) for k in ('POSITION','JOINTS_0','WEIGHTS_0')]
        t=arr(p['indices']).reshape(-1,3).astype(np.int32)
        kind=np.full(len(t),11,'u1')
        if i==0:kind[:]=1
        if echo and i==3:kind[:]=6
        if echo and i==4:
            ctr=x[t].mean(1)
            kind[(ctr[:,1]>1.58)&(ctr[:,1]<1.74)&(np.abs(ctr[:,0])<.14)&(ctr[:,2]>.145)]=7
        if echo and i in (0,1):
            group=islands(t,len(x))
            for k in np.unique(group):
                row=group==k
                pt=x[t[row].ravel()]
                lo=pt.min(0);hi=pt.max(0)
                if hi[1]<1.50 or lo[2]<.06:continue
                if i==0:
                    if 600<=row.sum()<=800 and hi[1]<1.65:kind[row]=5
                elif hi[1]<1.64:kind[row]=4
                elif row.sum()==414 or (hi[0]-lo[0]>.080 and hi[0]-lo[0]<.095):kind[row]=2
                elif row.sum()==144 or (hi[2]<.18 and hi[0]-lo[0]<.032 and lo[1]>1.65):kind[row]=3
                else:kind[row]=7
                if i==1:notes['echo_parts'].append([int(row.sum()),tags[int(kind[row][0])],(lo*1000).round(1).tolist(),(hi*1000).round(1).tolist()])
        if echo and i==2:
            is_lid=np.isin(j,[names.index('lid.L'),names.index('lid.R')])&(w>0)
            kind[is_lid.any(1)[t].any(1)]=10
        if not echo:
            h=t[:,0]
            if i==0:
                eye=(h>=4903)&(h<5789);a0=(h-4903)%443
                kind[eye]=np.where(a0[eye]<111,2,np.where(a0[eye]<288,9,8))
            if i==1:
                kind[(h>=2334)&(h<3310)]=3
                kind[(x[t,1].max(1)<1.85)&(x[t,1].min(1)>1.73)]=4
        chunks.append((x,j,w,t+num,kind));num+=len(x)
    x,j,w,t,kind=map(np.concatenate,zip(*chunks))
    assert abs(w.sum(1)-1).max()<.0001
    w=w/w.sum(1,keepdims=True)
    sel=(x[t,1].min(1)>base)&(np.abs(x[t,0]).max(1)<.24)
    return dict(x=x,j=j,w=w,t=t,kind=kind,near=sel,names=names,ib=ib)
def pose(m,k,diag=False):
    q=np.array([M(k['m'][k['names'].index(name)]) for name in m['names']])
    raw=M(k['skeleton_to_world'])@np.array([M(k['pose'][name]) for name in m['names']])@m['ib']
    err=float(abs(q-raw).max());assert err<.0001
    H=q[m['names'].index('head')];loc=np.linalg.inv(H)@q
    if diag:
        c=math.cos;s=math.sin;t=.24;u=-.25
        r=np.eye(4);r[:3,:3]=[[c(u),-s(u),0],[c(t)*s(u),c(t)*c(u),-s(t)],[s(t)*s(u),s(t)*c(u),c(t)]]
        for side in ('L','R'):
            lid=m['names'].index('lid.'+side);eye=m['names'].index('eye.'+side)
            loc[lid]=np.eye(4);loc[lid,1,3]=-.016
            loc[eye]=np.linalg.inv(m['ib'][eye])@r@m['ib'][eye]
        q=H@loc
    blink=-loc[m['names'].index('lid.R'),1,3]/.032
    jaw=loc[m['names'].index('jaw')]
    coords=apply(m['x'],m['j'],m['w'],q)
    return coords,xyz(coords,np.linalg.inv(H)),dict(blink=round(float(blink),5),jaw_deg=round(math.degrees(math.atan2(jaw[2,1],jaw[1,1])),3),pose_err=err)
def raster(screen,tri,w,h):
    depth=np.full(w*h,-np.inf);ids=np.full(w*h,-1,'i4')
    for base in range(0,len(tri),4096):
        ts=tri[base:base+4096];coords=screen[ts,:2]
        lo=np.maximum(np.ceil(coords.min(1)).astype(int),0)
        hi=np.minimum(np.floor(coords.max(1)).astype(int),[w-1,h-1])
        wh=np.maximum(0,hi-lo+1);count=wh.prod(1);ends=count.cumsum()
        for a in range(0,int(ends[-1]),18000):
            off=np.arange(a,min(a+18000,ends[-1]))
            i=ends.searchsorted(off,side='right');offset=off-ends[i]+count[i]
            u,v=lo[i].T;u+=offset%wh[i,0];v+=offset//wh[i,0]
            p,q,r=coords[i].transpose(1,2,0);ax,ay=q-p;bx,by=r-p;den=ax*by-ay*bx
            u0=u-p[0];v0=v-p[1];good=abs(den)>1e-12;den[~good]=1
            l=(u0*by-v0*bx)/den;k=(ax*v0-ay*u0)/den
            ok=good&(l>=-1e-8)&(k>=-1e-8)&(l+k<=1+1e-8)
            pix=(u+w*v)[ok];bc=np.stack((1-l-k,l,k),1)[ok];i=i[ok]
            z=(bc*screen[ts[i],2]).sum(1)
            np.maximum.at(depth,pix,z);win=depth[pix]==z
            ids[pix[win]]=base+i[win]
    return ids.reshape(h,w),depth.reshape(h,w)
def eye_rows(x,t,kind):
    # Rest-space grid of 21 meridians, 6 rows. Locate the eyelid margin by its
    # rearward free boundary. Identify the first two strips by graph distance.
    levels=np.full(len(t),-1)
    for sign in (-1,1):
        keep=(kind==8)&(sign*x[t[:,0],0]>0)
        a,rev=np.unique(np.round(x[t[keep]].reshape(-1,3),6),axis=0,return_inverse=True)
        f=rev.ravel().reshape(-1,3)
        if len(a)!=126 or len(f)!=200:
            notes['unclassified']=[len(a),len(f)];levels[keep]=9;continue
        # Label each column by longitudinal distance along edges at identical X.
        col=np.rint((np.abs(a[:,0])*1000-29)/4.8).astype(int)
        pairs=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));pairs=np.unique(np.sort(pairs,axis=1),axis=0)
        pairs=pairs[col[pairs[:,0]]==col[pairs[:,1]]]
        ends=np.bincount(pairs.ravel(),minlength=len(a))==1
        row=np.full(len(a),-1)
        if any(np.sum((col==j)&ends)!=2 for j in range(21)):
            notes['unclassified']='column ends';levels[keep]=9;continue
        for j in range(21):
            ids=np.flatnonzero((col==j)&ends)
            assert len(ids)==2
            row[ids[np.argmin(a[ids,1])]]=0
        for j in range(5):
            for u,v in pairs:
                if row[u]==j and row[v]<0:row[v]=j+1
                if row[v]==j and row[u]<0:row[u]=j+1
        if row.min()!=0 or row.max()!=5:
            notes['unclassified']='nonmatching grid';levels[keep]=9;continue
        levels[keep]=row[f].min(1)
    return levels
def check(role,key,models,diag=False):
    s=json.loads(read(key));e=role=='echo';m=models[role]
    world,local,info=pose(m,s[role],diag)
    x=m['x'];ok=m['near'];kind=m['kind'][ok];t=m['t'][ok]
    def normal(v):
        a,b,c=v[t].transpose(1,0,2)
        raw=np.cross(b-a,c-a)
        return raw/np.maximum(1e-16,np.linalg.norm(raw,axis=1,keepdims=True))
    ref=normal(x)
    if e:
        layers=np.full(len(t),-1)
        # The turned-in lip rows have equal XY edge endpoints; only depth differs.
        mouth=(kind==1)&(abs(x[t,0]).max(1)<.084)&(x[t,1].min(1)>1.55)&(x[t,1].max(1)<1.64)&(x[t,2].min(1)>.085)
        layers[mouth]=np.where(abs(ref[mouth,2])<.0002,0,1)
        item=4
        flip=(kind==1)&(x[t,2].min(1)>.085)&((ref*normal(local)).sum(1)<0)
        info.update(turn_count=int((layers==0).sum()),flipped=int(flip.sum()),flipped_turn=int((flip&(layers==0)).sum()))
    else:
        layers=eye_rows(x,t,kind);item=3;flip=layers==-9
    # Rest XY tags survive pose. Sample only inside the relevant feature crop.
    center=np.array([0,1.586,.15] if e else [0,1.9,.21])
    def compare(sc,all_t,all_k,w,h,scale):
        whole,front=raster(sc,all_t,w,h)
        seen=(whole>=0)&(all_k[whole]==item)
        part=layers>=0
        sub,depth=raster(sc,t[part],w,h)
        row=layers[part][sub]
        through=seen&(sub>=0)&(front>depth+1e-10)
        used=np.where(whole>=0,whole,-1)
        y0,x0=np.where(through)
        return dict(extent_mm_or_px=[float(np.ptp(x0)+1)/scale,float(np.ptp(y0)+1)/scale] if len(x0) else [],visible=float(seen.sum()/scale**2),overlap=float(through.sum()/scale**2),
            behind_by_strip={int(i):float(np.sum(through&(row==i))/scale**2) for i in np.unique(layers[part])},
            reversed_visible=float(np.isin(used,np.flatnonzero(flip)).sum()/scale**2))
    local_sc=(local-center)*[3000,-3000,1000]+[419.5,164.5,0]
    # Keep original indices for the flip test, redirect the transparent lens to empty space.
    t0=t.copy();t0[kind==6]=0
    info['front_mm2']=compare(local_sc,t0,kind,840,330,3)
    if not diag:
        other='oath' if e else 'echo';v=models[other];opp,_,_=pose(v,s[other])
        cam=np.linalg.inv(M(s['camera']));f=360/math.tan(math.radians(s['fov']/2))
        def project(x):
            q=xyz(x,cam);return np.column_stack((q[:,:2]*[f,-f]/-q[:,2:3],1/-q[:,2]))
        mid=project(xyz(center[None],M(s[role]['m'][s[role]['names'].index('head')])))[0,:2]
        points=project(np.vstack((world,opp)));points[:,:2]=(points[:,:2]-mid)*6+[263.5,167.5]
        all_t=np.concatenate([t,m['t'][~ok],v['t']+len(world)])
        all_k=np.concatenate([kind,m['kind'][~ok],np.full(len(v['t']),11)])
        all_k[len(t):len(m['t'])]=11
        all_t[np.concatenate([kind==6,m['kind'][~ok]==6,v['kind']==6])]=0
        info['camera_px2']=compare(points,all_t,all_k,528,336,6)
    name=role+'_'+('probe' if diag else key)
    print(name,info,flush=True);notes[name]=info
assert not (D/'edges.json').exists()
notes={'echo_parts':[],'script_sha256':sha(Path(__file__).read_bytes())}
models={k:actor(k) for k in ('echo','oath')}
check('echo','rise',models)
check('oath','blink',models)
check('oath','rise',models,True)
del notes['echo_parts']
with (D/'edges.json').open('x',encoding='utf8') as fp:json.dump(notes,fp,indent=2)
