"""Stream raw Blender blocks and GLB views. No scene or full-file allocation."""
from pathlib import Path
import os,re,struct,sys,json,hashlib
assert os.getenv('NEXT_FIGHTERS_SERIAL_ACTIVE') and sys.argv[-1]=='pack'
os.environ.update(OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
import numpy as np
D=Path(__file__).resolve().parent
work=D/'proof'
prior=D.parent/'v4/Ronaldo.glb'
assert not (D/'Ronaldo.glb').exists() and not (D/'Ronaldo.blend').exists()
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while block:=f.read(65536):h.update(block)
    return h.hexdigest()
def copyblock(f,w,n):
    while n:
        a=f.read(min(n,65536));assert a
        w.write(a);n-=len(a)
def portable():
    source=work/'assembled.blend'
    assert source.stat().st_size<44000000
    with source.open('rb') as f,(work/'clean.blend.part').open('wb') as out:
        h=f.read(12);assert h.startswith(b'BLENDER-v');out.write(h)
        while header:=f.read(24):
            tag,size=struct.unpack_from('<4sI',header)
            out.write(header)
            if tag==b'DATA' and size==2088:
                data=bytearray(f.read(size))
                if data[:20]==b'Save As Blender File' and re.match(rb'[A-Za-z]:[\\/]',data[96:99]):
                    stop=data.index(0,96,1120);data[96:stop]=b'//'.ljust(stop-96,b'\0')
                out.write(data)
            else:copyblock(f,out,size)
    assert source.stat().st_size==(work/'clean.blend.part').stat().st_size
    tail=b''
    with (work/'clean.blend.part').open('rb') as f:
        while data:=f.read(65536):
            segment=tail+data
            assert not re.search(rb'(?i)[a-z]:[\\/]users[\\/]',segment)
            tail=data[-32:]
def glb():
    assert digest(prior)=='27ca69d089a5b64d9ecf7e4758f093840e708d197a193d3bdd6c420b4311159b'
    with prior.open('rb') as f:
        f.seek(12);n=struct.unpack('<I',f.read(4))[0];f.read(4)
        doc=json.loads(f.read(n));views=doc['bufferViews'];access=doc['accessors']
        old=[(28+n+v['byteOffset'],v['byteLength']) for v in views]
        replace={};used=set()
        def patch(k,v):
            a=access[k]
            if k in used:
                a=a.copy();views.append(views[a['bufferView']].copy());a['bufferView']=len(views)-1
                access.append(a);k=len(access)-1
            used.add(k);a['count']=len(v)
            if a['type']=='SCALAR':
                a['componentType']=5123 if v.max()<65535 else 5125
                v=v.astype('<u2' if a['componentType']==5123 else '<u4')
            if 'min' in a:a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
            assert np.isfinite(v).all()
            replace[a['bufferView']]=v.tobytes()
            return k
        for side in ('Right','Left'):
            receipt=json.loads((work/(side+'.json')).read_bytes())
            p=work/(side+'.npz')
            assert p.stat().st_size<12100000 and digest(p)==receipt['output'] and receipt['side']==side
            with np.load(p,allow_pickle=False) as src:
                for label,code in [('arm','04.2'),('nails','04.3')]:
                    prim=next(m for m in doc['meshes'] if m['name'].startswith(code+'  '+side))['primitives'][0]
                    attr=prim['attributes']
                    for key,k in [('POSITION','_co'),('NORMAL','_no')]:
                        v=src[label+k];attr[key]=patch(attr[key],np.stack((v[:,0],v[:,2],-v[:,1]),1))
                    if 'COLOR_0' in attr:attr['COLOR_0']=patch(attr['COLOR_0'],src['sunset'][:,:3])
                    prim['indices']=patch(prim['indices'],src[label+'_ix'].ravel())
        assert len(replace)==14
        offset=0
        for i,v in enumerate(views):
            if i in replace:v['byteLength']=len(replace[i])
            v['byteOffset']=offset
            offset+=(v['byteLength']+3)//4*4
        doc['buffers'][0]['byteLength']=offset
        meta=json.dumps(doc,separators=(',',':')).encode()
        meta+=b' '*(-len(meta)%4)
        with (work/'packed.glb.part').open('wb') as w:
            w.write(struct.pack('<4sIIII',b'glTF',2,len(meta)+offset+28,len(meta),0x4E4F534A))
            w.write(meta);w.write(struct.pack('<II',offset,0x004E4942))
            for i,v in enumerate(views):
                if i in replace:w.write(replace.pop(i))
                else:
                    pos,size=old[i];f.seek(pos);copyblock(f,w,size)
                w.write(bytes(-v['byteLength']%4))
            assert w.tell()==len(meta)+offset+28
portable();glb()
(work/'packed.glb.part').rename(D/'Ronaldo.glb')
(work/'clean.blend.part').rename(D/'Ronaldo.blend')
print('PASS packed',digest(D/'Ronaldo.glb'),digest(D/'Ronaldo.blend'))

