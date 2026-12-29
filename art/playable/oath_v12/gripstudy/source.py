"""Load actual 1.2D hand, shared wrist frame in millimetres; no re-generation of geometry."""
from pathlib import Path
import os,sys,hashlib,json
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
D=here.parent/'lidfit/oath.glb'
P=Path(__file__).resolve().parents[4]
R=P/'.runs/next_fighters'
sys.path[:0]=[str(here.parent/'fitted'),str(here.parent/'fitted/inputs'),str(P/'tooling/skills/fighter-sculpt-review/scripts')]
from check_mitt import *
import review as screen
from contact_gap import gaps,minimum
from types import SimpleNamespace
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(D)=='406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797'
def read(path):
    folder=here.parent/'fitted'
    env={'__file__':str(folder/'read_hand.py'),'src':path}
    code=(folder/'read_hand.py').read_text('utf8').split('reportset={}')[0]
    code=code.replace("ver=sys.argv[1]","ver='v12'").replace("path=Path('../../oath_v11/oath.glb' if ver=='v11' else 'oath.glb')","path=src")
    code=code.replace('if not nearby:nearby=range(len(design))','if not nearby:nearby=[np.argmin(np.sum((design-pt)**2,axis=1))]')
    try:
        os.chdir(folder)
        exec(code,env)
    finally:os.chdir(here)
    env.pop('raw',None)
    return SimpleNamespace(**env)
k=read(D)
J=k.ix[np.argsort(k.mapping)]
original=k.x.copy()
X=original[J]
assert np.max(abs(X-k.design))<.001
T=k.mapping[k.mesh]
skin=k.r[k.ixs]=='00 Warm'
tags=np.array(k.tags)
group=k.group
weights=k.weights[J]
nozzle=SimpleNamespace(t=k.t,c=np.array(k.paints)[k.indices])
def apply(offset):
    Q=original.copy()
    Q[J]+=offset
    return Q
def normals(Q):
    tri=Q[k.t];N=np.zeros_like(Q)
    a,b,c=tri.transpose(1,0,2)
    gn=screen.unit(np.cross(b-a,c-a))
    for i in range(3):
        sides=[screen.unit(tri[:,j]-tri[:,i])for j in range(3)if i!=j]
        angle=np.arccos(np.clip(dot(*sides),-1,1))
        np.add.at(N,k.t[:,i],gn*angle[:,None])
    return screen.unit(N)
def meshcheck(Q,curl,full=False):
    q=pose(Q,weights,curl)
    info=report(q,T,group)
    result=dict(crossing=info)
    if full:result['gaps']=gaps(q,T,group,skin)
    return result
if __name__=='__main__':
    print(W,M)
    print('triangle group',len(X),len(T),len(k.t),len(k.x))
    print('tip labels',[(i,tags[i]) for i in (0,320,736,1152,1568,1984)])
    print('camera steps',[(r['step'],r['actors'][0].get('state'))for r in json.loads((here.parent/'fitted/inputs/v11-trace.json').read_bytes())if not r['mirror']])
    print('live',list(json.loads((R/'motion/contact_fix/live_motion.json').read_bytes()).keys())[-28:])
