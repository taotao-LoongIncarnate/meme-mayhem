"""Correct only the wrist band in the two first assembled files. No rerender or old project load."""
import numpy as np,sys,json,os,struct,gzip,re,hashlib,gc
from pathlib import Path
import bpy as b
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sculpt import B,arrays,test,packed
root=B;B=root/'wrist';B.mkdir(exist_ok=True)
"""Parametric forearm-to-palm transition using unwrapped angle and longitudinal coordinates."""
import numpy as np
def smooth(t):
    t=np.clip(t,0.,1.)
    return (3-2*t)*t*t
def fix(p,t,side):
    # t oriented triangles in Blender XYZ. Preserve vertices outside a short wrist band.
    v=p.astype(float)/.00238
    L=side=='L';sign=1 if L else -1
    station=581. if L else 487.
    src=(v[:,2]-station)*sign
    inside=((v[:,0]>120) if L else (v[:,0]<-110))&(src>-7)&(src<10)
    ff=t[inside[t].any(1)]
    ids,f=np.unique(ff,return_inverse=True);f=f.reshape(-1,3)
    z=src[ids].copy()
    def profile(z):
        if L:return 146.4+.354*z,80.09-.117*z,14.14-.175*z,13.45-.152*z
        return -143.53-.337*z,-108.65-.127*z,12.78-.147*z,12.26-.122*z
    x,y,rx,ry=profile(z)
    az=np.arctan2((v[ids,1]-y)/ry,(v[ids,0]-x)/rx)
    # Relax irregular angular steps from the voxel cut. Fixed outer rings keep the existing sculpt.
    e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);i,j=e.T
    weights=smooth((z+4.5)/3)*smooth((7-z)/3)
    oldz=z.copy()
    for it in range(20):
        z+=weights*.38*np.bincount(i,weights=z[j]-z[i],minlength=len(z))/np.maximum(1,np.bincount(i,minlength=len(z)))
        da=az[j]-az[i]
        da-=np.rint(da/(2*np.pi))*(2*np.pi)
        az+=weights*.56*np.bincount(i,weights=da,minlength=len(z))/np.maximum(1,np.bincount(i,minlength=len(z)))
    def shape(z,az):
        x,y,rx,ry=profile(z)
        return np.array([x+rx*np.cos(az),y+ry*np.sin(az),station+z*sign]).T
    mix=smooth((oldz+7)/6)*smooth((10-oldz)/5)*inside[ids]
    out=v[ids]+mix[:,None]*(shape(z,az)-v[ids])
    def dots(q):
        a,b,c=q[f].transpose(1,0,2);n=np.cross(b-a,c-a);n/=np.linalg.norm(n,axis=1)[:,None]
        center=(a+b+c)/3;x,y,rx,ry=profile((center[:,2]-station)*sign)
        normal=center[:,:2]-np.stack([x,y],1)
        normal/=np.linalg.norm(normal,axis=1)[:,None]
        return (n[:,:2]*normal).sum(1)
    before=dots(v[ids]);after=dots(out)
    dist=np.linalg.norm(out-v[ids],axis=1)
    stats=dict(triangles=len(f),inward_before=int((before<=0).sum()),inward_after=int((after<=0).sum()),min_after=float(after.min()),min_before=float(before.min()),max_shift_mm=float(dist.max()*2.38),moved=int(sum(dist>1e-6)))
    q=p.copy();q[ids]=out*.00238
    return q,stats

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(262144),b''):h.update(chunk)
    return h.hexdigest()

assert sys.argv[-1]=='finish'
assert digest(root/'Bolt.blend')=='42c302178ed6711dc31c32f8af8e5f6131bf87724f24f06191dc6314ac317274'
assert digest(root/'Bolt.glb')=='c2ec4eef8381482082e56d7a66c70c88dd4db3f82e1e2c34ceed02a2cd1ba334'
assert not (B/'Bolt.blend').exists() and not (B/'Bolt.glb').exists()
b.ops.wm.open_mainfile(filepath=str(root/'Bolt.blend'),load_ui=False,use_scripts=False)
b.context.preferences.filepaths.save_version=0
sc=b.context.scene;sc.render.threads=2;sc.render.threads_mode='FIXED';sc.cycles.device='CPU';sc.cycles.denoising_use_gpu=False;sc.render.use_stamp=False;sc.render.filepath='//Studio.png'
buf=bytearray((root/'Bolt.glb').read_bytes())
pos=struct.unpack_from('<I',buf,12)[0];d=json.loads(buf[20:20+pos])
def get(i):
    a=d['accessors'][i];view=d['bufferViews'][a['bufferView']]
    assert a['type']=='VEC3' and a['componentType']==5126 and not a.get('byteOffset',0)
    return np.ndarray((a['count'],3),'<f4',buf,28+pos+view['byteOffset'])
def key(v):return np.ascontiguousarray(v+np.float32(0),dtype='f4').view('V12').ravel()
def revise(side):
    L=side=='L'
    ob=next(o for o in sc.objects if o.name.startswith('17 •' if L else '15 •'))
    p,n,t,a,label=arrays(ob);q,stats=fix(p,t,side)
    print(side,stats,flush=True)
    assert stats['inward_after']==0 and stats['min_after']>.75
    me=ob.data;me.vertices.foreach_set('co',np.ascontiguousarray(q).ravel());me.update();b.context.view_layer.update()
    new,n,t,a,label=arrays(ob)
    result=test(new,t,label,L);assert result['disjoint_face_intersections']==0
    stats.update(result)
    mesh=next(o['mesh'] for o in d['nodes'] if o['name']==ob.name)
    tri=d['meshes'][mesh]['primitives'][0]
    v=get(tri['attributes']['POSITION']);normal=get(tri['attributes']['NORMAL'])
    order=key(packed(p));ix=np.argsort(order)
    mapped=ix[np.searchsorted(order[ix],key(v))]
    assert np.array_equal(packed(p)[mapped],v)
    # Re-evaluate the diagonal of native quads whose supporting angles changed.
    acc=d['accessors'][tri['indices']];view=d['bufferViews'][acc['bufferView']]
    assert acc['componentType']==5125 and not acc.get('byteOffset',0)
    idx=np.ndarray((acc['count']//3,3),'<u4',buf,28+pos+view['byteOffset'])
    inv=np.full(len(p),-1,'i4');inv[mapped]=np.arange(len(mapped))
    assert np.all(inv[t[a==0]]>=0)
    idx[:]=inv[t[a==0]]
    orig_bounds=(v.min(0),v.max(0))
    v[:]=packed(new)[mapped];normal[:]=packed(n)[mapped]
    assert np.array_equal(v.min(0),orig_bounds[0]) and np.array_equal(v.max(0),orig_bounds[1])
    return stats
report={s:revise(s) for s in ('L','R')}
(B/'Bolt.glb').write_bytes(buf)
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
(D/'wrist.json').write_text(json.dumps(report,indent=2),'utf8')
print(report['blend'])
