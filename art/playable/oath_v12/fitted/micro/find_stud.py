from pathlib import Path
exec(Path('stud_trial.py').read_text('utf8').split('results={}')[0])
# Compare actual local-space skin distances. Signed distance from stud center
# to all near triangles. Require outside or entirely buried, then prefer outside.
def nearest(X,P):
    delta=P[:,None]-X[None,:,0]
    u=X[:,1]-X[:,0];v=X[:,2]-X[:,0]
    norm=unit(np.cross(u,v))
    d=(norm*delta).sum(2)
    below=delta-d[:,:,None]*norm
    inside=((np.cross(u,below)*norm).sum(2)>=0)&((np.cross(below,v)*norm).sum(2)>=0)&((np.cross(v-u,below-u)*norm).sum(2)>=0)
    dist=np.where(inside,abs(d),np.inf)
    for side in range(3):
        e=X[:,side]-X[:,side-1];delta=P[:,None]-X[None,:,side-1]
        h=np.clip((e*delta).sum(2)/(e*e).sum(1),0,1)
        dist=np.minimum(dist,np.linalg.norm(delta-h[:,:,None]*e,axis=2))
    j=dist.argmin(1);q=np.arange(len(P))
    return dist[q,j]*np.sign(d[q,j])
