"""Check six arm samples and the grip with the new motion. No previous trajectory runs."""
from motion0b import *
from bearing import cases,sheets,weights,normalize,signed,gap
from echo_second import loc,grip


def run():
    e=Model("B")
    path=root/"wrist120.json"
    raw=json.loads(path.read_bytes())
    keymat={k:[raw[k][j]for j in e.joints]for k in ("282","hit","seal","release","894")}
    _,keymat["1099"],rest,source=read(e,1099)
    p=e.mesh()
    out={"source":stamp(path),"impact":source,"glb":e.stamp,"samples":{}}
    wb=weights(p)
    moving={i for i,row in wb.items()if any(k!="prop_socket.L"for k,v in row)}
    dynamic=[(j,t)for j,t in enumerate(p.triangles())if 11023<=t[0]<13622 and any(i in moving for i in t)]
    hull={lo:list(sheets(e.mesh(0,pi),lo,hi)) for pi,lo,hi in cases}
    support=[]
    for k,(lo,hi) in enumerate(zip(grip,grip[1:])):
        sign=-1 if k==4 else 1
        face=12.481 if k==4 else 9.519
        support.extend(i for i in range(lo,hi)if loc(p.point(i))[1]>=-130 and sign*loc(p.point(i))[2]<face+1)
    assert len(support)==129 and all(wb[i]==(('prop_socket.L',1.),)for i in support)
    for name,pose in keymat.items():
        state=out["samples"][name]={}
        for side in ("LR"if name=="1099"else "R"if name in ("seal","release")else "L"):
            o=state[side]=joints(e,pose,rest,side)
            w=o["skin"]=wrist(p,Posed(p,pose),side)
            print(name+side,"angle",round(o["elbow_angle"],2),"shift",round(o["wrist_shift"],2),
                  "extension",round(o["lower"]-o["rest_lower"],3),
                  "link",max(x["ratio"][-1]for x in w["links"]),"area",w["face_area_ratio"],
                  "cross",len(w["transverse"]),flush=True)
        posed=Posed(p,normalize(e,pose))
        body=[]
        for j,t in dynamic:
            pts=[loc(posed.point(i))for i in t]
            body.append((j,pts,tuple((min(a),max(a))for a in zip(*pts))))
        palm=signed([row for row in body if row[2][2][1]<0])
        state["supports"]=max(dist(posed.point(i),p.point(i))for i in support)
        state["plate"]={key:collide(body,case)for key,case in hull.items()}
        state["gap"]=gap(palm,signed(hull[2414]))
        print("contact",name,sum(d["crossings"]for d in state["plate"].values()),state["gap"]["directional_gap"],
              state["supports"],flush=True)
    with (root/"window.tsv").open("rt")as f:
        rows=[x for x in csv.DictReader(f,delimiter="\t")if
              int(x["step"]) in (1097,1098,1099,1100) and x["side"]==".R"]
    out["window"]=rows
    out["actual_jump"]={}
    for seat in (0,1):
        for role in ("echo","oath"):
            a,b=(next(row for row in rows if int(row["seat"])==seat and row["role"]==role and int(row["step"])==step)
                 for step in (1098,1099))
            dist0=dist(*[[float(row[k])*1000 for k in ("tx","ty","tz")]for row in (a,b)])
            out["actual_jump"][role+str(seat)]={"tip_delta":dist0,"angle_delta":float(b["angle"])-float(a["angle"])}
    print(out["actual_jump"])
    (HERE/"motion0b_echo.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":run()
