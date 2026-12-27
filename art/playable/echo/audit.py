"""Static GLB audit. Does not instantiate a renderer."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import json,struct,numpy as np,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
raw=(D/'echo.glb').read_bytes()
magic,v,length,n,t=struct.unpack_from('<4s4I',raw)
assert magic==b'glTF' and v==2 and len(raw)==length
d=json.loads(raw[20:20+n])
def read(i):
 a=d['accessors'][i]
 b=d['bufferViews'][a['bufferView']]
 count={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
 assert 'byteStride' not in b
 dtype={5126:'<f4',5121:'B',5123:'<u2',5125:'<u4'}[a['componentType']]
 pos=28+n+b.get('byteOffset',0)+a.get('byteOffset',0)
 return np.frombuffer(raw,dtype,count*a['count'],pos).reshape(-1,count)
joints=[d['nodes'][j]['name'] for j in d['skins'][0]['joints']]
assert len(joints)==len(set(joints))==45
assert {'palm_socket.R','prop_socket.L','jaw','hair.L','brow.R','eye.L','lid.L','thumb.R','fingers.L'}<=set(joints)
assert len(d['meshes'])==len(d['skins'])==1
prims=d['meshes'][0]['primitives']
result={'sha256':hashlib.sha256(raw).hexdigest(),'file_bytes':len(raw),'joints':len(joints),'primitives':len(prims),'triangles':0,'vertices':0,'images':len(d.get('images',[])),'materials':{},'max_influences':0,'max_weight_sum_error':0}
points=[];ws=[];ids=[]
for p in prims:
 a=p['attributes']
 assert {'NORMAL','POSITION','COLOR_0','JOINTS_0','WEIGHTS_0'}<=set(a.keys()) and 'WEIGHTS_1' not in a
 pos,weights,bones=[read(a[s]) for s in ['POSITION','WEIGHTS_0','JOINTS_0']]
 colors=read(a['COLOR_0'])
 assert colors.min()<.75 and np.isfinite(colors).all()
 assert np.isfinite(pos).all() and np.isfinite(weights).all() and weights.min()>=0 and bones.max()<45
 points.append(pos);ws.append(weights);ids.append(bones)
 tri=read(p['indices']).size//3
 mat=d['materials'][p['material']]
 result['materials'][mat['name']]={'triangles':tri,'texture':'baseColorTexture' in mat['pbrMetallicRoughness'],'alpha':mat.get('alphaMode','OPAQUE')}
 result['triangles']+=tri
 result['vertices']+=len(pos)
 result['max_influences']=max(result['max_influences'],int((weights>0).sum(axis=1).max()))
 result['max_weight_sum_error']=max(result['max_weight_sum_error'],float(abs(weights.sum(axis=1)-1).max()))
assert result['max_weight_sum_error']<1e-5
pos,w,idx=map(np.concatenate,(points,ws,ids))
def bounds(v):return {'min':v.min(axis=0).round(5).tolist(),'max':v.max(axis=0).round(5).tolist()}
result['rest_gltf_m']=bounds(pos.astype(float))
assert abs(pos[:,1].min())<.0001
assert result['materials']['echo.Canvas']['texture']
assert result['materials']['echo.Citrine']['alpha']=='BLEND'
print(json.dumps(result,indent=2))
for source in ['motion.json','live_motion.json','contact.json']:
 if not (D/source).exists(): continue
 poses=json.loads((D/source).read_text())
 if source=='contact.json':poses={k:v['skin'] for k,v in poses.items()}
 result[source]={}
 hp=np.column_stack((pos,np.ones(len(pos))))
 for key,pose in poses.items():
  matrices=np.array([pose[j] for j in joints])
  posed=np.zeros_like(pos,dtype=float)
  for k in range(4):
   posed+=np.einsum('ij,ijk->ik',hp,matrices[idx[:,k]])*w[:,k,None]
  assert np.isfinite(posed).all()
  result[source][key]=bounds(posed)
  print(key,bounds(posed))
(D/'audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')


