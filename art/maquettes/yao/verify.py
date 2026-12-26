"""Re-open native scene and GLB separately. Run with Blender 4.5 LTS -b -t 2."""
import os
if os.name=='nt':
    import ctypes as ct
    k32=ct.windll.kernel32
    this=ct.c_void_p(-1)
    current,system=ct.c_size_t(),ct.c_size_t()
    if k32.GetProcessAffinityMask(this,ct.byref(current),ct.byref(system)):
        allowed=[1<<i for i in range(64) if current.value & (1<<i)]
        mask=sum(allowed[-2:])
        if not k32.SetProcessAffinityMask(this,ct.c_size_t(mask)): raise RuntimeError('CPU limit failed')
        if not k32.SetPriorityClass(this,64): raise RuntimeError('Priority limit failed')
        print('Blender idle priority, affinity',hex(mask),flush=True)

import bpy as b, json, struct, hashlib, math, sys
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
import numpy as np
from pathlib import Path
D=Path(__file__).resolve().parent
ref=D.parents[1]/'concepts'/'姚明_发布会大笑_三维卡通人物设定手板_主姿势与三视图.png'
reference_digest='9818b20643ad66e035e9542044b484289d3ba8b604336f8ecf5a5211e4c4286f'
files=['Yao.blend','Yao.glb','Yao_Studio.png','Yao_Views.png','Yao_Detail.png']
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
    assert len(objs)==32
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
    cloth=next(m for m in b.data.materials if m.name.startswith('Sax blue'))
    image=next(node.image for node in cloth.node_tree.nodes if node.type=='TEX_IMAGE')
    assert tuple(image.size)==(256,256) and image.has_data
    buf=np.empty(256*256*4,np.float32)
    image.pixels.foreach_get(buf)
    assert np.isfinite(buf).all() and np.ptp(buf.reshape(-1,4)[:,0])>.25
    panels=[o for o in objs if cloth.name in o.data.materials]
    assert len(panels)==8 and all(o.data.uv_layers.active for o in panels)
    for o in panels:
        data=o.data.uv_layers.active.data
        uvs=np.empty(len(data)*2,np.float32)
        data.foreach_get('uv',uvs)
        assert np.isfinite(uvs).all() and np.ptp(uvs[::2])>1 and np.ptp(uvs[1::2])>1,o.name
    shirt,_=tree([o for o in objs if o.name.startswith('Shirt •')])
    abdomen,points=tree([nodes['Right • hand and five digits'],nodes['Right • nails and interphalangeal folds']])
    hits=len(shirt.overlap(abdomen))
    print('CHECK face of cloth vs hand',hits,flush=True)
    assert hits==0
    U=.002805
    contact={'shirt_to_hand_intersections':hits}
    for tag,x,z,r in [('palm',-24,515,17),('heel',-37,516,11),('thumb',3,550,9),('index',33,529,8),('middle',39,514,8),('ring',35,498,7),('little',23,485,7)]:
        gap=min(shirt.find_nearest(p)[3] for p in points if (p.x/U-x)**2+(p.z/U-z)**2<r*r)
        contact[tag+'_nearest_sample_mm']=round(1000*gap,4)
    print('CHECK fingers',contact,flush=True)
    assert max(v for k,v in contact.items() if k.endswith('sample_mm'))<1.5
    # Each palm and its five digits form one connected voxel surface, with separate nail details.
    for side in ('Left','Right'):
        me=nodes[side+' • hand and five digits'].data
        edges=[[] for _ in me.vertices]
        for edge in me.edges:
            a,c=edge.vertices;edges[a].append(c);edges[c].append(a)
        seen={0};queue=[0]
        while queue:
            for index in edges[queue.pop()]:
                if index not in seen:
                    queue.append(index);seen.add(index)
        assert len(seen)==len(edges),(side,len(seen),len(edges))
        contact[side+'_connected_hand']=True
    lo=np.min(mins,axis=0);hi=np.max(maxs,axis=0)
    assert abs(lo[2])<.0002 and 2.18<hi[2]<2.35,(lo,hi)
    for side in ('Right','Left'):
        obj=nodes[side+' • stacked heel and welt']
        low=min(v.co.z for v in obj.data.vertices)
        assert abs(low)<.0002
        contact[side+'_outsole_clearance_mm']=round(low*1000,4)
    stats=dict(meshes=len(objs),materials=len(mats),triangles=sum(v[2] for v in by_mesh.values()),bounds_m=[lo.round(6).tolist(),hi.round(6).tolist()],size_xyz_m=(hi-lo).round(6).tolist())
    print('CHECK',stats,contact,flush=True)
    return stats,by_mesh,contact
b.ops.wm.open_mainfile(filepath=str(D/files[0]))
native,A,contact=check()
assert any(i.packed_file and tuple(i.size)==(256,256) for i in b.data.images)
assert b.context.scene.camera and b.context.scene.cycles.device=='CPU' and len(b.data.lights)==4
data=(D/files[1]).read_bytes()
magic,version,size,n,kind=struct.unpack_from('<4sIII4s',data)
assert (magic,version,size,kind)==(b'glTF',2,len(data),b'JSON')
g=json.loads(data[20:20+n])
assert all(not g.get(k) for k in ('skins','animations','cameras'))
assert len(g['images'])==1 and 'bufferView' in g['images'][0] and 'uri' not in g['images'][0]
view=g['bufferViews'][g['images'][0]['bufferView']]
start=28+n+view.get('byteOffset',0)
tile=data[start:start+view['byteLength']]
assert tile.startswith(b'\x89PNG\r\n\x1a\n')
cloth=next(i for i,m in enumerate(g['materials']) if m['name'].startswith('Sax blue'))
assert 'baseColorTexture' in g['materials'][cloth]['pbrMetallicRoughness']
assert all('TEXCOORD_0' in p['attributes'] for m in g['meshes'] for p in m['primitives'] if p['material']==cloth)
assert all('uri' not in v for v in g['buffers'])
assert len(g['meshes'])==len(g['nodes'])==native['meshes']
assert len(g['materials'])==native['materials']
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
    for name,wh in zip(files[2:],[(1000,1580),(1740,1320),(1170,1200)]):
        img=b.data.images.load(str(D/name))
        assert tuple(img.size)==wh and img.has_data,name
        dimensions[name]=list(wh)
    report=dict(blender=b.app.version_string,native=native,imported_glb=imported,static=True,audio_strips=0,actions=0,nla_tracks=0,drivers=0,armatures=0,per_object_geometry_and_material_counts_match=True,concept_sha256={ref.name:reference_digest},sha256={name:sha(D/name) for name in files+['sculpt.py','verify.py']},zero_area_triangles=0,embedded_checks_texture=True,check_tile_sha256=hashlib.sha256(tile).hexdigest(),check_panels=8,previews=dimensions,contact_native=contact,contact_glb=contact2,mesh_checks=summary)
    (D/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('PASS')
