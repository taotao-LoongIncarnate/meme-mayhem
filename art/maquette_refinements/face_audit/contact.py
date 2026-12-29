"""Local contact reconstruction on the two sides of the same folded-finger seam."""
from pathlib import Path
import sys,struct,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import rebuild as R, cleanup as C
from rebuild import A,k,mode,start,b,sha,Vector,Matrix,clear_png
from mathutils.geometry import delaunay_2d_cdt
from forms import pack,unpack
def stripmask(v,t):
 x,y,z=v[t].mean(1).T;h=x-150.65;w=z-630.35-.585*h
 return (x>149.95)&(x<156.2)&(y>54.0)&(y<59.2)&(abs(w)<1.15)
def bounds(t):
 arcs=np.concatenate([t[:,[i,(i+1)%3]] for i in range(3)])
 s=set(map(tuple,arcs));return [tuple(map(int,(a,b))) for a,b in s if (b,a) not in s]
def loops(e):
 path=dict(e)
 if len(path)!=len(e):return 'bad'
 loops=[]
 while path:
    s=min(path);a=s;l=[]
    while True:
        l.append(a);a=path.pop(a)
        if a==s:break
    loops.append(l)
 return loops

def addpatch(v,ring,front):
    # A concave valley on the exterior side; a separate concave valley on the inside.
    p=[]
    for h in np.linspace(-.15,5.22,9):
        for dw in [-.53,0,.53]:
            y=55.56+.107*h+.026*h*h-1.41*dw*dw if front else 56.37+.105*h+.048*h*h+1.15*dw*dw
            p.append([150.65+h,y,630.35+.585*h+dw])
    coords=np.vstack([v[ring],p])[:,[0,2]]-[150.65,630.35]
    l=len(ring); chain=list(range(l))
    result=delaunay_2d_cdt([Vector(x) for x in coords],[],[chain],1,1e-6)
    new,edges,faces,orig,_,_=result
    assert len(new)==len(coords) and all(len(q)==1 for q in orig)
    mapping=np.array(ring+list(range(len(v),len(v)+len(p))))
    tri=mapping[np.array(orig).ravel()[np.asarray(faces)]]
    if not front:tri=tri[:,::-1]
    assert len(tri)==l-2+2*len(p)
    assert set(bounds(tri))==set(zip(ring,ring[1:]+ring[:1]))
    return np.vstack([v,p]),tri
def build():
    prev=A/'04'/'final';dest=R.D=A/'04'/'ready';dest.mkdir(exist_ok=True)
    info=json.loads((prev/'changes.json').read_text('utf8'))
    sc=R.sc=start(prev/'Bolt.blend');R.strip()
    buf=R.buf=bytearray((prev/'Bolt.glb').read_bytes());size=struct.unpack_from('<I',buf,12)[0];base=R.base=28+size
    d=R.d=json.loads(buf[20:20+size])
    pr,=d['meshes'][16]['primitives']
    ap,an,ai=pr['attributes']['POSITION'],pr['attributes']['NORMAL'],pr['indices']
    pos=R.attr(ap).copy();tr=R.attr(ai).astype('i4');v=unpack(pos)
    mask=stripmask(v,tr);rings=loops(bounds(tr[mask]))
    assert mask.sum()==193 and list(map(len,rings))==[39,30]
    v,tp=addpatch(v,rings[0],True);v,tq=addpatch(v,rings[1],False)
    patch=np.vstack([tp,tq]);alltri=np.vstack([tr[~mask],patch])
    ids,inverse=np.unique(alltri,return_inverse=True);fresh=inverse.reshape(-1,3)
    p=pack(v[ids]).astype('f4')
    o=b.data.objects[d['nodes'][16]['name']];me=o.data
    # Preserve uncut quads. Split only the quads touching the excised band.
    orig=R.gltf(R.coords(me))
    order=np.argsort(R.key(pos));match=np.argsort(R.key(orig))
    assert np.array_equal(pos[order],orig[match])
    g=np.zeros(len(match),'i4');g[match]=order
    tr2=np.empty(3*len(me.loop_triangles),'i4');me.loop_triangles.foreach_get('vertices',tr2)
    tr2=g[tr2.reshape(-1,3)]
    removed=stripmask(v,tr2)
    assert set(map(tuple,np.sort(tr2[removed],axis=1)))==set(map(tuple,np.sort(tr[mask],axis=1)))
    poly=np.empty(len(tr2),'i4');me.loop_triangles.foreach_get('polygon_index',poly)
    touched=np.isin(poly,np.unique(poly[removed]))
    quads=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',quads)
    qmask=np.ones(len(me.polygons),bool);qmask[poly[removed]]=False
    quads=g[quads.reshape(-1,4)[qmask]]
    remap=np.full(len(v),-1);remap[ids]=np.arange(len(ids))
    faces=remap[quads].tolist()+remap[tr2[touched & ~removed]].tolist()+remap[patch].tolist()
    out=b.data.meshes.new('17 | Finger contact')
    out.from_pydata((p[:,[0,2,1]]*[1,-1,1]).tolist(),[],faces)
    for mat in me.materials:out.materials.append(mat)
    out.polygons.foreach_set('use_smooth',np.ones(len(faces),bool));out.update()
    assert not out.validate(clean_customdata=False)
    o.data=out;b.context.view_layer.update()
    status=C.hand(sc)
    assert len(status['skin_component_polygons'])==1 and not any(status[f] for f in ('nonmanifold_vertices','boundary_edges','nonmanifold_edges','disjoint_triangle_overlap_pairs'))
    n=R.gltf(R.coords(out,'normal'))
    oldn=R.attr(an).copy();same=np.isin(ids,np.unique(patch),invert=True)
    n[same]=oldn[ids[same]]
    assert np.allclose(np.linalg.norm(n,axis=1),1,atol=1.e-5)
    C.compact(ap,p);C.compact(an,n);C.compact(ai,fresh)
    js=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode('utf8');js+=b' '*(-len(js)%4)
    target=dest/'Bolt.glb'
    with target.open('wb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf)-base,len(js),b'JSON'))
        f.write(js);f.write(memoryview(buf)[base-8:])
    R.save_portable()
    info['hand_pre_cleanup']=info['hand'];info['hand']=status
    info['before_contact']={s:info[s] for s in ('glb','blend')}
    info['contact']=dict(before_triangles=int(mask.sum()),after_triangles=len(patch),outer_border=len(rings[0]),inner_border=len(rings[1]),unaffected_quads=len(quads),changed_vertices_interior_old=int(len(pos)-same.sum()),new_interior=len(v)-len(pos))
    info['blend']=sha(target.with_suffix('.blend'));info['glb']=sha(target)
    (dest/'changes.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),'utf8')
if mode=='contact':build()
