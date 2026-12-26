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
art=next((p for p in D.parents if p.name=='art'),D.parents[1])
ref=art/'concepts'/'斯蒂芬·库里_晚安_三维卡通人物设定手板_主姿势与三视图.png'
reference_digest='922169d297c29b012e3b2c27c0d5d88fa41df64f81deb63c4c959efd06c63367'
files=['Curry.blend','Curry.glb','Curry_Studio.png','Curry_Views.png','Curry_Detail.png']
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
    assert len(objs)==42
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
    head=[o for o in objs if o.name.startswith(('Face','Ears','Resting','Brows','Smile','Crop','Beard','Moustache'))]
    assert len(head)==10
    skull,_=tree(head)
    cheek,_=tree([nodes['Face • cheek and chin planes']])
    limbs={};contact={}
    for side in ('Left','Right'):
        arm=[o for o in objs if o.name.startswith(side+' • ')]
        assert len(arm)==6
        for digit in ('thumb and pad','index','middle','ring','little'):
            assert side+' • '+digit in nodes
        limb,points=tree(arm);limbs[side]=limb,points
        hits=len(skull.overlap(limb))
        assert hits==0,(side,hits)
        contact[side+'_head_intersecting_triangle_pairs']=hits
        if side=='Left':
            close=[p for p in points if p.z>1.58 and p.x<-.09]
            nearest=min((cheek.find_nearest(p)[-1],tuple(p)) for p in close)
            contact['right_cheek_to_left_hand_sample_min_mm']=round(nearest[0]*1000,4)
            contact['witness_world_m']=[round(c,6) for c in nearest[1]]
            assert nearest[0]<.00055,nearest
    hits=len(limbs['Left'][0].overlap(limbs['Right'][0]))
    assert hits==0,hits
    contact['opposite_limb_intersecting_triangle_pairs']=hits
    gap=min(limbs['Left'][0].find_nearest(p)[-1] for p in limbs['Right'][1] if p.z>1.59)
    contact['hands_sample_min_mm']=round(gap*1000,4)
    assert gap<.0008,gap
    lo=np.min(mins,axis=0);hi=np.max(maxs,axis=0)
    assert abs(lo[2])<.0002 and 1.82<hi[2]<1.97,(lo,hi)
    # Inspect the visible outside of each ankle below the tilted rim.
    # The first hit per radial sample must be textile, never the leg or an opening.
    U=.002365
    for sign in (-1,1):
        leg=nodes['Leg • '+str(sign)]
        bvh,_=tree([leg])
        tested=0
        for h in range(74,116):
            x=(-150+.16*(h-74)) if sign<0 else (-8+.073*(h-74))
            for q in range(144):
                a=math.tau*q/144
                r=V((math.sin(a),-math.cos(a),0))
                center=V((x,0,h-(4 if sign<0 else 1.42)*r.x))*U
                _,_,idx,_=bvh.ray_cast(center+r*.075,-r,.075)
                assert idx is not None,(sign,h,q)
                tri=leg.data.loop_triangles[idx]
                name=leg.data.materials[tri.material_index].name
                assert name in ('Seam','Elastic'),(sign,h,q,name)
                tested+=1
        contact['sock_'+str(sign)+'_fabric_first_rays']=tested
        assert abs(min(v.co.z for v in nodes['Foam platform • '+str(sign)].data.vertices))<.0002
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
fade=next(m for m in g['meshes'] if m['name'].startswith('Crop • nape gradient'))
assert all('COLOR_0' in p['attributes'] for p in fade['primitives'])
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
    for name,wh in zip(files[2:],[(968,1540),(1760,1254),(1184,1110)]):
        img=b.data.images.load(str(D/name))
        assert tuple(img.size)==wh and img.has_data,name
        dimensions[name]=list(wh)
    report=dict(blender=b.app.version_string,native=native,imported_glb=imported,static=True,audio_strips=0,actions=0,nla_tracks=0,drivers=0,armatures=0,per_object_geometry_and_material_counts_match=True,concept_sha256={ref.name:reference_digest},sha256={name:sha(D/name) for name in files+['sculpt.py','verify.py']},previews=dimensions,nape_vertex_color=True,contact_native=contact,contact_glb=contact2,mesh_checks=summary)
    (D/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print('PASS')
