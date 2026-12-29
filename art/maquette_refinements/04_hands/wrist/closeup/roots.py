"""Single-side, CPU small GLB inspection. Read actual normals, materials and index buffers."""
import numpy as np, sys, mmap, struct, hashlib, json
from PIL import Image,ImageDraw
from pathlib import Path
dst=Path(__file__).resolve().parent
D=dst.parent;B=D.parent
side=sys.argv[-1];assert side in ('L','R')
L=side=='L'
def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
report=json.loads((dst/'closeup.json').read_text('utf8'))
assert report['input']['glb']==digest(D/'Bolt.glb')
assert report['glb']==digest(dst/'Bolt.glb')
def unit(x):return x/np.linalg.norm(x)
def arm(D):
    with np.load(B/'study'/('arm_'+side+'.npz'),allow_pickle=False) as data:
        it,ma,lab=data['t'],data['a'],data['l']
        p=np.full(data['p'].shape,np.nan);normal=p.copy()
    t=np.empty_like(it);mats=[]
    filename=D/'Bolt.glb'
    with filename.open('rb') as file:
        stream=mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ)
        size=struct.unpack_from('<I',stream,12)[0];doc=json.loads(stream[20:20+size])
        def arr(i):
            ac=doc['accessors'][i];view=doc['bufferViews'][ac['bufferView']]
            return np.ndarray((ac['count'],3) if ac['type']=='VEC3' else (ac['count']//3,3),{5123:'<u2',5125:'<u4',5126:'<f4'}[ac['componentType']],stream,28+size+view.get('byteOffset',0)+ac.get('byteOffset',0))

        assert not doc.get('animations') and not doc.get('skins')
        node=next(o for o in doc['nodes'] if o['name'][:2]==('17' if L else '15'))
        for j,pr in enumerate(doc['meshes'][node['mesh']]['primitives']):
            ids=np.unique(it[ma==j])
            p[ids]=arr(pr['attributes']['POSITION'])
            normal[ids]=arr(pr['attributes']['NORMAL'])
            t[ma==j]=ids[arr(pr['indices'])]
            mats.append(doc['materials'][pr['material']])
        assert np.isfinite(p).all()
    return p[:,[0,2,1]]*[1,-1,1]/.00238,normal[:,[0,2,1]]*[1,-1,1],t,ma,lab,mats

p,n,t,ma,lab,mats=arm(D)
q,n2,t2,ma2,lab2,mats2=arm(dst)
assert mats==mats2
diff=np.any(p!=q,axis=1)
assert int(diff.sum())==report[side]['vertices_moved']
shared=(lab==0)&(p[t,2].min(1)>601) if L else lab==0
assert not diff[t[shared]].any()
assert np.array_equal(t[shared],t2[shared])
checks={'changed':int(diff.sum()),'protected_palm_vertices_changed':0,'protected_palm_triangles_changed':0,'source_glb':report['input']['glb'],'target_glb':report['glb']}

from PIL import ImageDraw
if L:
    canvas=Image.new('RGB',(1140,414),'#16212d')
    draw=ImageDraw.Draw(canvas)
    for j,angle in enumerate((0,36)):
        a=np.radians(angle);axis=np.array([.354,-.117,1]);u=np.array([np.cos(a),np.sin(a),0])
        w=unit(np.cross(axis,u));O=np.array([146.4,80.09,581])
        for col,(P,tri) in enumerate(((p,t),(q,t2))):
            sel=(lab<=0)&(abs(p[tri[:,0],2]-585)<17)&(p[tri[:,0],0]>120)
            T=tri[sel];d=(P-O)@w
            sel=(d[T].min(1)<0)&(d[T].max(1)>=0)
            T=T[sel];r=T.ravel();c=np.roll(T,-1,1).ravel()
            crossed=(d[r]<0)!=(d[c]<0)
            r,c=r[crossed],c[crossed]
            pts=P[r]+(P[c]-P[r])*(d[r]/(d[r]-d[c]))[:,None]-O
            seg=np.stack([pts[:,2],pts@u-pts[:,2]*(axis@u)],1).reshape(-1,2,2)
            sel=(seg[:,0,1]>5)&(seg[:,0,0]>-6)&(seg[:,0,0]<16)
            for line in seg[sel]:
                xy=line*[21,-42]+[j*570+175,745]
                draw.line(tuple(xy.round().astype(int).ravel().tolist()),('#7d91b0','#5ae4d5')[col],width=3 if col else 5)
        draw.text((j*570+250,375),str(angle)+' deg',fill='#d8e5fe')
    canvas.save(dst/'wrist_cut.png')
# Probe exact normal retention on the palm and origins. The nail region is well clear of roots.
palm=np.unique(t[shared]);armtest={'palm_vertex_xyz_changes':int(diff[palm].sum()),'max_normal_delta':float(np.max(abs(n[palm]-n2[palm])))}
for i in range(1,6):
    vertices=np.unique(t[lab==i])
    root=np.intersect1d(vertices,np.unique(t[lab!=i]))
    mask=np.zeros(len(p),bool);mask[root]=True
    for _ in range(8):mask[t[mask[t].any(1)]]=True
    free=np.intersect1d(vertices,np.flatnonzero(mask))
    armtest[str(i)]=dict(root_ring=len(root),proximal_vertices=len(free),changed=int(diff[free].sum()),max_normal_delta=float(np.max(abs(n[free]-n2[free]))))
    assert not diff[free].any()
print(side,armtest)
(dst/('root_'+side+'.json')).write_text(json.dumps(armtest,indent=2),'utf8')
