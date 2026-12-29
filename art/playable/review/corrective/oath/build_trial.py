"""Oath 1.2D. A standalone, reversible two-key study, never touching the source.
Only opens the byte-identical local copy. No external imports, animation, render or export."""
import bpy,os,sys,hashlib,json
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
os.chdir(base)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert os.environ.get('NEXT_FIGHTERS_SERIAL_ACTIVE')=='1'
assert bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute
out=base/'OathD-anglekeys.blend'
report=base/'readout.json'
assert not out.exists() and not report.exists()
source=base/'basis-copy.blend'
data=base/'OathD_Knee.json'
fixtures=base/'fixtures.json'
source_pin=sha(source)
assert source_pin=='6c9ec7cdb4feed408d81cb8a03d2b3d1279bbf88833ba1e7788f42f03f5d2a5f'
keys_raw=data.read_bytes()
keys_pin=hashlib.sha256(keys_raw).hexdigest()
assert keys_pin=='bfa4d0781ebf3c9f3681661772ad34d7dc603bd4c4da54f4708e1786ce9a46b4'
tests_raw=fixtures.read_bytes()
assert hashlib.sha256(tests_raw).hexdigest()=='1e1881a40ae82b0e3799581f9a85b00d823afc4e3268cdec25472a7b6838cbae'
pack=json.loads(keys_raw)
tests=json.loads(tests_raw)
assert source_pin==pack['basis_sha']
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
scene.render.threads_mode='FIXED';scene.render.threads=3
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.denoising_use_gpu=False
def update():bpy.context.view_layer.update()
update()
ob=bpy.data.objects[pack['mesh']]
arm=bpy.data.objects[pack['rig']]
mesh=ob.data
assert len(arm.data.bones)==45 and not mesh.shape_keys and len(pack['rows'])==1501
mods=[mod for mod in ob.modifiers if mod.type=='ARMATURE']
assert len(mods)==1 and mods[0].object==arm and not mods[0].use_deform_preserve_volume
def signature():
    stream=hashlib.sha256()
    for v in mesh.vertices:
        stream.update(repr((tuple(v.co),[(g.group,g.weight) for g in v.groups])).encode('ascii'))
    for p in mesh.polygons:stream.update(repr(tuple(p.vertices)).encode('ascii'))
    for uv in mesh.uv_layers:
        for u in uv.data:stream.update(repr(tuple(u.uv)).encode('ascii'))
    for bone in arm.data.bones:
        stream.update(repr((bone.name,[tuple(x)for x in bone.matrix_local])).encode('utf8'))
    return stream.hexdigest()
unchanged=signature()
tree=KDTree(len(mesh.vertices))
for v in mesh.vertices:tree.insert(v.co,v.index)
tree.balance()
indices=[]
errors=[]
for row in pack['rows']:
    pos=Vector(row[:3])*.001
    hits=tree.find_range(pos,.000002)
    assert len(hits)==1,(tuple(pos),len(hits),tree.find(pos))
    _,index,dist=hits[0];indices.append(index);errors.append(dist*1000.)
assert len(set(indices))==len(indices)
print('BASIS MATCH',len(indices),'maximum mm',max(errors),flush=True)
basis=ob.shape_key_add(name='Basis',from_mix=False)
keys=[ob.shape_key_add(name=name,from_mix=False) for name in pack['labels']]
for i,row in zip(indices,pack['rows']):
    for k,b in enumerate(keys):b.data[i].co=basis.data[i].co+Vector(row[3+3*k:6+3*k])*.001
def driver(key,expr):
    f=key.driver_add('value');d=f.driver;d.type='SCRIPTED'
    for name,first,last in [('a',0,1),('b',1,2),('c',0,2)]:
        var=d.variables.new();var.name=name;var.type='LOC_DIFF'
        for target,k in zip(var.targets,(first,last)):
            target.id=arm;target.bone_target=pack['bones'][k];target.transform_space='WORLD_SPACE'
    d.expression=expr
    assert len(expr)<256 and d.is_simple_expression
    return f
assert pack['threshold_deg']==[74,95,117]
theta='degrees(acos(max(-1,min(1,(c*c-a*a-b*b)/(2*a*b)))))'
gather='smoothstep(74,95,'+theta+')'
press='smoothstep(95,117,'+theta+')'
drivers=[driver(keys[0],gather+'*(1-'+press+')'),driver(keys[1],press)]
mesh.update();ob.update_tag();arm.update_tag();update()
print('DRIVERS',[d.driver.expression for d in drivers],flush=True)
pb=arm.pose.bones
initial={n:pb[n].matrix_basis.copy() for n in tests['shots'][0]['m']}
z_up=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
records=[]
for shot in tests['shots']:
    for name,transform in shot['m'].items():
        b=pb[name]
        b.matrix=z_up@Matrix(transform)@z_up.transposed()@b.bone.matrix_local
        update()
    dg=bpy.context.evaluated_depsgraph_get()
    posed=ob.evaluated_get(dg)
    read_weights=[float(k.value) for k in keys]
    residual=max(abs(a-b) for a,b in zip(read_weights,shot['weights']))
    mm=[(posed.data.vertices[indices[j]].co*1000.-Vector(ref)).length for j,ref in zip(tests['sample'],shot['expected_mm'])]
    row=dict(step=shot['id'],weights=read_weights,max_weight_error=residual,max_point_error_mm=max(mm),points=len(mm))
    print('REPLAY',row,flush=True)
    assert all(f.driver.is_valid and f.driver.is_simple_expression for f in drivers)
    assert residual<.0001 and max(mm)<.08
    records.append(row)
for name,matrix in initial.items():pb[name].matrix_basis=matrix
update()
assert max(abs(k.value)for k in keys)<.0001 and signature()==unchanged
assert len(mesh.shape_keys.key_blocks)==3
ob.active_shape_key_index=1
assert not out.exists() and not report.exists()
saved=bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,copy=True)
if saved!={'FINISHED'}:raise IOError('native save failed')
with report.open('x',encoding='utf8') as fp:
    json.dump(dict(blender=bpy.app.version_string,source=source_pin,keys=keys_pin,script=sha(Path(__file__)),
                   output=None,output_name=out.name,native_saved=True,rig_bones=45,matching_positions=len(indices),max_map_error_mm=max(errors),
                   basis_signature_unchanged=unchanged,checks=records),fp,indent=2)
print('SAVED',out.name,flush=True)

