"""Focused analysis of 452592d9 only. Reuse earlier math, never run old entry points."""
import motion70 as core
import motion70_view as vis
from motion70_view import *
from motion70_elbow import profile
from micro_probe import triangles
from bearing import cases,sheets,collide,weights,normalize,signed,gap
from echo_second import grip,skin_check,loc
from pathlib import Path
import sys

root=core.root=vis.root=BASE/'.runs/next_fighters/motion/wrist_452592d9'
core.samples={"B":["hit","282","release","seal","894","slide_ex_20","recall_ex_14","light"],
              "M":["594"]}
source=stamp(root/"fighter_motion.gd")
assert source["sha256"]=="452592d99c69e0a5afa2bba3511f1a9d95dbe9f03e0a2fa90cd797eb0897c7fe"


def start(key):
    m=Model(key)
    poses,rest,src=motion(m)
    return m,poses,rest,{"script":source,"asset":m.stamp,"motion":stamp(src),"units":"GLB x 1000"}


def replay_check(key,step,m,pose,rest):
    path=root/("replay_"+step+".json")
    result={"source":stamp(path)}
    # Compare all upper-limb inter-joint distances between the canonical pose and both seats.
    names=[n+"."+s for s in "LR" for n in ("upper_arm","forearm","hand","prop_socket")]
    projected=[scale(transform(pose[m.joints.index(n)],rest[n]),1000)for n in names]
    for seat,x in json.loads(path.read_bytes()).items():
        actor=x[labels[key]]
        test=[scale(actor["j"][n][:3],1000)for n in names]
        ds=[dist(a,b)/dist(c,d)for i,(a,c)in enumerate(zip(test,projected))for b,d in zip(test[:i],projected[:i])if dist(c,d)>50]
        k=median(ds)
        result[seat]={"scale":k,"max_scaled_dist_error":max(abs(dist(a,b)-k*dist(c,d))
            for i,(a,c)in enumerate(zip(test,projected))for b,d in zip(test[:i],projected[:i]))}
    return result


def oath():
    m,poses,rest,r=start("M")
    pose=poses["594"]
    r["replay"]=replay_check("M","594",m,pose,rest)
    r["arm"]=obj=joints(m,pose,rest,"L")
    p=m.mesh()
    sk=Posed(p,pose)
    sk.idx=p.idx
    class Arm:
        def mesh(self):return sk
    a=skin_check(Arm(),7581,8609)
    r["skin_self"]={"crossings":len(a["proper"]),"sample":a["proper"][:2]}
    gauntlet=list(triangles(Posed(m.mesh(0,5),pose),6364,12751))
    source=list(triangles(sk,7581,8609))
    r["skin_vs_armor"]=collide(source,gauntlet)
    upper=[x for x in source if max(p.idx[3*x[0]:3*x[0]+3])<7924]
    r["proximal_skin_vs_armor"]=collide(upper,gauntlet)
    (HERE/"motion45_594.json").write_text(json.dumps(r,indent=1),encoding="utf-8")
    print(r,flush=True)


def echo():
    m,poses,rest,r=start("B")
    p=m.mesh()
    r["replay"]={i:replay_check("B",i,m,poses[i],rest)for i in ("282","894")}
    r["samples"]={}
    for name,side in [("282","L"),("hit","L"),("seal","R"),("release","R"),("894","L")]:
        pose=poses[name]
        o=r["samples"][name+side]=joints(m,pose,rest,side)
        w=o["skin"]=wrist(p,Posed(p,pose),side)
        print(name+side, "shift/side/arm",o["wrist_shift"],o["transverse"],o["lower"],
              "area",w["face_area_ratio"],"link",max(x["ratio"][-1]for x in w["links"]),
              "turn",max(w["turns"]),"chord",min(x["opposite_chords"][0]for x in w["rings"]),
              "crossings",len(w["transverse"]),flush=True)
    (HERE/"motion45_wrist.json").write_text(json.dumps(r,indent=1),encoding="utf-8")
    print(r["replay"],flush=True)


if __name__=="__main__":
    for item in sys.argv[1:]:
        {"oath":oath,"echo":echo}[item]()

