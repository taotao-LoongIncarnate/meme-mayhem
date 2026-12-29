"""Map 1.2 palm and fingers back to their actual exported GLB triangles.
Attribute-split vertices are welded at coincident rest positions for topology only.
"""
import hashlib
from contact_gap import gaps
from mitt_form import thumb_constraint
from check_mitt import np,sys,Path,rig,sculpt,pose,M,W,topology,defaultdict,report,dot
ver=sys.argv[1]
path=Path('../../../oath_v11/oath.glb' if ver=='v11' else 'oath.glb')
exec(Path('verify.py').read_text('utf8').split('err=0')[0].replace('Path("oath.glb")','path'),globals())
ids=[names.index(n) for n in ('hand.R','fingers.R','thumb.R')]
streams=[];faces=[];region=[];verts=[];bone=[];norm=[];paints=[]
for pr in data['meshes'][0]['primitives']:
    attrs={k:field(v) for k,v in pr['attributes'].items()}
    tri=field(pr['indices']).reshape(-1,3)
    weights=np.array([(attrs['WEIGHTS_0']*(attrs['JOINTS_0']==i)).sum(1) for i in ids]).T
    t=tri[(weights.sum(1)[tri]>.99999).all(1)]
    if not len(t):continue
    vi,idx=np.unique(t,return_inverse=True)
    faces.extend(idx.reshape(-1,3)+len(verts))
    region+=[data['materials'][pr['material']]['name']]*len(t)
    verts.extend(attrs['POSITION'][vi])
    paints.extend(attrs['COLOR_0'][vi,:3])
    norm.extend(attrs['NORMAL'][vi]);bone.extend(weights[vi])
def b3(x):return np.array(x)[:,[0,2,1]]*[1,-1,1]
v=np.array(verts)
xyz,indices,split=np.unique(v,axis=0,return_index=True,return_inverse=True)
t=split.ravel()[np.array(faces)]
x=(b3(xyz)-W)@M*1000
n=b3(np.array(norm)[indices])@M
weights=np.array(bone)[indices]
w=weights[:,1]-weights[:,2];r=np.array(region)
# Buckle, studs and wrist strap excluded by connected component, retained
# on screen in the corresponding render.
edges=defaultdict(list)
for i,(a,b,c) in enumerate(t):
    for pt in (a,b,c):edges[pt].append(i)
todo=set(range(len(t)));parts=[]
while todo:
    q=[todo.pop()];seen=set();found=[]
    while q:
        i=q.pop();found.append(i)
        for a in t[i]:
            if a not in seen:
                seen.add(a)
                for j in edges[a]:
                    if j in todo:todo.remove(j);q.append(j)
    parts.append(np.array(found))
parts.sort(key=len,reverse=True)
def selected(v):
    ix,tt=np.unique(t[v],return_inverse=True)
    return ix,tt.reshape(-1,3)
info=dict(glb=hashlib.sha256(path.read_bytes()).hexdigest(),components=[len(k) for k in parts])
print('components',info['components'])
if ver=='v11':
    def is_skin(c):return (r[c]=='00 Warm').all()
    groups=[a for a in parts if is_skin(a) and len(a)>200]
    groups.sort(key=lambda a:-x[t[a],0].mean())
    zones=np.array(['']*len(t),dtype='U30')
    for a in groups:
        center=x[t[a]].mean((0,1)).round(1)
        zones[a]='thumb' if weights[t[a],2].mean()>.5 else 'x'+str(round(center[0]))
        print(len(a),center,zones[a[0]])
    ixs=np.concatenate(groups)
    group=zones[ixs]
else:
    design,quads,_,dw,zones,_,tags=sculpt()
    cell=defaultdict(list)
    for j,pt in enumerate(design):cell[tuple(np.floor(pt).astype(int))].append(j)
    ix,mesh=selected(parts[0])
    assert len(design)==len(ix)
    mapping=[];err=[]
    for pt in x[ix]:
        nearby=cell[tuple(np.floor(pt).astype(int))]
        if not nearby:nearby=range(len(design))
        j=min(nearby,key=lambda y:np.linalg.norm(pt-design[y]))
        mapping.append(j);err.append(float(np.linalg.norm(pt-design[j])))
    mapping=np.array(mapping)
    assert len(set(mapping))==len(design) and max(err)<.001
    follower=np.array([thumb_constraint(a) for a in dw[mapping]])
    expected=np.column_stack([1-abs(dw[mapping]),np.maximum(dw[mapping],0)+follower,np.maximum(-dw[mapping],0)-follower])
    assert np.max(abs(expected-weights[ix]))<.00001
    info.update(vertex_error_mm=max(err),weight_error=float(np.max(abs(expected-weights[ix]))),topology=topology(x[ix],mesh))
    print(info['topology'])
    ixs=parts[0]
    labels=np.asarray(tags)[mapping][mesh]
    group=np.array([next((i for i in f if i not in ['palm','bridge']),'palm') for f in labels])
    info['digits']={}
    for title in ['index','middle','ring','little','thumb']:
        digit=np.array(tags)==title
        info['digits'][title]=dict(internal_vertices=int(digit.sum()),tris=int((group==title).sum()))
ix,mesh=selected(ixs)
reportset={}
for u in ([None,0.,.5,1.] if ver=='v11' else [None,*np.linspace(0,1,11)]):
    posed=pose(x[ix],weights[ix],u)
    contacts=report(posed,mesh,group)
    A,Q,C=posed[mesh].transpose(1,0,2)
    raw_normal=np.cross(Q-A,C-A)
    lengths=np.linalg.norm(raw_normal,axis=1)
    n1=pose(x[ix]+n[ix],weights[ix],u)-posed
    vn=n1[mesh].mean(1)
    angle=dot(raw_normal,vn)/(lengths*np.linalg.norm(vn,axis=1))
    info_row=dict(crossing_pairs=contacts,opposed=int((angle<-.15).sum()),min_area_mm2=float(lengths.min()/2),normal_dot_min=float(angle.min()))
    if ver!='v11' and u in (None,0.,.5,1.):
        info_row['gaps_mm']=gaps(posed,mesh,group,r[ixs]=='00 Warm')
    print(u,contacts,info_row['opposed'])
    reportset['rest' if u is None else f'{u:.1f}']=info_row
info['sweep']=reportset
Path('review',ver,'hand.json').write_text(json.dumps(info,indent=2))
