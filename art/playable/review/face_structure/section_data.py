"""Static facial sections. No scene load, rig evaluation, external files or rendering."""
import struct,json,hashlib,math,sys
import numpy as np
from pathlib import Path
F=Path(__file__).resolve().parent
P=F.parents[3]
N=P/'.runs/next_fighters/pro_reference/einar'
A=N.parents[1]/'skill-forward-art/pro-reference/rain'
O=P/'art/playable/oath_v12/fitted/micro/oath.glb'
E=P/'art/playable/echo_v12/bearing/echo.glb'
def h(f):
 with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def parts(path):
 assert h(path)==('91b0634ce87e86ea3738409ff30dbb46eb1a9161f26e25476adb184fc6e157ad' if path==O else '30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d')
 with path.open('rb') as f:
    f.seek(12);sz=struct.unpack('<I',f.read(4))[0];f.seek(20);g=json.loads(f.read(sz))
    def arr(i):
        ac=g['accessors'][i];v=g['bufferViews'][ac['bufferView']]
        assert 'byteStride' not in v and 'sparse' not in ac
        f.seek(sz+28+ac.get('byteOffset',0)+v.get('byteOffset',0))
        return np.fromfile(f,{5126:'<f4',5123:'<u2',5125:'<u4'}[ac['componentType']],ac['count']*(3 if ac['type']=='VEC3' else 1)).reshape(-1,3)
    for i,pr in enumerate(g['meshes'][0]['primitives']):
        if i>(3 if path==O else 4):continue
        p=arr(pr['attributes']['POSITION']).astype('f8')*1000;t=arr(pr['indices'])
        mask=(p[t,1].max(1)>1400)&(abs(p[t,0]).min(1)<260)
        t=t[mask]
        ids,inverse=np.unique(t,return_inverse=True)
        v,codes=np.unique(p[ids],axis=0,return_inverse=True)
        tri=codes.ravel()[inverse.ravel()].reshape(-1,3)
        parent=np.arange(len(v))
        for _ in range(48):
            m=parent[tri].min(1)
            np.minimum.at(parent,tri.ravel(),m.repeat(3))
            old=parent.copy();parent=parent[parent]
            if (parent[tri]==parent[tri[:,0],None]).all():break
        else:raise ValueError('island')
        for j,k in enumerate(np.unique(parent)):
            ff=tri[parent[tri[:,0]]==k]
            ids,a=np.unique(ff,return_inverse=True)
            yield f'{i}.{j}',v[ids],a.reshape(-1,3)
def einar(key):
 obj=json.loads((N/'meshes.json').read_bytes())[key];M=np.array(obj['mat']).reshape(4,4)
 with (N/'einar.raw').open('rb') as f:
    def load(layer,fmt):
        p,size,_,count=obj['layers'][layer];assert size<3000000 and count*struct.calcsize(fmt)==size
        f.seek(p);data=f.read(size)
        return np.asarray(list(struct.iter_unpack(fmt,data)))
    xyz=load('0','<fff4x')@M[:3,:3]+M[3,:3]
    v=xyz[:,[0,2,1]]*[1000,1000,-1000]
    ids=load('26','<i4x').ravel()
    polys=load('25','<ii4x')
    return v,[ids[l:l+n] for l,n in polys]
def rain(i):
 with np.load(A/'assembly.npz',allow_pickle=False) as a:
    return a['v'+str(i)][:,[0,2,1]]*[1000,1000,-1000],a['f'+str(i)]
def mset(model):
 if model=='Rain':
    assert h(A/'assembly.npz')=='6a59cae831511d330d6ad8784358ebb2b41addfd8a37e3127e30d0deebfca7f0'
    for i,style in [(10,'skin'),(3,'eye'),(4,'tooth'),(5,'tooth'),(14,'inside')]:
        yield str(i),style,*rain(i)
 elif model=='Einar':
    for k,style in [('GEO-einar_head','skin'),('GEO-eye.R','eye'),('GEO-einar_teeth_upper','tooth'),('GEO-einar_teeth_lower','tooth'),('GEO-einar_tongue','inside')]:
        yield k,style,*einar(k)
 else:
    echo=model=='Echo'
    for k,v,t in parts(E if echo else O):
        i=int(k.split('.')[0]);style=None
        if v[:,0].min()>2 or v[:,2].max()<80:continue
        if k=='0.3':style='skin'
        elif echo:
            if k=='0.5':style='lid'
            elif k in ('0.11','0.12'):style='mouth'
            elif k=='1.0' or k=='3.0' or k.startswith('4.'):style='access'
            elif i==1 and v[:,1].max()<1620:style='tooth'
            elif i==1 and v[:,2].max()<175:style='eye'
            elif k in ('2.49','2.50'):style='lid'
        else:
            if k in ('0.4','0.5','0.6'):style='eye' if k=='0.5' else 'lid'
            elif k=='0.7':style='mouth'
            elif k=='0.9':style='nose'
            elif i==1:style='tooth' if v[:,1].max()<1850 else 'eye'
            elif k=='2.0':style='jaw'
            elif k=='3.19':style='brow'
        if style:yield k,style,v,t
def cut(v,f,axis,d):
 if isinstance(f,np.ndarray):
    a=f.ravel();b=np.roll(f,-1,1).ravel()
    sel=(v[:,axis]<d)
    ix=sel[a]!=sel[b];a=a[ix];b=b[ix]
    return (v[a]+(v[b]-v[a])*((d-v[a,axis])/(v[b,axis]-v[a,axis]))[:,None]).reshape(-1,2,3)
 out=[]
 for face in f:
    pts=[];p=v[face[-1]]
    for j in face:
        q=v[j]
        if (p[axis]<d)!=(q[axis]<d):pts.append(p+(q-p)*((d-p[axis])/(q[axis]-p[axis])))
        p=q
    if len(pts)==2:out.append(pts)
    elif len(pts)>2:raise ValueError('ambiguous cut')
 return np.array(out).reshape(-1,2,3)
def line_at(seg,H,axis=1):
 a,b=seg.transpose(1,0,2)
 sel=(a[:,axis]<H)!=(b[:,axis]<H)
 a=a[sel];b=b[sel]
 return sorted((a[:,2]+(b[:,2]-a[:,2])*(H-a[:,axis])/(b[:,axis]-a[:,axis])).tolist())
params={'Rain':(-49.8,1474,1394,-9.8,1330),'Einar':(-30.3,1676,1611,-6.5,1575),'Oath':(-71.1,1903,1814,-12.5,1673),'Echo':(-69.1,1691,1598,-9.9,1516)}
def closest(P,T):
    a,b,c=T.transpose(1,0,2);U=b-a;V=c-a;W=P-a
    dot=lambda x,y:(x*y).sum(1)
    uu,vv,uv,uw,vw=[dot(x,y) for x,y in [(U,U),(V,V),(U,V),(U,W),(V,W)]]
    det=uu*vv-uv*uv;den=np.where(det>1e-13,det,1)
    x=(uw*vv-vw*uv)/den;y=(vw*uu-uw*uv)/den
    valid=(x>=0)&(y>=0)&(x+y<=1)&(det>1e-13)
    Q=a+x[:,None]*U+y[:,None]*V
    best=dot(Q-P,Q-P);best[~valid]=np.inf
    for a,b in [(a,b),(b,c),(c,a)]:
        d=b-a;alpha=np.clip(dot(P-a,d)/np.maximum(dot(d,d),1e-12),0,1)
        R=a+alpha[:,None]*d;val=dot(P-R,P-R);ok=val<best
        Q[ok]=R[ok];best[ok]=val[ok]
    j=best.argmin()
    return float(best[j]**.5),Q[j]
def edgecheck(allparts):
    st={k:(v,f) for k,v,f in allparts}
    out=[]
    for x in [-55.2,-71.1,-85.7,-97.1]:
        seg=cut(*st['0.6'],0,x)
        a=seg.reshape(-1,3);p=a[a[:,1].argmin()]
        hits=sorted((r,k,dest) for k,(v,f) in st.items() if k!='0.6' and np.all(p-v.min(0)>-40) and np.all(v.max(0)-p>-40) for r,dest in [closest(p,v[f])])
        b=cut(*st['0.5'],0,x).reshape(-1,3)
        z=line_at(b.reshape(-1,2,3),p[1])[0]
        out.append(dict(edge=p.tolist(),behind=z,projected_step=float(p[2]-z),nearest=hits[0][1],distance=hits[0][0],destination=hits[0][2].tolist()))
    return out

def collect():
 assert h(N/'meshes.json')=='0ce181059480167d7c5f52f8804377723f5dedbf10b764e664a48ca5b4c801d0'
 records={}
 for k,(xx,eye,mo,cx,chin) in params.items():
    M=list(mset(k));rows=[]
    for r,(axis,d) in enumerate([(0,xx),(1,mo),(0,cx)]):
        row=[]
        for key,style,v,f in M:
            if style in ('inside','nose'):continue
            if r==0 and style in ('mouth','tooth','jaw'):continue
            if r!=0 and style in ('eye','lid','access','brow'):continue
            if r==0 and (key in ('2.50',) or style=='access' and key!='3.0'):continue
            seg=cut(v,f,axis,d)
            if r==0:mask=(seg[:,:,1].max(1)>eye-65)&(seg[:,:,1].min(1)<eye+52)
            elif r==1:mask=(seg[:,:,0].min(1)<5)&(seg[:,:,0].max(1)>-160)
            else:mask=(seg[:,:,1].max(1)>chin-45)&(seg[:,:,1].min(1)<mo+30)
            seg=seg[mask&(seg[:,:,2].max(1)>60)]
            if len(seg):row.append((key,style,seg))
        rows.append(row)
    records[k]=rows
 return records
def full_check(hits):
 # Confirm the truncated island search against the complete set of primitive triangles.
 lid=next((v,f) for k,v,f in parts(O) if k=='0.6')
 rawset={tuple(sorted(tuple(q) for q in tri)) for tri in lid[0][lid[1]]}
 best=[1.e9]*len(hits)
 with O.open('rb') as f:
    f.seek(12);sz=struct.unpack('<I',f.read(4))[0];f.seek(20);g=json.loads(f.read(sz))
    def arr(i):
        ac=g['accessors'][i];v=g['bufferViews'][ac['bufferView']]
        assert 'byteStride' not in v
        f.seek(sz+28+ac.get('byteOffset',0)+v.get('byteOffset',0))
        return np.fromfile(f,{5126:'<f4',5123:'<u2',5125:'<u4'}[ac['componentType']],ac['count']*(3 if ac['type']=='VEC3' else 1)).reshape(-1,3)
    for i,pr in enumerate(g['meshes'][0]['primitives']):
        p=arr(pr['attributes']['POSITION']).astype(float)*1000
        t=arr(pr['indices']);tri=p[t]
        lo=tri.min(1);hi=tri.max(1)
        for j,H in enumerate(hits):
            P=np.array(H['edge'])
            q=tri[((lo<P+25)&(hi>P-25)).all(1)]
            if i==0:q=np.array([a for a in q if tuple(sorted(tuple(x) for x in a)) not in rawset])
            if len(q):best[j]=min(best[j],closest(P,q)[0])
    for k,h0 in enumerate(hits):
        assert abs(best[k]-h0['distance'])<1.e-6
        h0['all_primitive_check']=True

def proof(records):
    hits=edgecheck(list(parts(O)))
    full_check(hits)
    assert min(e['projected_step'] for e in hits)>13.5
    refs={'Rain':dict(asset='rain_v34.blend',sha256='b146bdfe74ead7d80468325a4fb410eb785b6a7c880ad39a69eafb52bf32784d',cache=h(A/'assembly.npz')),
       'Einar':dict(asset='einar_release_v1.blend',sha256='1c6663da0a2e9d6822978467c244e9186edc76083bae2414e02f9e695e711f7b',mesh_index=h(N/'meshes.json')),
       'Oath':dict(asset=str(O.relative_to(P).as_posix()),sha256=h(O)),'Echo':dict(asset=str(E.relative_to(P).as_posix()),sha256=h(E))}
    values={}
    for k,rows in records.items():
        xx,eye,mo,cx,chin=params[k];r=[]
        for j,group in enumerate(rows):
            for y in ({
                'Rain':[[1454,1447,1436],[-5,-27,-44],[1383,1377,1369]],
                'Einar':[[1665,1655,1648],[-5,-24,-32],[1605,1594,1579]],
                'Oath':[[1916.72,1883,1876,1872],[-5,-50,-85,-106],[1782,1771,1764,1757.31,1744]],
                'Echo':[[1690,1677,1671,1664],[-15,-27,-38,-65,-75],[1560,1555,1548]]
            }[k][j]):
                readings={}
                for key,style,seg in group:
                    pts=[round(x,4) for x in line_at(seg,y,int(j!=1)) if x>60]
                    if pts:readings[key+' '+style]=pts
                r.append(dict(row=j+1,probe_axis='X' if j==1 else 'Y',probe_mm=y,Z_mm=readings))
        values[k]=dict(eye_X=xx,corner_Y=mo,lip_X=cx,rays=r)
    return dict(sources=refs,frame='millimetres, +X image right, +Y up, +Z toward camera. GLB POSITION in authored axes; Blender (X,Z,-Y).',
       Oath_upper_rim=hits,coordinates=values)
if __name__=='__main__':
    data=proof(collect())
    (F/'readings.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    for k in data['coordinates']:
        r=data['coordinates'][k]['rays']
        print(k,[a for a in r if a['probe_mm'] in (-27,-5,1883,1677,1594)])
