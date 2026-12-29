"""Make a short, numerical Blender verifier fixture. Positions are sampled from original records."""
from holdout import *
idx=orig[np.any(length(d[:,orig],axis=2)>0,axis=0)]
def fixture():
    rows=axes_z(X[idx]).round(5)
    source=np.array(json.loads(Path(NAME).read_text('ascii'))['rows'])
    assert np.array_equal(rows,source[:,:3])
    probes=np.unique(np.r_[np.arange(0,len(idx),43),np.argmax(length(d[:,idx],axis=2),axis=1)])
    payload=dict(sample=probes.tolist(),shots=[])
    for k in (894,591,593,590):
        s=get(k)
        a=flex(s);co=factors(a)
        p,n=posed(s,d)
        residual=axes_z(p[idx[probes]]).round(5)
        payload['shots'].append(dict(id=k,pose=sha(path(k)),weights=co.tolist(),
            m={names[i]:s.m[i].tolist() for i in (1,41,42,43)},expected_mm=residual.tolist()))
    return json.dumps(payload,separators=(',',':')).encode('ascii')
if __name__=='__main__':
    out=Path('fixtures.json');body=fixture()
    if out.exists():assert out.read_bytes()==body
    else:out.write_bytes(body)
    print(sha(out),len(body))

