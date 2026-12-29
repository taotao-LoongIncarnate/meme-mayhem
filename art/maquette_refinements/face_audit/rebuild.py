"""Rebuild a static candidate from the archived native and GLB files."""
import bpy as b, numpy as np, json, sys, hashlib, math, os, shutil, tempfile
from pathlib import Path
from mathutils import Matrix, Vector
A=Path(__file__).resolve().parent;P=A.parents[2]
sys.path.insert(0,str(A))
from forms import revise,unpack,pack
mode,k=sys.argv[sys.argv.index('--')+1:][:2]
T=P/'.runs/next_fighters/maquette_faces'
D=A/k/'revised';D.mkdir(parents=True,exist_ok=True)
original=P/json.loads((A/k/'evidence.json').read_text('utf8'))['source']
name=original.stem
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def start(file):
    b.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
    b.context.preferences.filepaths.save_version=0
    sc=b.context.scene;sc.render.threads=2;sc.render.threads_mode='FIXED';sc.cycles.device='CPU';sc.cycles.denoising_use_gpu=False
    return sc
import struct, gzip, re
def clear_png(path):
    # No descriptive metadata. The pixel data, colour tags and checksums are unchanged.
    src=path.read_bytes()
    out=bytearray(src[:8]);k=8
    while k<len(src):
        size=struct.unpack_from('>I',src,k)[0]+12
        if src[k+4:k+8] not in (b'tEXt',b'zTXt',b'iTXt',b'eXIf',b'tIME'):
            out.extend(src[k:k+size])
        k+=size
    path.write_bytes(out)
def save_portable():
    import tempfile
    path=D/(name+'.blend')
    sc.render.filepath='//'+name+'_Studio.png'
    with tempfile.TemporaryDirectory(dir=T) as tmp:
        raw=Path(tmp)/(name+'.blend')
        b.ops.wm.save_as_mainfile(filepath=str(raw),compress=False,relative_remap=False,copy=True)
        data=raw.read_bytes()
        # The factory startup file browser can retain the OS documents folder.
        # Clear only the literal local directory fields, without changing offsets.
        for prefix in [str(Path.home()),Path.home().as_posix(),str(D),D.as_posix(),str(Path.home())[3:],Path.home().as_posix()[3:]]:
            if len(prefix)<5:continue
            rx=re.compile(re.escape(prefix.encode())+rb'[^\x00]{0,1024}(?=\x00)',re.I)
            data=rx.sub(lambda m:b'//'.ljust(len(m[0]),b'\x00'),data)
        for k in ('USERNAME','COMPUTERNAME'):
            token=os.environ.get(k,'')
            if len(token)>4:assert token.lower().encode() not in data.lower(),k
        assert data.startswith(b'BLENDER')
        path.write_bytes(gzip.compress(data,compresslevel=4,mtime=0))


def attr(i):
    a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
    dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
    assert 'byteStride' not in v
    return np.ndarray((a['count'],3) if a['type']=='VEC3' else (a['count']//3,3),dt,buf,base+v.get('byteOffset',0)+a.get('byteOffset',0))
def coords(me,what='co'):
    a=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get(what,a)
    return a.reshape(-1,3)
def gltf(v):return v[:,[0,2,1]]*np.array([1,1,-1],np.float32)
def key(v):
    return np.ascontiguousarray(v+np.float32(0)).view('V12').ravel()
def alter(i):
    label=d['nodes'][i]['name'];o=b.data.objects[label];me=o.data
    assert not o.modifiers and o.matrix_world==Matrix.Identity(4)
    prim,=d['meshes'][i]['primitives']
    v=attr(prim['attributes']['POSITION']);n=attr(prim['attributes']['NORMAL']);tr=attr(prim['indices'])
    p=gltf(coords(me))
    assert p.shape==v.shape,(label,p.shape,v.shape)
    order=np.argsort(key(v));match=np.argsort(key(p))
    assert np.array_equal(v[order],p[match]),label
    orig=v.copy()
    q=unpack(p)
    changed=revise(q,i)
    target=p.copy()
    moving=(q!=changed).any(axis=1)
    target[moving]=pack(changed[moving])
    me.vertices.foreach_set('co',np.ascontiguousarray(target[:,[0,2,1]]*np.array([1,-1,1],np.float32)).ravel())
    me.update();b.context.view_layer.update()
    v[order]=gltf(coords(me))[match]
    n[order]=gltf(coords(me,'normal'))[match]
    def cross(p):
        x,y,z=p[tr].transpose(1,0,2)
        return np.cross(y-x,z-x).astype(float)
    agrees=(cross(v)*cross(orig)).sum(1)
    assert np.all(agrees>0),(label,np.sum(agrees<=0))
    assert np.isfinite(n).all() and np.allclose(np.linalg.norm(n,axis=1),1,atol=1e-5)
    d['accessors'][prim['attributes']['POSITION']].update(min=v.min(0).tolist(),max=v.max(0).tolist())
    diff=np.linalg.norm(v-orig,axis=1)*1000
    info=dict(changed_vertices=int((diff>0).sum()),max_mm=round(float(diff.max()),4),p50_mm=round(float(np.median(diff[diff>0])),4),triangles_flipped_or_collapsed=0)
    print(label,info,flush=True)
    return info
def strip():
    sc.render.use_stamp=False
    for prop in sc.render.bl_rna.properties:
        if prop.identifier.startswith('use_stamp_') and prop.type=='BOOLEAN' and not prop.is_readonly:
            setattr(sc.render,prop.identifier,False)
if mode=='build':
    src=original.with_suffix('.blend')
    ref=(original.parent/'validation.json').read_text('utf-8-sig')
    assert sha(original) in ref and sha(src) in ref
    sc=start(src);strip()
    info=dict(blend_original=sha(src),glb_original=sha(original))
    target=D/original.name
    if k=='61':
        obj=next(x for x in sc.objects if x.name.startswith('07 • Extended tongue'))
        me=obj.data
        idx=next(i for i,m in enumerate(me.materials) if m.name=='Tongue')
        faces=[f for f in me.polygons if f.material_index==idx]
        assert len(set(v for f in faces for v in f.vertices))==1584
        for f in faces:f.flip()
        me.update();b.context.view_layer.update()
        info['reversed_polygons']=len(faces)
        study=A/k/'study'
        shutil.copyfile(study/'Einstein_Winding.glb',target)
        assert sha(target)==json.loads((study/'comparison.json').read_text())['sha256']
    else:
        buf=bytearray(original.read_bytes());size=struct.unpack_from('<I',buf,12)[0];base=28+size
        d=json.loads(buf[20:20+size]);info['changed']={d['nodes'][i]['name']:alter(i) for i in [14,16,18,19,20]}
        js=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode('utf8')
        js+=b' '*(-len(js)%4)
        with target.open('wb') as f:
            f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf)-base,len(js),b'JSON'))
            f.write(js);f.write(memoryview(buf)[base-8:])
        del buf
    save_portable()
    info['blend']=sha(target.with_suffix('.blend'));info['glb']=sha(target)
    (D/'changes.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),'utf8')
elif mode=='studio':
    for stage,fn in [('before',original.with_suffix('.blend')),('after',D/(name+'.blend'))]:
        sc=start(fn);strip()
        sc.render.resolution_percentage=100
        sc.render.resolution_x,sc.render.resolution_y=(576,720) if k=='04' else (440,752)
        sc.render.image_settings.file_format='PNG'
        sc.render.image_settings.color_mode='RGB';sc.cycles.samples=5
        sc.render.filepath=str(D/(stage+'.png'))
        b.ops.render.render(write_still=True);clear_png(Path(sc.render.filepath))
