"""CPU-only diagnostics for a single indexed, baked-axis GLB. All lengths in metres."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import argparse, hashlib, json, struct, math, io, html
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def check(test,msg):
    if not test: raise ValueError(msg)
def unit(v):
    return v / np.maximum(1.e-12,np.linalg.norm(v,axis=-1,keepdims=True))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def name(k):
    return k.replace('_L','.L').replace('_R','.R')
def affine(m):
    x=np.array(m,float)
    check(x.shape==(4,3) and np.isfinite(x).all(),'expected finite 4x3 row-vector skin delta')
    return np.column_stack((x,[0,0,0,1])).T
def unique_fields(pairs):
    obj={}
    for k,v in pairs:
        check(k not in obj,f'duplicate JSON key: {k}')
        obj[k]=v
    return obj

def parse_matrices(raw,where):
    check(isinstance(raw,dict) and raw,f'{where}: expected non-empty joint map')
    out={}
    for joint,v in raw.items():
        k=name(joint)
        check(k not in out,f'{where}: duplicate normalized joint {k}')
        try:
            matrix=affine(v)
            check(abs(np.linalg.det(matrix[:3,:3]))>1e-10,'singular basis')
        except (ValueError,TypeError) as e:
            raise ValueError(f'{where} / {joint}: {e}') from e
        out[k]=matrix
    return out

def pose_data(path):
    return json.loads(path.read_bytes(),object_pairs_hook=unique_fields)

def pose_options(data):
    if isinstance(data,dict):
        return {'model_space':list(data)}
    check(isinstance(data,list),'expected named samples or actor trace')
    out={}
    for row in data:
        if not row['mirror']:
            for actor in row['actors']:
                out.setdefault(actor['id'],[]).append(str(row['step']))
    return out

def poses(path,actor,selected=None):
    data=pose_data(path)
    options=pose_options(data)
    trace=isinstance(data,list)
    if trace:
        check(actor in options,f'{path.name}: --actor required, available: {list(options)}')
    names=options[actor if trace else 'model_space']
    wanted=set(names if selected is None else selected)
    missing=wanted-set(names)
    check(not missing,f'{path.name}: missing sample {sorted(missing)}. Available: {names}')
    out={}
    if not trace:
        for k,p in data.items():
            if k in wanted:
                check(isinstance(p,dict),f'{path.name} / {k}: expected joint map')
                out[k]=parse_matrices(p.get('skin',p),f'{path.name} / {k}')
        return out
    for row in data:
        if row['mirror'] or str(row['step']) not in wanted:continue
        for a in row['actors']:
            if a['id']!=actor:continue
            k=str(row['step'])
            loc=f'{path.name} / {actor} / {k}'
            check(k not in out,loc+': ambiguous pose sample')
            check(len(a['skeletons'])==1,loc+': expected one skeleton')
            sk=a['skeletons'][0]
            parents={name(b):name(v) if v else None for b,v in sk['parents'].items()}
            check(len(parents)==len(sk['parents']),loc+': duplicate normalized parents')
            def solve(field):
                raw=parse_matrices(sk[field],loc+' / '+field)
                check(raw.keys()==parents.keys(),f'{loc}: inconsistent {field} and parents: {sorted(raw.keys()^parents.keys())}')
                cache={}; visiting=set()
                def bone(j):
                    check(j in raw,f'{loc}: absent parent {j}')
                    check(j not in visiting,f'{loc}: cyclic chain at {j}')
                    if j not in cache:
                        visiting.add(j)
                        parent=parents[j]
                        cache[j]=(bone(parent) if parent else np.eye(4)) @ raw[j]
                        visiting.remove(j)
                    return cache[j]
                return {j:bone(j) for j in raw}
            rest,live=solve('rest'),solve('local')
            out[k]={j:live[j]@np.linalg.inv(rest[j]) for j in live}
    check(out,'actor not present')
    return out

class Asset:
    def __init__(self,path):
        self.raw=bytearray(path.read_bytes())
        magic,v,size,n,tag=struct.unpack_from('<4s4I',self.raw)
        check((magic,v,size,tag)==(b'glTF',2,len(self.raw),0x4e4f534a),'GLB 2 only')
        self.g=g=json.loads(self.raw[20:20+n]);self.off=n+28
        check(struct.unpack_from('<I4s',self.raw,20+n)==(size-self.off,b'BIN\0'),'one BIN only')
        nodes=[a for a in g['nodes'] if 'mesh' in a]
        check(len(g['meshes'])==len(nodes)==1 and len(g.get('skins',[]))<=1,'one mesh instance only')
        check(len(g['buffers'])==1 and 'uri' not in g['buffers'][0],'embedded only')
        self.bones=[]
        if 'skin' in nodes[0]:
            self.bones=[name(g['nodes'][j]['name']) for j in g['skins'][nodes[0]['skin']]['joints']]
            check(len(set(self.bones))==len(self.bones),'ambiguous joint names')
        else:
            check(not any({'translation','scale','rotation','matrix'} & set(nd) for nd in g['nodes']),'bake static transforms')
        self.attrs=[]; self.parts=[]; self.materials=[]
        ps=[];ns=[];ws=[];js=[];ts=[];cs=[];mats=[];self.visible=[];base=0
        for i,p in enumerate(g['meshes'][0]['primitives']):
            a=p['attributes']
            check(p.get('mode',4)==4 and not p.get('targets') and 'indices' in p and 'JOINTS_1' not in a and 'WEIGHTS_1' not in a,'indexed triangles, 4 influences, no morphs')
            self.attrs.append(a)
            x=self.array(a['POSITION']).astype(float)
            t=self.array(p['indices']).reshape(-1,3).astype(int)
            check(0<=t.min() and t.max()<len(x) and np.isfinite(x).all(),'bad positions or indices')
            self.parts.append(slice(base,base+len(x)))
            ts.append(t+base);ps.append(x);base+=len(x)
            norm=self.array(a['NORMAL']).astype(float)
            check(np.isfinite(norm).all() and len(norm)==len(x),'bad normals')
            ns.append(norm)
            if self.bones:
                w=self.array(a['WEIGHTS_0']).astype(float);j=self.array(a['JOINTS_0']).astype(int)
                check(w.shape==j.shape==(len(x),4) and w.min()>=0 and abs(w.sum(1)-1).max()<1e-4 and 0<=j.min() and j.max()<len(self.bones),'weights or indices')
                ws.append(w);js.append(j)
            mat=g['materials'][p['material']] if 'material' in p else {}
            self.materials.append(mat.get('name',str(i)))
            mats.append(np.full(len(t),i));factor=mat.get('pbrMetallicRoughness',{})
            rgba=factor.get('baseColorFactor',[1]*4)
            self.visible.extend([mat.get('alphaMode')!='BLEND' or rgba[3]>=.5]*len(t))
            c=np.ones_like(x)*rgba[:3]
            if 'COLOR_0' in a:c*=self.array(a['COLOR_0'])[:,:3]
            if 'baseColorTexture' in factor:
                tex=factor['baseColorTexture']
                uv=self.array(a['TEXCOORD_'+str(tex.get('texCoord',0))])%1
                source=g['images'][g['textures'][tex['index']]['source']]
                view=g['bufferViews'][source['bufferView']]
                start=self.off+view.get('byteOffset',0)
                with Image.open(io.BytesIO(self.raw[start:start+view['byteLength']])) as im:
                    check(im.width*im.height<=16777216,'texture too large')
                    uv=(uv*np.array(im.size)).astype(int)%np.array(im.size)
                    c*=(np.asarray(im.convert('RGB'))[uv[:,1],uv[:,0]]/255.)**2.2
            cs.append(c)
        self.x,self.n,self.t,self.c,self.mat=map(np.concatenate,(ps,ns,ts,cs,mats))
        self.visible=np.array(self.visible)
        self.w=np.concatenate(ws) if ws else None
        self.j=np.concatenate(js) if js else None
        self.dom=self.j[np.arange(base),self.w.argmax(1)] if js else np.zeros(base,int)
        self.labels=np.array(self.bones or ['static'])
    def array(self,i):
        a=self.g['accessors'][i]; b=self.g['bufferViews'][a['bufferView']]
        check('sparse' not in a and not b.get('buffer',0),'no sparse or external')
        dt=np.dtype({5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']])
        width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        step=b.get('byteStride',dt.itemsize*width);off=a.get('byteOffset',0)
        check(step>=dt.itemsize*width and off>=0 and off+step*(a['count']-1)+dt.itemsize*width<=b['byteLength'],'accessor range')
        arr=np.ndarray((a['count'],width),dt,self.raw,self.off+b.get('byteOffset',0)+off,(step,dt.itemsize))
        return arr/np.iinfo(dt).max if a.get('normalized') else arr
    def apply(self,p):
        if p is None:return self.x,self.n,np.ones(len(self.x))
        check(self.bones and all(b in p for b in self.bones),'pose mismatch')
        mats=np.array([p[b] for b in self.bones])
        a=sum(mats[self.j[:,k],:3,:]*self.w[:,k,None,None] for k in range(4))
        lin=a[:,:,:3];det=np.linalg.det(lin)
        xyz=np.einsum('ijk,ik->ij',lin,self.x)+a[:,:,3]
        cof=np.cross(lin[:,:,[1,2,0]],lin[:,:,[2,0,1]],axis=1)
        normal=unit(np.einsum('ijk,ik->ij',cof,self.n))
        return xyz,normal,det
    def head(self,ids):
        # Match coincident UV splits across skin/stubble. Select largest by surface area.
        mask=np.isin(self.mat,ids)
        if self.bones:mask&=np.isin(self.labels[self.dom[self.t]],['head','jaw']).all(1)
        ix=np.flatnonzero(mask)
        check(len(ix)>0,'no head faces, check skin material indices')
        _,q=np.unique(self.x[self.t[ix]].reshape(-1,3),axis=0,return_inverse=True)
        q=q.reshape(-1,3)
        comp=np.arange(q.max()+1)
        while True:
            old=comp.copy()
            np.minimum.at(comp,q.ravel(),np.repeat(comp[q].min(1),3))
            comp=comp[comp]
            if np.array_equal(old,comp):break
        tag=comp[q[:,0]]
        return ix[tag==np.bincount(tag,weights=geom(self.x,self.t[ix])[1]).argmax()]

def geom(x,t):
    a,b,c=x[t].transpose(1,0,2)
    g=np.cross(b-a,c-a)
    return unit(g),np.linalg.norm(g,axis=1)/2

def metrics(m,x,n,det):
    t=m.t
    g0,a0=geom(m.x,t); g,a=geom(x,t)
    e=np.roll(t,1,1)
    d0=np.linalg.norm(m.x[t]-m.x[e],axis=2)
    d=np.linalg.norm(x[t]-x[e],axis=2)
    stretch=(d/np.maximum(d0,1e-10)).max(1)
    ratio=np.divide(a,a0,out=np.ones_like(a),where=a0>=1e-14)
    cos=np.sum(g*unit(n[t].mean(1)),1)
    unchanged=np.sum(g0*unit(m.n[t].mean(1)),1)
    flags={'stretch':stretch>1.8,'pinch':ratio<.45,'normal':cos<-.15}
    def region(q):
        parts={}
        for key,mask in flags.items():
            f=mask&q
            if f.any():
                z=np.where(f)[0]
                score={'stretch':stretch,'pinch':-ratio,'normal':-cos}[key]
                i=z[score[z].argmax()]
                parts[key]=dict(count=int(f.sum()),rest_area_mm2=round(float(a0[f].sum()*1e6),2),
                    worst_tri=int(i),part=m.materials[m.mat[i]],joint=m.labels[m.dom[t[i,0]]],
                    centroid_mm=(x[t[i]].mean(0)*1000).round(2).tolist(),
                    rest_edges_mm=(d0[i]*1000).round(7).tolist(),edges_mm=(d[i]*1000).round(7).tolist(),
                    worst_rest_area_mm2=round(float(a0[i]*1e6),9),worst_area_mm2=round(float(a[i]*1e6),9),
                    edge_max=round(float(stretch[i]),3),area_ratio=round(float(ratio[i]),3),cos=round(float(cos[i]),3))
        return parts
    zones={}
    if m.bones:
        for b in ('upper_arm','forearm','hand','thigh','shin','foot','fingers','neck','jaw'):
            for j in [k for k in m.bones if k.split('.')[0]==b]:
                k=m.bones.index(j)
                # Transition ring, not a volume integral. Excludes rigid accessories.
                band=(((m.j==k)&(m.w>.05)&(m.w<.95)).any(1))
                if band.any():
                    q=band[t].any(1)
                    zones[j]={'n':int(band.sum()),'blend_det_p05':round(float(np.quantile(det[band],.05)),4),
                    'area_p05':round(float(np.quantile(ratio[q],.05)),4),**region(q)}
    floor={}
    for side in ['L','R']:
        ix=np.isin(m.labels[m.dom],['foot.'+side,'toe.'+side])
        if ix.any():floor[side]=round(float(x[ix,1].min()*1000),2)
    surfaces={key:region(m.mat==i) for i,key in enumerate(m.materials)}
    return dict(by_material=surfaces,all=region(np.ones(len(t),bool)),zero_faces=int((a==0).sum()),
            zero_face_examples=[dict(triangle=int(i),part=m.materials[m.mat[i]],joint=m.labels[m.dom[t[i,0]]],
                  rest_edges_mm=(d0[i]*1000).round(7).tolist(),edges_mm=(d[i]*1000).round(7).tolist(),
                  rest_area_mm2=round(float(a0[i]*1e6),9),area_mm2=0) for i in np.flatnonzero(a==0)[:64]],
            tiny_faces=int(((a>0)&(a<1e-14)).sum()),new_opposed=int(((cos<-.15)&(unchanged>=-.15)).sum()),
            bands=zones,lowest_mm=round(float(x[:,1].min()*1000),2),feet_mm=floor,
            non_unit_normals=int((abs(np.linalg.norm(n,axis=1)-1)>.01).sum()),span_mm=(np.ptp(x,axis=0)*1000).round(2).tolist())

def raster(x,t,ix,center,span,angle,size):
    # Orthographic z buffer. Process a bounded number of candidate samples per block.
    a=math.radians(angle);s,c=math.sin(a),math.cos(a)
    basis=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    cam=(x-center)@basis
    xy=cam[:,:2]*[size/span,-size/span]+(size-1)*.5
    xy=np.clip(xy,-1e6,1e6)
    lo=np.maximum(np.ceil(xy[t[ix]].min(1)).astype(int),0)
    hi=np.minimum(np.floor(xy[t[ix]].max(1)).astype(int),size-1)
    wh=np.maximum(0,hi-lo+1)
    count=wh.prod(1);ends=count.cumsum()
    depth=np.full(size*size,-np.inf); face=np.full(size*size,-1)
    bc=np.zeros((size*size,3))
    for start in range(0,int(ends[-1]),65000):
        off=np.arange(start,min(start+65000,ends[-1]))
        i=ends.searchsorted(off,side='right')
        offset=off-ends[i]+count[i]
        u,v=lo[i].T;u+=offset%wh[i,0];v+=offset//wh[i,0]
        j=ix[i]; tri=t[j];p,q,r=xy[tri].transpose(1,2,0)
        ax,ay=q-p;bx,by=r-p
        den=ax*by-ay*bx
        u0=u-p[0];v0=v-p[1]
        good=abs(den)>1e-10
        den[~good]=1
        l=(u0*by-v0*bx)/den;h=(ax*v0-ay*u0)/den
        ok=good&(l>=-1e-8)&(h>=-1e-8)&(l+h<=1+1e-8)
        pix=(u+size*v)[ok]; b=np.stack((1-l-h,l,h),1)[ok]
        z=(b*cam[tri[ok],2]).sum(1)
        np.maximum.at(depth,pix,z)
        win=depth[pix]==z
        face[pix[win]]=j[ok][win];bc[pix[win]]=b[win]
    return depth.reshape(size,size),face.reshape(size,size),bc,basis

def shade(m,x,n,buf,mode):
    depth,face,bc,basis=buf
    keep=face.ravel()>=0
    tri=m.t[face.ravel()[keep]]
    def interp(a):return np.einsum('ij,ijk->ik',bc[keep],a[tri])
    normal=(geom(x,tri)[0] if mode=='flat' else unit(interp(n)))@basis
    normal*=np.where(normal[:,2:3]<0,-1.,1.)
    light=unit(np.array([-.98,.18,.14] if mode!='color' else [-.58,.74,.76]))
    value=.14+.83*np.maximum(0,normal@light)+.15*np.maximum(0,normal[:,0])
    color=interp(m.c) if mode=='color' else np.array([[.73,.72,.69]])
    rgb=np.full((face.size,3),[26,32,43],np.uint8)
    rgb[keep]=(np.clip(value[:,None]*color,0,1)**(1/2.2)*255).astype('u1')
    return Image.fromarray(rgb.reshape(*face.shape,3))

def delta(A,B,span):
    a,fa=A[:2];b,fb=B[:2]
    ha,hb=fa>=0,fb>=0
    valid=ha&hb
    d=np.where(valid,b,0)-np.where(valid,a,0)
    # Reject silhouette and large depth steps. Compare depth to the mean of 8 neighbours.
    rad=max(3,len(d)//19)
    ring=np.zeros_like(d);ok=valid.copy()
    for i,j in [(1,0),(0,1),(-1,0),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)]:
        def shift(v):return np.roll(v,(i*rad,j*rad),(0,1))
        ring+=shift(d)/8
        ok&=shift(valid)
        for z in (a,b):
            f=np.where(valid,z,0)
            ok&=abs(f-shift(f))<span*.12
    ok[:rad]=False;ok[-rad:]=False;ok[:,:rad]=False;ok[:,-rad:]=False
    pit=np.where(ok,ring-d,0)
    pic=np.full((*d.shape,3),[26,32,43],np.uint8)
    pic[valid]=[68,76,89];pic[ha&~hb]=[253,173,43];pic[hb&~ha]=[49,193,205]
    mag=np.clip(abs(pit)/(span*.03),0,1)[:,:,None]
    pic=(pic*(1-mag)+np.where((pit>0)[:,:,None],[255,51,74],[117,169,255])*mag).astype('u1')
    y,x=np.unravel_index(pit.argmax(),pit.shape)
    diff=dict(reference_only_px=int((ha&~hb).sum()),candidate_only_px=int((hb&~ha).sum()),
           shared_px=int(valid.sum()),valid_px=int(ok.sum()),max_added_sag_mm=round(float(pit.max()*1000),3),
           sample_px=[int(x),int(y)] if pit.max()>0 else None,triangle=int(fb[y,x]) if pit.max()>0 else None,
           radius_mm=round(1000*span*rad/len(d),2),view_span_mm=round(1000*span,2))
    return Image.fromarray(pic),diff

def sheet(models,frames,faces,center,span,angles,size,path,area):
    head=area=='head'
    rows=['A flat','B flat','A smooth','B smooth','A color','B color','B - A'] if head else ['A clay','B clay','A color','B color','B - A']
    im=Image.new('RGB',(len(angles)*size+90,len(rows)*size+38),(16,20,29))
    draw=ImageDraw.Draw(im);font=ImageFont.load_default(size=14)
    for i,key in enumerate(rows):draw.text((8,38+size*i+size//2),key,fill='#e4d9c1',font=font)
    results={}
    for col,angle in enumerate(angles):
        left=90+size*col
        draw.text((left+size//2-20,10),f'{angle} deg',fill='#e4d9c1',font=font)
        bufs=[]
        for k,(m,(x,n,_)) in enumerate(zip(models,frames)):
            if k and frames[0] is frames[1] and np.array_equal(faces[0],faces[1]):
                bufs.append(bufs[0])
                for r in range(3 if head else 2):
                    y=38+2*r*size
                    im.paste(im.crop((left,y,left+size,y+size)),(left,y+size))
                continue
            flat=raster(x,m.t,faces[k],center,span,angle,size)
            bufs.append(flat)
            modes=['flat','clay','color'] if head else ['clay','color']
            for r,mode in enumerate(modes):
                buf=raster(x,m.t,np.flatnonzero(m.visible),center,span,angle,size) if mode=='color' and head else flat
                im.paste(shade(m,x,n,buf,mode),(left,38+(2*r+k)*size))
        img,results[angle]=delta(*bufs,span)
        im.paste(img,(left,38+(len(rows)-1)*size))
    im.save(path)
    return results

def select_faces(m,selector):
    """Select triangles by primitive and dominant labels. Default all corners, optional any."""
    part,sep,labels=selector.partition(':')
    check(sep and part and labels,'use primitive:joint[,joint...] with * for either field')
    valid=np.ones(len(m.t),bool)
    if part!='*':
        ids=[int(i) for i in part.split(',')]
        check(all(0<=i<len(m.materials) for i in ids),f'{selector}: invalid primitive, use --list')
        valid &= np.isin(m.mat,ids)
    if labels!='*':
        any_corner=labels.startswith('any=')
        wanted=[name(k) for k in labels.removeprefix('any=').split(',')]
        missing=set(wanted)-set(m.labels)
        check(not missing,f'{selector}: unknown joint(s) {sorted(missing)}, use --list')
        included=np.isin(m.labels[m.dom],wanted)[m.t]
        valid &= included.any(1) if any_corner else included.all(1)
    ids=np.flatnonzero(valid)
    check(len(ids),f'empty selection {selector}')
    return ids

def contact_selection(m,spec):
    left,right=(select_faces(m,k) for k in spec)
    check(not np.intersect1d(left,right).size,'overlapping contact regions, choose disjoint triangle sets')
    return left,right

def segment_test(segment,face):
    # Two-sided Moller-Trumbore. Exclude parallel, boundary-only and endpoint contacts.
    start=segment[:,0]
    direction=segment[:,1]-start
    a,b,c=face.transpose(1,0,2)
    u=b-a; v=c-a
    def dot(x,y):return np.einsum('ij,ij->i',x,y)
    h=np.cross(direction,v)
    det=dot(u,h)
    valid=abs(det)>1e-14
    denom=np.where(valid,det,1.)
    rel=start-a; q=np.cross(rel,u)
    beta=dot(rel,h)/denom; gamma=dot(direction,q)/denom
    lam=dot(v,q)/denom
    margin=np.minimum.reduce((beta,gamma,1-beta-gamma,lam,1-lam))
    return valid & (margin>1e-5),start+lam[:,None]*direction,margin

def crossings(m,x,selection,limit=256):
    """AABB reduction followed by both edge directions. Count unique ordered triangle pairs."""
    left,right=selection
    a=x[m.t[left]]; b=x[m.t[right]]
    lo=a.min(1); hi=a.max(1); low=b.min(1); high=b.max(1)
    ia=np.flatnonzero(((hi>=low.min(0))&(lo<=high.max(0))).all(1))
    ib=np.flatnonzero(((high>=lo.min(0))&(low<=hi.max(0))).all(1))
    check(len(ia)*len(ib)<=75000000,'contact broad phase too large, narrow regions')
    total=0; details=[]; labels={}; candidates=0
    # Bounded tiles keep temporary arrays small even for tightly folded regions.
    for j in range(0,len(ib),1024):
        group=ib[j:j+1024]
        for i in range(0,len(ia),32):
            batch=ia[i:i+32]
            u,v=np.where(((hi[batch,None]>=low[group])&(lo[batch,None]<=high[group])).all(2))
            if not len(u):continue
            u=batch[u];v=group[v]
            candidates+=len(u)
            check(candidates<=2000000,'contact narrow phase too large, narrow regions')
            best=np.full(len(u),-1.)
            point=np.zeros((len(u),3))
            first,second=a[u],b[v]
            for source,target in ((first,second),(second,first)):
                for k in range(3):
                    hit,xyz,margin=segment_test(source[:,[k,(k+1)%3]],target)
                    take=hit & (margin>best)
                    best[take]=margin[take];point[take]=xyz[take]
            for h in np.flatnonzero(best>0):
                f=int(left[u[h]]);g=int(right[v[h]])
                key=' / '.join(str(m.labels[m.dom[m.t[q,0]]]) for q in (f,g))
                labels[key]=labels.get(key,0)+1
                total+=1
                if len(details)<limit:
                    details.append(dict(triangles=[f,g],xyz_mm=(point[h]*1000).round(5).tolist(),
                                        first_vertex_joints=key,margin=round(float(best[h]),7)))
    return dict(selected_triangles=[len(left),len(right)],candidate_pairs=candidates,
                strict_triangle_pairs=total,by_first_vertex=labels,
                omitted_pairs=total-len(details),examples=details)

VERSION='2.0'
def model_info(m):
    return dict(primitives=dict(enumerate(m.materials)),bones=m.bones,
                dominant=sorted(set(m.labels[m.dom].tolist())),triangles=len(m.t))

def run():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--before',required=True,type=Path)
    for key in ['after','art','out']:p.add_argument('--'+key,type=Path)
    p.add_argument('--poses-before',type=Path);p.add_argument('--poses',type=Path);p.add_argument('--actor')
    p.add_argument('--samples',nargs='+',default=[])
    p.add_argument('--skin',help='comma-separated primitive numbers for the head, e.g. 0,2')
    p.add_argument('--skin-after')
    p.add_argument('--size',type=int,default=240,choices=range(144,481),metavar='144..480')
    p.add_argument('--detail',help='dominant joint for optional closeup')
    p.add_argument('--detail-m',type=float,default=.45)
    p.add_argument('--extra-views',action='store_true',help='add opposite side, oblique and back as separate sheets')
    p.add_argument('--contact',nargs=2,action='append',metavar=('REGION1','REGION2'),
                   help='repeatable strict triangle intersections, primitive:joint,joint or *:joint')
    p.add_argument('--contact-only',action='store_true',help='scan supplied regions only, no image sheets or global mesh statistics')
    p.add_argument('--list',action='store_true',help='list primitives, dominant joints and sample names without writing')
    p.add_argument('--preflight',action='store_true',help='validate selected inputs without writing or projecting')
    a=p.parse_args()
    if a.list:
        listing={'before':model_info(Asset(a.before))}
        if a.after:listing['after']=model_info(Asset(a.after))
        for k,path in [('poses_before',a.poses_before),('poses',a.poses)]:
            if path:listing[k]=pose_options(pose_data(path))
        print(json.dumps(listing,ensure_ascii=False,indent=2))
        return
    check(a.after and a.art and (a.out or a.preflight),'supply --after --art --out; use --list to inspect')
    check(not a.out or not a.out.exists(),'use a fresh output directory')
    check(not a.skin_after or a.skin,'--skin-after requires --skin')
    check(math.isfinite(a.detail_m) and a.detail_m>0,'invalid detail scale')
    check(not a.poses_before or a.poses,'supply paired poses')
    check(bool(a.poses)==bool(a.samples),'supply --poses and --samples together')
    check(len(set(a.samples))==len(a.samples) and '__rest__' not in a.samples,'duplicate or reserved sample name')
    check(a.art.suffix.lower() in ('.jpg','.jpeg','.png'),'art PNG/JPEG only')
    with Image.open(a.art) as src:src.verify()
    first=Asset(a.before)
    ms=[first,first if a.before.resolve()==a.after.resolve() else Asset(a.after)]
    samples=poses(a.poses,a.actor,a.samples) if a.poses else {}
    baseline=poses(a.poses_before,a.actor,a.samples) if a.poses_before else samples
    for side,m,data in zip('AB',ms,[baseline,samples]):
        for key in a.samples:
            missing=set(m.bones)-data[key].keys()
            check(m.bones and not missing,f'{side} / {key}: missing skin matrices {sorted(missing)} or unskinned asset')
    idx=[np.flatnonzero(m.visible) for m in ms]
    heads=[]
    if a.skin:
        for m,s in zip(ms,(a.skin,a.skin_after or a.skin)):
            ids=[int(k) for k in s.split(',')]
            check(all(0<=k<len(m.materials) for k in ids),f'bad skin primitive {s}, use --list')
            heads.append(m.head(ids))
    if a.detail:
        a.detail=name(a.detail)
        probe=first.labels[first.dom]==a.detail
        check(probe.any(),f'A: no dominant joint {a.detail}; use --list')
    specs=a.contact or []
    check(not a.contact_only or (specs and not a.detail and not a.skin),
          'use --contact-only with --contact and without --detail or --skin')
    regions=[[contact_selection(m,spec) for spec in specs] for m in ms]
    same_model=sha(a.before)==sha(a.after)
    same_pose=all(baseline[k].keys()==samples[k].keys() and
                  all(np.array_equal(baseline[k][j],samples[k][j]) for j in baseline[k]) for k in a.samples)
    mode=('zero_control' if same_pose else 'pose_only') if same_model else ('model_only' if same_pose else 'mixed')
    warning={'zero_control':'同文件或同摘要、同姿态的零差异自查。两侧共有的凹陷、穿插和坏权重不会显色。零差异不代表造型合格。',
             'pose_only':'同一模型，姿态输入不同。差值含动作与遮挡，不可据此判断模型改善或新增凹陷。',
             'model_only':'不同模型，共用姿态或静置。先确认朝向、尺寸、绑定与动作语义相符。',
             'mixed':'模型和姿态输入都改变，差值无法分离原因。请另做固定变量对照。'}[mode]
    if a.preflight:
        print(json.dumps(dict(preflight='ok',mode=mode,samples=a.samples,detail=a.detail,
                              head_triangles=[len(h) for h in heads],
                              contact_sizes=[[[len(i) for i in pair] for pair in side] for side in regions])))
        return
    def frame_pair(key):
        one=first.apply(None if key=='__rest__' else baseline[key])
        two=one if same_model and (same_pose or key=='__rest__') else ms[1].apply(None if key=='__rest__' else samples[key])
        return [one,two]
    keys=['__rest__']+a.samples
    contacts={}
    if specs:
        for k in keys:
            pair=frame_pair(k)
            contacts[k]=[]
            for num,spec in enumerate(specs):
                old=crossings(first,pair[0][0],regions[0][num])
                new=old if pair[0] is pair[1] else crossings(ms[1],pair[1][0],regions[1][num])
                contacts[k].append(dict(regions=spec,A=old,B=new))
        del pair
    a.out.mkdir(parents=True)
    report=dict(before=sha(a.before),after=sha(a.after),art=sha(a.art),
                poses_before=sha(a.poses_before) if a.poses_before else None,poses=sha(a.poses) if a.poses else None,actor=a.actor,detail=a.detail,
                primitives=[m.materials for m in ms],skin=[a.skin,a.skin_after or a.skin],
                head_triangles=[len(h) for h in heads],size=a.size,frames={},
                version=VERSION,script=sha(Path(__file__)),mode=mode,warning=warning,
                files={k:v.name for k,v in vars(a).items() if isinstance(v,Path) and k!='out'},
                detail_m=a.detail_m,samples=a.samples,extra_views=a.extra_views,contact_regions=specs,
                contact_only=a.contact_only)
    artname='art'+a.art.suffix.lower()
    (a.out/artname).write_bytes(a.art.read_bytes())
    page=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>角色基础形体复审</title>',
          '<style>body{background:#10141d;color:#eee;font:16px/1.65 system-ui;max-width:1280px;margin:auto;padding:2vw}img{display:block;max-width:100%;margin:12px 0}a{color:#ecc68f}strong{color:#ffcc80}h2{margin-top:2em;border-top:1px solid #556070;padding-top:1em}small{color:#b9c9db;overflow-wrap:anywhere}aside{padding:1em;background:#233343;border-left:4px solid #eaaa59}code{overflow-wrap:anywhere}</style>',
          '<h1>全身与局部形体复审</h1><aside><strong>'+warning+'</strong><br>CPU 正交投影。全身先看支撑和剪影，头部前四排只看主脸连通面。彩色近似省略低透明镜片，独立部件和发型可能超出头部窗口。</aside>',
          '<p>A 为基线，B 为候选。橙、青分别为 A、B 独占，红蓝表示局部相对后退与前移。灰色含不可比区。下方比例为有效深度像素 / 双方共同可见像素。<a href="review.json">查看量测与哈希</a></p>']
    esc=html.escape
    for side,model,pose in [('A','before','poses_before' if a.poses_before else 'poses'),('B','after','poses')]:
        page.append(f'<div>{side} · {esc(report["files"][model])} <code>{report[model][:12]}</code> · '+
                    esc(report['files'].get(pose,'静置'))+' <code>'+(report[pose] or '')[:12]+'</code></div>')
    page.append(f'<small>单格 {a.size} px · 局部 {esc(a.detail or "未指定")} · {a.detail_m:g} m · 复审脚本 {VERSION}</small>')
    page.append(f'<details><summary>展开原画，保留原比例</summary><img src="{artname}" alt="原画"></details>')
    if specs:
        page.append('<p><strong>三维相交单独计数。</strong>仅检查指定分区之间的严格穿越，均为三角面配对数，不等于穿深或缺陷数。握持、服装层叠等意图需人工判读。0 不排除贴面、完全包入及未采样问题。<a href="contacts.json">面号与交点</a></p>')
        for s in specs:page.append('<code>'+esc(' ↔ '.join(s))+'</code><br>')
        if a.contact_only:page.append('<p>仅复验指定接触区，未生成图版或全身量测。</p>')
        (a.out/'contacts.json').write_text(json.dumps(contacts,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    page.append('<p>'+'　'.join(f'<a href="#p{i}">{esc(k)}</a>' for i,k in enumerate(keys))+'</p>')
    for number,key in enumerate(keys):
        rec=report['frames'][key]={}
        page.append(f'<h2 id="p{number}">'+esc(key)+'</h2>')
        if specs:
            rec['contacts']=[]
            for pair in contacts[key]:
                counts={s:pair[s]['strict_triangle_pairs'] for s in 'AB'}
                rec['contacts'].append(dict(regions=pair['regions'],**counts))
                page.append('<aside>'+esc(' ↔ '.join(pair['regions']))+
                            f'　严格相交面配对　A {counts["A"]} → B {counts["B"]}</aside>')
        if a.contact_only:continue
        f=frame_pair(key)
        old=metrics(ms[0],*f[0])
        rec.update(A=old,B=old if f[0] is f[1] else metrics(ms[1],*f[1]))
        for side in 'AB':
            result=rec[side]
            page.append(f'<div>{side}　鞋底最低 Y (mm) {esc(str(result["feet_mm"]))}　零面积面 {result["zero_faces"]}　新增法线疑点 {result["new_opposed"]}</div>')
        def panel(area,ix,pts,angles,span=None):
            center=(pts.min(0)+pts.max(0))*.5
            span=span or max(float(np.linalg.norm((pts-center)[:,[0,2]],axis=1).max())*2,float(np.ptp(pts[:,1])))*1.09
            views=[(area,angles)]
            if a.extra_views:views.append((area+'-extra',[-90,-40,140] if area=='body' else [-90,-40,180]))
            for label,dirs in views:
                filename=f'{number:02d}-{label}.png'
                stats=sheet(ms,f,ix,center,span,dirs,a.size,a.out/filename,area)
                rec[label]=stats
                coverage='　'.join(f'{d}° {q["valid_px"]}/{q["shared_px"]}' for d,q in stats.items())
                title={'body':'全身','head':'主脸与合成','detail':'局部'}[area]+(' · 补角' if label!=area else '')
                page.append(f'<h3>{title}</h3><a href="{filename}"><img src="{filename}" alt="{label}"></a><small>{coverage}</small>')
        panel('body',idx,np.vstack([z[0] for z in f]),[0,40,90,180])
        if heads:
            pts=np.vstack([z[0][np.unique(m.t[h])] for m,h,z in zip(ms,heads,f)])
            panel('head',heads,pts,[0,40,90])
        if a.detail:panel('detail',idx,f[0][0][probe],[0,40,90],a.detail_m)
        print(key,rec['A']['feet_mm'],rec['B']['feet_mm'],flush=True)
    (a.out/'review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    (a.out/'index.html').write_text('\n'.join(page+['</html>']),encoding='utf8')
if __name__=='__main__':
    try:run()
    except (ValueError,KeyError,IndexError,TypeError,OSError,np.linalg.LinAlgError) as exc:
        raise SystemExit(f'Input/review error: {exc}')
