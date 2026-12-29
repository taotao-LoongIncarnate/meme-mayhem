"""Single-side, CPU small GLB inspection. Read actual normals, materials and index buffers."""
import numpy as np, sys, mmap, struct, hashlib, json
from PIL import Image,ImageDraw
from pathlib import Path
dst=Path(__file__).resolve().parent
D=dst.parent;B=D.parent.parent
side='R'
L=side=='L'
def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
report=json.loads((dst/'knuckle.json').read_text('utf8'))
assert report['input']['glb']==digest(D/'Bolt.glb')
assert report['glb']==digest(dst/'Bolt.glb')
def unit(x):return x/np.linalg.norm(x)
def arm(D):
    with np.load(B/'study'/('arm_'+side+'.npz'),allow_pickle=False) as data:
        it,ma,lab=data['t'],data['a'],data['l']
        p=np.full(data['p'].shape,np.nan);normal=p.copy()
    t=np.empty_like(it);mats=[]
    filename=D/'Bolt.glb'
    with filename.open('rb') as file:
        stream=mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ)
        size=struct.unpack_from('<I',stream,12)[0];doc=json.loads(stream[20:20+size])
        def arr(i):
            ac=doc['accessors'][i];view=doc['bufferViews'][ac['bufferView']]
            return np.ndarray((ac['count'],3) if ac['type']=='VEC3' else (ac['count']//3,3),{5123:'<u2',5125:'<u4',5126:'<f4'}[ac['componentType']],stream,28+size+view.get('byteOffset',0)+ac.get('byteOffset',0))

        assert not doc.get('animations') and not doc.get('skins')
        node=next(o for o in doc['nodes'] if o['name'][:2]==('17' if L else '15'))
        for j,pr in enumerate(doc['meshes'][node['mesh']]['primitives']):
            ids=np.unique(it[ma==j])
            p[ids]=arr(pr['attributes']['POSITION'])
            normal[ids]=arr(pr['attributes']['NORMAL'])
            t[ma==j]=ids[arr(pr['indices'])]
            mats.append(doc['materials'][pr['material']])
        assert np.isfinite(p).all()
    return p[:,[0,2,1]]*[1,-1,1]/.00238,normal[:,[0,2,1]]*[1,-1,1],t,ma,lab,mats

p,n,t,ma,lab,mats=arm(D)
q,n2,t2,ma2,lab2,mats2=arm(dst)
assert mats==mats2
diff=np.any(p!=q,axis=1)
assert int(diff.sum())==report[side]['vertices_moved']
shared=(lab==0)&(p[t,2].min(1)>601) if L else lab==0
assert not diff[t[shared]].any()
assert np.array_equal(t[shared],t2[shared])
checks={'changed':int(diff.sum()),'protected_palm_vertices_changed':0,'protected_palm_triangles_changed':0,'source_glb':report['input']['glb'],'target_glb':report['glb']}

assert not diff[t[(ma==1)|(lab<=0)|(lab==5)]].any()
assert np.array_equal(n[t[(ma==1)|(lab<=0)|(lab==5)]],n2[t[(ma==1)|(lab<=0)|(lab==5)]])
for i in range(1,5):
 ids=np.unique(t[lab==i]);root=np.intersect1d(ids,np.unique(t[lab!=i]))
 m=np.zeros(len(p),bool);m[root]=True
 for _ in range(8):m[t[m[t].any(1)]]=True
 assert not diff[m].any()
 checks[i]=dict(max_mm=float(np.max(np.linalg.norm(q[ids]-p[ids],axis=1))*2.38),root_vertices=len(root),proximal_unchanged=int(m[ids].sum()))
W=408;H=408;N=W*H
def lit(n,mat):
    m=mat['pbrMetallicRoughness']
    rgb=np.array(m['baseColorFactor'][:3],np.float32)
    assert m.get('metallicFactor',1)==0
    r=m['roughnessFactor'];a2=r**4;k=(r+1)**2/8
    v=np.array([0.,0.,1.],'f4');nv=np.clip(n[:,2],.01,1)
    color=rgb[None,:]*(.36+.20*n[:,1:2])
    for direction,power in [([-.55,.72,.52],3.0),([.83,.19,.44],1.0),([.55,.64,-.56],2.6)]:
        l=np.array(direction,'f4');l/=np.linalg.norm(l);h=l+v;h/=np.linalg.norm(h)
        nl=np.clip(n@l,0,1);nh=np.clip(n@h,0,1);F=.04+.96*(1-h[2])**5
        GGX=a2/(np.pi*(nh*nh*(a2-1)+1)**2)
        vis=.25/((nv*(1-k)+k)*(nl*(1-k)+k))
        color+=power*nl[:,None]*(rgb/np.pi+(F*GGX*vis)[:,None])
    return color
def photo(P,normals,deg,target,span,neutral=False):
    W=H=816 if neutral else 408;N=W*H
    depth=np.full(N,-np.inf,'f4')
    output=np.zeros((N,3),'f4');output[:]=[.005,.010,.017]
    a=np.radians(deg if type(deg)==int else 0);cs,sn=np.cos(a),np.sin(a)
    R=np.array([[cs,0,sn],[0,1,0],[-sn,0,cs]],'f4')

    if type(deg)!=int:R=np.array(deg,'f4')
    target=np.array(target,'f4');scale=H/span
    pos=(P[:,[0,2,1]]*[1,1,-1]*.00238).astype('f4')
    nrm=(normals[:,[0,2,1]]*[1,1,-1]).astype('f4')
    for j,color in enumerate(mats):
        faces=triangles[ma==j]
        for step in range(0,len(faces),768):
            t=faces[step:step+768]
            t=t[(((pos[:,1]>1.33)&(pos[:,0]>.285) if L else pos[:,1]<1.20)[t]).any(1)]
            if len(t)==0:continue
            sub,g=np.unique(t,return_inverse=True);t=g.reshape(-1,3)
            pts=(pos[sub]/.00238-target)@R
            normal=nrm[sub]@R
            pts*=np.array([scale,-scale,1],'f4');pts+=np.array([W*.5-.5,H*.5-.5,0],'f4')
            tri=pts[t];xmin,ymin,_=np.maximum(0,np.ceil(tri.min(1)).astype('i4')).T
            xmax,ymax,_=np.minimum([W-1,H-1,2000],np.floor(tri.max(1)).astype('i4')).T
            dx=np.maximum(0,xmax-xmin+1);dy=np.maximum(0,ymax-ymin+1)
            count=dx*dy;idx=np.repeat(np.arange(len(t)),count)
            local=np.arange(len(idx))-np.repeat(np.cumsum(count)-count,count)
            px=xmin[idx]+local%dx[idx];py=ymin[idx]+local//dx[idx]
            u=tri[:,1]-tri[:,0];v=tri[:,2]-tri[:,0]
            det=(u[:,0]*v[:,1]-u[:,1]*v[:,0])[idx];ok=np.abs(det)>1.e-8
            det[~ok]=1
            x=px-tri[idx,0,0];y=py-tri[idx,0,1]
            b=(x*v[idx,1]-y*v[idx,0])/det;c=(y*u[idx,0]-x*u[idx,1])/det
            ok&=(b>=-1e-6)&(c>=-1e-6)&(b+c<=1.000001)
            if not ok.any():continue
            pix=(py*W+px)[ok];idx=idx[ok]
            weights=np.stack([1-b-c,b,c],1)[ok].astype('f4')
            d=(tri[idx,:,2]*weights).sum(1)
            np.maximum.at(depth,pix,d)
            visible=depth[pix]==d
            nn=(normal[t[idx[visible]]]*weights[visible,:,None]).sum(1)
            nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],.000001)
            output[pix[visible]]=nn if neutral else lit(nn,color)
    if neutral:return clay(depth,output,W,span)
    return ((np.clip(output*1.95,0,1)**(1/2.2))*255).astype('uint8').reshape(H,W,3)

triangles=t

root=B.parents[1]/'playable/review/v12/tiles/bolt'
views=json.loads((root/'evidence.json').read_text('utf8'))['views']
def cam(k):
    c=views[k];return c['axes'],np.array(c['center'])/.00238,c['span']/.00238
angles=[cam('palm'),cam('angle'),cam('back'),(156,[-163,424,112],72)]
def measure(im,threshold=65):
    out=[]
    for x,cy in [(258,164),(214,148),(172,160),(130,180),(214,100)]:
        r=[]
        for y in (cy-16,cy,cy+16):
            hits=[]
            for row in im[y-2:y+3,:,0]:
                xx=np.flatnonzero(row>threshold)
                runs=[z for z in np.split(xx,np.flatnonzero(np.diff(xx)>1)+1) if len(z)>4]
                hits.append(len(min(runs,key=lambda z:abs(z.mean()-x))))
            r.append(int(np.median(hits)))
        out.append(r)
    return out

def clay(d,v,W,span):
    # Same camera, illumination and 2x sampling as the independent v12 inspection tiles.
    z=d.reshape(W,W)
    oc=np.zeros(z.shape,np.float32)
    for f in (.008,.024,.052):
        step=max(2,round(f*W))
        for dy,dx in [(0,1),(1,0),(-1,0),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
            y,x=step*dy,step*dx
            a=slice(max(y,0),min(y+W,W)),slice(max(x,0),min(x+W,W))
            b=slice(max(-y,0),min(-y+W,W)),slice(max(-x,0),min(-x+W,W))
            with np.errstate(invalid='ignore'):
                gap=(z[a]-z[b])/(f*span)
                oc[b]+=np.where((gap>.12)&(gap<4),np.minimum(gap-.12,1)*(1-gap/4),0)/24
    rgb=np.full((W*W,3),[31,42,54],'u1')
    keep=np.flatnonzero(np.isfinite(d));light=unit([-.62,.72,.66])
    for off in range(0,len(keep),12000):
        ix=keep[off:off+12000];normal=v[ix]
        normal[normal[:,2]<0]*=-1
        key=np.maximum(0.,(normal@light+.20)/1.2)
        rim=np.maximum(0.,normal@unit([.94,.43,-.30]))**2
        spec=np.maximum(0.,normal@unit(light+[0,0,1]))**22
        intensity=np.clip((.16+.66*key+.17*rim+.08*spec)*(1-1.38*oc.ravel()[ix]).clip(.35,1),0,1)**.65
        rgb[ix]=np.clip([25,36,48]+intensity[:,None]*[221,208,185],0,255)
    return rgb.reshape(408,2,408,2,3).mean((1,3)).astype('u1')
def chart(mode):
    global triangles
    neutral=mode=='clay'
    grid=np.empty((816,408*(3 if neutral else 4),3),'u1')
    for row,(xyz,N1,triangles) in enumerate(((p,n,t),(q,n2,t2))):
        for col,angle in enumerate(angles[:3 if neutral else 4]):
            a=photo(xyz,N1,*angle,neutral)
            if neutral and row==0:
                ref=np.array(Image.open(root/(['palm','angle','back'][col]+'.png')))[:,:,:3]
                checks['mean_abs_RGB_'+str(col)]=float(np.abs(a.astype(int)-ref).mean())
                if col==0:checks['independent']=measure(ref)
            if col==0:checks[mode+str(row)]={str(threshold):measure(a,threshold) for threshold in (65,85,105)}
            grid[row*H:(row+1)*H,col*W:(col+1)*W]=a
    Image.fromarray(grid).save(dst/(mode+'.png'))
if __name__=='__main__':
    chart('clay');chart('material')
    (dst/'checks.json').write_text(json.dumps(checks,indent=2),'utf8')
    print(checks)
