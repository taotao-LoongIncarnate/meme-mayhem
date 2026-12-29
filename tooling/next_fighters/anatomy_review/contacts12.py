"""Oath 97c59822 only. Directional sheet gaps and sewn glove-edge checks."""
from round2 import *
from echo_board import clip, turn, edges, area
from collections import Counter


def sheet(p,a,b,axis):
    """Local T,S,Z rotated cyclically, third axis is the probe direction."""
    pts = {}
    for i in range(a,b):
        pt = local(p.point(i))
        pts[i] = pt[axis-2:]+pt[:axis-2] if axis!=2 else pt
    for j,tri in enumerate(p.triangles()):
        if not a <= tri[0] < b:
            continue
        v = tuple(pts[i] for i in tri)
        det = turn(*v)
        if abs(det) < 1e-8:
            continue
        bounds = tuple((min(q),max(q)) for q in zip(*v))
        yield bounds,v,det,j


def gap(a,b):
    """Min of upper face minus lower face along the selected direction.

    Exact on projected triangles with non-zero area. Clipping generates
    the polygon of each overlap in projection. Height difference is affine
    per triangle pair, so the extremum occurs at a polygon corner.
    """
    best = (1e8,)
    crossed = 0
    for (x,y,z),ts,det,it in a:
        for (u,v,w),rs,den,ir in b:
            if x[1]<u[0] or x[0]>u[1] or y[1]<v[0] or y[0]>v[1]:
                continue
            if w[0]-z[1] > max(0,best[0]):
                continue
            poly = ts
            for c,d in edges(rs):
                poly = clip(poly,lambda q:turn(c,d,q)/den)
                if not poly:
                    break
            if not poly:
                continue
            table=[]
            e,f,g=rs
            for q in poly:
                z2 = e[2]+turn(g,e,q)/den*(f[2]-e[2])+turn(e,f,q)/den*(g[2]-e[2])
                table.append(z2-q[2])
                best = min(best,(z2-q[2],q,z2,it,ir))
            if min(table)<-1e-6 and max(table)>1e-6:
                crossed += 1
    return {"directional_gap":round(best[0],5),
            "sample": [*map(lambda n:round(n,5),best[1]),round(best[2],5)],
            "triangles":best[3:], "crossing_pairs":crossed}


def seam(m,pi,a,b):
    part=m.mesh(0,pi)
    counts=Counter()
    verts={}
    w=m.accessor(part.a["WEIGHTS_0"])
    j=m.accessor(part.a["JOINTS_0"])
    for tri in part.triangles():
        if a<=tri[0]<b:
            xyz=[part.point(i) for i in tri]
            for i,q in zip(tri,xyz):
                weights=tuple(sorted((j[t],w[t]) for t in range(i*4,i*4+4) if w[t]>0))
                verts.setdefault(q,set()).add(weights)
            for e in edges(xyz):
                counts[tuple(sorted(e))]+=1
    return {e for e,n in counts.items() if n==1},verts


def scan():
    model=Model("O12")
    p=model.mesh()
    out={"input":model.stamp}
    a,va=seam(model,0,8609,10749)
    b,vb=seam(model,6,14550,15989)
    shared = va.keys() & vb.keys()
    out["fingertip_cuffs"]={"skin_edges":len(a),"glove_edges":len(b),
                    "matching_edges":len(a&b),"shared_positions":len(shared),
                    "matching_weights":sum(va[q]==vb[q] and len(va[q])==1 for q in shared)}
    def group(i,axis):
        return list(sheet(p,limits[i],limits[i+1],axis))
    for i in range(3):
        out[names[i]+"_thumb_Z"]=gap(group(i,2),group(4,2))
        out[names[i+1]+"_"+names[i]+"_T"]=gap(group(i+1,0),group(i,0))
    model.finish()
    print(out)
    (HERE/"contacts_97c59822.json").write_text(json.dumps(out,indent=2),encoding="utf-8")


if __name__=="__main__":
    scan()
