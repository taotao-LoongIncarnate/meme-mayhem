"""2b866e6d facial audit. CPU only, one process, fixed local files.
Perspective depth is 1/d. Local depth is millimetres along +Z toward observer.
Outputs are numerical layer samples, not retouched stills."""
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
def draw(key,sc,t,kind,w,h,factor):
    ids,z=raster(sc,t,w,h);tag=np.where(ids<0,0,kind[ids])
    counts={tags[k]:round(float((tag==k).sum()/factor**2),4) for k in range(1,12)}
    out[key+'_tag']=tag.astype('u1');out[key+'_z']=z.astype('f4')
    return counts,ids,tag,z
def check(role,key,models,diag=False):
    snap=json.loads(read(key));other='oath' if role=='echo' else 'echo'
    m=models[role];a=snap[role];echo=role=='echo'
    world,local,info=pose(m,a,diag)
    info.update(state=a['state'],frame=a['frame'],source=key,synthetic=diag)
    name=role+'_'+('probe' if diag else key)
    camera=np.linalg.inv(M(snap['camera']));f=360/math.tan(math.radians(snap['fov']/2))
    def project(x):
        q=xyz(x,camera)
        return np.column_stack(([640,360]+q[:,:2]*[f,-f]/-q[:,2:3],1/-q[:,2]))
    center=np.array([0,1.645,.159] if echo else [0,1.869,.213])
    H=M(a['m'][a['names'].index('head')])
    center_px=project(xyz(center[None],H))[0,:2]
    # Perspective includes both actors' opaque geometry. No 2D effects or transparent lens tint.
    if not diag:
        v=models[other]
        opp,_,_=pose(v,snap[other])
        sc=project(np.vstack((world,opp)));assert np.all(sc[:,2]>0)
        info['reprojection_px']=max(float(np.linalg.norm(project(np.asarray(row[:3])[None])[0,:2]-row[3:5])) for row in a['j'].values())
        sc[:,:2]=(sc[:,:2]-center_px)*4+191.5
        t=np.concatenate([m['t'],v['t']+len(world)])
        k=np.concatenate([m['kind'],np.where(v['kind']==6,6,11)])
        ok=(k!=6);info['screen_px2'],_,_,_=draw(name+'_screen',sc,t[ok],k[ok],384,384,4)
        info['camera_center']=center_px.tolist()
    # Head-relative projection, 2 samples/mm. Separate lens/rim and tooth layers.
    ok=m['near'];t=m['t'][ok];k=m['kind'][ok]
    x=m['x'];w=640;hh=464
    sc=(local-center)*[2000,-2000,1000]+[319.5,231.5,center[2]*1000]
    opaque=k!=6
    info['front_mm2'],ids,tag,z=draw(name+'_front',sc,t[opaque],k[opaque],w,hh,2)
    def layer(tags):return raster(sc,t[np.isin(k,tags)],w,hh)[1]
    skin=layer([1,8,9]);teeth=layer([4])
    def dif(label,first,last,mask):
        use=np.isfinite(first)&np.isfinite(last)&mask
        if use.any():
            d=first[use]-last[use]
            info[label]=dict(shared_mm2=len(d)/4,min_mm=round(float(d.min()),3),p01_mm=round(float(np.quantile(d,.01)),3),behind_mm2=float((d<0).sum()/4))
    ys,xs=np.indices(tag.shape,dtype='i2')
    # The facial shell includes the turned-in lip. Exclude oral cavity from skin comparisons.
    if echo:
        lens=layer([6]);rim=layer([7])
        front=(xs>60)&(xs<580)&(ys<304)&(skin>90)
        dif('lens_over_skin',lens,skin,front)
        dif('rim_over_skin',rim,skin,front)
        dif('skin_over_tooth',skin,teeth,skin>100)
        out[name+'_lens']=lens.astype('f4')
        out[name+'_skin']=skin.astype('f4')
        out[name+'_teeth']=teeth.astype('f4')
        out[name+'_rim']=rim.astype('f4')
        out[name+'_eye']=layer([2,3]).astype('f4')
        out[name+'_mouth']=layer([5]).astype('f4')
        out[name+'_liner']=layer([10]).astype('f4')
    # Signed face orientation and collapse in head space, excluding wire and hair.
    def area(q):
        p,b,c=q[t[opaque]].transpose(1,0,2);return np.cross(b-p,c-p)
    init=area(x);end=area(local)
    ref=np.linalg.norm(init,axis=1);after=np.linalg.norm(end,axis=1)
    reg=np.isin(k[opaque],[1,8,9])&(ref>2e-7)&(x[t[opaque],2].min(1)>.085)
    reverse=reg&((init*end).sum(1)<0);collapse=reg&(after<ref*.1)
    info['skin_test']=dict(n=int(reg.sum()),reverse=int(reverse.sum()),area_under_tenth=int(collapse.sum()),
        visible_reverse_mm2=float(((ids>=0)&reverse[ids]).sum()/4),visible_collapse_mm2=float(((ids>=0)&collapse[ids]).sum()/4))
    out[name+'_flags']=np.where((ids>=0)&reverse[ids],1,np.where((ids>=0)&collapse[ids],2,0)).astype('u1')
    if not echo:
        # Read the upper lid alone, testing whether any nearest iris geometry is in front of it.
        lid=layer([8])
        iris=layer([3])
        dif('lid_over_iris',lid,iris,ys<238)
        out[name+'_lid']=lid.astype('f4');out[name+'_iris']=iris.astype('f4')
        out[name+'_white']=layer([2]).astype('f4')
        # Additional inferior oblique view of the right eye.
        az=math.radians(-54.6);el=math.radians(-30.5)
        right=np.array([math.cos(az),0,-math.sin(az)])
        view=np.array([math.sin(az)*math.cos(el),math.sin(el),math.cos(az)*math.cos(el)])
        eye=(local-[-.077,1.904,.2])@np.column_stack((right,np.cross(view,right),view))*[3000,-3000,1000]+[191.5,143.5,0]
        info['oblique_mm2'],_,_,_=draw(name+'_oblique',eye,t[opaque],k[opaque],384,288,3)
    notes[name]=info
    print(name,info['blink'],info['front_mm2']['white'],info['front_mm2']['iris'],info['skin_test'],flush=True)
notes={'echo_parts':[],'script_sha256':sha(Path(__file__).read_bytes()),'legend':tags}
out={}
assert not (D/'layers.npz').exists() and not (D/'audit.json').exists()
models={r:actor(r) for r in ('echo','oath')}
for key in ('block','rise','hit','wall','half','rest'):check('echo',key,models)
for key in ('rise','light','blink','block'):check('oath',key,models)
check('oath','rise',models,True)
with (D/'layers.npz').open('xb') as fp:np.savez_compressed(fp,**out)
with (D/'audit.json').open('x',encoding='utf8') as fp:json.dump(notes,fp,indent=2)
