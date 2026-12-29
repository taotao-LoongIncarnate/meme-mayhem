"""Locked, one-shot left thenar weight adjustment on Echo 5f8bc2be. Never overwrite a source or probe file."""
from pathlib import Path
import bpy
D=Path(__file__).resolve().parent
dst=D/'bearing'
assert not dst.exists() and bpy.app.background
base=(D/'pad_probe.py').read_text(encoding='utf8')
exec(base[:base.index('def delta(')])
assert hashlib.sha256((D/'echo.blend').read_bytes()).hexdigest()=='ea1f9d6ff3a17861bb638abaa30f7e1b20357b5afd622b55f5eefe1f671bb4a4'
# The 49 original control points, retained at 0.1 mm for ID lookup only.
samples=np.array([r['xyz'] for r in json.loads((D/'heel_math.json').read_text())['seal']['samples']])
assert samples.shape==(49,3)
match=(abs(rest[:,None]-samples[None])<=.051).all(axis=2)
assert np.max(match.sum(axis=0))==np.max(match.sum(axis=1))==1
x,y,z=rest.T
eligible=match.any(axis=1)&(y>=23)&((q[ids]==hand)|(q[ids]==prop)|(w[ids]==0)).all(axis=1)
falloff=smooth((x+44)/9)*smooth((-x-5)/15)*smooth((z-7)/8)*smooth((72-y)/24)
transfer=.35*eligible*falloff*((q[ids]==hand)*w[ids]).sum(axis=1)
mask=transfer>1e-6
assert 0<int(mask.sum())<=49 and np.all(rest[mask,1]>=23) and np.all(rest[mask,1]<72)
q2=q[ids].copy();w2=w[ids].copy()
for i in np.flatnonzero(mask):
 hw=w2[i,q2[i]==hand].sum()-transfer[i]
 assert 0<hw<1
 if hw>=.5:q2[i]=[hand,prop,0,0];w2[i]=[hw,1-hw,0,0]
 else:q2[i]=[prop,hand,0,0];w2[i]=[1-hw,hw,0,0]
assert np.allclose(w2.sum(axis=1),1,atol=1e-6)
assert np.array_equal(q2[~mask],q[ids[~mask]]) and np.array_equal(w2[~mask],w[ids[~mask]])
# Generate the game binary by patching the exact two skin accessors on changed
# vertices only. The glTF JSON and all other BIN bytes must remain identical.
original=ctx['raw'];raw=bytearray(original);edits=0
for channel,values in [('JOINTS_0',q2),('WEIGHTS_0',w2)]:
 attr=skin['attributes'][channel]
 offset=read(attr).__array_interface__['data'][0]-np.frombuffer(original,dtype='u1').ctypes.data
 stride=values.strides[0]
 assert 0<offset<len(raw) and stride==4*values.dtype.itemsize
 for i in np.flatnonzero(mask):
  start=offset+ids[i]*stride
  assert raw[start:start+stride]==read(attr)[ids[i]].tobytes()
  raw[start:start+stride]=values[i].tobytes()
  edits+=stride
ctx['raw']=bytes(raw)
assert np.array_equal(read(skin['attributes']['JOINTS_0'])[ids],q2)
assert np.array_equal(read(skin['attributes']['WEIGHTS_0'])[ids],w2)
assert len(raw)==len(original) and edits<=49*24
# Run precisely the previous 120 left hand checks on the narrowed patch.
exec(base[base.index("out={'sha'"):base.index("(D/'pad_probe.json')")])
assert len(out['frames'])==120
assert all(not sum(r['device'].values()) for r in out['frames'].values())
assert all(r['self_pairs']<=r['previous'] for r in out['frames'].values())
print('PATCH APPROVED',int(mask.sum()),flush=True)
# Mirror exactly the same weights in the editable scene. Only two assignment
# channels may be affected. Vertex positions are matched in Blender coordinates.
bpy.ops.wm.open_mainfile(filepath=str(D/'echo.blend'),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
obj=bpy.data.objects['Echo']
assert len(obj.find_armature().data.bones)==45 and len(obj.data.materials)==7
verts=np.array([tuple(v.co) for v in obj.data.vertices])
def gltf(v):return v[:,[0,2,1]]*[1,1,-1]
locations=gltf(verts)
aGroup=obj.vertex_groups['hand.L'];bGroup=obj.vertex_groups['prop_socket.L']
changes=[]
for i in np.flatnonzero(mask):
 pos=p[i]
 sel=np.flatnonzero((abs(locations-pos)<2e-7).all(axis=1))
 assert len(sel)==1
 k=int(sel[0])
 oldgroups={obj.vertex_groups[g.group].name:g.weight for g in obj.data.vertices[k].groups if g.weight>0}
 assert set(oldgroups)<={'hand.L','prop_socket.L'}
 assert abs(oldgroups['hand.L']-w[ids[i],q[ids[i]]==hand].sum())<1e-5
 new_hand=float(w2[i,q2[i]==hand].sum())
 new_prop=float(w2[i,q2[i]==prop].sum())
 aGroup.add([k],new_hand,'REPLACE');bGroup.add([k],new_prop,'REPLACE')
 changes.append(dict(blend=k,glb=int(ids[i]),rest_mm=rest[i].round(4).tolist(),old_hand=oldgroups['hand.L'],hand=new_hand,socket=new_prop))
assert len({s['blend'] for s in changes})==len(changes)
assert np.array_equal(verts,np.array([tuple(v.co) for v in obj.data.vertices]))
dst.mkdir()
bpy.ops.wm.save_as_mainfile(filepath=str(dst/'echo.blend'),compress=True,copy=True)
(dst/'echo.glb').write_bytes(raw)
out['changed_vertices']=changes
out['changed_bytes']=int((np.frombuffer(original,'u1')!=np.frombuffer(raw,'u1')).sum())
out['files']={k:hashlib.sha256((dst/k).read_bytes()).hexdigest() for k in ['echo.glb','echo.blend']}
print('SIGNED',out['files'],flush=True)
(dst/'weights.json').write_text(json.dumps(out,indent=2))

