"""Relay-specific checks for the actual serialized Godot animation."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

out = Path(__file__).resolve().parent
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
reference = read(out/'blender_samples.json')
validation = read(out.parent/'rig'/'validation.json')
clip = reference['clip']
glb = out/(clip+'.glb')
assert validation['status']=='PASS'
assert sha(out.parent/'model'/'Relay.blend') == reference['model_sha256'] == validation['input_sha256']['Relay.blend']
assert sha(out.parent/'rig'/'Relay_Rig.blend') == reference['source_sha256'] == next(
    v for k,v in validation['outputs'].items() if k.endswith('Relay_Rig.blend'))
assert sha(glb)==reference['glb_sha256']
names = ['Hand.R','Foot.L','Foot.R','Pelvis','UpperArm.R','Forearm.R','Root']
samples = out/'godot_samples.json'
if '--cached' not in sys.argv:
    result = subprocess.run([sys.executable,'-X','utf8',str(out.parent/'engine'/'check_glb.py'),str(glb),
        '--require-rig','--require-animation',clip,'--sample-bones',*names],
        stdout=subprocess.PIPE, encoding='utf-8')
    if result.returncode:
        sys.exit(result.stdout or 'Import failed')
    samples.write_text(result.stdout, encoding='utf-8')
g = read(samples)
assert g['ok'] and g['sha256']==sha(glb)
assert set(g['skeletons'][0]['bones']) == set(validation['parents'])
assert g['bound_meshes']==g['meshes']==len(validation['parents'])-1
assert len(g['animations']) == 1 and g['animations'][0]['name']==clip
assert abs(g['animations'][0]['seconds']-1)<1e-6
pose = g['poses_60hz']
assert len(pose) == len(reference['frames']) == 61
def angle(a,b):
    dot = sum(x*y for x,y in zip(a,b))/(math.hypot(*a)*math.hypot(*b))
    return 2*math.degrees(math.acos(min(1,abs(dot))))
def elbow(p):
    a,b,c = (p[k][:3] for k in ('UpperArm.R','Forearm.R','Hand.R'))
    ab,bc,ac = math.dist(a,b),math.dist(b,c),math.dist(a,c)
    return math.degrees(math.acos((ab*ab+bc*bc-ac*ac)/(2*ab*bc)))
errors = {n:max(math.dist(p[n][:3],r[n]) for p,r in zip(pose,reference['frames'])) for n in names[:-1]}
feet = {n:max(math.dist(p[n][:3],pose[0][n][:3]) for p in pose) for n in names[1:3]}
turn = {n:max(angle(p[n][3:],pose[0][n][3:]) for p in pose) for n in names[1:3]}
hand = [p['Hand.R'][:3] for p in pose]
forward = [p[2] for p in hand]
contact = [i+1 for i,z in enumerate(forward) if max(forward)-z < .001]
report = dict(engine=g['version'], animation=g['animations'][0], sample_count=len(pose),
    model_sha256=reference['model_sha256'],rig_sha256=reference['source_sha256'],
    glb_sha256=g['sha256'],blend_sha256=sha(out/(clip+'.blend')),
    bones=g['skeletons'][0]['count'],bound_meshes=g['bound_meshes'],
    hand_z_m={str(i):forward[i-1] for i in (1,16,25,26,29,30,46,61)},
    hand_z_advance_m=max(forward)-forward[0],hand_return_error_m=math.dist(hand[0],hand[-1]),
    near_peak_frames=contact,near_peak_tolerance_m=.001,
    elbow_degrees_at_contact=elbow(pose[25]),max_foot_drift_m=feet,max_foot_turn_deg=turn,
    max_blender_godot_error_m=errors)
print(json.dumps(report,indent=2))
assert max(errors.values())<.0001 and max(feet.values())<.0001 and max(turn.values())<.01
assert report['hand_z_advance_m']>.50 and report['hand_return_error_m']<.0001
assert contact==[26,27,28,29]
report['status']='PASS'
(out/'validation.json').write_text(json.dumps(report,indent=2), encoding='utf-8')
