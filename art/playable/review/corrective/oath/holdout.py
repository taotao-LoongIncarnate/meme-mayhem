"""Read the immutable two-key payload only. Geometry never recomputed from validation poses."""
from freeze import *
PACK_SHA='bfa4d0781ebf3c9f3681661772ad34d7dc603bd4c4da54f4708e1786ce9a46b4'
assert sha(Path(NAME))==PACK_SHA
d=read_pack()
assert tuple(json.loads(Path(NAME).read_text('ascii'))['threshold_deg'])==knots
def report(s,p,n):
    lower=trouser&(X[T,1].min(1)<675)
    pairs,_=intersect(p,trouser)
    score=normals(p,n,lower)[0]*np.sign(np.linalg.det(s.m[42,:3,:3]))
    q=ids[lower][score<0]
    aim=seam(s,p)
    return dict(self_all=len(pairs),self_lower=int(lower[pairs].any(1).sum()),opposed=q.tolist(),
        seam_3d=aim['world']['peak_deg'],seam_screen=max(aim['game']['angles'][2:]),
        volume_cm3=volumes(p).round(2).tolist(),gap_knee_mm=gaps(s,p,'knee',[140,175,210]).tolist(),
        gap_side_mm=gaps(s,p,'side',[140,175,210]).tolist(),
        cord_pairs=len(intersect(p,cloth,cord|eyelet)[0]),floor_mm=round(float(p[vert(shoe),1].min()),4))
def run_case(k,seat=0):
    file=run/f'trajectory.tsv.{k}.{seat}.json'
    s=get(k,seat);theta=flex(s);co=factors(theta)
    p0,n0=deform(s.m)
    p1,n1=posed(s,d,co)
    hold='train' if k in (894,591) else ('previous' if k in (588,282,1085,594,1099,1097) else 'held out')
    assert abs(p1[vert(~cloth)]-p0[vert(~cloth)]).max()<1e-6
    a=report(s,p0,n0);b=report(s,p1,n1)
    data=dict(basis_sha=sha(glb),pack_sha=PACK_SHA,pose=file.name,pose_sha=sha(file),role=hold,state=s.actor['state'],angle=theta,weights=co.tolist(),
              max_delta=float(length(p1-p0,axis=1).max()),D=a,keys=b)
    print(k,seat,hold,round(theta,2),co.round(3),a['self_lower'],b['self_lower'],len(a['opposed']),len(b['opposed']),a['volume_cm3'][1],b['volume_cm3'][1],b['gap_knee_mm'][1],flush=True)
    out=Path(f'pose-{k}-{seat}.json')
    body=json.dumps(data,indent=1)
    if out.exists():assert out.read_text('utf8')==body
    else:out.write_text(body,'utf8')
if __name__=='__main__':
    for k in sys.argv[1:]:run_case(*map(int,k.split('.')))

