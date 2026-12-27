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
    "YuTao.blend": "de69992fa0042e8d1661662855b4043b8c1cbde4ba61ca201aa38994f62955ee",
    "YuTao.glb": "2af9b1e60e13b5bccf180e0a87b1f7af4c180c302844f348afe8e1f3edb9fb10",
    "sculpt.py": "ab98f33f52a44804ded58ee34ee5e1cf1f9766cc9ee9b83d2be141de2c9891ce",
    "YuTao_Studio.png": "770c5229cc601d9a719aff157c6f4a5481059b349e70d8f55065c0e72ed3c458",
    "YuTao_Views.png": "d3e0574fce7c64f7f2ff72ea51e305e68530e0286f020b56b7e7b605a9f48ece",
    "YuTao_Detail.png": "7b3224c18eddf3e821bc8b5f3a1f6763aa4ba4e4023d4cabd9e16ead33d96a19"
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
        assert int((area==0).sum())==0,(o.name,int((area==0).sum()))
        mi=np.empty(len(tri),dtype=np.int32)
        mesh.loop_triangles.foreach_get('material_index',mi)
        assert mi.min()>=0 and mi.max()<len(mesh.materials)
        material_faces={}
        for i,m in enumerate(mesh.materials):
            assert m is not None
            material_faces[m.name]=int((mi==i).sum())
            p=next(node for node in m.node_tree.nodes if node.type=='BSDF_PRINCIPLED').inputs
            rgb=tuple(p['Base Color'].default_value[:3])
            if not native and p['Base Color'].is_linked:
                multiply=p['Base Color'].links[0].from_node
                assert multiply.label=='Color Factor' and multiply.blend_type=='MULTIPLY'
                rgb=tuple(multiply.inputs[7].default_value[:3])
            mats[m.name]=(*rgb,p['Alpha'].default_value,p['Metallic'].default_value,p['Roughness'].default_value)
        bbox=np.stack([xyz.min(axis=0),xyz.max(axis=0)])
        names[o.name]=(len(tri),material_faces,bbox,float(area.sum()),int((area==0).sum()))
        triangles+=len(tri);bounds.append(bbox)
        n=int(o.name[:2])
        if n==1:
            assert mesh.color_attributes
            color=mesh.color_attributes[0]
            c=np.empty(4*len(color.data),np.float32)
            color.data.foreach_get('color',c)
            assert np.isfinite(c).all() and np.ptp(c.reshape(-1,4)[:,1])>.22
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
    assert len(names)==45 and 800000<triangles<1400000 and len(mats)>=37
    assert abs(lo[2])<1e-6 and 1.68<hi[2]<1.8
    plate=next(v for k,v in bvh.items() if k.startswith('22'))
    from mathutils import Matrix
    inv=(Matrix.Translation((0,-215,470))@Matrix.Rotation(.276,4,'X')@Matrix.Rotation(-.012,4,'Z')).inverted()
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
            face_vertex_color_readback=True,raw_glb_indices_and_unit_normals_valid=True,host_path_checks=True,reference_sha256=accepted,
            sha256={p.name:digest(p) for p in [blend,glb,root/'sculpt.py',root/'verify.py']})
if '--reference' in sys.argv:
    folder=Path(sys.argv[sys.argv.index('--reference')+1])
    for name,reference in accepted.items():assert digest(folder/name)==reference,name
    assert digest(folder.parent.parent/'concepts'/source)==baseline
    report['original_files_match']=True
    # Both GLBs have Y up. Compare vertex extents in scene space, including
    # the translated tray node. These extents include hidden vertices.
    with (folder/'YuTao.glb').open('rb') as f:
        size=struct.unpack('<4sIII4s',f.read(20))[3]
        old=json.loads(f.read(size))
    def measures(data):
        assert not any(node.get('children') for node in data['nodes'])
        def bounds(label):
            node,=[i for i in data['nodes'] if i['name'].startswith(label)]
            assert not any(k in node for k in ('matrix','scale','rotation'))
            att=[data['accessors'][p['attributes']['POSITION']] for p in data['meshes'][node['mesh']]['primitives']]
            lo=np.min([a['min'] for a in att],axis=0)
            hi=np.max([a['max'] for a in att],axis=0)
            return (hi-lo)*1000,(lo+node.get('translation',[0,0,0]))*1000
        skull,lower=bounds('01')
        return {k:round(float(v),3) for k,v in dict(skull_width=skull[0],skull_height=skull[1],
            chin_floor=lower[1],lip_depth=bounds('04')[0][2],hair_width=bounds('06')[0][0],
            plate_low_point=bounds('22')[1][1]).items()}
    before,after=measures(old),measures(doc)
    assert before['skull_height']>after['skull_height'] and before['skull_width']<after['skull_width']
    assert abs(after['plate_low_point']-before['plate_low_point']-52.8)<.002
    report['object_bounds_mm']={'archived':before,'revised':after}
if '--images' in sys.argv:
    report['images_px']={}
    del buf,pos,nrm,idx
    for key,expected in [('Studio',(1080,1728)),('Views',(2232,1000)),('Detail',(1160,1160)),('Portrait',(1845,628)),('Hands',(1192,928)),('Faces',(1845,1256)),('Compare',(2232,2000)),('Reference',(1838,1724))]:
        path=(root/'studies' if key in ['Faces','Compare','Reference'] else root)/('YuTao_'+key+'.png')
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
        for panel in np.split(rgb,4 if key in ('Views','Compare') else 1,axis=1):
            assert np.isfinite(panel).all() and panel.std()>.08
        report['images_px'][path.name]=list(expected)
        report['sha256'][path.relative_to(root).as_posix()]=digest(path)
        if key in ['Faces','Compare']:
            first,second=np.split(rgb,2,axis=0)
            assert np.abs(first-second).mean()>.008
        bpy.data.images.remove(img)
        if key in ['Faces','Compare']: del first,second
        del pixels,panel,rgb
    for path in [root/'render.py',root/'sheets.py',root/'README.md',root/'rebuild.ps1',root/'verify.py']:
        no_paths(path.read_bytes())
        report['sha256'][path.relative_to(root).as_posix()]=digest(path)
    (root/'validation.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
print(json.dumps(report,indent=2))
