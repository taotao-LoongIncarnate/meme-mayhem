"""Direct near-field proof from two GLBs. One hand and one tile at a time."""
import os,sys,struct,hashlib,json,mmap,math
from pathlib import Path
assert os.getenv('NEXT_FIGHTERS_SERIAL_ACTIVE')
os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
S=D.parents[3]/'tooling/skills/fighter-sculpt-review/scripts'
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while data:=f.read(65536):h.update(data)
    return h.hexdigest()
assert digest(S/'review.py')=='e6232657b9deae03417f0a91ee576f90cf1ffe9b88d4b7be633a36053778d3ad'
sys.path.insert(0,str(S))
from review import raster,unit,np
from PIL import Image, ImageDraw, ImageFont
assert digest(D.parent/'v4/Ronaldo.glb')=='27ca69d089a5b64d9ecf7e4758f093840e708d197a193d3bdd6c420b4311159b'
size=432
def read(p,side):
    assert p.stat().st_size < 18000000
    with p.open('rb') as fp,mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as src:
        n=struct.unpack_from('<I',src,12)[0]
        g=json.loads(src[20:20+n])
        assert len(g['meshes'])==39 and all(set(node)=={'name','mesh'} for node in g['nodes'])
        def arr(ac):
            a=g['accessors'][ac];v=g['bufferViews'][a['bufferView']]
            assert 'byteStride' not in v and 'sparse' not in a and a['count']<400000
            return np.frombuffer(src,{5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*(1 if a['type']=='SCALAR' else 3),28+n+v['byteOffset']+a.get('byteOffset',0)).reshape(-1,3).copy()
        pos=[];norm=[];tris=[];offset=0
        for name in ('04.2  '+side,'04.3  '+side):
            prim=next(m for m in g['meshes'] if m['name'].startswith(name))['primitives'][0]
            pos.append(arr(prim['attributes']['POSITION']))
            norm.append(arr(prim['attributes']['NORMAL']))
            tris.append(arr(prim['indices']).astype('i4')+offset)
            offset+=len(pos[-1])
    x=np.concatenate(pos);norm=np.concatenate(norm);t=np.concatenate(tris)
    # Orthogonal wrist reference, common to both revisions. No posing of the mesh.
    s=1 if side=='Left' else -1
    origin=np.array([s*185+7.41,403+.038*s*185,-40+.048*s*185*.149])
    up=np.array([s*.515+.0325,-.854+s*.0196,-.075+.088*s])
    up/=np.linalg.norm(up)
    fore=np.array([.038,.075,1.])
    right=np.cross(up,fore);right/=np.linalg.norm(right)
    axes=np.stack([right,up,np.cross(right,up)],1)
    return (x/.00231-origin)@axes,norm@axes,t
def tile(mesh,angle,span,y,wire):
    x,n,t=mesh
    ix=np.flatnonzero((x[t,1]>y-span*.51).any(1))
    depth,face,bc,basis=raster(x,t,ix,np.array([0,y,0]),span,angle,size)
    rgb=np.full((size*size,3),[25,32,41],np.uint8)
    keep=np.flatnonzero(face.ravel()>=0)
    for start in range(0,len(keep),24000):
        k=keep[start:start+24000];tri=t[face.ravel()[k]]
        normal=unit(np.einsum('ij,ijk->ik',bc[k],n[tri]))@basis
        key=np.maximum(0,normal@np.array([-.68,.64,.36]))
        fill=np.maximum(0,normal@np.array([.82,.11,.42]))
        gray=(.135+.66*key+.18*fill+.10*(1-np.abs(normal[:,2]))**4)**.49
        c=gray[:,None]*np.array([245.,234.,215.])
        if wire:
            corners=((x[tri]@basis)[:,:,:2])*size/span
            edges=np.roll(corners,1,1)-np.roll(corners,2,1)
            area=abs(edges[:,0,0]*edges[:,1,1]-edges[:,0,1]*edges[:,1,0])
            edge=(bc[k]*area[:,None]/np.maximum(np.linalg.norm(edges,axis=-1),1e-9)).min(1)
            c*=np.clip(edge+.3,.3,1)[:,None]*np.array([.71,.99,1.07])
        rgb[k]=np.clip(c,0,255).astype('u1')
    return Image.fromarray(rgb.reshape(size,size,3))
font=ImageFont.load_default(size=15)
for side in ('Right','Left'):
    sheet=Image.new('RGB',(5*size,2*size))
    for j,folder in enumerate((D.parent/'v4',D)):
        mesh=read(folder/'Ronaldo.glb',side)
        for i,(ang,span,y,wire,label) in enumerate(((180,112,39,0,'DORSAL'),(0,112,39,0,'PALMAR'),(53,112,39,0,'OBLIQUE'),(21,62,37,0,'WEB'),(21,62,37,1,'GLB'))):
            img=tile(mesh,ang,span,y,wire)
            draw=ImageDraw.Draw(img)
            text=['V4B','V5'][j]+'    '+label
            draw.text((6,5),text,font=font,fill='#fae2bd',stroke_width=2,stroke_fill='#192029')
            sheet.paste(img,(size*i,size*j))
        del mesh
    sheet.save(D/('Hand_'+side+'.png'))
    print('CHECK',side,sheet.size,flush=True)

