"""Evaluate authenticated wall return samples, on CPU only, one chunk per queue slot."""
from pathlib import Path
import sys,os,math,struct,json,hashlib,io,csv
assert __debug__ and os.getenv("NEXT_FIGHTERS_SERIAL_ACTIVE")=="1"
for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","OMP_NUM_THREADS","BLIS_NUM_THREADS"):
    os.environ[key]="1"
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
P=ROOT.parents[3]
LAB=P/'.runs/next_fighters/motion/return_lab'
G=P/'candidates/2b866e6d/game/fighters'
H=dict(oath='406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797',
       echo='30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d')
M=dict(parent='5414d48c195f79f7c9a03d9d85c72d817430bb0a97d35a7216adabb33df13c01',
       sixth='25aae6aa1f96b0344e2c7299fad3892abd1c6088fcaee72ed8aa7e4462bffb0a')
groups={'focus':[193,190,191,192,194,195,226],'early':[*range(184,190),*range(196,202)],
        'middle':list(range(202,214)),'end':list(range(214,226))}
W,Y=1344,864
def digest(b):return hashlib.sha256(b).hexdigest()
def unit(x):return x/np.maximum(1e-12,np.linalg.norm(x,axis=-1,keepdims=True))
def load(role):
    raw=(G/(role+'.glb')).read_bytes()
    assert digest(raw)==H[role]
    end=20+struct.unpack_from('<I',raw,12)[0]
    g=json.loads(raw[20:end])
    names=[g['nodes'][i]['name'] for i in g['skins'][0]['joints']]
    def arr(i):
        a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
        assert 'byteStride' not in v and 'sparse' not in a
        ar=np.frombuffer(raw,{5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']],end+8+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
        return ar.astype('f4')/np.iinfo(ar.dtype).max if a.get('normalized') else ar
    parts=[]
    for k,p in enumerate(g['meshes'][0]['primitives']):
        a=p['attributes'];assert 'JOINTS_1' not in a and 'targets' not in p
        x,n,j,w,c=[arr(a[t]) for t in ['POSITION','NORMAL','JOINTS_0','WEIGHTS_0','COLOR_0']]
        c=c[:,:3].astype('f4')
        mat=g['materials'][p['material']];pb=mat['pbrMetallicRoughness']
        if 'baseColorTexture' in pb:
            tex=g['textures'][pb['baseColorTexture']['index']]
            view=g['bufferViews'][g['images'][tex['source']]['bufferView']]
            off=end+8+view.get('byteOffset',0)
            with Image.open(io.BytesIO(raw[off:off+view['byteLength']])) as img:
                assert img.width*img.height<=4194304
                uv=arr(a['TEXCOORD_0']).astype('f8')
                assert np.isfinite(uv).all()
                u,v=np.mod(np.floor(uv*img.size).astype('i8'),img.size).T
                c*=(np.asarray(img.convert('RGB'))[v,u].astype('f4')/255)**2.2
        assert np.max(abs(w.sum(1)-1))<1e-4
        parts.append((x,n,j,w,c,arr(p['indices']).reshape(-1,3).astype('i4'),pb.get('roughnessFactor',.7),pb.get('metallicFactor',0.)))
    return names,parts
def pose(model,r):
    names,parts=model
    assert names==r['names'] and len(names)==45
    m=np.asarray(r['m']).reshape(45,3,4)
    assert np.isfinite(m).all()
    out=[]
    for x,n,j,w,c,t,rough,metal in parts:
        a=np.einsum('ijkm,ij->ikm',m[j],w);lin=a[:,:,:3]
        p=np.einsum('ijk,ik->ij',lin,x)+a[:,:,3]
        cof=np.cross(lin[:,:,[1,2,0]],lin[:,:,[2,0,1]],axis=1)
        norm=unit(np.einsum('ijk,ik->ij',cof,n)).astype('f4')
        out.append((p,norm,c,t,rough,metal))
    return out
def camera(q,top):
    if top:
        t=math.radians(68);co,si=math.cos(t),math.sin(t)
        axes=np.array([[1.,0.,0.],[0.,co,si],[0.,-si,co]])
        def project(x):
            v=(x-[5.11,1.47,-.045])@axes
            return np.column_stack((W*.5+v[:,0]*W/1.21,Y*.5-v[:,1]*W/1.21,v[:,2]+1))
        return project,axes,1.21,None
    cam=np.asarray(q['camera']).reshape(3,4)
    axes=np.linalg.inv(cam[:,:3]).T
    f=360/math.tan(math.radians(q['fov']*.5))
    def project(x):
        v=(x-cam[:,3])@axes
        z=-v[:,2]
        assert min(z)>.1
        return np.column_stack(((640+f*v[:,0]/z-388)*3,(360-f*v[:,1]/z-128)*3,1/z))
    pts=np.array([u for k in H for u in q[k]['j'].values()])
    delta=np.linalg.norm(project(pts[:,:3])[:,:2]/3+[388,128]-pts[:,3:],axis=1).max()
    assert delta<.005
    return project,axes,5*448/f,float(delta)

def draw(parts,cam,top,buf,glass=False):
    D,N,C=buf
    project,axes,_,_=cam
    for p,n,c,t,rough,metal in parts:
        v=project(p);xy=v[:,:2]-.5
        lo=np.maximum(np.ceil(xy[t].min(1)).astype('i4'),0)
        hi=np.minimum(np.floor(xy[t].max(1)).astype('i4'),[W-1,Y-1])
        wh=np.maximum(hi-lo+1,0);count=wh.prod(1);use=np.flatnonzero(count)
        if not len(use):continue
        ends=count[use].cumsum()
        normal=n@axes.astype('f4')
        for start in range(0,int(ends[-1]),24000):
            off=np.arange(start,min(start+24000,ends[-1]))
            idx=ends.searchsorted(off,side='right')
            i=use[idx];offset=off-ends[idx]+count[i]
            u,h=lo[i].T;u+=offset%wh[i,0];h+=offset//wh[i,0]
            a,b,d=xy[t[i]].transpose(1,2,0)
            ax,ay=b-a;bx,by=d-a;den=ax*by-ay*bx
            x0=u-a[0];y0=h-a[1];good=abs(den)>1e-10;den[~good]=1
            l=(x0*by-y0*bx)/den;r=(ax*y0-ay*x0)/den
            ok=good&(l>=-1e-9)&(r>=-1e-9)&(l+r<=1+1e-9)
            if not ok.any():continue
            px=(u+W*h)[ok];tc=t[i[ok]];w=np.stack((1-l-r,l,r),1)[ok]
            zc=v[tc,2]*w;z=zc.sum(1).astype('f4')
            np.maximum.at(D,px,z);win=D[px]==z
            if not win.any():continue
            px=px[win];tc=tc[win]
            if glass:
                C[px]=True
                continue
            bc=(w[win] if top else zc[win]/z[win,None]).astype('f4')
            N[px]=np.einsum('ij,ijk->ik',bc,normal[tc])
            C[px,:3]=np.einsum('ij,ijk->ik',bc,c[tc])
            C[px,3:]=[rough,metal]
def shade(buf,span,top):
    d,n,c=buf
    depth=d.reshape(Y,W).copy()
    if not top:
        with np.errstate(invalid='ignore',divide='ignore'):depth[:]=np.where(depth>0,-1/depth,-np.inf)
    oc=np.zeros((Y,W),'f4')
    with np.errstate(invalid='ignore'):
        for factor in (.004,.013,.035):
            rad=max(2,round(factor*W))
            for dy,dx in [(0,1),(1,0),(-1,0),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
                y,x=rad*dy,rad*dx
                for k in range(max(-y,0),min(Y,Y-y),56):
                    end=min(k+56,Y,Y-y)
                    a=slice(k+y,end+y),slice(max(x,0),min(x+W,W))
                    b=slice(k,end),slice(max(-x,0),min(-x+W,W))
                    dif=(depth[a]-depth[b])/(factor*span)
                    oc[b]+=np.where((dif>.1)&(dif<4),np.minimum(dif-.1,1)*(1-dif/4),0)/24
    rgb=np.empty((Y,W,3),'u1')
    rgb[:]=np.linspace([22,38,57],[49,67,80],Y)[:,None,:]
    light=unit([-.56,.8,.69]);assert np.isfinite(d).any()
    for k in range(0,len(d),24000):
        ix=k+np.flatnonzero(np.isfinite(d[k:k+24000]))
        normal=unit(n[ix]);normal*=np.where(normal[:,2:3]<0,-1.,1.)
        key=np.maximum(0.,(normal@light+.25)/1.25)
        rim=np.maximum(0.,normal@unit([.94,.45,-.45]))**3
        rough,metal=c[ix,3:].T
        spec=np.maximum(0.,normal@unit(light+[0,0,1]))**(12+65*(1-rough))
        occ=np.maximum(.35,1-oc.ravel()[ix]*1.55)
        col=c[ix,:3]
        lit=col*(np.array([.32,.35,.42])+key[:,None]*[.91,.865,.82])
        lit+=spec[:,None]*(.022+.105*(1-rough)+.18*metal)[:,None]+rim[:,None]*[.10,.14,.19]
        lit*=occ[:,None]
        rgb.reshape(-1,3)[ix]=np.clip(255*(lit/(1+lit*.22))**(1/2.2),0,255).astype('u1')
    return Image.fromarray(rgb).resize((896,576),Image.Resampling.LANCZOS)

def slice_at(part,lo,hi,y):
    p,n,c,t,*_=part
    f=p[t[(t.min(1)>=lo)&(t.max(1)<hi)]]
    a=f[:,:,1]>y
    j,k=np.where(a!=np.roll(a,-1,1))
    u=f[j,k];v=f[j,(k+1)%3]
    cut=u+(v-u)*((y-u[:,1])/(v[:,1]-u[:,1]))[:,None]
    return (cut[:,[0,2]].reshape(-1,2,2)*1000).round(3).tolist()
def emit(dst,name,img):
    stream=io.BytesIO()
    img.save(stream,format='JPEG',quality=95,subsampling=0,optimize=False)
    data=stream.getvalue()
    with (dst/name).open('xb') as f:assert f.write(data)==len(data)
    return digest(data)
def main():
    mode=sys.argv[1];steps=groups[mode];dst=ROOT/mode
    assert not dst.exists()
    models={r:load(r) for r in H};indexes={}
    for key in M:
        z=json.loads((LAB/('review_'+key)/'wall.json').read_bytes())
        assert all(z[k]==h for k,h in H.items()) and z['motion']==M[key]
        indexes[key]=z['rows']
    dst.mkdir()
    report=dict(motion=M,roles=H,seat=0,screen_crop=[388,128,448,288],overhead=[5.11,1.47,-.045,68,1.21],ticks={})
    for i in steps:
        q={};records={}
        for key in M:
            path=LAB/'.new'/f'{key}.tsv.wall_0_0.{i}.json'
            raw=path.read_bytes();h=digest(raw)
            assert h==indexes[key][str(i)][0]
            sample=json.loads(raw);q[key]=sample
            assert sample['step']==i and sample['oath_seat']==0 and sample['oath']['face']==1 and sample['echo']['face']==-1
            records[key]=dict(sha256=h,state=sample['oath']['state'],frame=sample['oath']['frame'],images={})
        a,b=q.values()
        assert all(a[k]==b[k] for k in ['camera','fov','freeze']) and a['echo']['m']==b['echo']['m']
        echo=pose(models['echo'],a['echo'])
        thumb=echo[0][0][10956]
        y=thumb[1]
        rec=report['ticks'][i]=dict(actors=records,thumb_mm=(thumb*1000).round(5).tolist(),hand=slice_at(echo[0],8680,11023,y),camera=a['camera'],fov=a['fov'])
        oath={k:pose(models['oath'],q[k]['oath']) for k in M}
        for key in M:
            records[key]['shell']=slice_at(oath[key][6],7378,9841,y)
            records[key]['projection_residual']=camera(q[key],False)[3]
        for top in [False,True]:
            cam=camera(a,top)
            base=(np.full(Y*W,-np.inf,'f4'),np.zeros((Y*W,3),'f4'),np.zeros((Y*W,5),'f4'))
            draw(echo[:3]+echo[4:],cam,top,base)
            for key in M:
                buf=tuple(b.copy() for b in base) if key=='parent' else base
                draw(oath[key],cam,top,buf)
                glass=np.zeros(Y*W,bool)
                draw([echo[3]],cam,top,(buf[0].copy(),None,glass),True)
                buf[2][glass,:3]=buf[2][glass,:3]*.862+np.array([.92,.49,.10])*.138
                del glass
                img=shade(buf,cam[2],top)
                name=('top' if top else 'camera')+f'-{i}-{key}.jpg'
                records[key]['images'][name]=emit(dst,name,img)
                img.close()
                del buf
            del base
        del echo,oath
        print('step',i,flush=True)
    with (dst/'data.json').open('x',encoding='utf8') as f:json.dump(report,f,separators=(',',':'))
if __name__=='__main__':main()
