"""Local arm measurements only, using the supplied 70a3375c matrices."""
from fitted_review import BASE,MODELS,SNAPSHOTS,Model,HERE,stamp,json,Posed,transform,norm,cross,sub,dot,hypot,inverse,mul
from math import dist,acos,degrees,sqrt
from echo_second import proper
from collections import Counter
from statistics import median

root=BASE/'.runs/next_fighters/motion/wrist_70a3375c'
MODELS["M"]=BASE/"art/playable/oath_v12/fitted/micro/oath.glb"
MODELS["B"]=BASE/"art/playable/echo_v12/bearing/echo.glb"
SNAPSHOTS["M"]="91b0634ce87e86ea3738409ff30dbb46eb1a9161f26e25476adb184fc6e157ad"
SNAPSHOTS["B"]="30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d"
labels={"B":"echo","M":"oath"}
samples={"B":["idle","guard","light","release","seal","hit","282","894","slide_ex_20","recall_ex_14"],
         "M":["282","594","1099","1100"]}
origin={"R":8680,"L":11023}


def columns(v):
    return tuple(tuple(v[i::4])for i in range(4))


def scale(p,s):
    return tuple(x*s for x in p)


def mean(v):
    return tuple(sum(x)/len(x)for x in zip(*v))


def angle(v,u):
    return degrees(acos(min(1,max(-1,dot(norm(v),norm(u))))))


def geometry(tri):
    return cross(sub(tri[1],tri[0]),sub(tri[2],tri[0]))


def stats(row):
    x=sorted(row)
    return [round(t,4) for t in (x[0],x[int(.05*len(x))],median(x),x[int(.95*len(x))],x[-1])]


def motion(m):
    src=root/("wrist120.json"if m.key=="B"else "oath_motion.json")
    all_transforms=json.loads(src.read_bytes())
    poses={n:[all_transforms[n][j]for j in m.joints]for n in samples[m.key]}
    world=next(iter(json.loads((root/"replay_282.json").read_bytes()).values()))[labels[m.key]]
    rest={key:columns(row)[3]for key,row in world["rest"].items()}
    return poses,rest,src


def joints(m,pose,rest,side):
    names=[name+"."+side for name in ("upper_arm","forearm","hand","prop_socket")]
    u,f,w,b=[pose[m.joints.index(name)]for name in names]
    rest_u,rest_f,rest_w,rest_b=[rest[name]for name in names]
    U,F,W,B=[scale(transform(mat,rest[n]),1000)for mat,n in zip((u,f,w,b),names)]
    W0=scale(transform(f,rest_w),1000)
    E=scale(transform(u,rest_f),1000)
    vec=sub(W,W0)
    axis=norm(sub(W0,F))
    along=dot(axis,vec)
    transverse=sub(vec,scale(axis,along))
    return {"shoulder":U,"elbow":F,"wrist":W,"forearm_end":W0,"prop":B,
            "elbow_gap":dist(E,F),"upper":dist(U,F),"lower":dist(F,W),
            "rest_lower":dist(rest_f,rest_w)*1000,"wrist_shift":hypot(*vec),
            "axial":along,"transverse":hypot(*transverse),
            "elbow_angle":angle(sub(U,F),sub(W,F))}


def wrist(p,posed,side):
    """First 7 authored 40-vertex rings. Compare neighboring ring spans."""
    lo=origin[side]
    def rings(part):
        return [[part.point(lo+40*k+j)for j in range(40)]for k in range(7)]
    def widths(row):
        return [dist(row[i], row[i+20])for i in range(20)]
    old=rings(p)
    now=rings(posed)
    ctr=[mean(r)for r in now]
    out={"rings":[{"center":mean(r),"opposite_chords":stats(widths(r))}for r in now]}
    lengths=[]
    for i in range(6):
        r=[dist(u,v)for u,v in zip(now[i],now[i+1])]
        q=[dist(u,v)for u,v in zip(old[i],old[i+1])]
        rat=[x/y for x,y in zip(r,q)]
        lengths.append({"span":stats(r),"ratio":stats(rat),"longest":rat.index(max(rat)),
            "center_span":dist(ctr[i],ctr[i+1]),"old_center_span":dist(mean(old[i]),mean(old[i+1]))})
    out["links"]=lengths
    out["turns"]=[angle(sub(b,a),sub(c,b))for a,b,c in zip(ctr,ctr[1:],ctr[2:])]
    areas=[]
    tri=[]
    for j,t in enumerate(p.triangles()):
        if min(t)<lo or max(t)>=lo+7*40 or max(t)<lo+40:continue
        vv=[posed.point(i)for i in t]
        areas.append((hypot(*geometry(vv))/hypot(*geometry([p.point(i)for i in t])),j))
        box=tuple((min(q),max(q))for q in zip(*vv))
        tri.append((j,vv,box,set(t)))
    tested=0
    crossers=[]
    for k,(j,pts,((a,b),(c,d),(e,f)),ids) in enumerate(tri):
        for l,q,((x,y),(s,t),(u,v)),js in tri[:k]:
            if a>y or b<x or c>t or d<s or e>v or f<u or ids&js:continue
            tested+=1
            if proper(pts,q):crossers.append([j,l])
    out["face_area_ratio"]=stats([a for a,_ in areas])
    out["min_max_area_face"]=[min(areas),max(areas)]
    out["tested"]=tested
    out["transverse"]=crossers
    return out


def run():
    out={"motion":json.loads((root/"hashes.json").read_bytes()),"units":"GLB x 1000",
         "stats":"min, p05, median, p95, max"}
    for key in ("B","M"):
        m=Model(key)
        poses,rest,src=motion(m)
        p=m.mesh()
        rec=out[key]={"model":m.stamp,"matrices":stamp(src),"samples":{}}
        for mid,pose in poses.items():
            frame=rec["samples"][mid]={}
            posed=Posed(p,pose)
            for side in ("L","R"):
                obj=frame[side]=joints(m,pose,rest,side)
                if key=="B":
                    w=obj["skin"]=wrist(p,posed,side)
                    print(mid,side,"wrist/lat",round(obj["wrist_shift"],2),round(obj["transverse"],2),
                     "ratios",round(max(s["ratio"][-1]for s in w["links"]),2),
                     "turn",round(max(w["turns"]),1),"area",w["face_area_ratio"],
                     "chord",round(min(s["opposite_chords"][0]for s in w["rings"]),1),
                     "self",len(w["transverse"]))
        del p,m,posed,poses
    (HERE/"motion70.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":
    run()
