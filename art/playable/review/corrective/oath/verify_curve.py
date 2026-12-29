"""Dense numerical check of the weight law, 11 FK validation poses, and actual withheld throws."""
from holdout import *
from motion_sweep import virtual
def cosine_weight(s):
    A,K,H=[s.j[n] for n in ('foot.R','shin.R','thigh.R')]
    a=length(K-H);b=length(A-K);c=length(A-H)
    arg=(c*c-a*a-b*b)/(2*a*b)
    return factors(np.degrees(np.arccos(np.clip(arg,-1.,1.))))
def law():
    grid=np.linspace(0.,180.,18001)
    z=factors(grid)
    assert z.min()>=0 and z.sum(0).max()<=1+1.e-10 and abs(z[:,grid<=74]).max()==0.
    knots_check=[]
    for k in knots:
        q=.0001
        knots_check.append([k,factors(k).tolist(),((factors(k)-factors(k-q))/q).tolist(),((factors(k+q)-factors(k))/q).tolist()])
    steps=np.diff(z,axis=1)*100.
    assert abs(steps).max()<=.071429
    # Maximum of the derivative of the displacement in mesh coordinates on each interval.
    peak=max(length(d[0],axis=1).max()*1.5/21.,length(d[1]-d[0],axis=1).max()*1.5/22.)
    return dict(pack=PACK_SHA,thresholds=knots,grid_samples=len(grid),max_gradient_per_degree=float(abs(steps).max()),
                max_delta_derivative_mm_per_deg=float(peak),knot_one_sided_derivatives=knots_check)
def section_sweep():
    rows=[]
    for i in range(11):
        s=virtual(i*.1)
        p,n=posed(s,d)
        angle0=flex(s)
        x0,n0=deform(s.m)
        assert abs(cosine_weight(s)-factors(angle0)).max()<1.e-10
        rows.append(dict(index=i,angle=angle0,weights=factors(angle0).tolist(),gap_knee_mm=float(gaps(s,p,'knee',[175.])[0]),
                         self_lower_opposed=checks(s,p,n)[:2],knee_volume_cm3=round(float(volumes(p)[1]),2),
                         max_displacement_mm=float(length(x0-p,axis=1).max())))
        print(i,round(angle0,3),rows[-1]['self_lower_opposed'],rows[-1]['gap_knee_mm'],flush=True)
    return rows
def sequence():
    previous=None;rows=[]
    for k in (590,591,592,593,594):
        s=get(k);angle0=flex(s);co=factors(angle0)
        p0=deform(s.m)[0];p1=posed(s,d)[0]
        change=screenpos(p1,s)[:,:2]-screenpos(p0,s)[:,:2]
        r=dict(step=k,pose=sha(path(k)),angle=angle0,weights=co.tolist(),
               max_screen_offset_px=float(length(change,axis=1).max()))
        if previous is not None:
            r['max_screen_offset_difference_px']=float(length(change-previous,axis=1).max())
        previous=change
        rows.append(r)
    return rows
def held_throw():
    results=[]
    for i in (1,4,9):
        f=run/f'final.tsv.wall_0_0.{i}.json'
        j=json.loads(f.read_bytes());o=j['oath']
        s=SimpleNamespace(m=np.array([mat(o['m'][o['names'].index(name)])for name in names]),actor=o,cam=np.linalg.inv(mat(j['camera'])),f=360/np.tan(np.deg2rad(j['fov']*.5)),
             j={name:np.array(v[:3])*1000 for name,v in o['j'].items()},step=j['step'])
        a=report(s,*deform(s.m));b=report(s,*posed(s,d))
        results.append(dict(file=f.name,motion=sha(f),role='held out throw',angle=flex(s),weights=factors(flex(s)).tolist(),D=a,keys=b))
        print(i,a['self_lower'],b['self_lower'],len(a['opposed']),len(b['opposed']),b['gap_knee_mm'],flush=True)
    return results
if __name__=='__main__':
    for name in sys.argv[1:]:
        out=Path(name+'.json')
        code={'law':law,'sequence':sequence,'synthetic':section_sweep,'throw':held_throw}[name]
        body=json.dumps(code(),indent=1)
        if out.exists():assert out.read_text('utf8')==body
        else:out.write_text(body,'utf8')

