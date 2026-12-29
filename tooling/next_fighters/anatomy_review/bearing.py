"""Echo palm change only. Static and large wrist self-intersection tests stay separate."""
from echo_second import MODELS,SNAPSHOTS,Model,loc,HERE,stamp,json,grip,proper,sheets
from fitted_review import BASE,inverse,mul,mats,Posed,ID
from contacts12 import gap,turn
from collections import Counter
from hashlib import sha256

MODELS['EB']=MODELS['E12'].parent/'bearing/echo.glb'
SNAPSHOTS['EB']='30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d'
trace=BASE/'.runs/next_fighters/pose_review/run-20261227-152609-100837/poses.json'
cases=((1,2414,2582),(2,18970,19138),(2,19138,19306),(4,5993,6161))


def normalize(m,matrices):
    axis=inverse(matrices[m.joints.index('prop_socket.L')])
    return [mul(axis,t)for t in matrices]


def weights(p):
    m=p.model
    w,j=[m.accessor(p.a[attr])for attr in ('WEIGHTS_0','JOINTS_0')]
    return {i:tuple(sorted((m.joints[j[h]],w[h])for h in range(4*i,4*i+4)if w[h]>0))
            for i in range(11023,13622)}


def motions(m,report):
    path=m.path.parent/'live_motion.json'
    data=json.loads(path.read_bytes())
    report["motion"]=stamp(path)
    for k in ("seal","release","ninth"):
        yield k,normalize(m,[data[k][j]for j in m.joints])
    raw=trace.read_bytes()
    report["894_trace"]={"source":str(trace.relative_to(BASE)),"sha256":sha256(raw).hexdigest()}
    match=b'"step":894}'
    while match in raw:
        i=raw.index(match)+len(match)
        rec=json.loads(raw[raw.rfind(b'{"actors":',0,i):i])
        actor=next(w for w in rec["actors"]if w["id"]=="echo")
        assert actor["move"]=="ninth"
        mat,error=mats(m,actor["skeletons"][0])
        name="894_mirror"if rec["mirror"]else "894"
        report["894_trace"][name+"_rest_error"]=error
        yield name,normalize(m,mat)
        raw=raw[i:]


def collide(hand,case):
    actual=[]
    count=0
    for i,p,((x,y),(s,t),(u,v))in hand:
        for j,q,((a,b),(c,d),(e,f)) in case:
            if x>b or y<a or s>d or t<c or u>f or v<e:continue
            count+=1
            r=proper(p,q)
            assert r is not None
            if r:actual.append((i,j))
    return {"candidates":count,"crossings":len(actual),"sample":actual[:2]}


def signed(pts):
    return [(box,q,turn(*q),idx)for idx,q,box in pts if abs(turn(*q))>1e-8]


def run():
    old,m=Model("E12"),Model("EB")
    a,p=old.mesh(),m.mesh()
    assert a.idx==p.idx and a.pos==p.pos and m.joints==old.joints
    before,after=weights(a),weights(p)
    changed={i for i in after if before[i]!=after[i]}
    moving={i for i in after if any(b!='prop_socket.L' for b,w in before[i]+after[i])}
    assert len(changed)==27 and max(changed)<grip[0]
    assert all({j for j,w in before[i]+after[i]}=={"hand.L","prop_socket.L"}for i in changed)
    out={"source":m.stamp,"comparison":old.stamp,"changed":sorted(changed)}
    hull={}
    for pi,lo,hi in cases:
        obj=m.mesh(0,pi)
        prev=old.mesh(0,pi)
        assert obj.idx==prev.idx and obj.pos[lo*3:hi*3]==prev.pos[lo*3:hi*3]
        w,j=[m.accessor(obj.a[attr])for attr in ('WEIGHTS_0','JOINTS_0')]
        assert all(m.joints[j[h]]=='prop_socket.L'and w[h]==1 for h in range(lo*4,hi*4)if w[h]>0)
        hull[lo]=list(sheets(obj,lo,hi))
    body={j:t for j,t in enumerate(p.triangles())if 11023<=t[0]<13622}
    dynamic={j for j,t in body.items() if any(i in moving for i in t)}
    active={j for j,t in body.items() if any(i in changed for i in t)}
    out["dynamic_faces"],out["pad_faces"]=len(dynamic),len(active)
    out["support"]=[]
    for k,(lo,hi) in enumerate(zip(grip,grip[1:])):
        sign=-1 if k==4 else 1
        face=12.481 if k==4 else 9.519
        near={i for i in range(lo,hi) if loc(p.point(i))[1]>=-130 and sign*loc(p.point(i))[2]<face+1}
        sample=min((sign*loc(p.point(i))[2]-face,i)for i in near)
        assert near and all(after[i]==(('prop_socket.L',1.),)for i in near)
        out["support"].append({"near_1_vertices":len(near),"gap_at_vertex":sample})
    print("pad and support",len(active),len(dynamic),out["support"])
    back=signed(hull[2414])
    for name,mat in motions(m,out):
        result=out[name]={}
        for label,part in (("old",a),("new",p)):
            indices=active if label=="old"else dynamic
            posed=Posed(part,mat)
            tris=[]
            for j in sorted(indices):
                xyz=[loc(posed.point(i))for i in body[j]]
                tris.append((j,xyz,tuple((min(q),max(q))for q in zip(*xyz))))
            result[label]={"case":{k:collide(tris,b)for k,b in hull.items()},
                           "pad_to_back":gap(signed([q for q in tris if q[0] in active]),back)}
        print(name,[(k,sum(r["crossings"]for r in value["case"].values()),value["pad_to_back"]["directional_gap"])for k,value in result.items()])
    assert set(["894","894_mirror"])<=set(out)
    (HERE/"bearing_30107a1d.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":
    run()
