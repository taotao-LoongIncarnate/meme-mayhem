"""Static close-up. Only distal nail folds and the left wrist. Serial CPU, no rendering."""
import numpy as np,sys,json,os,struct,gzip,re,hashlib,gc
from pathlib import Path
import bpy as b
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent/'wrist'
B=root/'closeup'
sys.path.insert(0,str(root.parent))
def packed(v):return v[:,[0,2,1]]*[1,1,-1]
def values(arr,key='co',dtype='f4',width=3):
    a=np.empty(len(arr)*width,dtype);arr.foreach_get(key,a)
    return a.reshape(-1,width) if width>1 else a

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

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(262144),b''):h.update(chunk)
    return h.hexdigest()

assert sys.argv[-2:]==['--','closeup']
assert digest(root/'Bolt.blend')=='333cd1482d35d2e1250c7a68f560398a611c3615375a6f0d2ea086e269baa230'
assert digest(root/'Bolt.glb')=='2d342dd7caa4bf001a96f760ec7dc7b47e5f235bc5aacb59025fc939e05f71e8'
B.mkdir(exist_ok=True)
assert not (B/'native_stream.tmp.blend').exists()
assert not (B/'Bolt.blend').exists() and not (B/'Bolt.glb').exists()
b.ops.wm.open_mainfile(filepath=str(root/'Bolt.blend'),load_ui=False,use_scripts=False)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene;sc.render.threads=2;sc.render.threads_mode='FIXED';sc.cycles.device='CPU';sc.cycles.denoising_use_gpu=False;sc.render.use_stamp=False;sc.render.filepath='//Studio.png'
assert not (b.data.armatures or b.data.actions or b.data.shape_keys or b.data.sounds)
ids=[sc,*b.data.objects,*b.data.meshes,*b.data.materials,*b.data.cameras,*b.data.worlds,*b.data.lights,*b.data.node_groups]
for o in ids+[i.node_tree for i in ids if getattr(i,'node_tree',None)]:
    ad=o.animation_data
    assert not ad or not (ad.drivers or ad.nla_tracks or ad.action)
buf=bytearray((root/'Bolt.glb').stat().st_size)
with (root/'Bolt.glb').open('rb') as src:assert src.readinto(buf)==len(buf)
pos=struct.unpack_from('<I',buf,12)[0];d=json.loads(buf[20:20+pos])
def get(i):
    a=d['accessors'][i];view=d['bufferViews'][a['bufferView']]
    assert a['type']=='VEC3' and a['componentType']==5126 and not a.get('byteOffset',0)
    return np.ndarray((a['count'],3),'<f4',buf,28+pos+view['byteOffset'])
def key(v):return np.ascontiguousarray(v+np.float32(0),dtype='f4').view('V12').ravel()
from fingers import Form,subdiv,s,bell,unit
def detail(g):
    # Shape the separate cage rows before subdivision. No weld or displacement texture.
    L=g.left
    v=(np.array(g.v)-g.C)@np.linalg.inv(g.M).T
    palm=np.unique(np.array([q for q,k in zip(g.f,g.tag) if k==0]))
    x,y,z=v[palm].T
    inner=s((-y-.15)/4.8);outer=s((y-1)/5)
    y+=inner*(2.19*bell(x-2,7.2)*bell(z-1,10)
         -1.64*bell(x+10+.4*z,6.8)*bell(z+6,9.4)
         -1.3*bell(x-12+.24*z,5.9)*bell(z+5,13)
         +.92*bell(z-6+.28*x,1.78)*bell(x,15.4)
         -.64*bell(z-11+.22*x,3.1)*bell(x,17)
         +.80*bell(x+3+.33*z,1.7)*bell(z+5,8))
    for i,bone in enumerate(g.kn):
        y+=outer*(1.22*bell(x-bone,3.3)*bell(z-14-g.rise[i],3.05)
                   +.49*bell(x-bone*(.79+.013*z),1.44)*bell(z-5,9.5))
    v[palm,1]=y
    for finger in range(1,6):
        faces=[q for q,k in zip(g.f,g.tag) if k==finger]
        rings=np.array([q[3] for q in faces if len(q)==4]).reshape(-1,20)
        tip=faces[-1][-1];i=finger-1
        guide=np.array(g.guides[finger])
        thumb=i==4
        T=np.array([2,4,6,9,12,14,15.5,17,18.5,20,22,24.5,26,27.5,29,30.5,32,33,33.6,34.3,36,38.5,39.8,40.5,41.1,41.75,42.4,42.85]) if not thumb else np.linspace(0,42.85,len(rings))
        for j,(indices,k,center) in enumerate(zip(rings,T,guide)):
            pts=v[indices].copy()
            if thumb and j<5:
                # The carpometacarpal root descends along the thenar pad.
                pts[:,1]-=.98*bell(j-1.6,2)*bell(pts[:,0]+18,8)*s(-pts[:,1]/6)
                v[indices]=pts
                continue
            a=unit(pts[7]+pts[8]-pts[17]-pts[18])
            b=unit(pts[12]+pts[13]-pts[2]-pts[3])
            b=unit(b-np.dot(a,b)*a)
            X=(pts-center)@a;Y=(pts-center)@b
            if not thumb:
                P=bell(k-16.4,2.7);D=bell(k-29.4,2.25)
                # Broader PIP and DIP, flatter shaft facets, narrowing terminal phalanx.
                sx=1-.078*bell(k-10.6,3)+.027*P-.069*bell(k-24.6,3.6)+.042*D-.123*s((k-30)/9)
                off=.56*P+.52*D-.38*bell(k-23.5,3.8)-.39*bell(k-11,2.8)
                depth=1-.13*bell(k-13,3.7)+.056*P-.113*bell(k-25.8,3)+.067*D-.119*s((k-29)/10)
                pad=.53*bell(k-8.5,3.3)+.52*bell(k-22.7,2.95)+.59*bell(k-37,3.25)
                pad-=.36*bell(k-18,1.34)+.31*bell(k-31.5,1.22)
                shift=np.zeros(3)
                if L:
                    # Asymmetric curl. Distal little finger comes inward with the palm arch.
                    shift[0]=[-.06,-.22,-.63,-1.43][i]*s((k-15)/27)
                    shift[1]=[-1.25,-.21,.15,.52][i]*s((k-21)/22)
                    shift[2]=[1.46,.34,-.37,-1.1][i]*s((k-20)/22)
                    shift[2]+=.48*bell(k-16.2,3.1)
                    shift[1]-=.59*bell(k-29.4,3.24)
                else:
                    shift[0]=[-.62,0.,.08,-.55][i]*s((k-20)/22)
                    shift[1]=[.12,.26,-.02,-.33][i]*s((k-16)/20)
                shift*=s(k/5.)
            else:
                P=bell(j-8.6,1.25)
                sx=1+.08*bell(j-5,1.8)+.04*P-.084*s((j-9)/5)
                off=.46*P-.18*bell(j-11,1.4);pad=.36*bell(j-14,2.5)
                depth=1+.10*bell(j-5,1.8)+.08*P-.091*s((j-10)/5)
                shift=np.array([.55,-.55,-1.04])*s((j-10)/8) if L else np.zeros(3)
            dy=Y*(depth-1)+off*s((Y+.45)/2.5)-pad*s(-Y/2.75)
            # Delicate raised plate; shoulders run around the nail rather than across it.
            amount=bell(k-37.6,3.8) if not thumb else bell(j-13.7,2.45)
            dy+=amount*s(Y/2.5)*(.135*bell(X,1.7)-.18*bell(abs(X)-2.7,.73))
            weight=.76 if L or thumb else .48
            v[indices]=pts+weight*(np.outer(X*(sx-1),a)+np.outer(dy,b))+shift
        v[tip]+=shift
    g.v=list(g.C+v@g.M.T)
    return g


def adjust(p,t,L):
    g=Form(L);g.palm();detail(g);base=subdiv(g)[0]
    V=(np.array(g.v)-g.C)@np.linalg.inv(g.M).T
    for i in range(5):
        rings=np.array([f[3] for f,k in zip(g.f,g.tag) if len(f)==4 and k==i+1]).reshape(-1,20)
        c=V[rings].mean(1)
        # Thumb nail perimeter occupies rings 11-15 instead of 18-22.
        begin=11 if i==4 else 18
        for k in range(begin-2,begin+8):
            pts=V[rings[k]].copy()
            x=unit(pts[7]+pts[8]-pts[17]-pts[18])
            ax=unit(c[k+1]-c[k-1]);y=unit(np.cross(ax,x));ax=unit(np.cross(x,y))
            end=bell(k-begin,1.05);tip=bell(k-begin-4,1.12)
            for j in range(9,17):
                a=(j-12.5)/2.5
                lateral=abs(a)
                weight=1 if lateral<=1 else .31
                shift=weight*(.31*bell(k-begin-2,2.65)+.63*end+.50*tip)
                pts[j]+=x*a*shift+y*(.60*shift*min(lateral,1)**2-.065*weight*bell(k-begin-2,2))
                pts[j]+=ax*(.34*end-.34*tip)*min(lateral,1)**2*weight
            V[rings[k]]=pts
    g.v=list(g.C+V@g.M.T)
    q=p.copy();q[-len(base):]+=subdiv(g)[0]-base
    if L:
        ids=np.flatnonzero((p[:,0]>120)&(abs(p[:,2]-587)<11))
        z=p[ids,2]-581
        u=p[ids,:2]-np.column_stack([146.4+.354*z,80.09-.117*z]);u/=np.linalg.norm(u,axis=1)[:,None]
        # Ease local slope discontinuity at the ulnar rim without changing the wrist station.
        gain=s((u[:,0]+.09)/.94)
        q[ids,:2]+=u*((-.54*bell(z-4.47,3.58)+.66*bell(z-10.4,3.68))*gain*s((z+5)/3)*s((17-z)/3))[:,None]
    return q

def revise(side):
    L=side=='L'
    ob=next(o for o in sc.objects if o.name.startswith('17 •' if L else '15 •'))
    p,n,t,a,label=arrays(ob)
    q=(adjust(p.astype(float)/.00238,t,L)*.00238).astype('f4')
    moved=np.any(q!=p,axis=1)
    zone=np.zeros(len(p),bool);zone[t[a==1]]=True
    for _ in range(8):zone[t[zone[t].any(1)]]=True
    if L:zone|=(p[:,0]>120*.00238)&(abs(p[:,2]/.00238-587)<11)
    assert np.all(zone[moved]) and not np.any(moved[t[(label==0) if not L else (label==0)&(p[t,2].min(1)>.00238*601)]])
    use=moved[t].any(1)
    def norm(q):
        x,y,z=q[t[use]].astype('f8').transpose(1,0,2)
        u=np.cross(y-x,z-x);return u/np.linalg.norm(u,axis=1)[:,None]
    turns=(norm(q)*norm(p)).sum(1)
    assert turns.min()>.8
    stats=dict(vertices_moved=int(moved.sum()),max_delta_mm=float(np.linalg.norm(q-p,axis=1).max()*1000),minimum_normal_dot=float(turns.min()),outside_region_vertices_changed=0)
    if L:
        f=t[use&(label<=0)]
        x,y,z=q[f].astype('f8').transpose(1,0,2)
        normal=np.cross(y-x,z-x)
        center=(x+y+z)/(.00238*3);h=center[:,2]-581
        radial=center[:,:2]-np.column_stack([146.4+.354*h,80.09-.117*h])
        dots=(normal[:,:2]*radial).sum(1)
        assert np.all(dots>0)
        stats.update(wrist_faces=len(f),inward_faces=0)
    me=ob.data;me.vertices.foreach_set('co',np.ascontiguousarray(q).ravel());me.update();b.context.view_layer.update()
    new,n,t,a,label=arrays(ob)
    result=test(new,t,label,L);assert result['disjoint_face_intersections']==0
    stats.update(result)
    mesh=next(o['mesh'] for o in d['nodes'] if o['name']==ob.name)
    for material,tri in enumerate(d['meshes'][mesh]['primitives']):
        v=get(tri['attributes']['POSITION']);normal=get(tri['attributes']['NORMAL'])
        order=key(packed(p));ix=np.argsort(order)
        mapped=ix[np.searchsorted(order[ix],key(v))]
        assert np.array_equal(packed(p)[mapped],v)
        # Re-evaluate the diagonal of native quads whose supporting angles changed.
        acc=d['accessors'][tri['indices']];view=d['bufferViews'][acc['bufferView']]
        assert acc['componentType']==5125 and not acc.get('byteOffset',0)
        idx=np.ndarray((acc['count']//3,3),'<u4',buf,28+pos+view['byteOffset'])
        inv=np.full(len(p),-1,'i4');inv[mapped]=np.arange(len(mapped))
        assert np.all(inv[t[a==material]]>=0)
        idx[:]=inv[t[a==material]]
        orig_bounds=(v.min(0),v.max(0))
        v[:]=packed(new)[mapped];normal[:]=packed(n)[mapped]
        d['accessors'][tri['attributes']['POSITION']].update(min=v.min(0).tolist(),max=v.max(0).tolist())
    return stats
report={s:revise(s) for s in ('L','R')}
report['input']={k:digest(root/('Bolt.'+k)) for k in ['glb','blend']}
report['animation_tracks']=0
js=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode()
js+=b' '*(-len(js)%4)
with (B/'Bolt.glb').open('wb') as stream:
    stream.write(struct.pack('<4sIII4s',b'glTF',2,len(buf)+len(js)-pos,len(js),b'JSON'))
    stream.write(js);stream.write(memoryview(buf)[20+pos:])
report['glb']=digest(B/'Bolt.glb');del buf;gc.collect()
D=B
raw=D/'native_stream.tmp.blend'
b.ops.wm.save_as_mainfile(filepath=str(raw),compress=False,relative_remap=False,copy=True)
paths=[str(Path.home()),Path.home().as_posix(),str(B),B.as_posix(),str(Path.home())[3:],Path.home().as_posix()[3:]]
rx=re.compile(b'(?:'+b'|'.join(re.escape(x.encode()) for x in paths if len(x)>4)+rb')[^\x00]{0,1024}(?=\x00)',re.I)
dest=B/'Bolt.blend'
state=b''
with raw.open('rb') as stream,dest.open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',compresslevel=4,mtime=0) as out:
    while True:
        chunk=stream.read(524288)
        block=rx.sub(lambda m:b'//'.ljust(len(m[0]),b'\x00'),state+chunk)
        if not chunk:
            out.write(block);break
        out.write(block[:-4096]);state=block[-4096:]
raw.unlink()
with gzip.open(dest,'rb') as f:
    tail=b''
    while True:
        data=f.read(524288)
        if not data:break
        data=tail+data.lower()
        for s in paths+[os.environ.get('COMPUTERNAME',''),os.environ.get('USERNAME','')]:
            if len(s)>4:assert s.lower().encode() not in data
        tail=data[-1024:]
report['blend']=digest(dest)
(D/'closeup.json').write_text(json.dumps(report,indent=2),'utf8')
print(report['blend'])
