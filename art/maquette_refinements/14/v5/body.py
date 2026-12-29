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
import io
assert digest(D/'Ronaldo.glb')=='fa527020a2650521c9bbbbcaade20215d498f76bac652598176ccef34dba01e3'
# Render exact GLB coordinates. Resolve depth by batches so the whole model is never decompressed.
def draw(path,angle,clay,size=760):
    canvas=np.full((size,size,3),[29,34,44],np.uint8)
    zbuf=np.full((size,size),-np.inf)
    with path.open('rb') as fp,mmap.mmap(fp.fileno(),0,access=mmap.ACCESS_READ) as src:
        n=struct.unpack_from('<I',src,12)[0];g=json.loads(src[20:20+n])
        assert len(g['meshes'])==39 and all(set(nd)=={'name','mesh'} for nd in g['nodes'])
        def arr(i):
            a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
            assert 'byteStride' not in v and 'sparse' not in a and a['count']<=400000
            width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
            return np.frombuffer(src,{5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*width,28+n+v['byteOffset']+a.get('byteOffset',0)).reshape(-1,width).copy()
        for m in g['meshes']:
            for p in m['primitives']:
                a=p['attributes']
                x=arr(a['POSITION']);norm=arr(a['NORMAL']);t=arr(p['indices']).astype('i4').reshape(-1,3)
                mat=g['materials'][p['material']].get('pbrMetallicRoughness',{})
                colors=np.ones_like(x)*np.array(mat.get('baseColorFactor',[1]*4)[:3])
                if 'COLOR_0' in a:colors*=arr(a['COLOR_0'])[:,:3]
                if 'baseColorTexture' in mat:
                    tex=mat['baseColorTexture'];srcimg=g['images'][g['textures'][tex['index']]['source']]
                    v=g['bufferViews'][srcimg['bufferView']];at=28+n+v['byteOffset']
                    with Image.open(io.BytesIO(src[at:at+v['byteLength']])) as image:
                        assert image.size==(256,256)
                        # Low-pass weave before minification at the distant full-length camera.
                        swatch=np.asarray(image.convert('RGB').resize((16,16),Image.Resampling.BOX))
                        uv=(arr(a['TEXCOORD_0'])*16).astype(int)%16
                        colors*=(swatch[uv[:,1],uv[:,0]]/255.)**2.2
                if clay:colors[:]=(.66,.64,.59)
                for lo in range(0,len(t),24000):
                    part=t[lo:lo+24000]
                    z,face,b,axes=raster(x,part,np.arange(len(part)),np.array([0,.926,0]),2.01,angle,size)
                    good=(z>zbuf)&(face>=0)
                    zbuf[good]=z[good]
                    ids=np.flatnonzero(good)
                    for j in range(0,len(ids),18000):
                        i=ids[j:j+18000];tri=part[face.ravel()[i]]
                        N=unit(np.einsum('ij,ijk->ik',b[i],norm[tri]))@axes
                        C=np.einsum('ij,ijk->ik',b[i],colors[tri])
                        k=np.maximum(0,N@np.array([-.64,.62,.46]))
                        f=np.maximum(0,N@np.array([.88,.1,.29]))
                        rim=np.maximum(0,N@np.array([.77,.39,-.48]))
                        lum=.26+.73*k+.16*f
                        lit=lum[:,None]*C+rim[:,None]**3*np.array([.31,.20,.102])
                        canvas.reshape(-1,3)[i]=(np.clip(lit,0,1)**.4545*255).astype('u1')
                    del b,z,face,good
    return Image.fromarray(canvas[:,110:-110])
sheet=Image.new('RGB',(2160,1520))
for row,folder in enumerate((D.parent/'v4',D)):
    for col,(angle,clay) in enumerate([(-9,False),(0,True),(49,True),(180,False)]):
        tile=draw(folder/'Ronaldo.glb',angle,clay)
        ImageDraw.Draw(tile).text((12,8),['V4B','V5'][row]+'    '+str(angle)+' deg',font=ImageFont.load_default(size=18),fill='#edd6aa')
        sheet.paste(tile,(540*col,760*row))
        print('CHECK',row,col,flush=True)
sheet.save(D/'Body.png')

