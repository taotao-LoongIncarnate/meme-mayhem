"""Portable subset of the project's anatomy_review scripts.
Triangle coordinates are supplied in the caller's local A, B, D frame.
No built-in model IDs, pass criteria, or default anatomical direction.
"""
from array import array
from math import ceil, floor, hypot

def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def cross(a, b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def norm(a):
    d = hypot(*a)
    return tuple(x/d for x in a)


def blend(a, b, t):
    return tuple(x+t*(y-x) for x, y in zip(a, b))


def clip(poly, f):
    if not poly:
        return poly
    out, prev, d0 = [], poly[-1], f(poly[-1])
    for x in poly:
        d = f(x)
        if (d >= 0) != (d0 >= 0):
            out.append(blend(prev, x, d0/(d0-d)))
        if d >= 0:
            out.append(x)
        prev, d0 = x, d
    return out


def area(poly):
    return sum(hypot(*cross(sub(a, poly[0]), sub(b, poly[0]))) * .5
               for a, b in zip(poly[1:], poly[2:]))


def slice_triangle(tri, axis, level):
    edges = []
    for a, b in zip(tri, tri[1:]+tri[:1]):
        if (a[axis] >= level) != (b[axis] >= level):
            edges.append(blend(a, b, (level-a[axis])/(b[axis]-a[axis])))
    return edges


def turn(a, b, p):
    return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])


def edges(poly):
    return zip(poly, poly[1:]+poly[:1])


def section_loops(parts, planes, cut, raw):
    """Join the selected sections at coincident points rounded to 5 decimals."""
    from bisect import bisect_left, bisect_right
    segments=[[]for _ in planes]
    for tag,part in parts.items():
        raw[tag]=[[] for _ in planes]
        xyz=part.xyz
        for _,(a,b,c) in part.triangles():
            ix=[3*a,3*b,3*c]
            lo=min(xyz[i]for i in ix)
            hi=max(xyz[i]for i in ix)
            if hi<planes[0] or lo>planes[-1]:
                continue
            for k in range(bisect_left(planes,lo),bisect_right(planes,hi)):
                pts=slice_triangle([xyz[i:i+3]for i in ix],0,planes[k])
                if len(pts)!=2:
                    continue
                a0,b0=[(round(pt[1],5),round(pt[2],5)) for pt in pts]
                if a0!=b0:
                    segments[k].append((a0,b0))
                    raw[tag][k].append((a0,b0))

    result=[]
    for h,seg in zip(planes,segments):
        graph={}
        for a,b in seg:
            graph.setdefault(a,set()).add(b)
            graph.setdefault(b,set()).add(a)
        unpaired=sum(len(v)!=2 for v in graph.values())
        loops=[]
        while graph:
            pending=[next(iter(graph))]
            pts=[]
            while pending:
                v=pending.pop()
                if v in graph:
                    pts.append(v)
                    pending.extend(graph.pop(v))
            xs,ys=zip(*pts)
            loops.append([round(min(xs),5),round(max(xs),5),round(min(ys),5),round(max(ys),5)])
        loops.sort()
        result.append({"plane":h,"bounds":loops,"unpaired":unpaired,
                       "components_in_band":sum(b[3]>cut for b in loops)if cut is not None else None})
    return result


def layer(part,box):
    """Reuse wrist.layer at unit resolution in the chosen scaled frame."""
    L,R,B,H=box
    W=R-L
    z = array("d",[-float("inf")])*(W*(H-B))
    face = array("i",[-1])*(W*(H-B))
    skipped=0
    for side,tri in part.triangles():
        a,b,c = [part.point(i) for i in tri]
        x0, x1 = max(L,ceil(min(a[0],b[0],c[0]))), min(R-1,floor(max(a[0],b[0],c[0])))
        y0, y1 = max(B,ceil(min(a[1],b[1],c[1]))), min(H-1,floor(max(a[1],b[1],c[1])))
        if x0 > x1 or y0 > y1:
            continue
        dx,dy = b[0]-a[0],b[1]-a[1]
        ex,ey = c[0]-a[0],c[1]-a[1]
        det = dx*ey-dy*ex
        if abs(det) < 1e-8:
            skipped+=1
            continue
        for x in range(x0,x1+1):
            for y in range(y0,y1+1):
                u = ((x-a[0])*ey-(y-a[1])*ex)/det
                v = (dx*(y-a[1])-dy*(x-a[0]))/det
                if min(u,v,1-u-v) >= -1e-9:
                    h = a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                    i = (y-B)*W+x-L
                    if h > z[i]:
                        z[i],face[i] = h,side
    return z, face, skipped



def projected(poly):
    return abs(sum(turn(poly[0],p,q) for p,q in zip(poly[1:],poly[2:])))*.5 if poly else 0.


def sheet(part):
    rows=[]
    degenerate=0
    for j,tri in part.triangles():
        pts=tuple(part.point(i) for i in tri)
        det=turn(*pts)
        if abs(det)<1e-8:
            degenerate+=1
            continue
        bounds=tuple((min(q),max(q))for q in zip(*pts))
        rows.append((bounds,pts,det,j))
    return rows,degenerate



def gap(a,b,band):
    """Min of upper face minus lower face along the selected direction.

    Exact on projected triangles with non-zero area. Clipping generates
    the polygon of each overlap in projection. Height difference is affine
    per triangle pair, so the extremum occurs at a polygon corner.
    """
    best = (float("inf"),)
    crossed = 0
    crossing_example=None
    projected_near=0.
    projected_under=0.
    evaluated=0
    high=-float("inf")
    for (x,y,z),ts,det,it in a:
        for (u,v,w),rs,den,ir in b:
            if x[1]<u[0] or x[0]>u[1] or y[1]<v[0] or y[0]>v[1]:
                continue
            poly = ts
            for c,d in edges(rs):
                poly = clip(poly,lambda q:turn(c,d,q)/den)
                if not poly:
                    break
            if not poly:
                continue
            if len(poly)<3 or area(poly)<1e-12:continue
            evaluated+=1
            table=[]
            e,f,g=rs
            for q in poly:
                z2 = e[2]+turn(g,e,q)/den*(f[2]-e[2])+turn(e,f,q)/den*(g[2]-e[2])
                table.append(z2-q[2])
                best = min(best,(z2-q[2],q,z2,it,ir))
            high=max(high,max(table))
            # Signed patch clipping from echo_board.measure. Include 0 in
            # the near band only; count negative area separately.
            patch=[(p[0],p[1],t)for p,t in zip(poly,table)]
            near=clip(clip(patch,lambda p:p[2]),lambda p:band-p[2])
            projected_near+=projected(near)
            if min(table)<0:
                projected_under+=projected(clip(patch,lambda p:-p[2]))
            if min(table)<-1e-6 and max(table)>1e-6:
                crossed += 1
                if crossing_example is None:
                    crossing_example=[it,ir]
    if not evaluated:
        return {"overlap_pairs":0,"evidence":"no_projected_area","directional_gap":None}

    return {"directional_gap":best[0],"maximum_gap":high,
            "overlap_pairs":evaluated,"crossing_example":crossing_example,
            "near_projected_pair_area":projected_near,"negative_projected_pair_area":projected_under,
            "sample": [*map(lambda n:round(n,5),best[1]),round(best[2],5)],
            "triangles":best[3:], "crossing_pairs":crossed}
