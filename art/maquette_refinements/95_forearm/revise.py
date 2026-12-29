"""Static close-up. 95 right forearm and wrist only. Serial CPU, no rendering."""
import numpy as np,sys,json,os,struct,gzip,re,hashlib,gc
from pathlib import Path
import bpy as b
from mathutils.bvhtree import BVHTree
B=Path(__file__).resolve().parent
root=B.parents[1]/'maquettes/geyou'
U=.00221
def ease(x):
 x=np.clip(x,0.,1.)
 return (3-2*x)*x*x
def bell(x,w):return np.exp(-(x/w)**2)
def reshape(p):
 x,y,z=p.T;d=-y
 out=p.astype('f8').copy()
 # Forearm load path. Leave chair-facing contact strip and hand untouched.
 rise=3.6*bell(d-129,13.5)+1.69*bell(d-111,19)-7.15*bell(d-162,24.)
 rise*=ease((d-67)/29)*ease((202-d)/19)
 skin=ease((z-325.6)/29)
 out[:,2]+=rise*skin
 # Fold wrist underside toward heel of hand. Protect support and palm.
 region=ease((-x-175)/11)*ease((z-308)/6)
 w=region*ease((d-161)/7)*ease((z-305)/8)*ease((324-z)/10)
 out[:,1]-=2.95*bell(d-169,7.6)*w
 out[:,2]+=region*np.clip((177-d)*.70,-2.05,4.75)*ease((d-161)/7)*ease((189-d)/11)*ease((z-305)/7)*ease((327-z)/14)
 # Dorsal transition only. Estimate the longitudinal span using two bands
 # outside of the cap intersection. Fit in a moving radial frame to preserve
 # the angular cross-section and both projecting styloid contours.
 az=x+194.9+.135*(z-320)
 fwd=d-185.3+.41*(z-320)
 r=np.hypot(az,fwd)
 theta=np.arctan2(az,fwd)
 patch=(z>310)&(z<337)&(np.abs(theta)<1.59)&(r<24)&(r>7)
 bands=patch&(((z>=312)&(z<=318))|((z>=329)&(z<=334)))
 def basis(mask):
    T=theta[mask];L=(z[mask]-323)/10
    return np.column_stack([T**j*L**i for i in range(3) for j in range(7-i)])
 coeff=np.linalg.lstsq(basis(bands),r[bands],rcond=None)[0]
 slope=ease((z-313)/8)*ease((334-z)/7)*ease((1.56-abs(theta))/.58)
 step=(basis(patch)@coeff-r[patch])*slope[patch]
 out[patch,0]+=step*np.sin(theta[patch])
 out[patch,1]-=step*np.cos(theta[patch])
 out[(z<=325.6)&(d<=161)]=p[(z<=325.6)&(d<=161)]
 return out
def packed(v):return v[:,[0,2,1]]*[1,1,-1]
def values(arr,key='co',dtype='f4',width=3):
    a=np.empty(len(arr)*width,dtype);arr.foreach_get(key,a)
    return a.reshape(-1,width) if width>1 else a

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(262144),b''):h.update(chunk)
    return h.hexdigest()

assert sys.argv[-2:]==['--','forearm']
assert digest(root/'GeYou.blend')=='266a08579aa5c5dfdfc3ccccb68ecca509399f6f09f1a4a3d56ff7298b64a5f1'
assert digest(root/'GeYou.glb')=='9b3d46accc721b6d2b3399315ccd3db84f2f0237b6b7ee1e947761e1fb97f855'
B.mkdir(exist_ok=True)
assert not (B/'native_stream.tmp.blend').exists()
assert not (B/'GeYou.blend').exists() and not (B/'GeYou.glb').exists()
b.ops.wm.open_mainfile(filepath=str(root/'GeYou.blend'),load_ui=False,use_scripts=False)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene;sc.render.threads=2;sc.render.threads_mode='FIXED';sc.cycles.device='CPU';sc.cycles.denoising_use_gpu=False;sc.render.use_stamp=False;sc.render.filepath='//Studio.png'
assert not (b.data.armatures or b.data.actions or b.data.shape_keys or b.data.sounds)
ids=[sc,*b.data.objects,*b.data.meshes,*b.data.materials,*b.data.cameras,*b.data.worlds,*b.data.lights,*b.data.node_groups]
for o in ids+[i.node_tree for i in ids if getattr(i,'node_tree',None)]:
    ad=o.animation_data
    assert not ad or not (ad.drivers or ad.nla_tracks or ad.action)
buf=bytearray((root/'GeYou.glb').stat().st_size)
with (root/'GeYou.glb').open('rb') as src:assert src.readinto(buf)==len(buf)
pos=struct.unpack_from('<I',buf,12)[0];d=json.loads(buf[20:20+pos])
def get(i):
    a=d['accessors'][i];view=d['bufferViews'][a['bufferView']]
    assert a['type']=='VEC3' and a['componentType']==5126 and not a.get('byteOffset',0)
    return np.ndarray((a['count'],3),'<f4',buf,28+pos+view['byteOffset'])
def key(v):return np.ascontiguousarray(v+np.float32(0),dtype='f4').view('V12').ravel()

assert not(d.get('animations') or d.get('skins') or any('uri' in a for a in d.get('images',[])) or b.data.libraries)
if sc.sequence_editor:
    assert not sc.sequence_editor.strips_all, list(sc.sequence_editor.strips_all)
    sc.sequence_editor_clear()
assert sc.sequence_editor is None
assert not any(o.constraints or o.type in {'ARMATURE','SPEAKER'} for o in sc.objects)
def triangles(me):
    me.calc_loop_triangles()
    return values(me.loop_triangles,'vertices','i4')
def tree(p,t):
    return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True,epsilon=0)
def canonical(t):
    a=np.argmin(t,1)
    rows=t[np.arange(len(t))[:,None],(np.arange(3)+a[:,None])%3].astype('i8')
    return np.sort(rows@np.array([65536**2,65536,1],'i8'))
def revise():
    ob=b.data.objects[d['meshes'][37]['name']];me=ob.data
    assert not ob.modifiers and me.users==1 and np.allclose(ob.matrix_world,np.eye(4))
    p=values(me.vertices);t=triangles(me)
    v=get(261);normal=get(262);acc=d['accessors'][263]
    idx=np.ndarray((acc['count']//3,3),'<u2',buf,28+pos+d['bufferViews'][acc['bufferView']]['byteOffset'])
    keys=key(packed(p));order=np.argsort(keys)
    mapped=order[np.searchsorted(keys[order],key(v))]
    assert len(p)==len(v)==len(np.unique(mapped))==55950 and np.array_equal(packed(p)[mapped],v)
    inv=np.argsort(mapped)
    assert np.array_equal(canonical(mapped[idx]),canonical(t)), 'source tessellation mismatch'
    q=(reshape(p.astype('f8')/U)*U).astype('f4')
    moved=(q!=p).any(1)
    assert not moved[p[:,2]<=308*U].any() and not moved[(p[:,1]>=-161*U)&(p[:,2]<=325.6*U)].any()
    me.vertices.foreach_set('co',q.ravel());me.update();b.context.view_layer.update()
    assert np.array_equal(values(me.vertices),q)
    after=triangles(me)
    edge=np.concatenate([after[:,[i,(i+1)%3]] for i in range(3)]).astype('i8')
    direct=edge[:,0]*len(p)+edge[:,1];rev=edge[:,1]*len(p)+edge[:,0]
    assert np.array_equal(np.sort(direct),np.sort(rev)) and len(np.unique(direct))==len(direct)
    assert len(p)-len(edge)//2+len(after)==2
    del edge,direct,rev
    def face(p,t):
        a,c,e=p[t].astype('f8').transpose(1,0,2)
        x=np.cross(c-a,e-a);length=np.linalg.norm(x,axis=1)
        assert (length>0).all() and (a*x).sum()>0
        return x/length[:,None]
    dot=(face(p,t)*face(q,t)).sum(1)
    assert dot.min()>0
    face(q,after)
    use=moved[after].any(1)
    assert np.array_equal(canonical(t[~moved[t].any(1)]),canonical(after[~use]))
    stats=dict(arm_vertices=len(p),triangles=len(after),vertices_moved=int(moved.sum()),max_delta_mm=float(np.linalg.norm(q-p,axis=1).max()*1000),minimum_same_triangle_normal_dot=float(dot.min()),zero_area=0,unpaired_edges=0,euler=2,
        retessellated_triangles=int(len(t)-len(np.intersect1d(canonical(t),canonical(after)))),
        arm_position_buffer_sha256=hashlib.sha256(q).hexdigest(),native_mesh_name=me.name)
    check=tree(q,after)
    pairs=[(i,j) for i,j in check.overlap(check) if i<j and (use[i] or use[j]) and set(after[i]).isdisjoint(after[j])]
    stats['disjoint_intersections_touched']=len(pairs)
    assert not pairs,pairs[:3]
    for mi in (33,34):
        pri=d['meshes'][mi]['primitives'][0];a=d['accessors'][pri['indices']]
        fp=np.ndarray((a['count']//3,3),{5123:'<u2',5125:'<u4'}[a['componentType']],buf,28+pos+d['bufferViews'][a['bufferView']]['byteOffset'])
        c=get(pri['attributes']['POSITION'])[:,[0,2,1]]*[1,-1,1]
        roll=tree(c,fp)
        hit=check.overlap(roll)
        assert not hit
        mask=(q[:,1]<0)&(q[:,1]>-.42)&(q[:,2]<.77)
        nearest=min(roll.find_nearest(point)[3] for point in q[mask].tolist())
        stats[str(mi)]=dict(triangle_pairs=len(hit),nearest_sampled_mm=nearest*1000)
        if mi==33:assert nearest<.0015
    assert np.array_equal(v.min(0),packed(q).min(0)) and np.array_equal(v.max(0),packed(q).max(0))
    # Keep every untouched triangle at its original GLB offset.
    old_use=moved[mapped[idx]].any(1)
    idx[old_use]=inv[after[use]]
    mask=np.zeros(len(q),bool);mask[after[use]]=True;mask[t[moved[t].any(1)]]=True
    v[:]=packed(q)[mapped]
    normal[mask[mapped]]=packed(values(me.vertices,'normal'))[mapped[mask[mapped]]]
    assert np.array_equal(canonical(mapped[idx]),canonical(after))
    stats['glb_position_stream_sha256']=hashlib.sha256(v).hexdigest()
    stats['glb_triangles_sha256']=hashlib.sha256(idx).hexdigest()
    return stats
report={'right':revise(),'input':{k:digest(root/('GeYou.'+k)) for k in ['glb','blend']},'animation_tracks':0,'script':digest(Path(__file__))}
assert not any(i.source=='FILE' and not i.packed_file for i in b.data.images)
assert all('uri' not in a for a in d['buffers'])
report.update(readback=False,sha256_method='in-flight output streams',external_images=0)
with (B/'GeYou.glb').open('xb') as dest:
    h=hashlib.sha256()
    for i in range(0,len(buf),524288):
        piece=memoryview(buf)[i:i+524288]
        assert dest.write(piece)==len(piece)
        h.update(piece)
    report['glb']=h.hexdigest()
del piece,buf;gc.collect()
D=B
raw=D/'native_stream.tmp.blend'
b.ops.wm.save_as_mainfile(filepath=str(raw),compress=False,relative_remap=False,copy=True)
paths=[str(Path.home()),Path.home().as_posix(),str(B),B.as_posix(),str(Path.home())[3:],Path.home().as_posix()[3:]]
rx=re.compile(b'(?:'+b'|'.join(re.escape(x.encode()) for x in paths if len(x)>4)+rb')[^\x00]{0,1024}(?=\x00)',re.I)
dest=B/'GeYou.blend'
# Blender writes raw intermediate blocks; package once to the final gzip stream.
class Written:
    def __init__(self,fd):
        self.fd=fd
        self.h=hashlib.sha256()
    def write(self,data):
        size=self.fd.write(data)
        assert size==len(data)
        self.h.update(data)
        return size
    def flush(self): self.fd.flush()
state=tail=b''
blocked=[s.lower().encode() for s in paths+[os.environ.get('COMPUTERNAME',''),os.environ.get('USERNAME','')] if len(s)>4]
with raw.open('rb') as stream,dest.open('xb') as f:
    sink=Written(f)
    with gzip.GzipFile(filename='',fileobj=sink,mode='wb',compresslevel=4,mtime=0) as out:
        while True:
            chunk=stream.read(524288)
            block=rx.sub(lambda m:b'//'.ljust(len(m[0]),b'\x00'),state+chunk)
            data=block[:-4096] if chunk else block
            checked=tail+data.lower()
            assert not any(s in checked for s in blocked)
            tail=checked[-1024:]
            out.write(data)
            if not chunk:break
            state=block[-4096:]
    report['blend']=sink.h.hexdigest()
raw.unlink()
(D/'validation.json').write_text(json.dumps(report,indent=2),'utf8')
print(report['blend'])

