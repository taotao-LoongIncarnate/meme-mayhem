"""Independent binary read of the exact two accepted files, specific to these 4.5 blocks."""
from pathlib import Path
import numpy as np, gzip, hashlib, json, struct, mmap
D=Path(__file__).resolve().parent
def digest(f):
    with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
sha={k:digest(D/('Bolt.'+k)) for k in ['blend','glb']}
ref=json.loads((D/'closeup.json').read_text('utf8'))
assert all(ref[k]==v for k,v in sha.items())
f=(D/'Bolt.glb').open('rb')
buf=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
sz=struct.unpack_from('<I',buf,12)[0]
doc=json.loads(buf[20:20+sz])
assert not any(doc.get(k) for k in ['animations','skins','images','extensions'])
assert all(not n.get('skin') and not any(k in n for k in ['matrix','translation','rotation','scale','weights']) for n in doc['nodes'])
assert all(not pr.get('targets') for m in doc['meshes'] for pr in m['primitives'])
assert len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0]
def arr(i):
    ac=doc['accessors'][i];view=doc['bufferViews'][ac['bufferView']]
    assert not view.get('byteStride') and not ac.get('sparse')
    return np.frombuffer(buf,{5125:'<u4',5126:'<f4'}[ac['componentType']],count=ac['count']*(3 if ac['type']=='VEC3' else 1),offset=28+sz+view.get('byteOffset',0)+ac.get('byteOffset',0)).reshape(-1,3)
def compare(key,b):
    p=np.frombuffer(b[3],'<f4').reshape(-1,3)
    vt=np.frombuffer(b[9],'<i4')
    mat=np.frombuffer(b[12],'<i4')
    tag=np.frombuffer(b[13],'<i4')
    offs=np.frombuffer(b[16],'<i4')
    ct=np.diff(offs)
    assert len(tag)==len(mat)==len(ct) and np.all((ct==3)|(ct==4)) and offs[-1]==len(vt)
    assert set(mat)=={0,1} and set(tag)==set(range(-1,6))
    tri=np.empty(((ct-2).sum(),3),np.int32)
    node=next(n for n in doc['nodes'] if n['name'][:2]==key)
    mt=np.repeat(mat,ct-2);dt=np.repeat(tag,ct-2)
    names=[]
    # GLB primitives preserve ascending native vertex order within each material.
    for k,pr in enumerate(doc['meshes'][node['mesh']]['primitives']):
        ids=np.unique(vt[np.repeat(mat==k,ct)])
        v=arr(pr['attributes']['POSITION']);native=p[ids][:,[0,2,1]];native[:,2]*=-1
        assert np.array_equal(v,native)
        n=arr(pr['attributes']['NORMAL']);assert np.all(abs(np.linalg.norm(n,axis=1)-1)<.0001)
        tri[mt==k]=ids[arr(pr['indices'])]
        names.append(doc['materials'][pr['material']]['name'])
    assert names==['Sienna','Nails']
    for size in (3,4):
        rows=np.flatnonzero(ct==size)
        for j in range(0,len(rows),4096):
            ix=rows[j:j+4096];base=offs[ix]
            poly=vt[base[:,None]+np.arange(size)]
            idx=base-ix*2
            # Every native directed edge once. Both opposite diagonal directions cancel.
            tr=tri[idx[:,None]+np.arange(size-2)]
            a=tr.reshape(len(ix),-1);b_=np.roll(tr,-1,2).reshape(len(ix),-1)
            found=np.zeros_like(a,dtype=bool)
            for k in range(size):
                ok=(a==poly[:,k,None])&(b_==poly[:,(k+1)%size,None])
                assert np.all(ok.sum(1)==1)
                found|=ok
            if size==4:
                a=a[~found].reshape(-1,2);b_=b_[~found].reshape(-1,2)
                assert np.array_equal(a,b_[:,::-1])
    digits={}
    for i in range(1,6):
        sub=tri[dt==i]
        edges=np.stack((sub,np.roll(sub,-1,1)),2).reshape(-1,2)
        edges,cnt=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
        rim=edges[cnt==1]
        assert cnt.max()==2
        seen=set(np.unique(rim));total=len(np.unique(sub));roots=len(seen)
        assert total+len(sub)-len(edges)==1 and roots==len(rim)
        assert set(np.unique(sub))&set(np.unique(tri[dt!=i]))==seen
        frontier=set(seen)
        neighbors={int(k):set() for k in np.unique(sub)}
        for a,b2 in edges:neighbors[a].add(b2);neighbors[b2].add(a)
        while frontier:
            frontier={v for k in frontier for v in neighbors[k]}-seen
            seen.update(frontier)
        assert len(seen)==total
        digits[i]=dict(vertices=total,triangles=len(sub),shared_root_vertices=roots,nail_triangles=int((mt[dt==i]==1).sum()),shared_interior_vertices=0)
    return dict(vertices=len(p),native_polygons=len(ct),glb_triangles=len(tri),materials=names,exact_xyz=True,oriented_boundaries_match=True,digits=digits)
report=dict(sha256=sha,glb_meshes=len(doc['meshes']),glb_materials=len(doc['materials']),glb_skins=0,glb_animations=0,arms={})
with gzip.open(D/'Bolt.blend','rb') as src:
    assert src.read(12)==b'BLENDER-v405'
    key=None;codes={}
    while h:=src.read(24):
        code,n,_,dna,count=struct.unpack('<4siQii',h)
        codes[code]=codes.get(code,0)+1
        if code==b'ME\0\0':
            name=src.read(n)[42:44].decode('ascii')
            key=name if name in ('15','17') else None
            blocks=[None]
        elif key and code==b'DATA':
            blocks.append(src.read(n))
            if len(blocks)==17:
                report['arms']['L' if key=='17' else 'R']=compare(key,blocks)
                blocks=[];key=None
        else:
            for k in range(0,n,262144):assert len(src.read(min(262144,n-k)))==min(262144,n-k)
    assert codes[b'ENDB']==1 and len(report['arms'])==2
    assert not any(codes.get(k+b'\0\0') for k in [b'AC',b'AR',b'SO',b'KE'])
    report['native_id_block_counts']={'mesh':codes[b'ME\0\0'],'action':0,'armature':0,'sound':0,'shape_key':0}
# Prove every GLB primitive outside the two arms remains byte-identical.
with (D.parent/'Bolt.glb').open('rb') as old:
    assert hashlib.file_digest(old,'sha256').hexdigest()==ref['input']['glb']
    old.seek(0)
    with mmap.mmap(old.fileno(),0,access=mmap.ACCESS_READ) as raw:
        oldsz=struct.unpack_from('<I',raw,12)[0]
        source=json.loads(raw[20:20+oldsz])
        for k in ('asset','materials','nodes','meshes','scenes','buffers','bufferViews'):
            assert doc[k]==source[k],k
        assert len(doc['accessors'])==len(source['accessors'])
        for ac,prev in zip(doc['accessors'],source['accessors']):
            assert {k:v for k,v in ac.items() if k not in ('min','max')}=={k:v for k,v in prev.items() if k not in ('min','max')}
        others=0
        for node in doc['nodes']:
            if node['name'][:2] in ('15','17'):continue
            for pr in doc['meshes'][node['mesh']]['primitives']:
                for idx in [pr['indices'],*pr['attributes'].values()]:
                    ac=doc['accessors'][idx]
                    assert ac==source['accessors'][idx]
                    v=doc['bufferViews'][ac['bufferView']]
                    off=v['byteOffset'];size=v['byteLength']
                    for x in range(0,size,65536):
                        u=28+sz+off+x;y=28+oldsz+off+x;n=min(65536,size-x)
                        assert buf[u:u+n]==raw[y:y+n]
            others+=1
        report['unchanged_other_meshes']=others
        assert others==31
report['scope']='Compressed BHead arrays for both arm meshes only. No Blender evaluation or driver check.'
(D/'binary_check.json').write_text(json.dumps(report,indent=2),'utf8')
print({s:r['glb_triangles'] for s,r in report['arms'].items()})
