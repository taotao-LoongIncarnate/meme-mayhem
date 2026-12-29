"""Selected current wrist poses, in prop space. No older asset required."""
from motion70 import *
from bearing import cases,sheets,collide,weights,normalize,signed,gap
from echo_second import grip,skin_check,loc


def run():
    m=Model("B")
    poses,rest,src=motion(m)
    p=m.mesh()
    wb=weights(p)
    moving={i for i,row in wb.items()if any(k!="prop_socket.L"for k,v in row)}
    dynamic=[(j,t)for j,t in enumerate(p.triangles())if 11023<=t[0]<13622 and any(i in moving for i in t)]
    cases0={lo:list(sheets(m.mesh(0,pi),lo,hi))for pi,lo,hi in cases}
    out={"motion":stamp(src),"model":m.stamp,"dynamic":len(dynamic)}
    for state in ("light","release","seal","282","894","slide_ex_20","recall_ex_14"):
        posed=Posed(p,normalize(m,poses[state]))
        body=[]
        for j,t in dynamic:
            pts=[loc(posed.point(i))for i in t]
            body.append((j,pts,tuple((min(a),max(a))for a in zip(*pts))))
        palm=signed([row for row in body if row[2][2][1]<0])
        skin={name:collide(body,case)for name,case in cases0.items()}
        check=gap(palm,signed(cases0[2414]))
        out[state]={"plate":skin,"palm_negative_N_to_back":check}
        print(state,sum(d["crossings"]for d in skin.values()),check["directional_gap"])
    (HERE/"motion70_contact.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":
    run()
