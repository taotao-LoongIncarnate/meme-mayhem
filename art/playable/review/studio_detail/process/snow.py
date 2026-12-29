"""Snow v4.3, original static modifier stack. PNG + numeric receipt only. No mesh export."""
import sys,os,json,hashlib,struct,zlib
from pathlib import Path
assert __debug__ and os.getenv('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1'
assert sys.argv[1:]==['--background','--factory-startup','--disable-autoexec','--offline-mode','--threads','1','--python-exit-code','9','--python',sys.argv[-1]]
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[name]='1'
import bpy,numpy as np
root=Path(__file__).resolve().parents[5]
home=root/'art/playable/review/studio_detail'
assert home==Path(__file__).resolve().parents[1]
out=home/'snow'
source=root/'.runs/next_fighters/pro_reference/Snow v4.3/snow_v4.3.blend'
master=home.parent/'pro_reference/manifest.json'
def sha(p):
    with p.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
assert not out.exists() and bpy.app.background and bpy.app.version==(5,3,1) and bpy.app.build_hash==b'6dba84d904e6'
assert not bpy.app.online_access and not bpy.context.preferences.filepaths.use_scripts_auto_execute
assert sha(master)=='7029bfba1fdf1e7ef0aec0b7f79001dcd3146c8214ea251ee63bc0e2251956a6'
ref=json.loads(master.read_bytes())['snow']
assert sha(source)==ref['source_sha256']=='65fa84021fce4dff4d149a6b1c4a6e133f2c3c3dd3dfdcf37c54a1a745b05701'
bpy.context.preferences.filepaths.file_preview_type='NONE'
assert bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)=={'FINISHED'}
assert not bpy.context.preferences.filepaths.use_scripts_auto_execute and not bpy.data.libraries and not bpy.app.online_access
ctx=bpy.context;s=ctx.scene
for sc in bpy.data.scenes:
    sc.render.threads_mode='FIXED';sc.render.threads=1
    sc.cycles.device='CPU';sc.cycles.denoising_use_gpu=False
assert all(not s.objects['GEO-snow-'+part].hide_render for part in ['shirt','pants','shoes_base'])
key=('body','head','eyebrows','eyes')
objects={k:s.objects['GEO-snow-'+k] for k in key}
rec=dict(source=source.name,sha256=ref['source_sha256'],blender=bpy.app.version_string,autoexec=False,offline=True,
    driver_warning=bool(bpy.app.autoexec_fail),frame=s.frame_current,active_simplify=s.render.use_simplify,render_cap=s.render.simplify_subdivision_render,
    objects={},pictures={},measures={})
def getmod(o):
    sub=[m for m in o.modifiers if m.type=='SUBSURF']
    assert len(sub)==1
    return sub[0]
for k,o in objects.items():
    assert not o.hide_render
    m=getmod(o)
    attrs=o.data.attributes
    info=dict(name=o.name,type=m.subdivision_type,original_view=m.levels,original_render=m.render_levels,visible=m.show_render,
            boundary=m.boundary_smooth,creases=m.use_creases,limit=m.use_limit_surface,quality=m.quality,
            stack=[[v.name,v.type,v.show_viewport,v.show_render] for v in o.modifiers],drivers_muted=[])
    for name in ['crease_edge','crease_vert']:
        att=attrs.get(name);values=[i.value for i in att.data if i.value>0] if att else []
        info[name]=[len(values),max(values,default=0)]
    # In this unsaved session prevent only the viewport-level switch being reset by the rig.
    if o.animation_data:
        for fc in o.animation_data.drivers:
            if fc.data_path in [m.path_from_id('levels'),m.path_from_id('show_viewport')]:
                info['drivers_muted'].append(fc.data_path);fc.mute=True
    level=min(m.render_levels,rec['render_cap']) if rec['active_simplify'] else m.render_levels
    info['target']=level if m.show_render else 0
    rec['objects'][k]=info
print('CONFIG',[(k,v['original_view'],v['original_render'],v['target'],v['type']) for k,v in rec['objects'].items()],flush=True)
assert all(0<=i['target']<=3 for i in rec['objects'].values())
assert all(rec['objects'][k]['target']>0 for k in ['head','body'])
s.render.use_simplify=True;s.render.simplify_subdivision=3;s.render.simplify_child_particles=0
def read(seq,attr,n,dt):
    v=np.empty(len(seq)*n,dtype=dt);seq.foreach_get(attr,v)
    return v.reshape(-1,n)
def xyz(a):return a[:,[0,2,1]]*np.array([1,1,-1],np.float32)
def pieces(ob):
    m=ob.data;m.calc_loop_triangles()
    mat=np.asarray(ob.matrix_world,dtype=np.float32)
    v=read(m.vertices,'co',3,np.float32)@mat[:3,:3].T+mat[:3,3]
    n=read(m.vertices,'normal',3,np.float32)@np.linalg.inv(mat[:3,:3])
    return xyz(v),xyz(unit(n)),read(m.loop_triangles,'vertices',3,np.int32)
def unit(x):return x/np.maximum(1e-10,np.linalg.norm(x,axis=-1,keepdims=True))
def chunk(s,b):return struct.pack('>I',len(b))+s+b+struct.pack('>I',zlib.crc32(s+b))
def save(f,rgb):
    n=len(rgb);assert rgb.shape==(n,n,3)
    h=hashlib.sha256()
    with f.open('xb') as fp:
        def emit(data):
            count=fp.write(data)
            assert count==len(data)
            h.update(data)
        emit(bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0)))
        emit(chunk(b'IDAT',zlib.compress(b''.join(bytes([0])+a.tobytes() for a in rgb),3))+chunk(b'IEND',b''))
    return h.hexdigest()
def draw_block(pos,norm,tri,center,axes,span,clip,size,D,N,A):
    ids,idx=np.unique(tri.ravel(),return_inverse=True);ix=idx.reshape(-1,3)
    cam=(pos[ids]-center)@axes
    ok=(abs(cam[:,:2])<span*.62).all(1)&(abs(cam[:,2])<clip)
    take=ok[ix].any(1)
    if not take.any():return
    ix=ix[take];tri=tri[take]
    xy=cam[:,:2]*[size/span,-size/span]+(size-1)*.5
    lo=np.maximum(np.ceil(xy[ix].min(1)).astype(int),0)
    hi=np.minimum(np.floor(xy[ix].max(1)).astype(int),size-1)
    wh=np.maximum(0,hi-lo+1);count=wh.prod(1);ends=count.cumsum()
    for start in range(0,int(ends[-1]),12000):
        off=np.arange(start,min(start+12000,ends[-1]))
        i=ends.searchsorted(off,side='right');offset=off-ends[i]+count[i]
        u,v=lo[i].T;u+=offset%wh[i,0];v+=offset//wh[i,0]
        p,q,r=xy[ix[i]].transpose(1,2,0);ax,ay=q-p;bx,by=r-p;den=ax*by-ay*bx
        u0=u-p[0];v0=v-p[1];good=abs(den)>1e-10;den[~good]=1
        l=(u0*by-v0*bx)/den;h=(ax*v0-ay*u0)/den
        ok=good&(l>=-1e-8)&(h>=-1e-8)&(l+h<=1+1e-8)
        pix=(u+size*v)[ok];bc=np.stack((1-l-h,l,h),1)[ok];i=i[ok]
        z=(bc*cam[ix[i],2]).sum(1)
        np.maximum.at(D,pix,z);win=D[pix]==z
        pix=pix[win];i=i[win];bc=bc[win]
        if len(pix)==0:continue
        N[pix]=unit(np.einsum('ij,ijk->ik',bc,norm[tri[i]]))@axes
        if A is not None:
            corners=xy[ix[i]];sides=corners[:,[1,2,0]]-corners[:,[2,0,1]]
            double=abs(sides[:,0,0]*sides[:,1,1]-sides[:,0,1]*sides[:,1,0])
            dist=bc*double[:,None]/np.maximum(1.e-9,np.linalg.norm(sides,axis=2))
            A[pix]=np.clip(1.34-dist.min(1),0,.78)
def finish(D,N,A,span,size):
    D=D.reshape(size,size);oc=np.zeros(D.shape,np.float32)
    with np.errstate(invalid='ignore'):
        for factor in (.008,.024,.052):
            rad=max(2,round(factor*size))
            for dy,dx in [(0,1),(1,0),(-1,0),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
                y,x=rad*dy,rad*dx
                for k in range(max(-y,0),min(size,size-y),32):
                    j=min(k+32,size,size-y)
                    a=slice(k+y,j+y),slice(max(x,0),min(x+size,size))
                    b=slice(k,j),slice(max(-x,0),min(-x+size,size))
                    d=(D[a]-D[b])/(factor*span)
                    oc[b]+=np.where((d>.12)&(d<4),np.minimum(d-.12,1)*(1-d/4),0)/24
    rgb=np.full((size*size,3),[31,42,54],np.uint8)
    light=unit([-.62,.72,.66]);assert np.isfinite(D).any()
    for start in range(0,size*size,16000):
        ids=start+np.flatnonzero(np.isfinite(D.ravel()[start:start+16000]))
        normal=N[ids];normal*=np.where(normal[:,2:3]<0,-1.,1.)
        key=np.maximum(0.,(normal@light+.20)/1.2)
        rim=np.maximum(0.,normal@unit([.94,.43,-.30]))**2
        spec=np.maximum(0.,normal@unit(light+[0,0,1]))**22
        intensity=np.clip((.16+.66*key+.17*rim+.08*spec)*(1-1.38*oc.ravel()[ids]).clip(.35,1),0,1)**.65
        col=np.array([25,36,48])+intensity[:,None]*[221,208,185]
        if A is not None:col=col*(1-A[ids,None])+[11.,52.,61.]*A[ids,None]
        rgb[ids]=np.clip(col,0,255).astype('u1')
    return rgb.reshape(size//2,2,size//2,2,3).mean((1,3)).astype('u1')

def draw(stage,tag,dg):
    cam=ref['views'][tag]
    size=816;D=np.full(size*size,-np.inf);N=np.zeros((size*size,3))
    for k in (['head','eyebrows','eyes'] if tag=='eye' else ['body']):
        pos,norm,tri=pieces(objects[k].evaluated_get(dg))
        for i in range(0,len(tri),4800):
            draw_block(pos,norm,tri[i:i+4800],np.array(cam['center']),np.array(cam['axes']),cam['span'],cam['z_limit'],size,D,N,None)
        del pos,norm,tri
    # Two samples per output pixel; record depth only along one small visible band of each camera.
    if tag=='eye':line=D.reshape(size,size)[430:642,384]
    elif tag=='palm':line=D.reshape(size,size)[578,353:660]
    else:line=D.reshape(size,size)[578,380:649]
    rec['measures'][stage+'-'+tag]=[round(float(x)*1000,5) if np.isfinite(x) else None for x in line]
    rgb=finish(D,N,None,cam['span'],size)
    filename=stage+'-'+tag+'.png'
    rec['pictures'][filename]=save(out/filename,rgb)
    print(filename,flush=True)
out.mkdir()
for stage in ('control','surface'):
    for k,o in objects.items():
        m=getmod(o);t=0 if stage=='control' else rec['objects'][k]['target']
        m.show_viewport=t>0;m.levels=t
    ctx.view_layer.update()
    dg=ctx.evaluated_depsgraph_get()
    for k,o in objects.items():
        ob=o.evaluated_get(dg);mod=getmod(ob);mesh=ob.data
        level=mod.levels if mod.show_viewport else 0
        assert level==(0 if stage=='control' else rec['objects'][k]['target'])
        assert 0<len(mesh.vertices)<420000
        rec['objects'][k][stage]=dict(vertices=len(mesh.vertices),polygons=len(mesh.polygons),edges=len(mesh.edges),level=level,quads=int((read(mesh.polygons,'loop_total',1,np.int32)==4).sum()))
        if stage=='surface' and level>0:assert len(mesh.polygons)>rec['objects'][k]['control']['polygons']
    for tag in ('eye','palm','angle'):draw(stage,tag,dg)
with (out/'record.json').open('x',encoding='utf8') as f:json.dump(rec,f,indent=1)
print('SNOW_STATIC_OK',flush=True)
