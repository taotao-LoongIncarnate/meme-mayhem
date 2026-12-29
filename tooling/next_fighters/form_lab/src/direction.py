"""Disambiguate contact-fold direction changes. Diagnostic reference is the mean transformed rest normal."""
import sys
from correct import *
def run(d):
    rec=json.loads((d/'readback.json').read_bytes())
    p,q,w,f,mat,names,poses=load(d);region=select(p,q,w,mat,names)
    tri=f[region[f].all(1)]
    delta=np.load(d/'knee_R.npz',allow_pickle=False)
    normals=unit(cross(p[tri]))
    results={}
    for name in ('recall','slide'):
        r=rec['poses'][name]
        m=poses[name];B=lbs(p,q,w,names,m)
        a=p.copy();a[delta['indices']]+=delta['delta_xyz']*r['weight']+delta['rear_xyz']*r['rear_weight']
        C=lbs(a,q,w,names,m)
        D=np.array([m[k] for k in names])[:,:3,:]
        rot=np.einsum('ij,ijxy->ixy',w,D[q])[tri].mean(axis=1)
        ref=unit(np.einsum('ij,ijk->ik',normals,rot))
        old,new=[unit(cross(x[tri])) for x in (B,C)]
        turned=(old*new).sum(1)<0
        negative=[(ref*v).sum(1)<0 for v in (old,new)]
        sec=(p[tri[turned]].mean(1)-K)*1000
        results[name]={'over90':int(turned.sum()),'negative_to_reference':[int(x.sum()) for x in negative],
        'over90_negative_to_reference':[int((turned&x).sum()) for x in negative],
        'centroid_mm_min_max':np.round([sec.min(0),sec.max(0)],1).tolist()}
    print(results);(d/'orientation.json').write_text(json.dumps(results,indent=2),encoding='utf8')
if __name__=='__main__':run(Path(sys.argv[1]))
