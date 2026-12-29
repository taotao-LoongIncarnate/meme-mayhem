"""Verify unchanged order, exact stream identity outside upper eyelid loops and signed displacements."""
from pathlib import Path
exec(Path('eye.py').read_text('utf8'))
def load(p):
    d={'__file__':__file__,'path':p}
    code=Path('../fitted/micro/verify.py').read_text('utf8').split('err=0')[0].replace('Path("oath.glb")','path')
    exec(code,d)
    return SimpleNamespace(**d)
o=load(prior);u=load(current)
print('metadata changes',[k for k in o.data if o.data[k]!=u.data[k]])
assert o.data==u.data
assert o.names==u.names and np.array_equal(o.rest,u.rest)
def images(obj):
    def data(v):
        k=obj.jsize+28+v.get('byteOffset',0)
        return hashlib.sha256(obj.raw[k:k+v['byteLength']]).hexdigest()
    return [data(obj.data['bufferViews'][a['bufferView']]) for a in obj.data['images']]
assert images(o)==images(u)
report=dict(before=screen.sha(prior),after=screen.sha(current),blend=screen.sha(Path('oath.blend')),identical_metadata=True,textures=images(u),bones=len(o.names))
counts={};tri=verts=0
for prim,p in enumerate(o.data['meshes'][0]['primitives']):
    x={k:o.field(a) for k,a in p['attributes'].items()}
    y={k:u.field(a) for k,a in p['attributes'].items()}
    T=o.field(p['indices']).reshape(-1,3)
    tri+=len(T);verts+=len(x['POSITION'])
    diff={k:np.where((x[k]!=y[k]).any(1))[0] for k in x}
    diff['TRIS']=np.where((T!=u.field(p['indices']).reshape(-1,3)).any(1))[0]
    counts[prim]={k:len(a) for k,a in diff.items()}
    print(prim,counts[prim])
    assert all(np.isfinite(a).all()for a in y.values())
    assert np.max(abs(y['WEIGHTS_0'].sum(1)-1))<.0001
    assert np.all(y['WEIGHTS_0']>=0)
    assert not any(len(a)for k,a in diff.items()if prim!=0 or k not in ('POSITION','NORMAL','WEIGHTS_0','JOINTS_0','TRIS'))
    if prim:continue
    old=x['POSITION'].astype(float)*1000;new=y['POSITION'].astype(float)*1000
    changed=diff['POSITION'];weights=diff['WEIGHTS_0']
    mask=np.isin(x['JOINTS_0'],[o.names.index('lid.R'),o.names.index('lid.L')])&(x['WEIGHTS_0']>0)
    on=mask.any(1)
    upper=T[on[T].any(1)]
    assert len(upper)==400
    ids=diff['TRIS']
    assert set(T[ids].ravel())<=set(upper.ravel())
    assert len(ids)%2==0
    other=u.field(p['indices']).reshape(-1,3)
    for pair in ids.reshape(-1,2):
        assert set(T[pair].ravel())==set(other[pair].ravel()) and len(set(T[pair].ravel()))==4
    report.update(changed_triangles=ids.tolist(),before_triangles=T[ids].tolist(),after_triangles=other[ids].tolist())
    assert set(diff['NORMAL'])<=set(upper.ravel())
    allowed=np.unique(upper)
    expected=old.copy()
    expected_w=np.sum(mask*x['WEIGHTS_0'],1).astype(float)
    for sign in [-1,1]:
        for k in range(21):
            idx=allowed[abs(sign*old[allowed,0]-29-4.8*k)<.002]
            ys=np.sort(np.unique(old[idx,1]))
            assert len(ys)==6
            w0=max(.064,math.sin(math.pi*k/20.)**.80)
            for row in range(3):
                a=idx[old[idx,1]==ys[row]]
                expected[a,1]+=(.14+.86*w0)*[1.70,-2.85,-2.75][row]
                expected[a,2]+=w0*[-17.75,-6.5,.10][row]
                if row==2:expected_w[a]=.88*w0
    residual=np.linalg.norm(expected-new,axis=1)
    report.update(max_delta_error_mm=float(residual.max()),moved_positions=len(np.unique(old[changed],axis=0)),reweighted_positions=len(np.unique(old[weights],axis=0)))
    assert set(diff['JOINTS_0'])<=set(weights)
    assert residual.max()<.0005 and report['moved_positions']==126 and report['reweighted_positions']==42
    new_w=np.sum(np.isin(y['JOINTS_0'],[o.names.index('lid.R'),o.names.index('lid.L')])*y['WEIGHTS_0'],1)
    assert abs(new_w-expected_w).max()<.00001
    assert np.allclose(old[changed,0],new[changed,0])
    report.update(pos_vertex_ids=changed.tolist(),weight_vertex_ids=weights.tolist())
report.update(vertices=verts,triangles=tri,attribute_changes=counts)
print('PASS',verts,tri,report['max_delta_error_mm'])
Path('delta.json').write_text(json.dumps(report,indent=2),'utf8')
