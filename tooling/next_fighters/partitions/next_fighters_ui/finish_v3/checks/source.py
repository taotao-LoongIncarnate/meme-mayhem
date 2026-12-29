"""Read-only GLB accessor, texture and stage-frame checks, no image generation."""
from pathlib import Path
import os, json, hashlib, io, sys, struct
os.environ['OPENBLAS_NUM_THREADS']='1'
from PIL import Image
import numpy as np
def read(path,skin=False):
    raw=path.read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    j=json.loads(raw[20:20+n])
    print(path.name,hashlib.sha256(raw).hexdigest())
    def view(i):
        b=j['bufferViews'][i]
        off=28+n+b.get('byteOffset',0)
        return memoryview(raw)[off:off+b['byteLength']]
    def data(i):
        a=j['accessors'][i]
        assert 'byteStride' not in j['bufferViews'][a['bufferView']]
        t={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        v=np.frombuffer(view(a['bufferView']),dtype=t,offset=a.get('byteOffset',0)).reshape(a['count'],-1)
        return v.astype(float)/np.iinfo(t).max if a.get('normalized') else v
    for m in j['meshes'][0]['primitives']:
        mat=j['materials'][m['material']]
        pbr=mat['pbrMetallicRoughness']
        c=mat['name']
        base=pbr.get('baseColorFactor',[1]*4)
        xyz,norm,rgba=[data(m['attributes'][k]) for k in ('POSITION','NORMAL','COLOR_0')]
        t=data(m['indices']).reshape(-1,3)
        print(c,mat.get('alphaMode','OPAQUE'),'base_a',round(base[-1],3),'double',mat.get('doubleSided',False),'vertex_a',np.unique(rgba[:,3])[:4] if rgba.shape[1]>3 else 'n/a')
        if 'baseColorTexture' in pbr:
            src=j['textures'][pbr['baseColorTexture']['index']]['source']
            im=Image.open(io.BytesIO(view(j['images'][src]['bufferView'])))
            pix=np.array(im.convert('RGB').resize((128,128),Image.Resampling.BOX)) # in-memory texture statistics only
            print(' texture',im.size,'128-grid p05/p50/p95',np.percentile(pix,[5,50,95]),'mean',round(pix.mean(),1))
        if skin:
            attrs=m['attributes']
            yield c,xyz,norm,rgba,t,[j['nodes'][i]['name'] for i in j['skins'][0]['joints']],data(attrs['JOINTS_0']),data(attrs['WEIGHTS_0'])
        else:
            yield c,xyz,norm,rgba,t
def analyze(path):
    seen=set()
    for name,v,n,c,t in read(path):
        a,b,d=v[t[:,0]].astype(float),v[t[:,1]].astype(float),v[t[:,2]].astype(float)
        cross=np.cross(b-a,d-a)
        area=np.linalg.norm(cross,axis=1)
        avg=n[t].mean(axis=1)
        cos=(cross*avg).sum(axis=1)/np.maximum(1e-20,np.linalg.norm(avg,axis=1)*area)
        opp=(area>=1e-13)&(cos<0)
        ids=[tuple(sorted(tuple(x) for x in tri)) for tri in v[t]]
        before=len(seen)
        seen.update(ids)
        print(' triangles',len(t),'degenerate',sum(area<1e-13),'duplicate',len(ids)+before-len(seen),'nonunit',sum(abs(np.linalg.norm(n,axis=1)-1)>.01),'opposed',opp.sum(),'strong',sum(opp&(cos<-.5)),'opposed_area_pct',round(100*area[opp].sum()/area.sum(),4))
        if name=='echo.Satin':
            mid=(a+b+d)/3
            rgb=c[:,:3]
            code=np.floor(rgb*255).astype(int)
            for tag,mask in [('halo',np.all(code==[35,148,78],axis=1)),('fine_mint',np.all(code==[3,109,48],axis=1)),('dark_liner',np.all(code==[4,1,4],axis=1)),('dark_brow',np.all(code==[5,1,4],axis=1))]:
                sel=mask[t].all(axis=1)
                # Shortest triangle altitude at opening. Upper estimate, ignoring foreshortening.
                longest=np.maximum.reduce([np.linalg.norm(b-a,axis=1),np.linalg.norm(d-b,axis=1),np.linalg.norm(a-d,axis=1)])
                altitude=area/np.maximum(1e-12,longest)*1.10*720/(2*4.9755*np.tan(np.pi/10))
                print(' ',tag,'verts',mask.sum(),'tri',sel.sum(),'opposed',sum(sel&opp),'min-height<1px',sum(sel&(altitude<1)),'bounds',v[mask].min(axis=0).round(4),v[mask].max(axis=0).round(4))
            for tag,mask in [('head_mint',(mid[:,1]>1.53)&(rgb[t].mean(axis=1)[:,1]>rgb[t].mean(axis=1)[:,0]+.005)),('other_head',(mid[:,1]>1.53)),('below',mid[:,1]<=1.53)]:
                print(' ',tag,'opposed',sum(opp&mask),'strong',sum(opp&mask&(cos<-.5)))
            print(' opposed_bounds',mid[opp].min(axis=0).round(4),mid[opp].max(axis=0).round(4))
def frames(root):
    for shot,groups in [('opening',[(1127,163,1174,198),(59,371,120,397),(55,288,101,308),(1082,306,1125,356),(356,261,404,294)]),
                        ('guard',[(921,209,954,242),(475,375,523,401),(424,306,454,336),(861,349,902,389),(695,344,720,373)])]:
        raw=(root/(shot+'.png')).read_bytes()
        print(shot,hashlib.sha256(raw).hexdigest())
        im=np.asarray(Image.open(io.BytesIO(raw)))[:,:,:3]
        assert im.shape==(720,1280,3)
        for label,(x,y,r,b) in zip(('knot','forearm','orange','violet','glove'),groups):
            reg=im[y:b,x:r]
            l=reg@[.2126,.7152,.0722]
            ridge=l[1:-1]-np.maximum(l[2:],l[:-2])
            print(' ',label,'p10/50/90',np.rint(np.percentile(l,[10,50,90])).astype(int),'spikes>30',int((ridge>30).sum()),'clipped',int((reg==255).any(axis=2).sum()),'n',l.size)
if __name__=='__main__':
    for role in ('echo','oath'): analyze(Path(sys.argv[1])/'fighters'/(role+'.glb'))
    if len(sys.argv)>2: frames(Path(sys.argv[2]))
