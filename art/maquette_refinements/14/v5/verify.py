"""Static sculpture 14. Standalone CPU-only round trip. No render or resave."""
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
import bpy as b, math, random, sys, os, json
assert os.getenv('NEXT_FIGHTERS_SERIAL_ACTIVE') and b.app.background and b.app.version == (4,5,18)
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix, Quaternion as Q
from pathlib import Path
D=Path(__file__).resolve().parent

import numpy as np
from hashlib import sha256
import re, struct, zlib
dims={'Ronaldo_Studio.png':(960,1240),'Ronaldo_Views.png':(1480,918),'Ronaldo_Hand.png':(608,604),'Ronaldo_Clay.png':(620,800),'Hand_Right.png':(2160,864),'Hand_Left.png':(2160,864),'Compare.png':(1920,1304)}
files=['Ronaldo.blend','Ronaldo.glb','sculpt.py','verify.py','plates.py','publish.py','layout.ps1','evidence.py','control.py','proof/cage.json',*dims]
reference='克里斯蒂亚诺·罗纳尔多_Siuuu_三维卡通人物设定手板_主姿势与三视图.png'
expected='7dfd5b809bfc0886c2801173b671a260951d05f7c75814e1925ed6848c200896'
def digest(path):
    return sha256(path.read_bytes()).hexdigest()
for candidate in D.parents:
    src=candidate/'art'/'concepts'/reference
    if src.is_file():
        assert digest(src)==expected
        break

def frame(s):
    u=V((s*.515,.075,-.854)).normalized()
    h=u.cross(V((s*.855,0,.515))).normalized()*s
    v=h.cross(u)*s
    # Match V4's final weight transfer at the wrist, including its lateral roll.
    center=V((s*185+7.41,40-.048*s*185*ease(29/119),403+.038*s*185))
    M=Matrix.Rotation(-.038,3,'Y')@Matrix((u,v,h)).transposed()
    adjusted=(M.col[0]-V((0,s*.088,0))).normalized()
    dorsal=adjusted.cross(M.col[1]).normalized()*s
    return center,Matrix((adjusted,dorsal.cross(adjusted)*s,dorsal)).transposed()
def G(a):return exp(-a*a)
def clip(x):return min(1.,max(0.,x))
def ease(t):t=clip(t);return t*t*(3-2*t)

def static():
    assert not b.data.actions and not b.data.armatures and not b.data.sounds
    assert not b.data.shape_keys and not b.data.libraries and not b.data.speakers
    assert not b.data.images or all(i.packed_file or i.source in ('GENERATED','VIEWER') for i in b.data.images)
    for pool in [b.data.objects,b.data.meshes,b.data.materials,b.data.scenes,b.data.node_groups,b.data.worlds,b.data.cameras,b.data.lights,b.data.collections]:
        for data in pool:
            for block in [data,getattr(data,'node_tree',None)]:
                tracks=getattr(block,'animation_data',None)
                assert not tracks or (not tracks.action and not tracks.drivers and not tracks.nla_tracks)
    for ob in b.context.scene.objects:
        assert ob.type in ('MESH','CAMERA','LIGHT') and not ob.modifiers and not ob.constraints
    for scn in b.data.scenes:
        editor=scn.sequence_editor
        if editor is not None:
            contents=editor.strips_all if hasattr(editor,'strips_all') else editor.sequences_all
            assert len(contents)==0

def arr(pool,field,width=3,dtype=np.float32):
    a=np.empty(len(pool)*width,dtype=dtype)
    pool.foreach_get(field,a)
    return a.reshape((-1,width))
def pieces(count,edges,mask):
    # Connected regions of the surface remaining after an anatomical cut.
    adjacent={}
    for i,j in edges[mask[edges].all(axis=1)].tolist():
        adjacent.setdefault(i,[]).append(j)
        adjacent.setdefault(j,[]).append(i)
    result=[]
    while adjacent:
        todo=[next(iter(adjacent))]
        region=[]
        while todo:
            v=todo.pop()
            if v in adjacent:
                region.append(v)
                todo.extend(adjacent.pop(v))
        result.append(len(region))
    return sorted(result)

def mesh_data(ob,raw):
    me=ob.data
    assert np.array_equal(np.array(ob.matrix_world),np.eye(4)),ob.name
    assert not me.validate(verbose=False,clean_customdata=False),ob.name
    xyz=arr(me.vertices,'co')
    assert np.isfinite(xyz).all() and len(xyz)
    me.calc_loop_triangles()
    tri=arr(me.loop_triangles,'vertices',3,np.int32)
    labels=arr(me.loop_triangles,'material_index',1,np.int32).ravel()
    assert labels.min()>=0 and labels.max()<len(me.materials)
    assert len(np.unique(tri))==len(xyz)
    if ob.name.startswith(('03.1','04.1','05.1')):
        # Only match positions across UV seams. Vertex order and UV splits can differ.
        assert me.uv_layers and np.isfinite(arr(me.uv_layers.active.data,'uv',2)).all()
        xyz,alias=np.unique(xyz,axis=0,return_inverse=True)
        tri=alias.reshape(-1)[tri]
    # Triangles are compared as oriented edge incidence, including cap fans.
    directed=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    x,y=directed.astype(np.int64).T
    code=x*len(xyz)+y
    unique,counts=np.unique(code,return_counts=True)
    assert np.all(x!=y)
    bad=int(np.count_nonzero(counts!=1))
    unmatched=int(np.count_nonzero(np.sort(code)!=np.sort(y*len(xyz)+x)))
    p=xyz[tri].astype(np.float64)
    cross=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    area=np.linalg.norm(cross,axis=1)/2
    assert np.isfinite(area).all()
    zero=int((area==0).sum())
    if zero or unmatched or bad:
        print('Topology notice',ob.name,zero,bad,unmatched,flush=True)
    mat={}
    for i,m in enumerate(me.materials):
        assert m.use_nodes and m.name in material_names
        count=int((labels==i).sum())
        assert count
        mat[m.name]=count
    key=ob.name
    facts={}
    if key.startswith('07.3'):
        contacts=xyz[xyz[:,2]==0]
        assert len(contacts)==154
        studs=pieces(len(xyz),directed,xyz[:,2]==0)
        assert studs==[14]*11,studs
        facts['stud_contacts']=len(studs)
    if key.startswith('04.2'):
        sign=1 if 'Left' in key else -1
        from mathutils import Matrix
        from mathutils.bvhtree import BVHTree
        C,M=frame(sign)
        rel=(xyz/.00231-np.array(C))@np.array(M)
        u,v,h=rel.T
        samples={}
        # Deliberately include the thumb past the web separately, avoiding its web with the index.
        for cut in (49,53,56):
            distal=(u>cut)|((v>29)&(u>14)&(u<35))
            fingers=pieces(len(xyz),directed,distal)
            print('CHECK separated finger regions',cut,key,fingers,flush=True)
            assert len(fingers)==5 and min(fingers)>15,(key,cut,fingers)
            samples[cut]=fingers
        facts['distal_region_samples']=samples
        bvh=BVHTree.FromPolygons(xyz.tolist(),tri.tolist(),all_triangles=True)
        hits=[(i,j) for i,j in bvh.overlap(bvh) if i<j and not set(tri[i]).intersection(tri[j])]
        print('CHECK nonadjacent triangle pairs',key,len(hits),flush=True)
        assert not hits
        facts['nonadjacent_self_intersection_pairs']=len(hits)
        facts['finger_regions']=len(fingers)
        continuous=pieces(len(xyz),directed,np.ones(len(xyz),bool))
        assert len(continuous)==1,(key,continuous)
        facts['arm_and_hand_components']=len(continuous)
        assert xyz[distal,1].mean()>.03
    if key.startswith('05.2'):
        assert xyz[:,0].max()<0 and xyz[:,1].max()<0 and list(mat)==['Black seven']
    if key.startswith('03.4'):
        assert xyz[:,1].min()>0 and list(mat)==['Collar']
    if key.startswith(('01.1','04.2','06.1')):
        attr=me.color_attributes[0]
        c=arr(attr.data,'color',4)
        assert np.isfinite(c).all() and c.min()>=0 and c.max()<=1 and np.ptp(c[:,0])>.02
    # Comparison is independent of exporter vertex order.
    coords=np.unique(xyz,axis=0)
    return dict(triangles=len(tri),materials=mat,bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()],
                zero_area=zero,nonmanifold_directed=bad,orientation_mismatches=unmatched,**facts),coords

def inspect(raw):
    static()
    b.context.view_layer.update()
    values={};pointsets={}
    for ob in b.context.scene.objects:
        if ob.type=='MESH' and ob.name!='Seamless':
            values[ob.name],pointsets[ob.name]=mesh_data(ob,raw)
    # Identify each distinct nail by connectivity, then test triangle contacts.
    from mathutils.bvhtree import BVHTree
    for side in ('Left','Right'):
        arm,plates=[next(o for o in b.context.scene.objects if o.name.startswith(code+'  '+side)) for code in ('04.2','04.3')]
        def surface(obj):
            me=obj.data
            me.calc_loop_triangles()
            ids=arr(me.loop_triangles,'vertices',3,np.int32)
            return BVHTree.FromPolygons(arr(me.vertices,'co').tolist(),ids.tolist(),all_triangles=True),ids
        skin,_=surface(arm)
        nails,tris=surface(plates)
        adjacency={}
        for face in tris.tolist():
            for i in face: adjacency.setdefault(i,set()).update(face)
        overlaps=skin.overlap(nails)
        hit={int(tris[j,0]) for _,j in overlaps}
        assert not any(i<j and not set(tris[i]).intersection(tris[j]) for i,j in nails.overlap(nails))
        patches=[]
        while adjacency:
            todo=[next(iter(adjacency))]
            patch=set()
            while todo:
                v=todo.pop()
                if v not in patch:
                    patch.add(v)
                    todo.extend(adjacency.pop(v))
            patches.append(bool(hit.intersection(patch)))
        print('CHECK nail contacts',side,patches,flush=True)
        assert patches==[True]*5
        values[plates.name]['plates_intersecting_skin']=sum(patches)
    assert set(values)==set(names)
    used={m for stats in values.values() for m in stats['materials']}
    assert used==material_names
    bounds=np.array([v['bounds'] for v in values.values()])
    low=bounds[:,0].min(axis=0);high=bounds[:,1].max(axis=0)
    assert low[2]==0 and 1.8<high[2]<1.9
    stats={'meshes':len(values),'materials':len(used),'triangles':sum(v['triangles'] for v in values.values()),
           'bounds_m':np.array([low,high]).round(7).tolist()}
    # Check newly built distal surfaces against all other rigid parts.
    for side in (-1,1):
        word='Right' if side<0 else 'Left'
        C,M=frame(side)
        for prefix in ('04.2','04.3'):
            obj=next(o for o in b.context.scene.objects if o.name.startswith(prefix+'  '+word))
            m=obj.data;faces=arr(m.loop_triangles,'vertices',3,np.int32)
            co=arr(m.vertices,'co')
            proj=(co/.00231-np.array(C))@np.array(M)[:,0]
            patch=faces[(proj[faces]>-8.0).any(axis=1)]
            bounds=co[np.unique(patch)]
            shape=BVHTree.FromPolygons(co.tolist(),patch.tolist(),all_triangles=True)
            tested=[]
            for other,vv in pointsets.items():
                if other.startswith(('04.2  '+word,'04.3  '+word)):continue
                if (vv.min(0)>bounds.max(0)).any() or (vv.max(0)<bounds.min(0)).any():continue
                target,_=surface(b.context.scene.objects[other])
                tested.append(other)
                assert not shape.overlap(target),(other,obj.name)
            values[obj.name]['outside_hand_intersection_pairs']=0
            values[obj.name]['other_meshes_checked']=len(pointsets)-2
    return stats,values,pointsets

blob=(D/files[1]).read_bytes()
magic,version,size,length,tag=struct.unpack_from('<4sIII4s',blob)
assert (magic,version,size,tag)==(b'glTF',2,len(blob),b'JSON')
g=json.loads(blob[20:20+length])
assert len(g['buffers'])==1 and 'uri' not in g['buffers'][0]
assert not any(g.get(k) for k in ('cameras','skins','animations','lights'))
assert len(g["images"])==2 and all("uri" not in j and "bufferView" in j for j in g["images"])
assert len(g['meshes'])==len(g['nodes'])==39
assert sorted(n['mesh'] for n in g['nodes'])==list(range(39))
assert all(set(n)=={'mesh','name'} for n in g['nodes'])
names=[m['name'] for m in g['meshes']]
material_names={m['name'] for m in g['materials']}
assert len(material_names)==len(g['materials']) and {'Carmine pique','Ivory diagonal'}<=material_names
total=0
for m in g['meshes']:
    for p in m['primitives']:
        assert p.get('mode',4)==4 and not p.get('targets') and p['material']<len(material_names)
        if g['materials'][p['material']]['name'] in ['Carmine pique','Ivory diagonal']:
            assert 'TEXCOORD_0' in p['attributes'] and 'baseColorTexture' in g['materials'][p['material']]['pbrMetallicRoughness']
        assert 'NORMAL' in p['attributes'] and 'POSITION' in p['attributes']
        assert ('COLOR_0' in p['attributes'])==m['name'].startswith(('01.1','04.2','06.1'))
        count=g['accessors'][p['indices']]['count']
        assert count%3==0
        total+=count//3
del blob
def plate_data():
    sc=b.context.scene
    def frame(o):return [round(v,6) for row in o.matrix_world for v in row]
    key=sc.world.node_tree.nodes['Background'].inputs
    return dict(camera=frame(sc.camera),scale=sc.camera.data.ortho_scale,
                lights={o.name:[frame(o),o.data.energy,o.data.size,list(o.data.color)] for o in sc.objects if o.type=='LIGHT'},
                background=[list(key[0].default_value),key[1].default_value],
                agx=[sc.view_settings.view_transform,sc.view_settings.look,sc.view_settings.exposure],
                resolution=[sc.render.resolution_x,sc.render.resolution_y],samples=sc.cycles.samples)
prior=D.parent/'v4'
baseline=json.loads((prior/'validation.json').read_bytes())
for f,h in baseline['sha256'].items():assert digest(prior/f)==h
def packed(p):
    raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0]
    j=json.loads(raw[20:20+n]);bin=memoryview(raw)[28+n:]
    def piece(i):
        view=j['bufferViews'][i]
        return sha256(bin[view['byteOffset']:view['byteOffset']+view['byteLength']]).hexdigest()
    fixed={}
    for m in j['meshes']:
        if m['name'].startswith(('04.2','04.3')):continue
        fixed[m['name']]=[(prim['material'],{k:piece(j['accessors'][i]['bufferView']) for k,i in dict(**prim['attributes'],indices=prim['indices']).items()}) for prim in m['primitives']]
    assert len(fixed)==35
    return fixed,j['nodes'],j['materials'],[piece(i['bufferView']) for i in j['images']]
assert packed(prior/'Ronaldo.glb')==packed(D/'Ronaldo.glb')
def locked():
    out={}
    for o in b.context.scene.objects:
        if o.type!='MESH' or o.name.startswith('04.3'):continue
        co=arr(o.data.vertices,'co')
        if o.name.startswith('04.2'):
            C,M=frame(1 if 'Left' in o.name else -1)
            mask=((co/.00231-np.array(C))@np.array(M)[:,0]) < -8
            co=co[mask]
            colors=arr(o.data.color_attributes[0].data,'color',4)[mask]
            co=np.column_stack((co,colors))
        else:
            assert not o.modifiers
        out[o.name]=[len(co),sha256(np.unique(co,axis=0).tobytes()).hexdigest()]
    return out
b.ops.wm.open_mainfile(filepath=str(prior/'Ronaldo.blend'),load_ui=False)
previous=plate_data();initial=locked()
b.ops.wm.open_mainfile(filepath=str(D/files[0]),load_ui=False)
scene=b.context.scene
assert locked()==initial,[(k,c,locked()[k]) for k,c in initial.items() if locked()[k]!=c]
assert previous==plate_data(),(previous,plate_data())
print("CHECK matching studio",flush=True)
assert len(b.data.lights)==4 and len(b.data.cameras)==1
assert scene.cycles.device=='CPU' and not scene.cycles.denoising_use_gpu
assert scene.render.threads_mode=='FIXED' and scene.render.threads==2
assert not scene.render.use_stamp and scene.render.filepath=='//Ronaldo_Studio.png'
native,a,pa=inspect(True)
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(D/files[1]),merge_vertices=False)
reloaded,bx,pb=inspect(False)
assert native==reloaded and total==native['triangles']
errors=[]
for key in names:
    assert a[key]==bx[key],(key,a[key],bx[key])
    assert pa[key].shape==pb[key].shape
    errors.append(float(np.abs(pa[key]-pb[key]).max()))
assert max(errors)<1e-6
print('Reopen passed',native,'Max error',max(errors),flush=True)

for key in names:
    assert not any(a[key][field] for field in ('zero_area','nonmanifold_directed','orientation_mismatches')),(key,a[key])
if '--geometry' in sys.argv:
    print('PASS geometry',native,flush=True)
    sys.exit(0)
images={}
for name,wh in dims.items():
    image=b.data.images.load(str(D/name))
    assert tuple(image.size)==wh and image.has_data
    images[name]=list(image.size)
    b.data.images.remove(image)
    data=(D/name).read_bytes()
    assert data.startswith(b'\x89PNG\r\n\x1a\n')
    loc=8
    while loc<len(data):
        n,tag=struct.unpack_from('>I4s',data,loc)
        end=loc+8+n
        assert zlib.crc32(data[loc+4:end])==struct.unpack_from('>I',data,end)[0]
        if tag==b'tEXt':
            assert data[loc+8:end].split(b'\0')[0] not in [b'File',b'Camera',b'Scene',b'Author']
        loc=end+4
    assert tag==b'IEND' and loc==len(data)
for name in files:
    data=(D/name).read_bytes()
    assert not re.search(rb'(?i)[a-z]:[\\/]users[\\/]',data),name
    assert (b'.ru'+b'ns') not in data,name
report={'matched_studio_versions':['v4','v5'],'locked_positions_native':initial,'glb_unmodified_mesh_streams':35,'matching_materials_and_images':True,'prior_glb_sha256':digest(prior/'Ronaldo.glb'),'matched_original_studio':previous,'embedded_textures':2,'concept_sha256':{reference:expected},'blender':b.app.version_string,
        'native':native,'imported_glb':reloaded,'static':True,
        'per_object_geometry_and_material_counts_match':True,
        'max_unique_position_error_m':max(errors),
        'unique_positions_by_mesh_total':sum(len(x) for x in pa.values()),
        'no_actions_drivers_nla_skins_morphs_sounds':True,
        'topology':'Closed oriented triangle edges per native and reimported mesh. No exact zero-area triangles. Intersections between overlapping sculpt surfaces not excluded.',
        'hands':'One connected arm/hand surface plus five distinct distal regions per hand. Separate nail plates.',
        'contact':'Eleven stud footprints at Z=0 per boot, 14 bottom vertices per stud.',
        'per_object':a,'images_px':images,'sha256':{f:digest(D/f) for f in files},
        'cycles':'CPU 2 threads, no GPU denoising','local_user_paths_found':False}
(D/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print('PASS',native,flush=True)



