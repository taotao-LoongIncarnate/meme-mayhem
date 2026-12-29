"""Compare real forearm overlap with palm leather in wrist coordinates."""
from check_mitt import np,sys,Path,rig,pose,M,W,json
from contact_gap import nearest
from sections import load
from collections import Counter
from check_mitt import cross
import hashlib
mode=sys.argv[1] if len(sys.argv)>1 else 'current'
assert mode in ['current','before','design']
if mode=='current':
    k=load('v12')
else:
    from types import SimpleNamespace
    env={'__file__':str(Path('read_hand.py').resolve())}
    sys.argv=['read_hand.py','v12']
    exec(Path('read_hand.py').read_text('utf8').split('reportset={}')[0].replace("else 'oath.glb'", "else '../../oath.glb'"),env)
    k=SimpleNamespace(**env)

# Indexing is by bone weights and position. Keep only right forearm skin.
s=next(s for s in k.data['meshes'][0]['primitives'] if k.data['materials'][s['material']]['name']=='00 Warm')
a={n:k.field(i)for n,i in s['attributes'].items()}
p=(k.b3(a['POSITION'])-W)@M*1000
T=k.field(s['indices']).reshape(-1,3)
idx=k.names.index('forearm.R')
wa=(a['WEIGHTS_0']*(a['JOINTS_0']==idx)).sum(1)
sel=(wa>0)&(p[:,2]>-350)
legs=np.flatnonzero(sel)
print('named skin',(len(legs),p[legs].min(0),p[legs].max(0)))
origin=np.array(rig.anchors('oath')['elbow.R'])
axis=W-origin;axis/=np.linalg.norm(axis)
dist=406+(k.b3(a['POSITION'])-origin)@axis*1000

def basis(sk):
    y=np.array(sk).T
    m=np.eye(4);m[:3]=y
    return m
def rot(q):
    l=basis(q['local']['hand.R'])
    r=basis(q['rest']['hand.R'])
    return np.linalg.inv(l)@r
def sample(r):
    t=rot(r);return np.arccos(np.clip((np.trace(t[:3,:3])-1)*.5,-1,1))*180/np.pi
trace=json.loads(Path('inputs/v11-trace.json').read_bytes())
wh=(a['WEIGHTS_0']*(a['JOINTS_0']==k.names.index('hand.R'))).sum(1)
a=[(r['step'],sample(r['actors'][0]['skeletons'][0]))for r in trace if not r['mirror']]
print('angle',sorted(a,key=lambda x:-x[1])[:5])

from check_mitt import test,sculpt,thumb_constraint
def intersects(a,b):
    low=a.min(1);high=a.max(1);mn=b.min(1);mx=b.max(1)
    i=np.where(((high>=mn.min(0))&(low<=mx.max(0))).all(1))[0]
    j=np.where(((mx>=low.min(0))&(mn<=high.max(0))).all(1))[0]
    if not len(i) or not len(j):return []
    rows=[]
    for x in range(0,len(i),48):
        grp=i[x:x+48];q,t=np.where(((high[grp,None]>=mn[j])&(low[grp,None]<=mx[j])).all(2))
        u,v=grp[q],j[t]
        for tri,m in ((a[u],b[v]),(b[v],a[u])):
            for k2 in range(3):
                start=tri[:,k2]
                direction=tri[:,k2-1]-start
                e1=m[:,1]-m[:,0];e2=m[:,2]-m[:,0]
                h=np.cross(direction,e2)
                dot=lambda x,y: np.einsum('ij,ij->i',x,y)
                det=dot(e1,h);ok=abs(det)>1e-10
                det[~ok]=1
                delta=start-m[:,0];r2=np.cross(delta,e1)
                alpha=dot(h,delta)/det;beta=dot(direction,r2)/det;frac=dot(e2,r2)/det
                found=ok&(np.minimum.reduce([alpha,beta,1-alpha-beta,frac,1-frac])>1e-6)
                rows.extend(start[found]+direction[found]*frac[found,None])
    return rows
C=np.array([[1,0,0],[0,0,1],[0,-1,0]])
H=k.rest[k.names.index('hand.R'),:3,:3]
D=M.T@C.T@H
arm=T[(wa[T].min(1)>0)&(p[T,2].max(1)>-340)]
palm=k.t[k.ixs][(k.r[k.ixs]=='02 Hide')&(k.x[k.t[k.ixs],2].min(1)<86)]
ts=[(0,np.eye(3),None)]
for rec in trace:
    if rec['mirror']:continue
    sk=rec['actors'][0]['skeletons'][0]
    g=np.arccos(np.clip((np.trace(rot(sk)[:3,:3])-1)*.5,-1,1))
    m=rot(sk)
    m=D@m[:3,:3]@D.T
    grip=np.arccos(np.clip((np.trace(basis(sk['local']['fingers.R'])[:3,:3])-1)*.5,-1,1))/.13
    ts.append((rec['step'],m,grip))
# For all rows on the lower 265mm of the right forearm, require no
# influence except forearm.R and hand.R. Use actual recorded finger transforms.
arm=arm[p[arm,2].min(1)>-265]
assert np.min(wa[arm]+wh[arm])>.9999
if mode=='design':
    from wrist_fit import fit
    for i in np.flatnonzero(sel&(p[:,2]>-212)):
        p[i],w1=fit(*p[i],wh[i]);wa[i]=1-w1
ix,tag,rr=np.unique(p[arm].reshape(-1,3),axis=0,return_index=True,return_inverse=True)
f=rr.ravel().reshape(-1,3)
fw=wa[arm.flatten()[tag]]
def deform(sk):
    v=k.x.copy()
    if sk is None:return v
    for i,nm in enumerate(['hand.R','fingers.R','thumb.R']):
        if not i:continue
        lr=basis(sk['local'][nm])@np.linalg.inv(basis(sk['rest'][nm]))
        local=k.x@D*.001
        delta=(local@(lr[:3,:3].T-np.eye(3))+lr[:3,3])@D.T
        v+=k.weights[:,i,None]*delta*1000
    return v
skels=[None]+[r['actors'][0]['skeletons'][0]for r in trace if not r['mirror']]
res={'asset':k.info['glb'],'model':mode,'forearm_triangles':len(f),'poses':{}}
for (step,m,u),sk in zip(ts,skels):
    v=ix+(ix@m.T-ix)*fw[:,None]
    glove=deform(sk)
    contacts=cross(v,f,[])
    rows=intersects(v[f],glove[palm])
    top=max([point[2]for point in rows],default=-100.)
    # Distinguish intended buried intersections from hits ahead of the cuff.
    res['poses'][step]=dict(self_pairs=len(contacts),end_z=float(top),past_strap=sum(int(point[2]>6)for point in rows),all_hits=len(rows))
    if contacts or top>6:print(step,res['poses'][step])
res['exposed_poses']=sum(int(d['past_strap']>0) for d in res['poses'].values())
res['self_poses']=sum(int(d['self_pairs']>0) for d in res['poses'].values())
print('RESULT',mode,res['exposed_poses'],res['self_poses'],max(row['end_z']for row in res['poses'].values()))
Path('review/wrist-'+mode+'.json').write_text(json.dumps(res,indent=2),'utf8')

