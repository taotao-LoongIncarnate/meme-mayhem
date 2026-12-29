"""Static bilateral hand rebuild. The comparison-only 'ready' design is never a source."""
import sys,os,json,struct,hashlib,math
from pathlib import Path
import bpy as b,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B=Path(__file__).resolve().parent;sys.path.insert(0,str(B))
from visual import old,T,packed,read,views
from fingers import Form,subdiv
D=B;name='Bolt';source=old/'final'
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



def values(arr,key='co',dtype='f4',width=3):
    a=np.empty(len(arr)*width,dtype);arr.foreach_get(key,a)
    return a.reshape(-1,width) if width>1 else a
def rim(q):
    a=q.ravel().astype('i8');c=np.roll(q,-1,axis=1).ravel().astype('i8')
    ix=(np.minimum(a,c)<<32)+np.maximum(a,c)
    e,ind,count=np.unique(ix,return_index=True,return_counts=True)
    rest=ind[count==1];d=dict(zip(a[rest],c[rest]))
    assert len(d)==len(rest)
    out=[min(d)]
    while len(d):
        if out[-1] not in d:raise ValueError((len(out),len(d)))
        out.append(d.pop(out[-1]))
    assert out.pop()==out[0]
    return np.array(out)
def connect(p,a,c):
    # Reverse original edge traversal. Walk both loops, picking the shorter diagonal.
    a=a[::-1];c=np.roll(c,-int(np.argmin(np.linalg.norm(p[c]-p[a[0]],axis=1))))
    L=len(a);K=len(c);a=np.r_[a,a[0]];c=np.r_[c,c[0]]
    i=j=0;f=[]
    while i<L or j<K:
        if i<L and (j==K or np.linalg.norm(p[a[i+1]]-p[c[j]])<np.linalg.norm(p[a[i]]-p[c[j+1]])):
            f.append([a[i],a[i+1],c[j]]);i+=1
        else:
            f.append([a[i],c[j+1],c[j]]);j+=1
    return np.asarray(f)
def forge(side):
    L=side=='L';tag='17' if L else '15'
    o=next(x for x in b.context.scene.objects if x.name.startswith(tag+' •'));me=o.data
    assert not o.modifiers and len(me.loops)==4*len(me.polygons)
    v=values(me.vertices)
    q=values(me.loops,'vertex_index','i4',1).reshape(-1,4)
    z=v[q,2].mean(1)/.00238;xx=v[q,0].mean(1)/.00238
    keep=(z<580.8)|(xx<115) if L else z>487.3
    q=q[keep]
    ids,idx=np.unique(q,return_inverse=True);q=idx.reshape(-1,4);v=v[ids]
    a=rim(q)
    g=Form(L);g.palm();p,f,labels,ma,c=subdiv(g)
    if not L:f=f[:,::-1];c=c[::-1]
    f+=len(v);c+=len(v)
    verts=np.vstack((v,(p*.00238).astype('f4')))
    bridge=connect(verts,a,c)
    assert np.max(np.linalg.norm(verts[bridge[:,0]]-verts[bridge[:,2]],axis=1))<.02
    new=b.data.meshes.new(me.name+' | MCP to nail')
    new.from_pydata(verts.tolist(),[],q.tolist()+bridge.tolist()+f.tolist())
    new.materials.append(me.materials[0]);new.materials.append(b.data.materials['Nails'])
    tags=np.r_[np.full(len(q),-1),np.zeros(len(bridge)),labels].astype('i4')
    new.polygons.foreach_set('material_index',np.r_[np.zeros(len(q)+len(bridge)),ma].astype('i4'))
    new.polygons.foreach_set('use_smooth',np.ones(len(new.polygons),bool))
    new.attributes.new('digit','INT','FACE').data.foreach_set('value',tags)
    new.update()
    assert not new.validate(clean_customdata=False)
    o.data=new
    decoration=next(x for x in b.context.scene.objects if x.name.startswith(('18' if L else '16')+' •'))
    b.data.objects.remove(decoration,do_unlink=True)
    b.context.view_layer.update()
    print(side,'preserved',len(q),'annulus',len(bridge),'hand quads',len(f),flush=True)
    return o
def arrays(o):
    me=o.data
    p=values(me.vertices)
    n=values(me.vertices,'normal')
    t=values(me.loop_triangles,'vertices','i4')
    a=values(me.loop_triangles,'material_index','i4',1)
    label=values(me.attributes['digit'].data,'value','i4',1)[values(me.loop_triangles,'polygon_index','i4',1)]
    return p,n,t,a,label
def test(p,t,labels,L):
    # Whole arm. Edge pairing by index, no implicit welding.
    edge=np.concatenate([t[:,[i,(i+1)%3]] for i in range(3)]).astype('i8')
    direct=edge[:,0]*len(p)+edge[:,1];rev=edge[:,1]*len(p)+edge[:,0]
    assert np.array_equal(np.sort(direct),np.sort(rev)) and len(np.unique(direct))==len(direct)
    assert len(p)-len(edge)//2+len(t)==2
    x,y,z=p.astype(float)[t].transpose(1,0,2);cross=np.cross(y-x,z-x)
    assert (np.linalg.norm(cross,axis=1)>0).all() and (x*cross).sum()>0
    use=((p[:,0]>.27)&(p[:,2]>1.33)) if L else p[:,2]<1.22
    idx=use[t].any(1);ff=t[idx];ll=labels[idx]
    ids,g=np.unique(ff,return_inverse=True);u=g.reshape(-1,3).tolist()
    tree=BVHTree.FromPolygons(p[ids].tolist(),u,all_triangles=True,epsilon=0.0)
    pairs=[(a,c) for a,c in tree.overlap(tree) if a<c and set(u[a]).isdisjoint(u[c])]
    if pairs:
        print('clashes',len(pairs),[(ll[a],ll[c],(p[ff[a]].mean(0)/.00238).round(2).tolist()) for a,c in pairs[:8]],flush=True)
    return dict(arm_triangles=len(t),wrist_hand_triangles=len(ff),disjoint_face_intersections=len(pairs),euler=2,unpaired_edges=0,zero_area=0)
def export(parts):
    # Copy every unrelated accessor unmodified. Removed lacquer blobs and painted joint lines
    # are replaced by actual nail regions in each arm's continuous surface.
    orig,get=read(source/'Bolt.glb');body=bytearray()
    d={key:orig[key] for key in ['asset','materials','scene','scenes']}
    d.update(nodes=[],meshes=[],accessors=[],bufferViews=[])
    def store(data,kind):
        data=np.ascontiguousarray(data,dtype='<u4' if kind=='idx' else '<f4')
        i=len(d['accessors']);ac=dict(bufferView=i,componentType=5125 if kind=='idx' else 5126,count=int(data.size if kind=='idx' else len(data)),type='SCALAR' if kind=='idx' else 'VEC3')
        if kind=='pos':ac.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        d['bufferViews'].append(dict(buffer=0,byteLength=data.nbytes,byteOffset=len(body),target=34963 if kind=='idx' else 34962))
        d['accessors'].append(ac);body.extend(data.tobytes())
        return i
    def prim(p,n,t,mat):
        return dict(attributes=dict(POSITION=store(p,'pos'),NORMAL=store(n,'norm')),indices=store(t,'idx'),material=mat)
    for j,node in enumerate(orig['nodes']):
        if j in (15,17):continue
        obj=orig['meshes'][j];prims=[]
        if j in (14,16):
            p,n,t,a,label=arrays(parts[j])
            for mat in [0,1]:
                ids,ix=np.unique(t[a==mat],return_inverse=True)
                prims.append(prim(packed(p[ids]),packed(n[ids]),ix.reshape(-1,3),[0,22][mat]))
        else:
            for pr in obj['primitives']:
                at=pr['attributes'];assert set(at)=={'POSITION','NORMAL'}
                prims.append(prim(get(at['POSITION']),get(at['NORMAL']),get(pr['indices']),pr['material']))
        d['nodes'].append(dict(node,mesh=len(d['meshes'])))
        d['meshes'].append(dict(obj,primitives=prims))
    d['scenes'][0]['nodes']=list(range(len(d['nodes'])));d['buffers']=[dict(byteLength=len(body))]
    js=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode('utf8')
    js+=b' '*(-len(js)%4)
    with (B/'Bolt.glb').open('wb') as stream:
        stream.write(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(body),len(js),b'JSON'))
        stream.write(js);stream.write(struct.pack('<I4s',len(body),b'BIN\0'));stream.write(body)
if __name__=='__main__':
    sc=start(source/'Bolt.blend')
    parts={14:forge('R'),16:forge('L')}
    result={}
    for j,o in parts.items():
        p,n,t,a,label=arrays(o);result[o.name]=test(p,t,label,j==16)
    print(result,flush=True)
    assert not any(x['disjoint_face_intersections'] for x in result.values())
    export(parts);save_portable()
    views(B/'Bolt.glb',B/'clay',620,750)
    print('saved',flush=True)
