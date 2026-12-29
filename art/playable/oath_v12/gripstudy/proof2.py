"""Small isolated grip comparison. Does not write a game asset."""
from angles import *
from curve import revise
Q=revise(X)
probe=apply(Q-X)
report0=dict(glb=sha(D),form=sha(here/'form.py'),curve=sha(here/'curve.py'),projection=sha(here/'angles.py'),traces=sha(trace),camera_rotation=axiscover.tolist(),hero=sha(reference/'rebuild/hero.py'),pose=sha(reference/'rebuild/pose.py'),cover=sha(R.parent.parent/'art/playable/rooftop_v12/Rooftop-v12D-1600.jpg'),samples={},profile={})
for v in [None,0.,.5,1.]:
    a=meshcheck(Q,v,True)
    print(v,a['crossing'],{i:j[0] for i,j in a['gaps'].items()},flush=True)
    report0['samples'][str(v)]=a
for name,q in [('baseline',original),('test',probe)]:
    project0=cover(q,normals(q))[0][J]
    shift=project0[-16:,:2].mean(0)-project0[1984+8*16:1984+9*16,:2].mean(0)
    heights=[float(q[J[320+416*i:736+416*i],2].max())for i in range(4)]
    info={'max_knuckle_extent_mm':heights,'thumb_cut_to_tip_px':shift.tolist(),'PIP_xy_px':[]}
    for d in range(4):
        start=320+416*d+16*12
        info['PIP_xy_px'].append(project0[start:start+16,:2].mean(0).tolist())
    report0['profile'][name]=info
    print(name,info,flush=True)
report0['framing']=sheet(probe,'comparison',238,('cover','wrap','web','back','knuckles',65,282,594,894,1099))
Path('comparison.json').write_text(json.dumps(report0,indent=2),'utf8')
