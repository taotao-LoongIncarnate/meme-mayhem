"""Static native / GLB readback for the two independent studies. Run in Blender 4.5.18."""
from pathlib import Path
import bpy as b, numpy as np, sys,hashlib,struct,json,gzip,os
A=Path(__file__).resolve().parent;P=A.parents[2];k=sys.argv[-1]
assert k=='04'
D=A/k/'ready'
evidence=json.loads((A/k/'evidence.json').read_text('utf8'))
g=P/evidence['source']
file=D/g.name
native=file.with_suffix('.blend')
info=json.loads((D/'changes.json').read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check_scene(native):
    sc=b.context.scene;dg=b.context.evaluated_depsgraph_get()
    assert not (b.data.actions or b.data.armatures or b.data.sounds or b.data.shape_keys or b.data.libraries)
    ids=[sc,*b.data.materials,*b.data.objects,*b.data.meshes,*b.data.lights,*b.data.cameras,*b.data.worlds,*b.data.node_groups]
    for part in ids+[i.node_tree for i in ids if getattr(i,'node_tree',None)]:
        a=part.animation_data
        assert not a or not (a.drivers or a.nla_tracks or a.action)
    assert not sc.sequence_editor or not sc.sequence_editor.strips_all
    if native:assert sc.camera and sc.cycles.device=='CPU' and sc.render.threads==2
    else:assert all(o.type=='MESH' for o in sc.objects)
    data={};mats=set();ntri=0;vmin=np.ones(3)*100;vmax=-vmin;changed={}
    for o in sc.objects:
        if o.type!='MESH' or o.name=='Seamless':continue
        obj=o.evaluated_get(dg);m=obj.data
        temp=m.copy();assert not temp.validate(clean_customdata=False),o.name;b.data.meshes.remove(temp)
        p=np.empty(len(m.vertices)*3,'f4');m.vertices.foreach_get('co',p)
        W=np.array(obj.matrix_world)
        p=p.reshape(-1,3)@W[:3,:3].T+W[:3,3]
        assert np.isfinite(p).all()
        lo=p.min(0);hi=p.max(0);vmin=np.minimum(lo,vmin);vmax=np.maximum(hi,vmax)
        tr=np.empty(len(m.loop_triangles)*3,'i4');m.loop_triangles.foreach_get('vertices',tr);tr=tr.reshape(-1,3)
        mid=np.empty(len(tr),'i4');m.loop_triangles.foreach_get('material_index',mid)
        assert 0<=mid.min()<=mid.max()<len(m.materials)
        faces={x.name:int((mid==i).sum()) for i,x in enumerate(m.materials)}
        mats.update(faces);ntri+=len(tr)
        x,y,z=p[tr].transpose(1,0,2);n=np.cross(y-x,z-x);area=np.linalg.norm(n,axis=1)
        zero=int(np.count_nonzero(area==0))
        data[o.name]=(faces,np.r_[lo,hi],float(area.sum()*.5),zero)
        if o.name in info.get('changed',{}) or (k=='61' and o.name.startswith('07 • Extended tongue')):
            t=tr
            if k=='61':t=t[mid==next(j for j,mate in enumerate(m.materials) if mate.name=='Tongue')]
            idx,t=np.unique(t.ravel(),return_inverse=True);t=t.reshape(-1,3)
            xyz=p[idx];edges=np.concatenate([t[:,[i,(i+1)%3]] for i in range(3)]).astype('i8')
            code=edges[:,0]*len(idx)+edges[:,1]
            assert np.array_equal(np.sort(code),np.sort(edges[:,1]*len(idx)+edges[:,0]))
            assert len(np.unique(code))==len(code)
            x,y,z=(xyz-xyz.mean(axis=0))[t].transpose(1,0,2)
            vol=float((x*np.cross(y,z)).sum()/6*1e9)
            assert zero==0 and vol>0,(o.name,zero,vol)
            changed[o.name]=dict(triangles=len(t),signed_volume_mm3=round(vol,3),euler=len(idx)-len(edges)//2+len(t),open_edges=0,zero_area=0)
    assert len(data)==(35 if k=='04' else 61) and len(changed)==(5 if k=='04' else 1)
    assert abs(vmin[2])<1.e-6
    return data,dict(meshes=len(data),materials=len(mats),triangles=ntri,bounds_m=[vmin.round(7).tolist(),vmax.round(7).tolist()],changed_regions=changed,zero_area_all=sum(x[3] for x in data.values()))
assert sha(g)==info['glb_original'] and sha(g.with_suffix('.blend'))==info['blend_original']
assert sha(file)==info['glb'] and sha(native)==info['blend']
def document(p):
    with p.open('rb') as f:
        m,v,total,n,tag=struct.unpack('<4sIII4s',f.read(20));assert m==b'glTF' and v==2 and total==p.stat().st_size
        doc=json.loads(f.read(n));size,tag=struct.unpack('<I4s',f.read(8))
        assert size+n+28==total and tag==b'BIN\0'
        return doc
old=document(g);new=document(file)
assert not any(new.get(x) for x in ['animations','skins','cameras'])
assert len(new['buffers'])==1 and 'uri' not in new['buffers'][0]
assert not any('uri' in x for x in new.get('images',[]))
assert all('targets' not in p for m in new['meshes'] for p in m['primitives'])
for item in ['meshes','nodes','materials','images','textures']:
    assert old.get(item)==new.get(item)
prev=A/k/'revised'/'Bolt.glb'
assert sha(prev)==info['previous']['glb'] and sha(prev.with_suffix('.blend'))==info['previous']['blend']
def getdata(path):
    d=document(path)
    base=path.stat().st_size-d['buffers'][0]['byteLength']
    buf=path.read_bytes()
    def arr(idx):
        a=d['accessors'][idx];v=d['bufferViews'][a['bufferView']]
        dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        assert not v.get('byteStride',0)
        a=np.ndarray((a['count'],3) if a['type']=='VEC3' else (a['count']//3,3),dt,buf,base+v.get('byteOffset',0)+a.get('byteOffset',0))
        assert a.nbytes==v['byteLength']
        return a
    return arr
def compare_glb():
    dropped={};orig=getdata(prev);cur=getdata(file)
    for i,m in enumerate(new['meshes']):
        label=new['nodes'][i]['name']
        for p in m['primitives']:
            idx=p['indices'];a=p['attributes']['POSITION'];n=p['attributes']['NORMAL']
            if i==16:
                import sys
                sys.path.insert(0,str(A))
                from contact import stripmask,unpack
                v=unpack(orig(a));t=orig(idx);keep=~stripmask(v,t)
                assert np.array_equal(orig(a)[t[keep]],cur(a)[cur(idx)[:keep.sum()]])
                assert len(cur(idx))==keep.sum()+173
                assert (len(np.unique(cur(idx)))==len(cur(a)))
                continue
            if label not in info['cleanup']:
                assert all(np.array_equal(orig(j),cur(j)) for j in [a,n,idx])
                continue
            t=orig(idx);v=orig(a)
            x,y,z=v.astype(float)[t].transpose(1,0,2)
            bad=(np.cross(y-x,z-x)==0).all(1)
            assert np.array_equal(v[t[~bad]],cur(a)[cur(idx)]) and np.array_equal(orig(n)[t[~bad]],cur(n)[cur(idx)])
            assert len(np.unique(cur(idx)))==len(cur(a))
            if bad.any():
                mat=new['materials'][p['material']]['name']
                assert int(bad.sum())==info['cleanup'][label]['removed'][mat]
                w,inv=np.unique(cur(a),axis=0,return_inverse=True);tt=inv.ravel()[cur(idx)]
                e=np.concatenate([tt[:,[j,(j+1)%3]] for j in range(3)])
                edge,counts=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
                assert counts.max()==2
                dropped[mat]=dict(removed=int(bad.sum()),preserved=len(tt),geometric_open_edges=int((counts==1).sum()))
    assert sum(a['removed'] for a in dropped.values())==102
    return dropped
details=compare_glb()
print('verified surviving GLB triangle positions and normals',details,flush=True)
def seam_crossings():
    measurements=[]
    for stage in ('final','ready'):
        data=getdata(A/k/stage/'Bolt.glb')
        pr=new['meshes'][16]['primitives'][0]
        from forms import unpack
        v=unpack(data(pr['attributes']['POSITION']));t=data(pr['indices'])
        t=t[((v[:,0]>147)&(v[:,0]<159)&(v[:,2]>626)&(v[:,2]<638))[t].all(1)]
        a,b,c=v[t].transpose(1,0,2)
        u=b-a;w=c-a
        det=u[:,0]*w[:,2]-u[:,2]*w[:,0]
        good=abs(det)>1.e-9
        for x,z in [(150.65,630.35),(151.6,631.05),(153.2,631.9),(155.05,633.18)]:
            s=((x-a[:,0])*w[:,2]-(z-a[:,2])*w[:,0])/np.where(good,det,1)
            p=((z-a[:,2])*u[:,0]-(x-a[:,0])*u[:,2])/np.where(good,det,1)
            mask=good&(s>=0)&(p>=0)&(s+p<=1)
            y=np.sort((a[:,1]+u[:,1]*s+w[:,1]*p)[mask])
            layers=y[y<61]
            assert len(layers)==(2 if stage=='ready' else 0)
            measurements.append(dict(stage=stage,x=x,z=z,fingers_y=layers.round(5).tolist(),unit_mm=2.38))
    return measurements
sys.path.insert(0,str(A))
rays=seam_crossings()
for raw in [gzip.decompress(native.read_bytes()),file.read_bytes()]:
    for s in [str(Path.home()),Path.home().as_posix(),os.environ.get('COMPUTERNAME','')]:
        if len(s)>4:assert s.lower().encode() not in raw.lower()
del raw
b.ops.wm.open_mainfile(filepath=str(native),load_ui=False)
a,sa=check_scene(True)
sys.path.insert(0,str(A))
from cleanup import hand
assert hand(b.context.scene)==info['hand']
assert sa['triangles']==1544946 and sa['zero_area_all']==0 and sa['materials']==29
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(file))
c,sc=check_scene(False)
assert a.keys()==c.keys()
for label,(faces,box,area,zero) in a.items():
    f,bounds,s,z=c[label]
    assert f==faces and z==zero and np.allclose(box,bounds,atol=1e-6,rtol=0) and np.isclose(area,s,rtol=1e-5,atol=1e-7),label
for key,o in sa['changed_regions'].items():
    u=sc['changed_regions'][key]
    assert o['euler']==u['euler'] and np.isclose(o['signed_volume_mm3'],u['signed_volume_mm3'],rtol=1e-5)
assert sc['triangles']==1544946 and sc['zero_area_all']==0
assert next(v for label,v in sa['changed_regions'].items() if label.startswith('17 •'))['euler']==-6
assert hand(b.context.scene)['disjoint_triangle_overlap_pairs']==0
res=dict(crossings=rays,contact=info['contact'],native=sa,removed_by_material=details,exact_GLTF_surviving_positions_and_normals_except_contact_mesh=True,hand=info['hand'],glb=sc,actions=0,armatures=0,tracks=0,drivers=0,sounds=0,external_glb_dependencies=0,unchanged_GLTF_materials=True,readback_match=True,source_preserved=True,sha256={p.name:sha(p) for p in [native,file,D/'changes.json']})
(D/'validation.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),'utf8')
print(sa)
