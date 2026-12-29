"""Distinguish 2-D overlap at the glasses and apparent sleeve contact from true depth."""
from parry6a import *
from itertools import chain


def witness(A,B):
    # Any fixed axis with disjoint projected intervals proves separation of both triangle sets.
    # Upper bound: the distance between actual mesh vertices. Lower bound: interval separation.
    best=0.
    pair_len=float("inf")
    axis=sub(A[0],B[0])
    for _ in range(28):
        if hypot(*axis)<1e-7:break
        dx,dy,dz=norm(axis)
        value=lambda v:v[0]*dx+v[1]*dy+v[2]*dz
        a=min(A,key=value)
        b=max(B,key=value)
        lower=value(a)-value(b)
        if lower>best:best=lower
        if dist(a,b)<pair_len:pair=(a,b);pair_len=dist(a,b)
        edge=sub(sub(a,b),axis)
        if dot(edge,edge)<1e-8:break
        t=max(0,min(1,-dot(axis,edge)/dot(edge,edge)))
        if t<1e-6:break
        axis=tuple(v+t*w for v,w in zip(axis,edge))
    a,b=pair
    for _ in range(3):
        a=min(A,key=lambda p:dist(p,b))
        b=min(B,key=lambda p:dist(p,a))
    return {"lower":max(0,best),"upper":dist(a,b),"vertex_witness":[a,b]}


def choose(p,lo,hi,eye=False):
    return [p.point(i)for i in range(lo,hi) if not eye or (
        1.54<=p.p.pos[3*i+1]<=1.81 and abs(p.p.pos[i*3])<=.16 and p.p.pos[i*3+2]>.128)]


def run():
    a,b=Model("Game"),Model("B")
    ap={pi:a.mesh(0,pi)for pi in (0,4,5,6)}
    bp={pi:b.mesh(0,pi)for pi in (0,1,2,3,4)}
    out={"source":ident,"assets":[a.stamp,b.stamp]}
    for n in (1089,1090):
        s=step(n,0)
        A=[columns(x)for x in s["oath"]["m"]]
        B=[columns(x)for x in s["echo"]["m"]]
        glove=choose(Posed(ap[6],A),7378,14550)
        metal=choose(Posed(ap[5],A),6364,12751)
        head=choose(Posed(bp[0],B),0,8680)
        hand=choose(Posed(bp[0],B),8680,11023)
        upper=choose(Posed(ap[0],A),7581,8609)
        lens=[]
        for k in (1,2,3,4):lens.extend(choose(Posed(bp[k],B),0,bp[k].count,True))
        tw=Posed(ap[4],A)
        body=choose(tw,0,ap[4].count)
        checks=out[n]={"lens_sample_count":len(lens)}
        for tag,x,y in (("glove_lens",glove,lens),("glove_headneck",glove,head),
                        ("metal_headneck",metal,head),("hand_glove",hand,glove),
                        ("hand_metal",hand,metal),("hand_arm",hand,upper),("hand_twill",hand,body)):
            w=checks[tag]=witness(x,y)
            print(n,tag,"bounding mm:",round(w["lower"],2),round(w["upper"],2),flush=True)
        for target,which in (("head",head),("lens",lens)):
            checks["glove_"+target+"_depths"]=[[min(q[2]for q in group),max(q[2]for q in group)]for group in (glove,which)]
        if checks["hand_twill"]["lower"]<.1:
            ph=Posed(bp[0],B)
            src=[(j,tuple(ph.point(i)for i in t))for j,t in enumerate(ph.triangles())if 8680<=t[0]<11023]
            obj=[(j,tuple(tw.point(i)for i in t))for j,t in enumerate(tw.triangles())]
            checks["skin_twill"]=grid_intersections(src,obj)
            print(n,checks["skin_twill"],flush=True)
    (HERE/(stem_+"_depth.json")).write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":run()
