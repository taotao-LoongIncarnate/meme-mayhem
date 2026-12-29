"""One hand, one GLB at a time. Small CPU material check. No Blender, attachments or jobs."""
import numpy as np,json,struct,mmap,sys,math
from pathlib import Path
from PIL import Image
B=Path(__file__).resolve().parent;D=B/'wrist'
s=sys.argv[-1];assert s in ('L','R')
L=s=='L';W=346;H=414;N=W*H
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
def photo(filename,deg):
    depth=np.full(N,-1.e8,'f4')
    output=np.zeros((N,3),'f4');output[:]=[.038,.047,.060]
    a=np.radians(deg);cs,sn=np.cos(a),np.sin(a)
    R=np.array([[cs,0,sn],[0,1,0],[-sn,0,cs]],'f4')
    target=np.array([155,617,-70] if L else [-155,444,111],'f4')
    scale=H/(101 if L else 112)
    with filename.open('rb') as file:
        stream=mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ)
        size=struct.unpack_from('<I',stream,12)[0];doc=json.loads(stream[20:20+size])
        def arr(i):
            ac=doc['accessors'][i];view=doc['bufferViews'][ac['bufferView']]
            return np.ndarray((ac['count'],3) if ac['type']=='VEC3' else (ac['count']//3,3),{5123:'<u2',5125:'<u4',5126:'<f4'}[ac['componentType']],stream,28+size+view.get('byteOffset',0)+ac.get('byteOffset',0))
        for node in doc['nodes']:
            if node['name'][:2] not in (('17','18') if L else ('15','16')):continue
            for pr in doc['meshes'][node['mesh']]['primitives']:
                pos,nrm=map(lambda key:arr(pr['attributes'][key]),('POSITION','NORMAL'))
                faces=arr(pr['indices']);color=doc['materials'][pr['material']]
                for step in range(0,len(faces),2048):
                    t=faces[step:step+2048]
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
grid=np.empty((H*2,W*3,3),'u1')
for row,path in enumerate([B.parent/'face_audit/04/ready/Bolt.glb',D/'Bolt.glb']):
    for col,angle in enumerate([14,90,-46] if L else [10,90,156]):
        grid[row*H:(row+1)*H,col*W:(col+1)*W]=photo(path,angle)
Image.fromarray(grid).save(D/f'material_{s}.png')
