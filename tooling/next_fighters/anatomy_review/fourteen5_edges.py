"""Low-memory, selected transverse slabs only. Report intersecting pairs and sharp edges."""
from fourteen5 import *
from echo_second import proper
from math import floor,acos,degrees,dist
from collections import Counter
slabs=[(33,36),(40,44),(55,59),(77,86),(86,94),(107,112),(119,125),(138,143),(171,176),(185,192)]


def run():
    m=Model("14v5")
    report={"glb":m.stamp,"ranges":slabs}
    for side,(arm,nails,s) in sides.items():
        xx,_=frame(m,side)
        p=m.mesh(arm)
        rows=report[side]=[]
        coord=array("d")
        for i in range(p.count):coord.extend(xx(p.point(i)))
        def pt(i):return tuple(coord[3*i:3*i+3])
        pending=[array("I")for _ in slabs]
        for j,(a,b,c) in enumerate(p.triangles()):
            x=(coord[3*a],coord[3*b],coord[3*c])
            lo,hi=min(x),max(x)
            if lo>192 or hi<33:continue
            for k,(m0,n0) in enumerate(slabs):
                if hi>=m0 and lo<=n0:pending[k].append(j)
        for slab,ids in zip(slabs,pending):
            grid={}
            edges={}
            hits=[]
            fail=total=0
            sharp=[]
            for j in ids:
                inds=tuple(p.idx[3*j:3*j+3])
                xyz=[pt(i)for i in inds]
                a,b,c=xyz
                v=cross(sub(b,a),sub(c,a))
                if hypot(*v)<1e-8:continue
                normal=norm(v)
                for i,i2 in zip(inds,inds[1:]+inds[:1]):
                    key=(min(i,i2),max(i,i2))
                    if key in edges:
                        other,normal0=edges.pop(key)
                        u=dot(normal0,normal)
                        sharp.append((degrees(acos(min(1,max(-1,u)))),dist(pt(i),pt(i2)),j,other,i,i2))
                    else:edges[key]=(j,normal)
                box=tuple((min(q),max(q))for q in zip(*xyz))
                tiles=[range(floor(x/3),floor(y/3)+1)for x,y in box]
                checked=set()
                for x in tiles[0]:
                    for y in tiles[1]:
                        for z in tiles[2]:
                            bucket=grid.setdefault((x,y,z),[])
                            for k,q,idx,box1 in bucket:
                                if k in checked:continue
                                checked.add(k)
                                if any(i in idx for i in inds):continue
                                if any(low>stop or high<start for (low,high),(start,stop)in zip(box,box1)):continue
                                total+=1
                                status=proper(xyz,q)
                                if status is None:fail+=1
                                if status:hits.append((j,k))
                            bucket.append((j,xyz,inds,box))
            sharp.sort(reverse=True)
            row={"slab":slab,"faces":len(ids),"crossings":len(hits),"sample":hits[:5],"tested":total,
                 "degenerate":fail,"max_dihedral":sharp[:3],"over35":sum(row[0]>=35 for row in sharp)}
            rows.append(row)
            print(side,slab,len(ids),len(hits),fail,round(sharp[0][0],1),row["over35"],flush=True)
            del grid,edges,sharp
    (HERE/"fourteen_edges_fa527020.json").write_text(json.dumps(report,indent=1),encoding="utf-8")


if __name__=="__main__":run()
