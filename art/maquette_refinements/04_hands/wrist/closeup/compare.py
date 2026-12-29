"""Single-side, CPU small GLB inspection. Read actual normals, materials and index buffers."""
import numpy as np, sys, mmap, struct, hashlib, json
from PIL import Image,ImageDraw
from pathlib import Path
dst=Path(__file__).resolve().parent
D=dst.parent;B=D.parent
side=sys.argv[-1];assert side in ('L','R')
L=side=='L'
def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
report=json.loads((dst/'closeup.json').read_text('utf8'))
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
views=[]
for i in range(1,6):
    ix=np.unique(t[(ma==1)&(lab==i)]);center=p[ix].mean(0)
    normal=unit(n[ix].mean(0));angle=np.rad2deg(np.arctan2(normal[0],-normal[1]))
    views.append((angle,center[[0,2,1]]*[1,1,-1],24.))
W=450;H=480;N=W*H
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
def photo(P,normals,deg,target,span):
    depth=np.full(N,-1.e8,'f4')
    output=np.zeros((N,3),'f4');output[:]=[.038,.047,.060]
    a=np.radians(deg);cs,sn=np.cos(a),np.sin(a)
    R=np.array([[cs,0,sn],[0,1,0],[-sn,0,cs]],'f4')

    target=np.array(target,'f4');scale=H/span
    pos=(P[:,[0,2,1]]*[1,1,-1]*.00238).astype('f4')
    nrm=(normals[:,[0,2,1]]*[1,1,-1]).astype('f4')
    for j,color in enumerate(mats):
        faces=triangles[ma==j]
        for step in range(0,len(faces),384):
            t=faces[step:step+384]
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
            output[pix[visible]]=lit(nn,color)
    return ((np.clip(output*1.95,0,1)**(1/2.2))*255).astype('uint8').reshape(H,W,3)


grid=np.empty((H*2,W*4,3),'u1')
angles=[(14,[155,617,-70],101),(-28,[154,632,-56],55),views[-1],(90,[154,589,-79],52)] if L else [(10,[-155,444,111],112),(12,[-166,411,119],56),views[-1],(156,[-160,445,111],65)]
for row,(xyz,triangles,N1) in enumerate(((p,t,n),(q,t2,n2))):
    for col,angle in enumerate(angles):
        grid[row*H:(row+1)*H,col*W:(col+1)*W]=photo(xyz,N1,*angle)
assert all(np.ptp(c)>50 for r in np.split(grid,2) for c in np.split(r,4,1))
Image.fromarray(grid).save(dst/f'compare_{side}.png')
# At each nail, use a fixed plane through the middle; derive its direction by grouped rings.
canvas=Image.new('RGB',(1600,374),'#16212d');draw=ImageDraw.Draw(canvas)
ratios=[]
for i in range(1,6):
    ix=t[(ma==1)&(lab==i)]
    O=p[np.unique(ix)].mean(0)
    Wd=unit(p[ix[-40:]].mean((0,1))-p[ix[:40]].mean((0,1)))
    U=unit(np.cross(n[ix].mean((0,1)),Wd));V=unit(np.cross(Wd,U))
    widths=[]
    for row,(P,tri) in enumerate(((p,t),(q,t2))):
        T=tri[lab==i];mat=ma[lab==i];d=(P-O)@Wd
        sel=(d[T].min(1)<0)&(d[T].max(1)>=0)
        T=T[sel];mat=mat[sel]
        a=T.ravel();c=np.roll(T,-1,1).ravel()
        crossed=(d[a]<0)!=(d[c]<0);a,c=a[crossed],c[crossed]
        pts=(P[a]+(P[c]-P[a])*(d[a]/(d[a]-d[c]))[:,None]-O)@np.stack([U,V]).T
        seg=pts.reshape(-1,2,2)
        keep=np.linalg.norm(seg,axis=2).min(1)<(11 if i==5 else 9)
        mat=mat[keep];seg=seg[keep]
        widths.append(float(np.ptp(seg[mat==1,:,0])/np.ptp(seg[:,:,0])))
        for line,m in zip(seg,mat):
            scl=28 if i==5 else 34
            px=(line*[scl,-scl]+[160+320*(i-1),77]).round().astype(int)
            draw.line(tuple(px.ravel().tolist()),(('#7d91b0','#ff9c49'),('#5ae4d5','#ffe9a8'))[row][int(m)],width=3 if row else 5)
    ratios.append(widths)
    draw.text((114+320*(i-1),346),'%.1f%%   /   %.1f%%'%(widths[0]*100,widths[1]*100),fill='#d8e5fe')
checks['width_ratios_index_to_thumb']=ratios
canvas.save(dst/f'cut_{side}.png')
(dst/f'diff_{side}.json').write_text(json.dumps(checks,indent=2),'utf8')
print(side,checks)
