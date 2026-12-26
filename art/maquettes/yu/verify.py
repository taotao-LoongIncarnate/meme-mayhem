"""Read both YuTao models from disk with Blender 4.5. -- --images includes final PNGs and writes validation.json."""
from pathlib import Path
import bpy
import hashlib
import json
import struct, gzip, os, re
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
blend,glb=root/'YuTao.blend',root/'YuTao.glb'
source='俞涛_九转大肠_三维卡通人物设定手板_主姿势与三视图.png'
baseline='2e7a1d309439a67fe600818d5e814542eecf43d699bccceae92490b129aae5b0'
accepted={
    "YuTao.blend": "259f985789c18c8a1cac1851076bcef50780061f9d8d6782dda14b0a18cc4ab5",
    "YuTao.glb": "dfcdbd7d8a75de5ad2dab28b199bde01521388d29e2f2dd103cef98fb537a930",
    "sculpt.py": "e8e672ef5877880bd0ba3edb9dfb8dbdefc955355e0aa9eb712b613456a5bc22",
    "YuTao_Studio.png": "32a3efebd06aefc2eb5413c7a80eac1991249ac8536e2abe1cf875b2a967368b",
    "YuTao_Views.png": "a163a2b7484df6f317a290905d9a5beef63b2e9d92e7a97d31b45ca30b5dab97",
    "YuTao_Detail.png": "9b047a964652f233ca58fcd9e22e3bad9ebdfe4ddfae1eb54eaee03677e30f69"
}
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def check_static(native):
    sc=bpy.context.scene
    assert not (bpy.data.actions or bpy.data.armatures or bpy.data.libraries or bpy.data.sounds)
    assert not bpy.data.shape_keys
    if sc.sequence_editor:
        assert not sc.sequence_editor.strips_all, list(sc.sequence_editor.strips_all)
    ids=[sc,*bpy.data.objects,*bpy.data.meshes,*bpy.data.materials,*bpy.data.worlds,
         *bpy.data.cameras,*bpy.data.lights,*bpy.data.node_groups]
    ids.extend(x.node_tree for x in list(ids) if getattr(x,'node_tree',None))
    for x in ids:
        a=x.animation_data
        assert not a or not (a.action or a.nla_tracks or a.drivers),x.name
    assert not any(o.constraints or o.type in ('SPEAKER','ARMATURE') for o in sc.objects)
    if native:
        assert sc.camera and sum(o.type=='LIGHT' for o in sc.objects)==4
        assert sc.cycles.device=='CPU' and sc.render.threads==2
        assert not any(i.source=='FILE' and not i.packed_file for i in bpy.data.images)
    else:
        assert all(o.type=='MESH' for o in sc.objects)
    return sc

def check_scene(native):
    sc=check_static(native)
    details={}
    dg=bpy.context.evaluated_depsgraph_get()
    bvh={}; coords={}; contacts={}; names={}; mats={}; bounds=[]; triangles=0
    for o in sc.objects:
        if o.type!='MESH' or (native and o.name=='Seamless'):continue
        ev=o.evaluated_get(dg); mesh=ev.data
        assert mesh.vertices and mesh.polygons and mesh.materials,o.name
        probe=mesh.copy()
        assert not probe.validate(clean_customdata=False),o.name
        bpy.data.meshes.remove(probe)
        p=np.empty(3*len(mesh.vertices),dtype=np.float32)
        mesh.vertices.foreach_get('co',p)
        assert np.isfinite(p).all()
        trans=np.asarray(ev.matrix_world,dtype=np.float64)
        xyz=p.reshape((-1,3))@trans[:3,:3].T+trans[:3,3]
        tri=np.empty(3*len(mesh.loop_triangles),dtype=np.int32)
        mesh.loop_triangles.foreach_get('vertices',tri)
        assert tri.min()>=0 and tri.max()<xyz.shape[0]
        tri=tri.reshape((-1,3))
        assert np.all(tri!=np.roll(tri,1,axis=1))
        u,v,w=xyz[tri[:,0]],xyz[tri[:,1]],xyz[tri[:,2]]
        area=np.linalg.norm(np.cross(v-u,w-u),axis=1)*.5
        assert np.isfinite(area).all()
        # Original eye accents and herb leaves have collapsed patch ends.
        # Keep their exact geometry and reject any degeneracy elsewhere.
        expected={'03 • Gaze, brow and smile lines':36,'25 • Cilantro 1':210,
                  '25 • Cilantro 2':210,'25 • Cilantro 3':209}
        assert int((area==0).sum())==expected.get(o.name,0),(o.name,int((area==0).sum()))
        mi=np.empty(len(tri),dtype=np.int32)
        mesh.loop_triangles.foreach_get('material_index',mi)
        assert mi.min()>=0 and mi.max()<len(mesh.materials)
        material_faces={}
        for i,m in enumerate(mesh.materials):
            assert m is not None
            material_faces[m.name]=int((mi==i).sum())
            p=next(node for node in m.node_tree.nodes if node.type=='BSDF_PRINCIPLED').inputs
            rgb=tuple(p['Base Color'].default_value[:3])
            mats[m.name]=(*rgb,p['Alpha'].default_value,p['Metallic'].default_value,p['Roughness'].default_value)
        bbox=np.stack([xyz.min(axis=0),xyz.max(axis=0)])
        names[o.name]=(len(tri),material_faces,bbox,float(area.sum()),int((area==0).sum()))
        triangles+=len(tri);bounds.append(bbox)
        n=int(o.name[:2])
        if n==26:
            # A hand should form a single closed skin. In particular no
            # accidental bridges between adjacent fingers may create tunnels.
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(mesh)
            assert all(edge.is_manifold for edge in bm.edges),o.name
            assert len(bm.verts)-len(bm.edges)+len(bm.faces)==2,o.name
            stack=[next(iter(bm.verts))]
            visited=set(stack)
            while stack:
                cur=stack.pop()
                for edge in cur.link_edges:
                    other=edge.other_vert(cur)
                    if other not in visited:
                        visited.add(other)
                        stack.append(other)
            assert len(visited)==len(bm.verts)
            bm.free()
        if n in (22,23,24,25,26,27):
            key=o.name
            bvh[key]=BVHTree.FromPolygons(xyz.tolist(),tri.tolist(),all_triangles=True)
            if n in (26,27):
                coords[key]=xyz;details[key]=tri
    lo=np.min(bounds,axis=(0,1));hi=np.max(bounds,axis=(0,1))
    assert len(names)==45 and 800000<triangles<1400000 and len(mats)==37
    assert abs(lo[2])<1e-6 and 1.72<hi[2]<1.8
    plate=next(v for k,v in bvh.items() if k.startswith('22'))
    from mathutils import Matrix
    inv=(Matrix.Translation((0,-215,446))@Matrix.Rotation(.276,4,'X')@Matrix.Rotation(-.012,4,'Z')).inverted()
    readings={}
    for sign in (-1,1):
        def item(n):
            return next(k for k in coords if k.startswith(n) and k.endswith(' '+str(sign)))
        hand,nails=item('26'),item('27')
        for name in (hand,nails):
            tree=bvh[name]
            for k,object_tree in bvh.items():
                if k[:2] in ('22','23','24','25'):
                    assert not tree.overlap(object_tree),(name,k)
            # Exclude only adjacent triangles from the self-intersection count.
            ff=details[name].tolist()
            crosses=[(a,b) for a,b in tree.overlap(tree) if a<b and set(ff[a]).isdisjoint(ff[b])]
            assert not crosses,(name,len(crosses))
        nailhits={a for a,b in bvh[nails].overlap(bvh[hand])}
        links={}
        for i,tri in enumerate(details[nails]):
            for v in tri:links.setdefault(tuple(coords[nails][v]),set()).add(i)
        queue=set(range(len(details[nails])))
        count=0
        while queue:
            stack=[queue.pop()];attached=False
            while stack:
                i=stack.pop()
                attached|=i in nailhits
                for v in details[nails][i]:
                    adj=links[tuple(coords[nails][v])]&queue
                    stack.extend(adj);queue-=adj
            assert attached
            count+=1
        assert count==5
        # Slice the tilted grip in dish coordinates. Count individual skin
        # loops using mesh-edge identities, and measure inter-loop clearance.
        xyz=coords[hand]
        local=xyz/.0022@np.array(inv)[:3,:3].T+np.array(inv)[:3,3]
        local[:,0]*=sign
        x,y,z=local.T
        tri=details[hand]
        tri=tri[(y[tri]<0).all(axis=1)]
        xx=x[tri]
        gaps={}
        for plane in (68,74,81):
            faces=tri[(xx.min(axis=1)<plane)&(xx.max(axis=1)>=plane)]
            segments={}
            for i,j,k in faces:
                ab=[]
                for a,b in [(i,j),(j,k),(k,i)]:
                    if (x[a]<plane)!=(x[b]<plane):ab.append((min(a,b),max(a,b)))
                a,b=ab
                segments.setdefault(a,set()).add(b)
                segments.setdefault(b,set()).add(a)
            assert all(len(v)==2 for v in segments.values())
            loops=[]
            while segments:
                stack=[next(iter(segments))];points=[]
                while stack:
                    e=stack.pop()
                    if e not in segments:continue
                    stack.extend(segments.pop(e));a,b=e
                    points.append(local[a,1:]+(plane-x[a])/(x[b]-x[a])*(local[b,1:]-local[a,1:]))
                pts=np.array(points)
                if pts[:,1].mean()<12:loops.append(pts)
            loops.sort(key=lambda p:p[:,0].mean())
            assert len(loops)==4,(hand,plane,len(loops))
            def distance(p,q):
                # Exact nearest point of each sample to the opposing polyline.
                u=q[None,:,:]-p[:,None,:]
                v=np.roll(q,-1,axis=0)-q
                t=np.clip(-(u*v).sum(axis=2)/np.maximum((v*v).sum(axis=1),1.e-16),0,1)
                return np.linalg.norm(u+t[:,:,None]*v,axis=2).min()
            gaps[str(plane)]=[round(float(2.2*min(distance(p,q),distance(q,p))),3) for p,q in zip(loops,loops[1:])]
            assert min(gaps[str(plane)])>.3,gaps
        contact={}
        for digit,mask in [('thumb',(x<98)&(x>77)&(y<-40)&(z>16)),
                           ('index',(x<88)&(x>56)&(y<-57)&(z<12)),
                           ('middle',(x<65)&(x>46)&(y>-52)&(y<-42)&(z<3)),
                           ('ring',(x<66)&(x>53)&(y>-37)&(y<-26)&(z<3)),
                           ('little',(x<76)&(x>63)&(y>-21)&(y<-10)&(z<3))]:
            d=min(plate.find_nearest(Vector(p))[3]*1000 for p in xyz[mask])
            assert d<.42,(hand,digit,d)
            contact[digit]=round(d,3)
        readings[str(sign)]=dict(nails_attached=count,sections_with_four_individual_fingers=len(gaps),
            section_gaps_mm=gaps,nearest_sample_to_dish_mm=contact)
    stats=dict(meshes=len(names),triangles=triangles,materials=len(mats),
        bounds_m=[lo.round(6).tolist(),hi.round(6).tolist()],hands=readings,
        hand_and_nail_intersections_with_dish_and_food=0,nonadjacent_self_intersections_in_hand_and_nail_meshes=0,
        both_arms_closed_connected_euler_2=True,zero_area_hand_triangles=0,
        preexisting_degenerate_counts={k:d[4] for k,d in names.items() if d[4]},zero_area_triangles=sum(item[4] for item in names.values()))
    print('Readback',native,stats,flush=True)
    return stats,names,mats

buf=glb.read_bytes()
magic,version,size,n,tag=struct.unpack('<4sIII4s',buf[:20])
assert magic==b'glTF' and version==2 and size==len(buf) and tag==b'JSON'
doc=json.loads(buf[20:20+n])
assert not any(doc.get(k) for k in ('animations','skins','cameras','extensionsUsed'))
assert not doc.get('images') and not doc.get('textures')
byname={m['name']:m for m in doc['materials']}
def no_paths(data):
    # Inspect uncompressed data, including the factory file browser directory.
    for v in [Path.home().as_posix(),str(Path.home()),str(root),os.environ.get('COMPUTERNAME',''),os.environ.get('USERNAME','')]:
        if len(v)>4:assert v.encode().lower() not in data.lower(),'host reference'
    assert not re.search(rb'(?i)[a-z]:[\\/](?:Users|Documents|Windows|Program Files)[\\/]',data)
no_paths(gzip.decompress(blend.read_bytes()))
no_paths(buf)
no_paths((root/'sculpt.py').read_bytes())
assert len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0]
assert all('skin' not in n and 'weights' not in n for n in doc['nodes'])
assert sorted(n['mesh'] for n in doc['nodes'])==list(range(len(doc['meshes'])))
parts=[p for m in doc['meshes'] for p in m['primitives']]
assert all(p.get('mode',4)==4 and not p.get('targets') and 'POSITION' in p['attributes']
           and 'NORMAL' in p['attributes'] and 'material' in p for p in parts)
bin_size,bin_tag=struct.unpack_from('<I4s',buf,20+n)
assert bin_tag==b'BIN\0' and bin_size+28+n==len(buf)
def attribute(index,kind):
    acc=doc['accessors'][index]
    view=doc['bufferViews'][acc['bufferView']]
    assert acc['type']==kind and view['buffer']==0
    width={'VEC3':3,'VEC2':2,'SCALAR':1}[kind]
    dtype=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[acc['componentType']])
    stride=view.get('byteStride',width*dtype.itemsize)
    offset=acc.get('byteOffset',0)
    assert 0<=offset and offset+(acc['count']-1)*stride+width*dtype.itemsize<=view['byteLength']
    return np.ndarray((acc['count'],width),dtype,buf,28+n+view.get('byteOffset',0)+offset,(stride,dtype.itemsize))
for primitive in parts:
    pos,nrm=(attribute(primitive['attributes'][key],'VEC3') for key in ('POSITION','NORMAL'))
    if 'baseColorTexture' in doc['materials'][primitive['material']]['pbrMetallicRoughness']:
        uv=attribute(primitive['attributes']['TEXCOORD_0'],'VEC2')
        assert len(uv)==len(pos) and np.isfinite(uv).all() and np.ptp(uv,axis=0).min()>.2
    idx=attribute(primitive['indices'],'SCALAR')
    assert np.isfinite(pos).all() and nrm.shape==pos.shape and idx.size%3==0
    assert idx.dtype.kind=='u' and idx.max()<len(pos)
    assert np.allclose(np.linalg.norm(nrm,axis=1),1,atol=1e-4)
    assert 0<=primitive['material']<len(doc['materials'])
bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
a,na,ma=check_scene(True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(glb))
b,nb,mb=check_scene(False)
assert {k:v for k,v in a.items() if k!='hands'}=={k:v for k,v in b.items() if k!='hands'}
for k in a['hands']:
    p=a['hands'][k];q=b['hands'][k]
    assert np.allclose(list(p['nearest_sample_to_dish_mm'].values()),list(q['nearest_sample_to_dish_mm'].values()),atol=.002)
    assert np.allclose(list(p['section_gaps_mm'].values()),list(q['section_gaps_mm'].values()),atol=.002)
assert na.keys()==nb.keys() and ma.keys()==mb.keys()
for m in doc['materials']:
    p=m['pbrMetallicRoughness']
    factors=(*p.get('baseColorFactor',[1]*4),p.get('metallicFactor',1),p.get('roughnessFactor',1))
    for source_mats in (ma,mb):
        assert np.allclose(factors,source_mats[m['name']],atol=1e-6),m['name']
for key,(count,assign,box,area,degenerate) in na.items():
    c,other,bounds,surf,zero=nb[key]
    assert c==count and assign==other and zero==degenerate,key
    assert np.allclose(bounds,box,atol=1e-6,rtol=0) and np.isclose(area,surf,atol=1e-7,rtol=1e-5),key
assert len(doc['meshes'])==a['meshes'] and len(doc['materials'])==a['materials']
assert sum(doc['accessors'][p['indices']]['count'] for p in parts)==3*a['triangles']
concept=root.parent.parent/'concepts'/source
if concept.exists():assert digest(concept)==baseline
report=dict(blender=bpy.app.version_string,concept_sha256={source:baseline},
            native=a,imported_glb=b,static=True,actions=0,nla_tracks=0,drivers=0,armatures=0,
            sequence_strips=0,shape_keys=0,sounds=0,
            per_object_geometry_and_material_counts_match=True,pbr_factors_match=True,
            raw_glb_indices_and_unit_normals_valid=True,host_path_checks=True,reference_sha256=accepted,
            sha256={p.name:digest(p) for p in [blend,glb,root/'sculpt.py',root/'verify.py']})
def original_comparison(folder):
    """Compare the 41 untouched objects without depending on vertex numbering."""
    from mathutils.kdtree import KDTree
    for name,reference in accepted.items():
        assert digest(folder/name)==reference,name
    raw=(folder/'YuTao.glb').read_bytes()
    length=struct.unpack_from('<I',raw,12)[0]
    reference=json.loads(raw[20:20+length])
    old={m['name']:m for m in reference['meshes']}
    material=lambda d:sorted(d['materials'],key=lambda m:m['name'])
    assert material(doc)==material(reference)
    same=0;max_error=0;tested=0;changes=[]
    def unpack(d,raw,start,p,label):
        j=p['indices'] if label=='indices' else p['attributes'][label]
        a=d['accessors'][j]
        view=d['bufferViews'][a['bufferView']]
        width={'SCALAR':1,'VEC3':3}[a['type']]
        typ=np.dtype({5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        assert view.get('byteStride',width*typ.itemsize)==width*typ.itemsize
        offset=start+view.get('byteOffset',0)+a.get('byteOffset',0)
        return np.frombuffer(raw,dtype=typ,count=width*a['count'],offset=offset).reshape(-1,width)
    def nearest(u,v):
        t=KDTree(len(v))
        for i,pt in enumerate(v):t.insert(pt,i)
        t.balance()
        return max(t.find(pt)[2] for pt in u)
    for m in doc['meshes']:
        name=m['name']
        if name[:2] in ('26','27'):continue
        tested+=1
        original=old[name]
        assert len(m['primitives'])==len(original['primitives'])
        identical=True
        for p,q in zip(m['primitives'],original['primitives']):
            assert doc['materials'][p['material']]['name']==reference['materials'][q['material']]['name']
            for label in ('POSITION','indices','NORMAL'):
                x=unpack(doc,buf,28+n,p,label)
                y=unpack(reference,raw,28+length,q,label)
                assert x.shape==y.shape,(name,label)
                if np.array_equal(x,y):continue
                identical=False
                if label=='POSITION':
                    max_error=max(max_error,nearest(x,y),nearest(y,x))
        if identical:same+=1
        else:changes.append(name)
        if name[:2] in ('01','02','03','04','05','06','22','23','24','25'):
            assert identical,name
    assert tested==41 and max_error<1.e-6
    return dict(reference_hashes_match=True,objects_compared=tested,
                identical_index_normal_position_arrays=same,
                max_bidirectional_nearest_vertex_error_m=float(max_error),
                all_material_definitions_match=True,face_hair_dish_food_exact=True,
                objects_with_different_array_order_or_rounding=changes)
if '--reference' in sys.argv:
    report['original_comparison']=original_comparison(Path(sys.argv[sys.argv.index('--reference')+1]))

if '--images' in sys.argv:
    report['images_px']={}
    for key,expected in [('Studio',(1080,1728)),('Views',(2232,1000)),('Detail',(1160,1160)),('Grip',(1728,694)),('Side',(1280,364))]:
        path=(root/'studies' if key in ['Grip','Side'] else root)/('YuTao_'+key+'.png')
        raw=path.read_bytes()
        no_paths(raw)
        p=8
        while p<len(raw):
            assert raw[p+4:p+8] not in (b'tEXt',b'zTXt',b'iTXt',b'eXIf',b'tIME')
            p+=12+struct.unpack_from('>I',raw,p)[0]
        assert p==len(raw)
        img=bpy.data.images.load(str(path),check_existing=False)
        assert tuple(img.size)==expected
        pixels=np.empty(4*img.size[0]*img.size[1],dtype=np.float32)
        img.pixels.foreach_get(pixels)
        rgb=pixels.reshape((img.size[1],img.size[0],4))[:,:,:3]
        for panel in np.split(rgb,4 if key=='Views' else 2 if key in ['Grip','Side'] else 1,axis=1):
            assert np.isfinite(panel).all() and panel.std()>.08
        report['images_px'][path.name]=list(expected)
        report['sha256'][path.relative_to(root).as_posix()]=digest(path)
        if key in ['Studio','Detail']:
            assert digest(path)==digest(root/'preview'/path.name)
            report['sha256']['preview/'+path.name]=digest(path)
        if key in ['Grip','Side']:
            left,right=np.split(rgb,2,axis=1)
            assert np.abs(left-right).mean()>.008
    for path in [root/'studies/compare.py',root/'README.md']:
        no_paths(path.read_bytes())
        report['sha256'][path.relative_to(root).as_posix()]=digest(path)
    (root/'validation.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
print(json.dumps(report,indent=2))

