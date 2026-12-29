"""Inspect actual GLB skin and game vertex streams, with no Blender dependency."""
from pathlib import Path
import os, json, struct, sys, numpy as np
root=Path(__file__).resolve().parent
os.chdir(root)
sys.dont_write_bytecode=True
sys.path.insert(0,os.environ.get("FIGHTER_RIG",str(Path(__file__).resolve().parent / "inputs")))
import fighter_rig as rig
raw=Path("oath.glb").read_bytes()
magic,version,length,jsize,kind=struct.unpack_from("<4sIIII",raw)
assert magic==b'glTF' and version==2 and len(raw)==length
data=json.loads(raw[20:20+jsize])
def field(index):
    a=data['accessors'][index];v=data['bufferViews'][a['bufferView']]
    dtype=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
    cols={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    start=28+jsize+v.get('byteOffset',0)+a.get('byteOffset',0)
    values=np.ndarray((a['count'],cols),dtype=dtype,buffer=raw,offset=start,strides=(v.get('byteStride',cols*dtype.itemsize),dtype.itemsize))
    if a.get('normalized',False):values=values/np.iinfo(dtype).max
    return values
bones=rig.bones('oath')
assert len(data['skins'])==len(data['meshes'])==1
skin=data['skins'][0]
names=[data['nodes'][i]['name'] for i in skin['joints']]
assert len(bones)==len(names) and set(bones)==set(names)
def gl(v):return np.array([v[0],v[2],-v[1]])
rest=np.linalg.inv(field(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1))
err=0
for i,name in enumerate(names):
    a,b,parent=bones[name]
    if parent:assert skin['joints'][i] in data['nodes'][skin['joints'][names.index(parent)]]['children']
    basis=np.stack([gl(x) for x in rig.axes(a,b)],1)
    err=max(err,np.max(np.abs(rest[i,:3,3]-gl(a))),np.max(np.abs(rest[i,:3,:3]-basis)))
print('rest max',err)
assert err<1e-5
tri=verts=degenerate=0;parts=[];used=set();max_sum=0;max_inf=0;bounds=[];spring=[]
for p in data['meshes'][0]['primitives']:
    attrs={k:field(v) for k,v in p['attributes'].items()}
    assert {'POSITION','COLOR_0','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0'}<=set(attrs)
    assert 'WEIGHTS_1' not in attrs
    pos=attrs['POSITION'];w=attrs['WEIGHTS_0'];j=attrs['JOINTS_0'];idx=field(p['indices']).reshape(-1,3)
    assert all(np.isfinite(a).all() for a in attrs.values()) and np.min(w)>=0 and j.max()<len(names)
    max_sum=max(max_sum,np.max(np.abs(w.sum(1)-1)));max_inf=max(max_inf,int((w>0).sum(1).max()))
    assert max_sum<1e-4 and np.ptp(attrs['COLOR_0'][:,:3])>.05
    used.update(names[i] for i in np.unique(j[w>0]))
    f=pos[idx]
    degenerate+=int((np.linalg.norm(np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]),axis=1)<1e-12).sum())
    mat=data['materials'][p['material']]
    pbr=mat['pbrMetallicRoughness']
    tex='baseColorTexture' in pbr
    if 'Enamel' not in mat['name']:assert tex
    parts.append(dict(name=mat['name'],triangles=len(idx),vertices=len(pos),texture=tex,rough=pbr.get('roughnessFactor',1),metal=pbr.get('metallicFactor',1)))
    tri+=len(idx);verts+=len(pos);bounds.append(pos)
    glove=(w*(j==names.index('glove.L'))).sum(1)
    hand=(w*(j==names.index('hand.L'))).sum(1)
    valid=(glove>0)&(hand>0)
    if valid.any():spring.extend(glove[valid].tolist())
bounds=np.concatenate(bounds)
assert min(spring)<.1 and max(spring)>.87 and len(spring)>100
assert abs(bounds[:,1].min())<1e-5
for n in ('head','brow.L','eye.R','jaw','thumb.R','fingers.R','glove.L','pack_socket','belt_socket'): assert n in used
result=dict(bytes=length,triangles=tri,vertices=verts,meshes=1,materials=parts,bones=len(names),weighted_bones=sorted(used),rest_max_error=float(err),weight_sum_max_error=float(max_sum),max_influences=max_inf,degenerate=degenerate,spring_blended=len(spring),spring_range=[min(spring),max(spring)],bounds=[bounds.min(0).tolist(),bounds.max(0).tolist()])
print(json.dumps(result,indent=2))
Path('inspection.json').write_text(json.dumps(result,indent=2),encoding='utf8')

# Linear skin test along the glove bone's local Y, using the actual GLB attributes.
axis=rest[names.index("glove.L"),:3,1]
origin=rest[names.index("hand.L"),:3,3]
socket=rest[names.index("fist_socket.L"),:3,3]
rigid=[];blended=[];fixed=[]
for prim in data['meshes'][0]['primitives']:
    attrs={k:field(v) for k,v in prim['attributes'].items()}
    pos=attrs['POSITION'];w=attrs['WEIGHTS_0'];j=attrs['JOINTS_0']
    wg=(w*(j==names.index('glove.L'))).sum(1)
    wh=(w*(j==names.index('hand.L'))).sum(1)
    wf=(w*(j==names.index('forearm.L'))).sum(1)
    rigid.extend(pos[wg>.999999])
    valid=(wg>0)&(wh>0)
    blended.extend(np.column_stack((pos[valid],wg[valid])))
    fixed.extend(pos[wf>.999999])
rigid=np.array(rigid);blended=np.array(blended);fixed=np.array(fixed)
cap_offset=float(np.max((rigid-socket)@axis))
assert abs(cap_offset)<.012 and len(fixed)>500 and degenerate==0
trials=[]
for d in [0.,-.06,-.039,.04,.12,.18,.24,.60875839,.8,1.,0.]:
    delta=d*axis
    spring_pos=blended[:,:3]+blended[:,3,None]*delta
    travelled=(spring_pos-blended[:,:3])@axis
    assert abs(float(np.max((rigid+delta-(socket+delta))@axis))-cap_offset)<.00001
    assert np.max(np.abs(travelled-d*blended[:,3]))<1e-6
    trials.append(dict(extension=d,min_shift=float(travelled.min()),max_shift=float(travelled.max()),tip=(socket+delta).tolist()))
result.update(fist_cap_offset_m=cap_offset,glove_rigid_vertices=len(rigid),forearm_rigid_vertices=len(fixed),trials=trials)
Path('inspection.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print('PASS',cap_offset,'m cap offset,',len(trials),'poses including reset')

