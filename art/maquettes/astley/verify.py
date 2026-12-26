"""Re-open native scene and GLB separately. Run with Blender 4.5 LTS -b -t 1."""
import os
if os.name=='nt':
    import ctypes as ct
    k32=ct.windll.kernel32
    this=ct.c_void_p(-1)
    current,system=ct.c_size_t(),ct.c_size_t()
    if k32.GetProcessAffinityMask(this,ct.byref(current),ct.byref(system)):
        allowed=[1<<i for i in range(64) if current.value & (1<<i)]
        mask=sum(allowed[-1:])
        if not k32.SetProcessAffinityMask(this,ct.c_size_t(mask)): raise RuntimeError('CPU limit failed')
        if not k32.SetPriorityClass(this,64): raise RuntimeError('Priority limit failed')
        print('Blender idle priority, affinity',hex(mask),flush=True)

import bpy as b, json, struct, hashlib, math, sys
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
import numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent
concept='里克·阿斯特利_被钓到了_三维卡通人物设定手板_主姿势与三视图.png'
ref=next((p/'art'/'concepts'/concept for p in D.parents if (p/'art'/'concepts'/concept).exists()),D/concept)
reference_digest='73177e56c983e2ad3e573aa0a50529c7f7148f2846b51c81fb06b206d46d2c69'
files=['Astley.blend','Astley.glb','Astley_Studio.png','Astley_Views.png','Astley_Detail.png']
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def tree(objects):
    points=[];faces=[]
    for o in objects:
        k=len(points)
        points.extend([o.matrix_world@v.co for v in o.data.vertices])
        faces.extend([tuple(k+i for i in p.vertices) for p in o.data.loop_triangles])
    return BVHTree.FromPolygons(points,faces,all_triangles=True),points
def static_check():
    assert len(b.data.sounds)==len(b.data.speakers)==0 and all(sc.sequence_editor is None or len(sc.sequence_editor.strips_all)==0 for sc in b.data.scenes)
    assert len(b.data.actions)==len(b.data.armatures)==len(b.data.shape_keys)==0
    libraries=[b.data.objects,b.data.scenes,b.data.materials,b.data.meshes,b.data.cameras,b.data.lights,b.data.worlds,b.data.node_groups]
    ids=[i for l in libraries for i in l]
    ids.extend([i.node_tree for i in ids if getattr(i,'node_tree',None)])
    for obj in ids:
        ad=getattr(obj,'animation_data',None)
        assert ad is None or (not ad.action and not ad.drivers and not ad.nla_tracks),obj.name
    assert all(not o.constraints and not o.modifiers and o.type!='ARMATURE' for o in b.context.scene.objects)
def check():
    b.context.view_layer.update()
    static_check()
    objs=[o for o in b.context.scene.objects if o.type=='MESH' and o.name!='Seamless']
    assert len(objs)>30
    nodes={o.name:o for o in objs}
    by_mesh={};mats=set();mins=[];maxs=[]
    for o in objs:
        mesh=o.data
        assert len(mesh.polygons) and not mesh.shape_keys and not mesh.validate(verbose=False),o.name
        mesh.calc_loop_triangles()
        p=np.empty(3*len(mesh.vertices),np.float32)
        mesh.vertices.foreach_get('co',p)
        assert np.isfinite(p).all()
        p=p.reshape(-1,3).astype(np.float64)
        mat=np.array(o.matrix_world,dtype=np.float64)
        p=p@mat[:3,:3].T+mat[:3,3]
        mins.append(p.min(axis=0));maxs.append(p.max(axis=0))
        faces=np.empty(3*len(mesh.loop_triangles),np.int32)
        mesh.loop_triangles.foreach_get('vertices',faces)
        assert faces.min()>=0 and faces.max()<len(p)
        idx=faces.reshape(-1,3)
        assert np.all(np.diff(np.sort(idx,axis=1),axis=1)>0)
        uvw=p[idx]
        a=np.linalg.norm(np.cross(uvw[:,1]-uvw[:,0],uvw[:,2]-uvw[:,0]),axis=1)*.5
        assert np.isfinite(a).all() and a.min()>0,o.name
        counts={m.name:0 for m in mesh.materials}
        for f in mesh.polygons:counts[mesh.materials[f.material_index].name]+=len(f.vertices)-2
        assert counts and all(counts.values()),o.name
        mats.update(counts)
        # GLB may split vertices at shading boundaries. Compare geometry by its distinct positions.
        unique=np.unique(p.round(6),axis=0)
        by_mesh[o.name]=(counts,unique,len(idx),float(a.sum()),int(np.sum(a<1e-15)))
    contact={}
    def get(*names):return [o for o in objs if o.name.startswith(names)]
    def clearance(label,group1,group2,limit=None):
        a,_=tree(group1);c,points=tree(group2)
        hits=a.overlap(c)
        gap=min(a.find_nearest(p)[3] for p in points)
        contact[label]={'intersecting_pairs':len(hits),'nearest_sample_mm':round(gap*1000,4)}
        print('CHECK contact',label,len(hits),round(gap*1000,4),flush=True)
        if hits:
            print('CHECK overlap',[(x.name,y.name,len(tree([x])[0].overlap(tree([y])[0]))) for x in group1 for y in group2 if tree([x])[0].overlap(tree([y])[0])],flush=True)
        if limit:assert gap*1000<limit,(label,gap,limit)
    hands={};hand_checks={}
    for side in ('Right','Left'):
        palm=nodes['Hand | '+side]
        hands[side]=[palm,nodes['Knuckle lines | '+side]]
        clearance(side+'_coat',get('Polo','Blazer','Belt','Trouser'),hands[side])
        assert tree([palm])[0].overlap(tree(get('Sleeve | '+side))[0]),side
        me=palm.data
        # Extra check for any nonadjacent triangles crossing within a hand.
        bvh,_=tree([palm])
        tri=[set(t.vertices) for t in me.loop_triangles]
        nonadjacent=[(a,c) for a,c in bvh.overlap(bvh) if a<c and tri[a].isdisjoint(tri[c])]
        print('CHECK palm self',side,len(nonadjacent),flush=True)
        hand_checks[side]=len(nonadjacent)
        assert not nonadjacent,side
        edges=[[] for _ in me.vertices]
        for edge in me.edges:
            a,c=edge.vertices;edges[a].append(c);edges[c].append(a)
        seen={0};queue=[0]
        while queue:
            for index in edges[queue.pop()]:
                if index not in seen:
                    queue.append(index);seen.add(index)
        assert len(seen)==len(edges),(side,len(seen),len(edges))
    clearance('hands',hands['Right'],hands['Left'])
    clearance('coat_trousers',get('Blazer | canvas'),get('Pleats','Trouser'))
    clearance('coat_shirting',get('Blazer | canvas'),get('Polo | woven'))
    prop=get('Mic |')
    assert len(prop)==6
    boots=get('Loafer')
    pole=[nodes['Mic | weight'],nodes['Mic | telescoping tube'],nodes['Mic | mount'],nodes['Mic | black capsule']]
    for a,c in zip(pole,pole[1:]):
        assert tree([a])[0].overlap(tree([c])[0]),(a.name,c.name)
    for group in [boots,get('Sleeve','Hand'),get('Head','Wave','Coiffure')]:
        clearance('mic_'+group[0].name.split(' |')[0],prop,group)
    for axis,point in [('X',0),('Camera',-7)]:
        r=math.radians(point)
        def screen(obj):
            for o in obj:
                for v in o.data.vertices:
                    p=o.matrix_world@v.co
                    yield 1000*(p.x*math.cos(r)+p.y*math.sin(r))
        gap=min(screen(boots))-max(screen([pole[0]]))
        assert gap>80,gap
        contact['mic_'+axis+'_gap']={'gap_mm':round(gap,3),'intersecting_pairs':0}
    lo=np.min(mins,axis=0);hi=np.max(maxs,axis=0)
    assert abs(lo[2])<.0002 and 1.71<hi[2]<1.86,(lo,hi)
    supports=boots+[pole[0]]
    assert len(supports)==3
    floor={}
    for o in supports:
        z=min((o.matrix_world@v.co).z for v in o.data.vertices)
        floor[o.name]=round(z*1000,4)
        assert abs(z)<.0001,(o.name,z)
    assert all(c['intersecting_pairs']==0 for c in contact.values())
    contact.update(support_min_mm=floor,both_hands_connected=True,non_adjacent_hand_surface_pairs=hand_checks)
    stats=dict(meshes=len(objs),materials=len(mats),triangles=sum(v[2] for v in by_mesh.values()),bounds_m=[lo.round(6).tolist(),hi.round(6).tolist()],size_xyz_m=(hi-lo).round(6).tolist())
    print('CHECK',stats,contact,flush=True)
    return stats,by_mesh,contact
b.ops.wm.open_mainfile(filepath=str(D/files[0]))
native,A,contact=check()
assert b.context.scene.camera and b.context.scene.cycles.device=='CPU' and len(b.data.lights)==4
data=(D/files[1]).read_bytes()
magic,version,size,n,kind=struct.unpack_from('<4sIII4s',data)
assert (magic,version,size,kind)==(b'glTF',2,len(data),b'JSON')
g=json.loads(data[20:20+n])
assert all(not g.get(k) for k in ('skins','animations','cameras','images'))
assert all('uri' not in v for v in g['buffers'])
assert len(g['meshes'])==len(g['nodes'])==native['meshes']
assert len(g['materials'])==native['materials']
assert 'COLOR_0' in next(m for m in g['meshes'] if m['name'].startswith('Head |'))['primitives'][0]['attributes']
assert len(g['buffers'])==1
assert sum(g['accessors'][p['indices']]['count'] for m in g['meshes'] for p in m['primitives'])==3*native['triangles']
assert all('material' in p and 'NORMAL' in p['attributes'] and p.get('mode',4)==4 and not p.get('targets') for m in g['meshes'] for p in m['primitives'])
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(D/files[1]))
imported,B,contact2=check()
assert native==imported and set(A)==set(B)
summary={}
for name,(m,p,t,area,tiny) in A.items():
    mat,pos,tris,surface,small=B[name]
    assert m==mat and t==tris and np.array_equal(p,pos),(name,t,tris,p.shape,pos.shape)
    assert math.isclose(area,surface,rel_tol=.0001,abs_tol=1e-8),(name,area,surface)
    summary[name]=dict(triangles=t,distinct_positions_micron_grid=len(p),materials=m,area_m2=round(area,7),triangles_under_1e_minus_15_m2=tiny)
if '--models-only' not in sys.argv:
    if ref.exists():assert sha(ref)==reference_digest
    dimensions={}
    for name,wh in zip(files[2:],[(990,1434),(1584,1382),(1000,1072)]):
        import zlib
        raw=(D/name).read_bytes()
        assert raw[:8]==bytes.fromhex('89504e470d0a1a0a')
        j=8
        while j<len(raw):
            length,typ=struct.unpack_from('>I4s',raw,j)
            assert typ not in (b'tEXt',b'iTXt',b'zTXt',b'eXIf'),(name,typ)
            assert zlib.crc32(raw[j+4:j+length+8])==struct.unpack_from('>I',raw,j+length+8)[0]
            j+=12+length
        assert j==len(raw) and typ==b'IEND'
        img=b.data.images.load(str(D/name))
        assert tuple(img.size)==wh and img.has_data,name
        dimensions[name]=list(wh)
    report=dict(blender=b.app.version_string,native=native,imported_glb=imported,static=True,audio_strips=0,actions=0,nla_tracks=0,drivers=0,armatures=0,per_object_geometry_and_material_counts_match=True,concept_sha256={ref.name:reference_digest},sha256={name:sha(D/name) for name in files+['sculpt.py','verify.py']},grille_mesh=True,zero_area_triangles=0,previews=dimensions,contact_native=contact,contact_glb=contact2,mesh_checks=summary)
    (D/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('PASS')
