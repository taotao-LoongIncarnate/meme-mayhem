"""2b866e6d Echo hit corrective trial. CPU only, one process, fixed local files.
Perspective depth is 1/d. Local depth is millimetres along +Z toward observer.
Outputs are numerical layer samples, not retouched stills."""
from pathlib import Path
import os,sys,struct,json,hashlib,math
assert __debug__ and os.environ.get("NEXT_FIGHTERS_SERIAL_ACTIVE")=="1" and len(sys.argv)==1
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import numpy as np
OUT=Path(__file__).resolve().parent;D=OUT.parent;P=D.parents[3]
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
        chunks.append((x,j,w,t+num,kind,arr(a['COLOR_0'])[:,:3].astype('f4')));num+=len(x)
    x,j,w,t,kind,color=map(np.concatenate,zip(*chunks))
    assert abs(w.sum(1)-1).max()<.0001
    w=w/w.sum(1,keepdims=True)
    sel=(x[t,1].min(1)>base)&(np.abs(x[t,0]).max(1)<.24)
    return dict(color=color,x=x,j=j,w=w,t=t,kind=kind,near=sel,names=names,ib=ib)
def pose(m,k):
    q=np.array([M(k['m'][k['names'].index(name)]) for name in m['names']])
    raw=M(k['skeleton_to_world'])@np.array([M(k['pose'][name]) for name in m['names']])@m['ib']
    err=float(abs(q-raw).max());assert err<.0001
    H=q[m['names'].index('head')];loc=np.linalg.inv(H)@q
    blink=-loc[m['names'].index('lid.R'),1,3]/.032
    jaw=loc[m['names'].index('jaw')]
    coords=apply(m['x'],m['j'],m['w'],q)
    return coords,xyz(coords,np.linalg.inv(H)),dict(blink=round(float(blink),5),jaw_deg=round(math.degrees(math.atan2(jaw[2,1],jaw[1,1])),3),pose_err=err)
def raster(screen,tri,w,h,color=None):
    if color is not None:rgb=np.full((w*h,3),[23,39,55],dtype="u1")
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
            if color is not None:
                rgb[pix[win]]=np.clip(np.einsum('ij,ijk->ik',bc[win],color[ts[i[win]]]),0,255)
    ret=ids.reshape(h,w),depth.reshape(h,w)
    return ret if color is None else (*ret,Image.fromarray(rgb.reshape(h,w,3)))

from PIL import Image,ImageDraw,ImageFont
assert OUT==D/'impact'
assert not any((OUT/n).exists() for n in ('compare.png','trial.json','key.json'))
notes={'echo_parts':[]}
m=actor('echo');v=actor('oath')
x=m['x']=m['x'].astype(float);t=m['t'];k=m['kind']
N=len(x)
def S(a):
    q=np.clip(a,0,1)
    return q*q*(3-2*q)
def field(r):
    # Reference millimeters, +Y up, +Z toward viewer. Shared function across all oral layers.
    X,Y,Z=(r*1000).T
    a=abs(X);p=np.minimum(1,a/82);sg=np.sign(X)
    # Ease through the dimple instead of making a hard derivative break at the corner.
    u=p+.069*(1-np.exp(-np.maximum(a-82,0)/5.658))
    curv=.5*u*u*(3-u)
    mid=1582+12*sg*p+33*p*p+5*p**3
    down=S((Y-1519)/(mid-1519))*S((1664-Y)/(1664-mid))
    envelope=down*S((141-a)/53)*S((Z-46)/36)
    # Keep the nostril bridge still. Broader cheek takes up the corner tension.
    envelope*=1-S((Y-1607)/23)*S((39-a)/17)
    dx=-5.8*sg*curv
    dy=2.1*np.exp(-(X/30)**2)-10*sg*u-31.7*curv
    dz=1.3*np.exp(-(X/39)**2)-3*curv+4.2*np.exp(-((a-77)/29)**2-((Y-mid-22)/19)**2)
    return np.column_stack((dx,dy,dz))*envelope[:,None]*.001
active=np.zeros(N,bool);active[t[np.isin(k,[1,4,5])]]=True
allowed=np.isin(m['j'],[m['names'].index(b) for b in ['head','jaw']])|(m['w']==0)
active &= allowed.all(1)
delta=field(x);delta[~active]=0
delta[np.linalg.norm(delta,axis=1)<1e-6]=0
moving=np.any(delta!=0,axis=1)
assert not moving[t[~np.isin(k,[1,4,5])]].any()
_,rev=np.unique(x,axis=0,return_inverse=True);rev=rev.ravel()
last=np.zeros(N,int);last[rev]=np.arange(N)
assert np.all(delta[last[rev]]==delta)
anchor=np.flatnonzero(moving&(last[rev]==np.arange(N)))
assert 0<len(anchor)<10000
targets=[]
for X,Y in [(-82,1608),(0,1600),(82,1632),(0,1564)]:
    points=np.flatnonzero(moving&(abs(x[:,0]*1000-X)<.01)&(abs(x[:,1]*1000-Y)<.01))
    if not len(points):points=np.argsort(np.linalg.norm(x[:,:2]*1000-[X,Y],axis=1)+1e4*(~moving))[:1]
    targets.append(int(points[np.argmax(x[points,2])]))
def cross(Y,T):
    A,B,C=Y[T].transpose(1,0,2)
    return np.cross(B-A,C-A)
norm=lambda y:np.linalg.norm(y,axis=1)
unit=lambda y:y/np.maximum(1e-18,norm(y)[:,None])
# Measure outer skin separately from the inward turn of the lip.
ref=unit(cross(x,t))
region=(k==1)&(abs(x[t,0]).max(1)<.087)&(x[t,1].min(1)>1.548)&(x[t,1].max(1)<1.643)&(x[t,2].min(1)>.085)
outer=region&(abs(ref[:,2])>=.0002)
turned=region&~outer
changed=moving[t].any(1)
def light(local):
    # Two-sided diagnostic light in head space. No lens tint, PBR or postprocessing.
    q=m['near']
    n=np.zeros_like(local);tri=t[q]
    np.add.at(n,tri.ravel(),cross(local,tri).repeat(3,axis=0))
    n=unit(n);n[n[:,2]<0]*=-1
    L=np.clip(n@np.array([-.41,.51,.75]),0,1)
    linear=np.clip(m['color']*(.42+.64*L[:,None]),0,1)
    return (255*np.power(linear,1/2.2)).astype('f4')
def display(scr,T,K,w,h,factor,col):
    nearest,z,bmp=raster(scr,T,w,h,col)
    seen=(nearest>=0)&(K[nearest]==4)
    _,face=raster(scr,t[outer],w,h)
    brim,deep=raster(scr,t[turned],w,h)
    risk=seen&np.isfinite(face)&(z>face+1e-9)
    turn=seen&(brim>=0)&(z>deep+1e-9)
    area=lambda mask:round(float(mask.sum()/factor**2),4)
    return bmp,dict(tooth=area(seen),tooth_over_external_skin=area(risk),tooth_over_inward_return=area(turn)),nearest,z
def safety(old,new):
    f=t[changed]
    n0=cross(old,f);n1=cross(new,f)
    valid=norm(n0)>1e-12
    dot=(unit(n0)*unit(n1)).sum(1)[valid]
    ratio=norm(n1)[valid]/norm(n0)[valid]
    # Check even the base reversal against rest so pre-existing tucked faces stay separate.
    def flipped(loc):return ((unit(cross(loc,f))*ref[changed]).sum(1)<0)&valid
    fail=flipped(new)&~flipped(old)
    return dict(affected=int(len(f)),flips_relative_to_baseline=int((dot<0).sum()),
        new_flips_vs_rest=int(fail.sum()),min_area_ratio=round(float(ratio.min()),4),
        first_percentile=round(float(np.quantile(ratio,.01)),4),max_area_ratio=round(float(ratio.max()),4))

sheet=Image.new('RGB',(1456,1240),'#0e1927')
ink=ImageDraw.Draw(sheet)
def text(x0,y,s,size=22,fill='#f4f7f9',bold=False):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
    ink.text((x0,y),s,fill=fill,font=font)
text(26,19,'回响    /    受击时的嘴角与面颊',34,bold=True)
text(940,30,'ECHO     30107a1d     /     真实回放骨骼     /     CPU',18,'#98b3c7')
for j,title in enumerate(['A    原始蒙皮','B    同一姿势叠加局部补形']):
    text(26+714*j,80,title,24,['#ffc27e','#70e8d7'][j],True)
    text(415+714*j,84,'同机位放大    +    头部正面',19,'#b0c5d5')
stats={}
for row,(key,title) in enumerate([('hit','01    直击    /    第 282 步'),('wall','02    墙边受击    /    第 0 帧'),('half','03    墙边回弹    /    第 11 帧'),('rest',''),('block',''),('rise','')]):
    s=json.loads(read(key));a=s['echo']
    original,old,info=pose(m,a)
    # Only use the measured eyelid travel to recover the existing hit channel WITHIN a hit.
    strength=float(np.clip(info['blink'],0,1)) if a['state']=='hit' else 0.
    altered=dict(m,x=x+delta*strength)
    edited,new,_=pose(altered,a)
    info.update(frame=a['frame'],state=a['state'],gain=strength,max_move_mm=round(float(norm(edited-original).max()*1000),5))
    assert np.array_equal(edited[~moving],original[~moving])
    stats[key]=info
    if row>=3:
        assert strength==0 and np.array_equal(edited,original)
        continue
    assert strength>0
    info['geometry']=safety(old,new)
    opp,_,_=pose(v,s['oath'])
    cam=np.linalg.inv(M(s['camera']));f=360/math.tan(math.radians(s['fov']/2))
    def project(world):
        q=xyz(world,cam);return np.column_stack((q[:,:2]*[f,-f]/-q[:,2:3],1/-q[:,2]))
    center=project(xyz(np.array([[0,1.641,.14]]),M(a['m'][a['names'].index('head')])))[0,:2]
    info['camera_error_px']=max(float(np.linalg.norm(project(np.asarray(b[:3])[None])[0,:2]-b[3:5])) for b in a['j'].values())
    T=np.concatenate([t[k!=6],v['t']+N]);K=np.concatenate([k[k!=6],np.full(len(v['t']),11)])
    top=120+338*row
    text(26,top,title,21,'#e4ebf2',True)
    text(740,top,'补形权重   %.2f%%'%(strength*100),21,'#70e8d7',True)
    for j,(world,local) in enumerate([(original,old),(edited,new)]):
        sc=project(np.vstack((world,opp)))
        # 90 by 74 source pixels at six samples on each axis.
        sc[:,:2]=(sc[:,:2]-center)*6+[269.5,221.5]
        colors=light(local)
        side,cam_test,_,_=display(sc,T,K,540,444,6,np.vstack((colors,np.full_like(v['color'],[72,82,103]))))
        F=m['near']&(k!=6)
        front=(local-[0,1.627,.15])*[2000,-2000,1000]+[323.5,283.5,150]
        aligned,head_test,ids,z=display(front,t[F],k[F],648,568,2,colors)
        # A visible hole, background or rear wall inside this region would give a low depth.
        core=z[242:446,156:492]
        head_test.update(min_surface_z_mm=round(float(np.maximum(-999.,core.min())),3),void_samples=int((core<65).sum()))
        marks=(1000*local[targets]).round(3)
        rise=marks[[0,2],1]-marks[1,1]
        record=dict(landmarks_mm=marks.tolist(),corners_above_upper_mid_mm=rise.round(2).tolist(),camera_px2=cam_test,front_mm2=head_test)
        info[['before','after'][j]]=record
        left=26+j*714
        sheet.paste(side.resize((351,289),Image.Resampling.LANCZOS),(left,top+37))
        sheet.paste(aligned.resize((324,284),Image.Resampling.LANCZOS),(left+360,top+39))
    print(key,info,flush=True)
text(26,1144,'回放相机保留双方几何遮挡。正面以头骨对齐，三排等尺度。颜色取自顶点，透明镜片不参与遮挡。',20,'#bbd0db')
text(26,1180,'离线网格诊断    /    原眼睑、镜框与下颌骨姿势保持    /    未合成游戏材质、舞台、闪白与特效',18,'#89a7ba')
data=dict(source_glb=pins['echo'][1],source_blend='05d7ba724dd41881712a97309bbd2c02ed3ee314c8e38a9ef175e1493e4034ed',
    meaning='glTF local metres. Each row is [x,y,z,dx,dy,dz] before skinning.',rows=np.column_stack([x[anchor],delta[anchor]]).round(10).tolist())
b=json.dumps(data,separators=(',',':')).encode()
report=dict(script=sha(Path(__file__).read_bytes()),inputs=sha(src.read_bytes()),key_sha256=sha(b),anchors=len(anchor),
    moved=int(moving.sum()),fixed=N-int(moving.sum()),max_delta_mm=round(float(norm(delta).max()*1000),3),
    landmarks=['-X corner','upper center','+X corner','lower center'],samples=stats)
with (OUT/'key.json').open('xb') as fp:fp.write(b)
with (OUT/'compare.png').open('xb') as fp:sheet.save(fp,format='PNG',compress_level=3)
with (OUT/'trial.json').open('x',encoding='utf8') as fp:json.dump(report,fp,indent=2,allow_nan=False)
print('registered',len(anchor),'key_sha256',sha(b),flush=True)
