"""Write immutable, sparse, coordinate-indexed corrective targets, in Blender axes and mm."""
from masking import *
BASIS_SHA="6c9ec7cdb4feed408d81cb8a03d2b3d1279bbf88833ba1e7788f42f03f5d2a5f"
NAME='OathD_Knee.json'
def axes_z(p):return np.array(p)[...,[0,2,1]]*[1.,-1.,1.]
def quantize(d):
    assert np.max(abs(d-d[:,orig[welded]]))<.0005
    out=d[:,orig].round(5)
    # Drop deltas smaller than one micron. No decimation or change to Basis.
    out[length(out,axis=2)<.001]=0.
    return out
def write_pack():
    assert sha(here_keys/'basis-copy.blend')==BASIS_SHA
    d=quantize(adjusted('wide'))
    active=np.flatnonzero(np.any(length(d,axis=2)>0,axis=0))
    rows=np.column_stack((axes_z(X[orig[active]]).round(5),axes_z(d[0,active]),axes_z(d[1,active])))
    for row in rows:row[row==0]=0.
    assert np.unique(rows[:,:3].round(3),axis=0).shape[0]==len(rows)
    assert abs(d[:,welded[vert(~cloth)]]).max()==0.
    manifest=dict(variant='Oath 1.2 D | Right trouser | Two corrective shape keys',basis_sha=BASIS_SHA,asset_sha=sha(glb),
        mesh='11 | Overalls - saddle and legs',rig='FighterRig',bones=['thigh.R','shin.R','foot.R'],
        labels=['Knee.R - Gather','Knee.R - Compression'],threshold_deg=knots,
        schema='Blender local axes mm. Each row = Basis XYZ, Gather delta XYZ, Compression delta XYZ',
        rows=rows.tolist())
    return (json.dumps(manifest,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')
def read_pack():
    data=json.loads(Path(NAME).read_bytes())
    m=np.array(data['rows'])
    pos={tuple(p):i for i,p in enumerate(axes_z(X[orig]).round(3))}
    d=np.zeros((2,len(orig),3))
    for p in m:
        # Resolve nearest position if rounding across 0.001 mm.
        j=pos.get(tuple(np.round(p[:3],3)))
        if j is None:j=length(axes_z(X[orig])-p[:3],axis=1).argmin()
        assert abs(axes_z(X[orig[j]])-p[:3]).max()<.00002
        d[:,j]=p[3:].reshape(2,3)[:,[0,2,1]]*[1,1,-1]
    return d[:,welded]
if __name__=='__main__':
    out=write_pack()
    if Path(NAME).exists():assert out==Path(NAME).read_bytes()
    else:Path(NAME).write_bytes(out)
    delta=read_pack()
    assert np.array_equal(delta,quantize(adjusted('wide'))[:,welded])
    print('SHA-256',sha(Path(NAME)),len(out),'bytes',len(json.loads(out)['rows']),'vertices')

