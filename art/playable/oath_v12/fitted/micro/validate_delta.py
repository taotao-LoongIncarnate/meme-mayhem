"""Binding, attribute streams, actual triangle adjacency and 28-pose clearance."""
from pathlib import Path
exec(Path('find_stud.py').read_text('utf8'))
from collections import Counter
prior=screen.Asset(Path('../oath.glb'))
assert prior.bones==m.bones and prior.materials==m.materials and len(m.bones)==45
for key in ('skins','materials','textures','images'):
    assert prior.g[key]==m.g[key],key
def packed(o):
    images=[]
    for tex in o.g['images']:
        v=o.g['bufferViews'][tex['bufferView']]
        i=o.off+v.get('byteOffset',0)
        images.append(hashlib.sha256(o.raw[i:i+v['byteLength']]).hexdigest())
    return images
assert packed(prior)==packed(m)
assert all(np.array_equal(getattr(prior,key),getattr(m,key))for key in ['j','w','t','mat','c'])
assert all(np.array_equal(m.array(g['TEXCOORD_0']),prior.array(h['TEXCOORD_0']))for g,h in zip(m.attrs,prior.attrs))
P0=C@W*1000
local=(prior.x*1000-P0)@axes
select=ids(6,15989,16735)
ctr=local[prior.t[select]]
err=np.abs(np.abs(ctr-[0,-85,-28])-[43.50,7,19.50])
buckle=select[(err.min(2)<.01).all(1)]
assert len(buckle)==44
gear=np.r_[stud,other,buckle]
verts=np.unique(m.t[gear])
positions=np.unique(m.x[verts],axis=0)
assert len(positions)==120
assert np.array_equal(verts,np.where(np.linalg.norm(prior.x-m.x,axis=1)>1.e-7)[0])
unmoved=np.ones(len(m.x),bool);unmoved[verts]=False
assert np.array_equal(prior.n[unmoved],m.n[unmoved])
rot=turn(2,np.deg2rad(-120))
expected=P0+local[verts]@rot.T@axes.T
residual=np.linalg.norm(expected-m.x[verts]*1000,axis=1)
assert residual.max()<.001
buckle_t=m.x[m.t[buckle]]*1000
cuff=np.setdiff1d(strap,buckle)
contact={'stud_box':[counts(m.x[m.t[v]]*1000,buckle_t) for v in (stud,other)],'box_cuff':counts(m.x[m.t[cuff]]*1000,buckle_t)}
assert all(contact['stud_box']) and contact['box_cuff']>0
center=np.stack([m.x[np.unique(m.t[part])].mean(0)*1000 for part in (stud,other)])
cases={}
for key,X in cuts.items():
    hits=[counts(X,m.x[m.t[part]]*1000)for part in (stud,other,buckle)]
    gaps=nearest(X,center)
    cases[key]=dict(intersections=hits,center_to_skin_mm=gaps.tolist())
report=dict(old=screen.sha(Path('../oath.glb')),new=screen.sha(Path('oath.glb')),images=packed(m),vertices=len(m.x),changed_attributes=len(verts),moved_positions=len(positions),residual_mm=float(residual.max()),contact=contact,poses=cases,failures=[key for key,q in cases.items()if any(q['intersections']) or min(q['center_to_skin_mm'])<6])
print('mesh delta',report['changed_attributes'],report['moved_positions'],report['residual_mm'],'connect',contact,'errors',report['failures'])
print('min clearance to radius',np.min([a['center_to_skin_mm'] for a in cases.values()])-6)
Path('review/changes.json').write_text(json.dumps(report,indent=2),'utf8')
assert len(cases)==28 and not report['failures']
