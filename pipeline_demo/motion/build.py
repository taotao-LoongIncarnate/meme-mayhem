"""Bake an original right straight on the supplied rigid rig, without editing the source."""
from pathlib import Path
import bpy
import hashlib
import json
import math
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parent
SRC = OUT.parent / 'rig' / 'Relay_Rig.blend'
NAME = 'Relay_Straight_R'
assert bpy.app.background
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
validation = json.loads((SRC.parent/'validation.json').read_text(encoding='utf-8'))
model = OUT.parent/'model'/'Relay.blend'
assert validation['status'] == 'PASS'
assert validation['input_sha256'][model.name] == sha(model)
assert validation['input_sha256']['joints.json'] == sha(model.with_name('joints.json'))
assert sha(SRC) == next(v for k,v in validation['outputs'].items() if k.endswith(SRC.name))
bpy.ops.wm.open_mainfile(filepath=str(SRC), use_scripts=False)
bpy.context.preferences.filepaths.save_version = 0
sc = bpy.context.scene
sc.render.fps, sc.render.fps_base = 60, 1
sc.frame_start, sc.frame_end = 1, 61
rig = bpy.data.objects['RelayRig']
rig.show_in_front = False
rig.hide_render = True
pb = rig.pose.bones
bones = rig.data.bones
V = Vector
def rot(axis, degrees):
    return Matrix.Rotation(math.radians(degrees), 3, axis)

def ramp(t, a, b):
    x = min(1, max(0, (t-a)/(b-a)))
    return x*x*(3-2*x)

def pulse(t, a,b,c,d):
    return ramp(t,a,b) - ramp(t,c,d)

def orientation(y, x):
    y = y.normalized()
    z = x.cross(y).normalized()
    return Matrix((y.cross(z),y,z)).transposed()

def solve(start, end, pole, a, b):
    axis = end-start
    length = axis.length
    if not abs(a-b) < length < a+b:
        raise ValueError((start, end, length, a+b))
    axis.normalize()
    d = (length**2 + a*a - b*b)/(2*length)
    return start + d*axis + math.sqrt(a*a-d*d)*(pole-axis*pole.dot(axis)).normalized()

def pose(t):
    # Weight transfer starts at the hips, with a delayed shoulder and elbow.
    load = pulse(t,6,16,16,25)
    drive = pulse(t,15,25,29,46)
    twist = pulse(t,17,26,29,45)
    reach = pulse(t,19,26,29,43)
    recoil = pulse(t,29,34,34,42)
    settle = pulse(t,37,46,46,59)
    breath = math.sin(math.pi*(t-1)/60)**2
    hip = V((-.025*load+.031*drive, .065*load-.079*drive+.017*settle,
             .809-.039*load-.008*drive-.017*settle+.004*breath))
    yaw = -14 - 8*load + 26*drive - 3*settle
    chest = -22 - 13*load + 51*twist - 6*settle
    lean = 5 - 4*load + 9*twist - 2*settle
    rotations = {'Root':Matrix.Identity(3), 'Pelvis':rot('Z',yaw),
                 'Spine':rot('X',lean*.65) @ rot('Z',(yaw+chest)/2),
                 'Chest':rot('X',lean) @ rot('Z',chest),
                 'Neck':rot('X',5+3*twist) @ rot('Z',chest*.32),
                 'Head':rot('X',4+2*load+2*twist) @ rot('Z',-3+2*twist)}
    origins = {'Root':V((0,0,0)),'Pelvis':hip}
    def attached(name):
        bone = bones[name]
        par = bone.parent.name
        return origins[par] + rotations[par] @ (bone.head_local-bone.parent.head_local)
    for name in ['Spine','Chest','Neck','Head']:
        origins[name] = attached(name)
    for side,s in (('.R',-1),('.L',1)):
        a,b,c = [stem+side for stem in ('Thigh','Shin','Foot')]
        start = origins[a] = attached(a)
        ankle = origins[c] = V((s*.231,-s*.235,.13))
        knee = origins[b] = solve(start,ankle,V((s*.51,-1,0)),bones[a].length,bones[b].length)
        for name, vec in ((a,knee-start),(b,ankle-knee)):
            rotations[name] = orientation(vec,V((-1,-s*.45,0))) @ bones[name].matrix_local.to_3x3().transposed()
        rotations[c] = rot('Z',-24 if s<0 else 8)
        a,b,c = [stem+side for stem in ('UpperArm','Forearm','Hand')]
        shoulder = origins[a] = attached(a)
        if s < 0:
            # Keep a small elbow bend even at contact. Delayed wrist rolls into the line of force.
            target = shoulder + V((.129,-.578,.012))
            guard = V((-.263-.042*load, -.312+.122*load+.032*settle-.039*twist,
                       1.256-.112*load-.032*settle+.016*breath+.026*twist))
            wrist = guard.lerp(target,reach)
            wrist.z += .027*recoil
            pole = V((-.43-.52*reach,0,-1))
        else:
            wrist = V((.195-.004*twist, -.489+.125*twist-.018*load, 1.338-.047*load+.016*twist-.023*settle))
            pole = V((.41,0,-1))
        origins[c] = wrist
        elbow = origins[b] = solve(shoulder,wrist,pole,bones[a].length,bones[b].length)
        upper, lower = elbow-shoulder, wrist-elbow
        hinge = upper.cross(lower).normalized()
        hand = lower.normalized().lerp(V((-.12*s,-1,.04)).normalized(),.19+.69*reach if s<0 else .2)
        for name,vec in ((a,upper),(b,lower),(c,hand)):
            aim = orientation(vec,hinge)
            if name == c and s < 0:
                aim = aim @ rot('Y',-31*reach)
            rotations[name] = aim @ bones[name].matrix_local.to_3x3().transposed()
    # Convert the desired rigid transforms to local FK rotations, never scale a link.
    for p in pb:
        n = p.name
        if n == 'Root':
            continue
        rest = bones[n].matrix_local.to_3x3()
        basis = rest.transposed() @ rotations[p.parent.name].transposed() @ rotations[n] @ rest
        q = basis.to_quaternion()
        p.rotation_mode = 'QUATERNION'
        if q.dot(p.rotation_quaternion) < 0:
            q.negate()
        p.rotation_quaternion = q
        p.keyframe_insert(data_path='rotation_quaternion',frame=t,group=n)
        if n == 'Pelvis':
            p.location = rest.transposed() @ (hip-bones[n].head_local)
            p.keyframe_insert(data_path='location',frame=t,group=n)
    bpy.context.view_layer.update()
    for p in pb:
        assert (p.head-origins[p.name]).length < 1e-5, (t,p.name,p.head,origins[p.name])

for frame in range(1,62):
    pose(frame)
action = rig.animation_data.action
action.name = NAME
for curve in action.fcurves:
    for key in curve.keyframe_points:
        key.interpolation = 'LINEAR'
for frame, name in [(1,'GUARD'),(7,'LOAD'),(16,'DRIVE'),(20,'EXTEND'),(26,'CONTACT'),(30,'RETURN'),(46,'SETTLE'),(61,'LOOP')]:
    sc.timeline_markers.new(name, frame=frame)

def godot(v):
    return [round(x,7) for x in (v.x,v.z,-v.y)]

samples = []
for f in range(1,62):
    sc.frame_set(f)
    sample = {n:godot(rig.matrix_world @ pb[n].head) for n in ('Hand.R','Foot.L','Foot.R','Pelvis','UpperArm.R','Forearm.R')}
    sample['tip'] = godot(rig.matrix_world @ pb['Hand.R'].tail)
    samples.append(sample)
sc.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
for obj in sc.objects:
    if obj.type in {'MESH','ARMATURE'}:
        obj.select_set(True)
bpy.context.view_layer.objects.active = rig
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.overlay.show_overlays = False
        area.spaces.active.shading.color_type = 'MATERIAL'
        view = area.spaces.active.region_3d
        view.view_location = (0,-.18,.86)
        view.view_distance = 2.85
        view.view_rotation = V((5,2.6,-1.05)).to_track_quat('-Z','Y')
        view.view_perspective = 'ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(NAME+'.blend')))
glb = OUT/(NAME+'.glb')
# Give exported mesh nodes their own namespace so Godot keeps the original bone names.
for obj in sc.objects:
    if obj.type == 'MESH':
        obj.name = 'Shell_' + obj.name
assert 'FINISHED' in bpy.ops.export_scene.gltf(filepath=str(glb), export_format='GLB',
    use_selection=True, export_skins=True, export_yup=True, export_def_bones=False,
    export_texcoords=False, export_apply=False, export_animations=True, export_animation_mode='ACTIONS',
    export_frame_range=True, export_anim_slide_to_zero=True, export_force_sampling=True,
    export_optimize_animation_size=False)
(OUT/'blender_samples.json').write_text(json.dumps(dict(model_sha256=sha(model),source_sha256=sha(SRC),glb_sha256=sha(glb),
    fps=60,clip=NAME,frames=samples),indent=2),encoding='utf-8')
print('Ready:',samples[0],samples[25])
