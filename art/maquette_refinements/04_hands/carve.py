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

assert sys.argv[-1]=='carve'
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

def revise(side):
    L=side=='L'
    ob=next(o for o in sc.objects if o.name.startswith('17 •' if L else '15 •'))
    p,n,t,a,label=arrays(ob);q,stats=fix(p,t,side)
    g=Form(L);g.palm()
    start=subdiv(g)[0]
    assert np.array_equal((start*.00238).astype('f4'),p[-len(start):])
    after=subdiv(detail(g))[0]
    q[-len(after):]+=((after-start)*.00238).astype('f4')
    if side=='L':print('new tapered ends with shared nail material boundary',flush=True)
    print(side,stats,flush=True)
    assert stats['inward_after']==0 and stats['min_after']>.75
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
(D/'wrist.json').write_text(json.dumps(report,indent=2),'utf8')
print(report['blend'])
