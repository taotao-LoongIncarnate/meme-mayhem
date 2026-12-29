"""Sample seam-to-panel relative displacement. A pose-pair diagnostic, not a watertightness proof."""
from correct import *
import sys
def run(d):
    p,q,w,f,mat,names,poses=load(d);reg=select(p,q,w,mat,names)
    _,dup=np.unique(np.round(p,6),axis=0,return_inverse=True);dup=dup.ravel()
    tri=f[reg[f].all(1)]
    adj={}
    for a,b,c in dup[tri]:
        for i,j in ((a,b),(b,c),(c,a)):adj.setdefault(i,set()).add(j);adj.setdefault(j,set()).add(i)
    groups=[]
    while adj:
        group=set();todo={next(iter(adj))}
        while todo:
            i=todo.pop()
            if i in group:continue
            group.add(i);todo.update(adj.pop(i,set())-group)
        groups.append(np.flatnonzero(np.isin(dup,list(group))))
    groups.sort(key=len,reverse=True)
    shell=groups[0]
    keys=np.load(d/'knee_R.npz',allow_pickle=False)
    front=np.zeros_like(p);rear=np.zeros_like(p)
    front[keys['indices']]=keys['delta_xyz'];rear[keys['indices']]=keys['rear_xyz']
    p0=json.loads((d/'readback.json').read_bytes())['poses']['recall']
    delta=front*p0['weight']+rear*p0['rear_weight']
    a=lbs(p,q,w,names,poses['recall']);b=lbs(p+delta,q,w,names,poses['recall'])
    rsp={'front':int((np.linalg.norm(front,axis=1)>1e-10).sum()),'rear':int((np.linalg.norm(rear,axis=1)>1e-10).sum()),'components':[]}
    for g in groups[1:]:
        if len(g)<20:continue
        lo=p[g].min(0);hi=p[g].max(0)
        if lo[1]<.27 and hi[1]>.7 and hi[0]<-.2:name='side welt'
        elif lo[1]>.54 and lo[2]>.03:name='cargo'
        else:continue
        # Four nearest original shell vertices define a local inverse-distance anchor.
        distances=np.linalg.norm(p[g,None]-p[shell][None],axis=2)
        ii=np.argpartition(distances,3,axis=1)[:,:4]
        ww=1/np.maximum(np.take_along_axis(distances,ii,axis=1),1e-8)**2
        ww/=ww.sum(1,keepdims=True)
        def anchor(x):return np.einsum('ij,ijk->ik',ww,x[shell[ii]])
        diff=np.linalg.norm((b[g]-anchor(b))-(a[g]-anchor(a)),axis=1)
        rsp['components'].append(dict(name=name,count=len(g),bound_mm=np.round(np.vstack([lo,hi])*1000,1).tolist(),max_motion_mm=round(float(np.linalg.norm((b-a)[g],axis=1).max()*1000),3),relative_p50_p95_max_mm=np.round(np.percentile(diff,[50,95,100])*1000,3).tolist()))
    print(rsp)
    (d/'trim_check.json').write_text(json.dumps(rsp,indent=2),encoding='utf8')
if __name__=='__main__':run(Path(sys.argv[1]))
