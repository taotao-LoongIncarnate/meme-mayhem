"""Check the current four board surfaces and the five existing fingertip patches."""
from motion45 import *


def run():
    m,poses,rest,r=start("B")
    p=m.mesh()
    wb=weights(p)
    moving={i for i,row in wb.items()if any(k!="prop_socket.L"for k,v in row)}
    dynamic=[(j,t)for j,t in enumerate(p.triangles())if 11023<=t[0]<13622 and any(i in moving for i in t)]
    hull={}
    for pi,lo,hi in cases:
        obj=m.mesh(0,pi)
        w,j=[m.accessor(obj.a[attr])for attr in ('WEIGHTS_0','JOINTS_0')]
        assert all(m.joints[j[h]]=='prop_socket.L'and w[h]==1 for h in range(lo*4,hi*4)if w[h]>0)
        hull[lo]=list(sheets(obj,lo,hi))
    r["dynamic"]=len(dynamic)
    near=[]
    r["supports"]=[]
    for k,(lo,hi) in enumerate(zip(grip,grip[1:])):
        sign=-1 if k==4 else 1
        face=12.481 if k==4 else 9.519
        ids={i for i in range(lo,hi) if loc(p.point(i))[1]>=-130 and sign*loc(p.point(i))[2]<face+1}
        sample=min((sign*loc(p.point(i))[2]-face,i)for i in ids)
        assert all(wb[i]==(('prop_socket.L',1.),) for i in ids)
        r["supports"].append({"near":len(ids),"min":sample})
        near.extend(ids)
    assert len(near)==129
    print("support",r["supports"],flush=True)
    for name,pose in poses.items():
        posed=Posed(p,normalize(m,pose))
        drift=max(dist(posed.point(i),p.point(i))for i in near)
        body=[]
        for j,t in dynamic:
            pts=[loc(posed.point(i))for i in t]
            body.append((j,pts,tuple((min(a),max(a))for a in zip(*pts))))
        palm=signed([row for row in body if row[2][2][1]<0])
        skin={key:collide(body,case)for key,case in hull.items()}
        check=gap(palm,signed(hull[2414]))
        r[name]={"plate":skin,"palm_negative_N_to_back":check,"max_support_drift":drift}
        print(name,sum(d["crossings"]for d in skin.values()),check["directional_gap"],drift,flush=True)
    (HERE/"motion45_contact.json").write_text(json.dumps(r,indent=1),encoding="utf-8")


if __name__=="__main__":
    run()
