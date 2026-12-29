"""Use selected packed 0bc7df61 trajectory samples in the actor reference frame."""
from motion70_view import *
from motion70_elbow import profile
from bearing import collide
from micro_probe import triangles
from math import floor
from hashlib import sha256
import csv,sys
root=BASE/".runs/next_fighters/motion/wrist_0bc7df61"
trace=root/".new"
expected=json.loads((root/"hashes.json").read_bytes())
assert stamp(root/"fighter_motion.gd")["sha256"]==expected["visual/fighter_motion.gd"]=="0bc7df610dc07cf05511cc78dcd5243b7f75df870de4aa3554b0d25b19885175"
steps=[594,602,604,607,609,1099]


def read(m,step,seat=0):
    path=trace/("trajectory.tsv.%d.%d.json"%(step,seat))
    data=path.read_bytes()
    r=json.loads(data)
    assert r["step"]==step and r["oath_seat"]==seat
    ctx=r[labels[m.key]]
    assert list(ctx["names"])==list(m.joints)
    q=inverse(columns(ctx["skeleton_to_world"]))
    mats=[mul(q,columns(v))for v in ctx["m"]]
    rest={k:columns(v)[3]for k,v in ctx["rest"].items()}
    error=max(dist(scale(transform(q,ctx["j"][k][:3]),1000),scale(transform(t,rest[k]),1000))
              for k,t in zip(m.joints,mats))
    assert error<.01,error
    return ctx,mats,rest,{"step":step,"seat":seat,"sha256":sha256(data).hexdigest(),"error":error}


def vertex_box(p,tri):
    v=tuple(p.point(i)for i in tri)
    return v,tuple((min(q),max(q))for q in zip(*v))


def extract(p,lo,hi):
    for j,t in enumerate(p.triangles()):
        if lo<=t[0]<hi:
            assert lo<=min(t)and max(t)<hi
            yield j,*vertex_box(p,t)


def check_sheet(hull,orig,lo,hi):
    # Restrict broad phase to the actual joint-dependent box before exact intersections.
    flat=[x for _,_,q in hull for x in [q]]
    bounds=[(min(a for a,b in row),max(b for a,b in row))for row in zip(*flat)]
    pts={i:orig.point(i)for i in range(lo,hi)}
    near=set(i for i,v in pts.items() if all(l-32<=v[k]<=h+32 for k,(l,h) in enumerate(bounds)))
    rows=[]
    for j,t in enumerate(orig.triangles()):
        if not lo<=t[0]<hi:continue
        if all(i not in near for i in t):
            # For coarse faces, a triangle could pass through this box with no nearby corner.
            if any(all(pts[i][k]<l for i in t)or all(pts[i][k]>h for i in t)for k,(l,h) in enumerate(bounds)):continue
        v,b=vertex_box(orig,t)
        if any(x>stop or y<start for (x,y),(start,stop)in zip(b,bounds)):continue
        rows.append((j,v,b))
    return collide(rows,hull)


def oath():
    m=Model("M")
    out={"source":expected,"glb":m.stamp,"samples":{}}
    skin=m.mesh()
    cloth=m.mesh(0,4)
    metal=m.mesh(0,5)
    for step in steps:
        a,mats,rest,r=read(m,step)
        r["state"]=a["state"]
        r["frame"]=a["frame"]
        r["L"]=joints(m,mats,rest,"L")
        r["R"]=joints(m,mats,rest,"R")
        r["hand_tip"]=a["j"]["fist_socket.L"]
        hull=list(extract(Posed(metal,mats),6364,12751))
        r["upper"]=collide(
            [x for x in extract(Posed(skin,mats),7581,8609)if max(skin.idx[3*x[0]:3*x[0]+3])<7924],hull)
        r["twill"]=check_sheet(hull,Posed(cloth,mats),0,cloth.count)
        print(step,r["state"],r["frame"],r["upper"],r["twill"],[round(r[s]["elbow_angle"],3) for s in "LR"],flush=True)
        out["samples"][step]=r
        del hull
    (HERE/"motion0b_arms.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":
    if "oath" in sys.argv:oath()
