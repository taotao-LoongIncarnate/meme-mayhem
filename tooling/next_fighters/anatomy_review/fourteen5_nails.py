"""Sample V5 caps against their own finger surfaces in nail-local coordinates."""
from fourteen5 import *
from nails import hits
from collections import Counter


def center(row):
    return tuple(sum(q)/len(q) for q in zip(*row))


def run():
    m=Model("14v5")
    report={"glb":m.stamp}
    for side,(arm,nails,s) in sides.items():
        p=m.mesh(arm)
        n=m.mesh(nails)
        r=report[side]=[]
        qs=[]
        for i in range(5):
            points=[n.point(168*i+j)for j in range(168)]
            org=center(points)
            ax=norm(sub(points[72],points[84]))
            normal=norm(cross(ax,sub(points[78],points[90])))
            if dot(normal,sub(center(points[-24:]),center(points[:24])))<0:
                normal=tuple(-x for x in normal)
            ay=cross(normal,ax)
            form=axes(ax,ay,normal,org)
            qs.append((org,normal,form,[form(q)for q in points],[[]for _ in points]))
        for tri in p.triangles():
            if min(p.pos[3*j+1]for j in tri)>.97:continue
            pts=[p.point(i)for i in tri]
            for org,normal,form,nail,samples in qs:
                # Local hand triangles are small. Only retain the near nail skin layer.
                if any(abs(x-y)>24 for x,y in zip(org,pts[0])):continue
                q=[form(v)for v in pts]
                if min(v[2]for v in q)>8 or max(v[2]for v in q)<-8:continue
                x,y,z=zip(*q)
                a,b,c,d=min(x),max(x),min(y),max(y)
                if min(x)>11 or max(x)<-11 or min(y)>11 or max(y)<-11:continue
                for k,(u,v,w)in enumerate(nail):
                    if a<=u<=b and c<=v<=d:
                        h=hits((u,v,w),*q)
                        if h is not None and abs(h)<8:samples[k].append(h)
        for k,(org,normal,form,nail,samples) in enumerate(qs):
            groups=[]
            for j in range(7):
                data=[round(nail[q][2]-max(samples[q]),4)for q in range(24*j,24*(j+1))if samples[q]]
                groups.append({"n":len(data),"inside":sum(x<0 for x in data),
                               "lo":min(data,default=None),"hi":max(data,default=None)})
            item={"name":names[k],"normal":normal,"center":org,"rings":groups,
                  "ray_hit_counts":dict(Counter(len(set(round(h,5)for h in row))for row in samples))}
            print(side,names[k],[(q["inside"],q["lo"],q["hi"])for q in groups],item["ray_hit_counts"])
            r.append(item)
    (HERE/"fourteen_nails_fa527020.json").write_text(json.dumps(report,indent=1),encoding="utf-8")


if __name__=="__main__":run()
