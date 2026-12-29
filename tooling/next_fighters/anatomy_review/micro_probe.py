"""Only the revised right wrist attachment, in three recorded poses."""
from fitted_review import ROOT,mats,Posed
from round2 import local,MODELS,SNAPSHOTS,Model,stamp,json,HERE,dot,sub,norm,cross,hypot
from echo_second import proper
from echo_board import edges
from collections import Counter

MODELS["Mic"]=ROOT/"micro/oath.glb"
SNAPSHOTS["Mic"]="91b0634ce87e86ea3738409ff30dbb46eb1a9161f26e25476adb184fc6e157ad"
selection={"arm":(0,6400,7581),"strap":(6,15989,16387),
           "plate":(6,16387,16439),"stud1":(5,12751,12839),"stud2":(5,12839,12927)}


def frames(raw,step):
    match=('"step":'+str(step)+'}').encode()
    result={}
    while match in raw:
        n=raw.index(match)+len(match)
        rec=json.loads(raw[raw.rfind(b'{"actors":',0,n):n])
        result[rec["mirror"]]=next(p for p in rec["actors"] if p["id"]=="oath")["skeletons"][0]
        raw=raw[n:]
    assert set(result)=={True,False}
    return result


def triangles(part,lo,hi):
    for j,tri in enumerate(part.triangles()):
        if not lo<=tri[0]<hi:continue
        if lo!=6400:assert min(tri)>=lo and max(tri)<hi
        pts=tuple(local(part.point(i))for i in tri)
        yield j,pts,tuple((min(axis),max(axis))for axis in zip(*pts))


def face_margin(p,q):
    # A lower bound for triangle distance via separation along either face normal.
    bound=0
    for x,y in ((p,q),(q,p)):
        v=cross(sub(x[1],x[0]),sub(x[2],x[0]))
        if hypot(*v)<1e-8:continue
        axis=norm(v)
        dist=[dot(axis,sub(a,x[0]))for a in y]
        bound=max(bound,min(dist),-max(dist))
    if bound>0:return bound
    # If both face tests overlap, the separating direction can be edge x edge.
    for a,b in edges(p):
        for c,d in edges(q):
            v=cross(sub(a,b),sub(c,d))
            if hypot(*v)<1e-8:continue
            axis=norm(v)
            left=[dot(axis,u) for u in p]
            right=[dot(axis,u) for u in q]
            bound=max(bound,min(left)-max(right),min(right)-max(left))
    return bound


def compare(a,b):
    hits=[]
    pending=tested=0
    margin=5.0
    for i,p,((x,y),(s,t),(u,v))in a:
        for j,q,((a0,b0),(c,d),(e,f))in b:
            sep=max(x-b0,a0-y,s-d,c-t,u-f,e-v)
            if sep>=margin and sep>0:continue
            margin=min(margin,max(sep,face_margin(p,q)))
            if sep>0:continue
            tested+=1
            r=proper(p,q)
            if r:hits.append([i,j])
            if r is None:pending+=1
    return {"pairs":tested,"degenerate":pending,"crossings":len(hits),
            "example":hits[:1],"separation_lower_bound_capped_5":int(margin*1000)/1000}


def run():
    m=Model("Mic")
    base=m.path.parent
    path=base/"inputs/v11-trace.json"
    raw=path.read_bytes()
    from hashlib import sha256
    sha=sha256(raw).hexdigest()
    assert sha=="b88815bf92d617d1899b9b1a872963403019f370d045ede4af512c2f08370d4e"
    data={"source":m.stamp,"trace_sha256":sha,"parts":selection,"review":{},
          "pose":"v11 local matrices applied to 91b0634c"}
    mesh={pi:m.mesh(0,pi)for pi in (0,5,6)}
    fixed={}
    data["bones"]={}
    for name,(pi,lo,hi)in selection.items():
        if name=="arm":continue
        part=mesh[pi]
        w,j=[m.accessor(part.a[k])for k in ("WEIGHTS_0","JOINTS_0")]
        bones=Counter((m.joints[j[r]],w[r])for r in range(lo*4,hi*4)if w[r]>0)
        assert bones==Counter({("hand.R",1.):hi-lo}),bones
        data["bones"][name]=["hand.R",hi-lo]
        fixed[name]=list(triangles(part,lo,hi))
    data["mounts"]={name:compare(fixed[name],fixed["plate"])for name in ("strap","stud1","stud2")}
    print(data["mounts"])
    for step in (594,1099,1100):
        poses=frames(raw,step)
        mat,err=mats(m,poses[False])
        rev,_=mats(m,poses[True])
        delta=max(abs(x-y)for a,b in zip(mat,rev)for c,d in zip(a,b)for x,y in zip(c,d))
        assert delta<1e-6
        arm=list(triangles(Posed(mesh[0],mat),6400,7581))
        result={name:compare(arm,fixed[name])for name in ("plate","stud1","stud2")}
        result.update(rest_error=err,mirror_delta=delta)
        data[step]=result
        print(step,result)
    for image in ["mount.png","pose-594.png","pose-1099.png","pose-1100.png"]:
        data["review"][image]=stamp(base/"review"/image)
    (HERE/"micro_91b0634c.json").write_text(json.dumps(data,indent=2),encoding="utf-8")


if __name__=="__main__":
    run()
