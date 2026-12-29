"""Bolt: repair only exact zero-length edges. Keep corner shading separate from connectivity."""
import sys, json, math, struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import rebuild as R
from rebuild import A,k,mode,start,b,np,sha,Vector,Matrix,clear_png
assert k=='04'
src=R.D; D=R.D=A/k/'final';D.mkdir(exist_ok=True)
U=.00238
affected=[2,3,11,22,27]
def hand(sc):
    from mathutils.bvhtree import BVHTree
    o=next(x for x in sc.objects if x.name.startswith('17 •'))
    me=o.data
    assert o.matrix_world==Matrix.Identity(4)
    v=R.coords(me)
    t=np.empty(3*len(me.loop_triangles),'i4');me.loop_triangles.foreach_get('vertices',t)
    t=t.reshape(-1,3)
    # Include whole wrist and all finger roots. The far side of the upper arm lies at x < 100.
    f=t[np.any((v[:,0]>111*U)[t] & (v[:,2]>566*U)[t],axis=1)]
    ids,local=np.unique(f,return_inverse=True)
    local=local.reshape(-1,3).tolist()
    tree=BVHTree.FromPolygons(v[ids].tolist(),local,all_triangles=True,epsilon=0.0)
    p=[(a,c) for a,c in tree.overlap(tree) if a<c and set(local[a]).isdisjoint(local[c])]
    print('fist overlaps',len(p),len(f),flush=True)
    if p:print(v[f[p[0][0]]]/U,v[f[p[0][1]]]/U,flush=True)
    # Count edge-adjacent face components of the entire arm, including enclosed shells.
    import bmesh
    bm=bmesh.new();bm.from_mesh(me)
    active=[f for f in bm.faces];sizes=[]
    for face in active:
        if face.tag:continue
        face.tag=True;stack=[face];count=0
        while stack:
            x=stack.pop();count+=1
            for e in x.edges:
                for q in e.link_faces:
                    if not q.tag:q.tag=True;stack.append(q)
        sizes.append(count)
    checks=dict(skin_component_polygons=sorted(sizes,reverse=True),nonmanifold_vertices=sum(not x.is_manifold for x in bm.verts),boundary_edges=sum(x.is_boundary for x in bm.edges),nonmanifold_edges=sum(not x.is_manifold for x in bm.edges),wrist_and_fist_triangles=len(f),disjoint_triangle_overlap_pairs=len(p))
    bm.free()
    print(checks,flush=True)
    return checks
def zero(v,t):
    x,y,z=v.astype('f8')[t].transpose(1,0,2)
    return (np.cross(y-x,z-x)==0).all(1)
def compact(a,data):
    acc=R.d['accessors'][a];view=R.d['bufferViews'][acc['bufferView']]
    assert not acc.get('byteOffset',0)
    old=R.attr(a)
    assert old.nbytes==view['byteLength']
    new=np.asarray(data,dtype=old.dtype)
    assert len(new)<=len(old)
    old[:len(new)]=new;old[len(new):]=0
    acc['count']=new.size if acc['type']=='SCALAR' else len(new)
    view['byteLength']=new.nbytes
    for rule in ('min','max'):
        if rule in acc:acc[rule]=getattr(new,rule)(axis=0).tolist() if acc['type']!='SCALAR' else [int(getattr(new,rule)())]
def repair(i):
    d=R.d;label=d['nodes'][i]['name'];o=b.data.objects[label]
    assert o.matrix_world==Matrix.Identity(4)
    expected={}
    for pr in d['meshes'][i]['primitives']:
        attrs=pr['attributes'];pos=R.attr(attrs['POSITION']);tr=R.attr(pr['indices'])
        bad=zero(pos,tr)
        if not bad.any():continue
        mat=d['materials'][pr['material']]['name']
        expected[mat]=int(bad.sum())
        ids,indices=np.unique(tr[~bad],return_inverse=True)
        for acc in attrs.values():
            if len(ids)!=len(pos):compact(acc,R.attr(acc)[ids])
        compact(pr['indices'],indices.reshape(-1,3))
    print(label,expected,flush=True)
    ev=o.evaluated_get(b.context.evaluated_depsgraph_get()).data
    v=R.coords(ev)
    def extract(arr,key,width,dtype='i4'):
        a=np.empty(len(arr)*width,dtype);arr.foreach_get(key,a);return a.reshape(-1,width)
    tr=extract(ev.loop_triangles,'vertices',3);loops=extract(ev.loop_triangles,'loops',3)
    mats=extract(ev.loop_triangles,'material_index',1).ravel()
    n=extract(ev.corner_normals,'vector',3,'f4')
    bad=zero(v,tr)
    assert {m.name:int((mats[bad]==j).sum()) for j,m in enumerate(ev.materials) if (mats[bad]==j).any()}==expected
    remap=np.arange(len(v))
    for t in tr[bad]:
        pairs=[(a,c) for a,c in zip(t,np.roll(t,1)) if np.array_equal(v[a],v[c])]
        assert len(pairs)==1
        a,c=pairs[0];remap[remap==remap[c]]=remap[a]
    ids,tri=np.unique(remap[tr[~bad]],return_inverse=True);tri=tri.reshape(-1,3)
    assert np.array_equal(v[ids][tri],v[tr[~bad]])
    # Only these five evaluated parts are baked. Preserve material order, slots and corner normals.
    me=b.data.meshes.new(o.data.name+' | clean')
    me.from_pydata(v[ids].tolist(),[],tri.tolist())
    for item in o.data.materials:me.materials.append(item)
    me.polygons.foreach_set('material_index',mats[~bad]);me.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
    assert not me.validate(clean_customdata=False)
    me.update()
    wanted=n[loops[~bad].ravel()]
    me.normals_split_custom_set(wanted.tolist());me.update()
    delta=np.linalg.norm(extract(me.corner_normals,'vector',3,'f4')-wanted,axis=1)
    result=dict(removed=expected,merged=len(v)-len(ids),max_normal_delta=float(delta.max()),baked=[m.type for m in o.modifiers])
    old=o.data;o.modifiers.clear();o.data=me
    b.context.view_layer.update()
    print(result,flush=True)
    return result
if mode=='repair':
    info=json.loads((src/'changes.json').read_text('utf8'))
    assert sha(src/'Bolt.blend')==info['blend'] and sha(src/'Bolt.glb')==info['glb']
    sc=R.sc=start(src/'Bolt.blend');R.strip()
    info['previous']={s:info[s] for s in ('glb','blend')}
    info['hand']=hand(sc)
    buf=R.buf=bytearray((src/'Bolt.glb').read_bytes())
    size=struct.unpack_from('<I',buf,12)[0];base=R.base=28+size
    d=R.d=json.loads(buf[20:20+size])
    info['cleanup']={d['nodes'][i]['name']:repair(i) for i in affected}
    assert sum(sum(o['removed'].values()) for o in info['cleanup'].values())==102
    js=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode('utf8')
    js+=b' '*(-len(js)%4)
    target=D/'Bolt.glb'
    with target.open('wb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf)-base,len(js),b'JSON'))
        f.write(js);f.write(memoryview(buf)[base-8:])
    R.save_portable()
    info['blend']=sha(target.with_suffix('.blend'));info['glb']=sha(target)
    (D/'changes.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),'utf8')
