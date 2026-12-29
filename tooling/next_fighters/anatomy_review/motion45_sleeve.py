"""Trace 594 sleeve intersections with arm hardware locally. Only the new pose."""
from motion45 import *


def run():
    m,poses,rest,r=start("M")
    pose=poses["594"]
    obj=joints(m,pose,rest,"L")
    transform=profile(obj)
    def back(pt):
        x,y,z=transform(pt)
        return -x,y,-z
    def prepared(part,lo,hi):
        for j,tri in enumerate(part.triangles()):
            if not lo<=tri[0]<hi:continue
            assert min(tri)>=lo and max(tri)<hi
            pts=tuple(back(part.point(i))for i in tri)
            box=tuple((min(axis),max(axis))for axis in zip(*pts))
            yield j,pts,box
    def dominant(part,j):
        count=Counter()
        for i in part.p.idx[3*j:3*j+3]:
            for u in range(i*4,i*4+4):
                if part.w[u]>0:count[m.joints[part.j[u]]]+=part.w[u]/3
        return count.most_common(1)[0][0]
    metal=Posed(m.mesh(0,5),pose)
    sleeve=Posed(m.mesh(0,4),pose)
    cell=42
    def grid(box):
        (a,b),(c,d),(e,f)=box
        for x in range(floor(a/cell),floor(b/cell)+1):
            for y in range(floor(c/cell),floor(d/cell)+1):
                for z in range(floor(e/cell),floor(f/cell)+1):
                    yield x,y,z
    case={}
    for j,v,box in prepared(metal,6364,12751):
        for loc0 in grid(box):case.setdefault(loc0,{})[j]=(v,box)
    hits={}
    for i,p,b in prepared(sleeve,0,sleeve.p.count):
        test={}
        for loc0 in grid(b):test.update(case.get(loc0,{}))
        for j,(q,c) in test.items():
            if any(lo1>hi2 or lo2>hi1 for (lo1,hi1),(lo2,hi2)in zip(b,c)):continue
            outcome=proper(p,q)
            assert outcome is not None
            if outcome:
                tag=dominant(sleeve,i)+" / "+dominant(metal,j)
                hits.setdefault(tag,[]).append((i,j))
    r["dominant_bone_groups"]={k:{"count":len(v),"samples":v[:5]}for k,v in hits.items()}
    print(r["dominant_bone_groups"])
    (HERE/"motion45_sleeve.json").write_text(json.dumps(r,indent=1),encoding="utf-8")


if __name__=="__main__":run()
