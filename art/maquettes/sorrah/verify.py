"""Read both Sorrah models from disk with Blender 4.5. -- --images includes final PNGs and writes validation.json."""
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
blend,glb=root/'Sorrah.blend',root/'Sorrah.glb'
source='雷娜塔·索拉_数学女士_三维卡通人物设定手板_主姿势与三视图.png'
baseline='6f308bc7d026f4327f232cdb8f20b50228377233bdcf54308ebd440aa26154fc'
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
        assert (area>0).all(),o.name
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
        if n==36:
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
        if n in (13,14):
            s=int(o.name.split()[-1])
            mask=abs(xyz[:,2])<1e-6
            pts=xyz[mask]
            assert len(pts)>=4 and np.ptp(pts[:,:2],axis=0).min()>.003,(o.name,len(pts))
            contacts[('left_' if s==1 else 'right_')+('heel' if n==13 else 'forefoot')]=round(float(xyz[:,2].min()),6)
        key=o.name[:2]+(o.name.split()[-1] if o.name.split()[-1] in ('1','-1') else '')
        assert key not in coords
        bvh[key]=BVHTree.FromPolygons(xyz.tolist(),tri.tolist(),all_triangles=True)
        coords[key]=xyz
        if n==37:details[key]=tri
    lo=np.min(bounds,axis=(0,1));hi=np.max(bounds,axis=(0,1))
    assert len(names)>=45 and 300000<triangles<950000
    assert len(contacts)==4 and abs(lo[2])<1e-6 and 1.60<hi[2]<1.73
    assert abs(coords['38'][:,2].min())<1e-6
    for item in (38,39,40,41,42,43,44):
        assert (coords[str(item)][:,0]<-.28).all()
    figure=np.vstack([p for k,p in coords.items() if int(k[:2])<38])
    panel=np.vstack([p for k,p in coords.items() if int(k[:2])>=38])
    gaps={}
    for label,angle in [('front',0),('studio',5)]:
        axis=np.array([np.cos(np.radians(angle)),np.sin(np.radians(angle)),0.])
        value=(figure@axis).min()-(panel@axis).max()
        assert value>.022,(label,value)
        gaps[label]=round(float(value*1000),3)
    sidegap=min(coords['36'+s][:,1].min() for s in ['1','-1'])-coords['42'][:,1].max()
    assert sidegap>0,sidegap
    pairs=[(a,p) for a in coords if int(a[:2])<38 for p in ('38','39','40','41','42','43','44')]
    for s in ['-1','1']:
        for x in ('36','37'):
            pairs.extend((x+s,y) for y in ('18','19','20','21','25','28'+s))
    pairs.extend([('36-1','361'),('13-1','131'),('14-1','141'),('43','44'),('40','44')])
    anchors=[('01','24'),('24','29'),('29','26'),('25','26'),('25','18'),('18','20'),('20','21'),
             ('38','39'),('39','40'),('40','41'),('40','42'),('41','43'),('41','44')]
    for s in ('-1','1'):
        anchors.extend([('18','15'+s),('13'+s,'14'+s),('15'+s,'16'+s),('16'+s,'17'+s),
                        ('23'+s,'27'+s),('23'+s,'36'+s),('27'+s,'25'),('27'+s,'28'+s),('09'+s,'01')])
    # The inlays are real triangles and a radial line, independent of the clear sheet.
    assert mats['Clear acrylic'][3]<.12 and mats['Petrol enamel'][3]>.99
    for k in ['43','44']:
        assert np.ptp(coords[k][:,2])>.21 and np.ptp(coords[k][:,0])>.21
    for k,j in pairs:
        overlap=bvh[k].overlap(bvh[j])
        assert not overlap,(k,j,len(overlap))
    for k,j in anchors:assert bvh[k].overlap(bvh[j]),(k,j)
    # Each of the five nail beds must be anchored to its own hand.
    attached=0
    for k,tri in details.items():
        hits={a for a,b in bvh[k].overlap(bvh['36'+k[2:]])}
        incident={}
        for i,f in enumerate(tri):
            for v in f:incident.setdefault(tuple(coords[k][v]),set()).add(i)
        missing=set(range(len(tri)))
        while missing:
            todo=[missing.pop()]
            found=False
            while todo:
                i=todo.pop()
                found|=i in hits
                for v in tri[i]:
                    others=incident[tuple(coords[k][v])] & missing
                    missing-=others
                    todo.extend(others)
            assert found,k
            attached+=1
    assert attached==10,attached
    stats=dict(meshes=len(names),triangles=triangles,materials=len(mats),
               bounds_m=[lo.round(6).tolist(),hi.round(6).tolist()],
               sole_contact_z_m=contacts,base_z_m=0,projected_gap_mm=gaps,side_arm_to_panel_mm=round(float(sidegap*1000),3),
               required_contact_pairs=len(anchors),tested_separate_pairs=len(pairs),
               unexpected_intersections_in_tested_pairs=0,
               attached_nails=attached,both_hands_closed_connected_euler_2=True,
               zero_area_triangles=sum(item[4] for item in names.values()))
    print('Readback',native,stats,flush=True)
    return stats,names,mats

buf=glb.read_bytes()
magic,version,size,n,tag=struct.unpack('<4sIII4s',buf[:20])
assert magic==b'glTF' and version==2 and size==len(buf) and tag==b'JSON'
doc=json.loads(buf[20:20+n])
assert not any(doc.get(k) for k in ('animations','skins','cameras','extensionsUsed'))
assert not doc.get('images') and not doc.get('textures')
byname={m['name']:m for m in doc['materials']}
assert all(byname[n]['alphaMode']=='BLEND' for n in ['Clear acrylic','Polished bevel','Glancing reflection'])
assert byname['Petrol enamel'].get('alphaMode','OPAQUE')=='OPAQUE'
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
assert a==b,(a,b)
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
            raw_glb_indices_and_unit_normals_valid=True,host_path_checks=True,independent_opaque_diagrams=True,
            sha256={p.name:digest(p) for p in [blend,glb,root/'sculpt.py',root/'verify.py']})
if '--images' in sys.argv:
    report['images_px']={}
    for key,expected in [('Studio',(1224,1696)),('Views',(1956,1000)),('Detail',(1144,1280))]:
        path=root/('Sorrah_'+key+'.png')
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
        for panel in np.split(rgb,3 if key=='Views' else 1,axis=1):
            assert np.isfinite(panel).all() and panel.std()>.08
        report['images_px'][path.name]=list(expected)
        report['sha256'][path.name]=digest(path)
    (root/'validation.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
print(json.dumps(report,indent=2))
