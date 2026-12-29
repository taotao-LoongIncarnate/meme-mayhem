"""Pack and project a standalone GLB; no Blender dependency or native scene in memory."""
from visual import B,old,packed,read,views
import numpy as np,sys,json,struct,hashlib
source=old/'final'
D=B/'study'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sys.argv[1:]==['pack']
assert digest(source/'Bolt.glb')=='da06c83a8aa1f14aeffd4c71bf941731c6f67cd5413b74c7a8ffc1c4125bb7c4'
report=json.loads((D/'native.json').read_text('utf8'))
def arrays(side):
    filepath=D/('arm_'+side+'.npz')
    assert filepath.stat().st_size<14000000 and digest(filepath)==report[side]['sha256']
    with np.load(filepath,allow_pickle=False) as f:
        return [f[i] for i in ('p','n','t','a','l')]
def export(parts):
    # Copy every unrelated accessor unmodified. Removed lacquer blobs and painted joint lines
    # are replaced by actual nail regions in each arm's continuous surface.
    orig,get=read(source/'Bolt.glb');body=bytearray()
    d={key:orig[key] for key in ['asset','materials','scene','scenes']}
    d.update(nodes=[],meshes=[],accessors=[],bufferViews=[])
    def store(data,kind):
        data=np.ascontiguousarray(data,dtype='<u4' if kind=='idx' else '<f4')
        i=len(d['accessors']);ac=dict(bufferView=i,componentType=5125 if kind=='idx' else 5126,count=int(data.size if kind=='idx' else len(data)),type='SCALAR' if kind=='idx' else 'VEC3')
        if kind=='pos':ac.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        d['bufferViews'].append(dict(buffer=0,byteLength=data.nbytes,byteOffset=len(body),target=34963 if kind=='idx' else 34962))
        d['accessors'].append(ac);body.extend(data.tobytes())
        return i
    def prim(p,n,t,mat):
        return dict(attributes=dict(POSITION=store(p,'pos'),NORMAL=store(n,'norm')),indices=store(t,'idx'),material=mat)
    for j,node in enumerate(orig['nodes']):
        if j in (15,17):continue
        obj=orig['meshes'][j];prims=[]
        if j in (14,16):
            p,n,t,a,label=arrays(parts[j])
            for mat in [0,1]:
                ids,ix=np.unique(t[a==mat],return_inverse=True)
                prims.append(prim(packed(p[ids]),packed(n[ids]),ix.reshape(-1,3),[0,22][mat]))
        else:
            for pr in obj['primitives']:
                at=pr['attributes'];assert set(at)=={'POSITION','NORMAL'}
                prims.append(prim(get(at['POSITION']),get(at['NORMAL']),get(pr['indices']),pr['material']))
        d['nodes'].append(dict(node,mesh=len(d['meshes'])))
        d['meshes'].append(dict(obj,primitives=prims))
    d['scenes'][0]['nodes']=list(range(len(d['nodes'])));d['buffers']=[dict(byteLength=len(body))]
    js=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode('utf8')
    js+=b' '*(-len(js)%4)
    with (B/'Bolt.glb').open('wb') as stream:
        stream.write(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(body),len(js),b'JSON'))
        stream.write(js);stream.write(struct.pack('<I4s',len(body),b'BIN\0'));stream.write(body)

assert not (B/'Bolt.glb').exists()
export({14:'R',16:'L'})
views(B/'Bolt.glb',B/'clay',620,750)
print(digest(B/'Bolt.glb'))
