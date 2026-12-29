"""Compare e5504d66 against the 0bc7df61 trajectory measurements, selected steps only."""
import motion0b as arm
from motion0b_contact import *
baseline=root
root=BASE/".runs/next_fighters/motion/counter_e5504d66"
trace=arm.trace=root/".new"
expected=json.loads((root/"hashes.json").read_bytes())
assert stamp(root/"fighter_motion.gd")["sha256"]==expected["visual/fighter_motion.gd"]=="e5504d6692904756589d7f1236eba8c139b08fded95af0c3454e97327f0ea6b7"
MODELS["Game"]=BASE/"art/playable/oath_v12/lidfit/oath.glb"
SNAPSHOTS["Game"]="406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797"
labels["Game"]="oath"
steps=(1096,1097,1098,1099,1100,1109,1110,1111,1112)
unique=(1096,1097,1098,1099,1110,1111,1112)


def get(step,seat=0):
    return json.loads((trace/("trajectory.tsv.%d.%d.json"%(step,seat))).read_bytes())


def compatible():
    m,a=Model("Game"),Model("M")
    record={"game":m.stamp,"trajectory":a.stamp}
    assert m.joints==a.joints
    for ix in [0,4,5,6]:
        u,v=m.mesh(0,ix),a.mesh(0,ix)
        assert len(u.idx)==len(v.idx) and u.count==v.count
        def lid(i):return ix==0 and (5191<=i<5346 or 5634<=i<5789)
        idxdiff=[(i,j)for i,j in zip(u.idx,v.idx) if i!=j]
        assert all(lid(i)and lid(j)for i,j in idxdiff)
        counts={}
        for name in ("WEIGHTS_0","JOINTS_0"):
            left,right=m.accessor(u.a[name]),a.accessor(v.a[name])
            check0=[i for i in range(u.count)if left[4*i:4*i+4]!=right[4*i:4*i+4]]
            assert all(lid(i)for i in check0)
            counts[name]=len(check0)
        changed=[k for k in range(u.count)if u.pos[k*3:k*3+3]!=v.pos[k*3:k*3+3]]
        assert all(ix==0 and (5191<=k<5346 or 5634<=k<5789)for k in changed)
        record[ix]={"count":u.count,"changed_points":len(changed),"index_changes":idxdiff,"channels":counts,
                    "first":min(changed,default=None),"last":max(changed,default=None)}
    print(record,flush=True)
    return record


def frames(out):
    for folder in (baseline,root):
        path=folder/".new/trajectory.tsv.elbows.tsv"
        rows=[]
        with path.open("rt")as f:
            for r in csv.DictReader(f,delimiter="\t"):
                if r["role"]=="oath"and r["side"]==".L"and 1089<=int(r["step"])<=1115:rows.append(r)
        out[folder.name]={"frame_source":stamp(path),"entry_exit":rows}
    out["wrist120_same"]=stamp(root/"wrist120.json")["sha256"]=="44b2472cc8f7c912d6fa0f497bb1d815f96d6489302c291969f042ab028441f6"


def run():
    out={"source":expected,"compatible":compatible()}
    frames(out)
    m=Model("Game")
    skin=m.mesh()
    cloth=m.mesh(0,4)
    metal=m.mesh(0,5)
    results=out["poses"]={}
    for step in steps:
        a,pose,rest,r=read(m,step,0)
        b,pose2,rest2,r2=read(m,step,1)
        r["mirror"]=r2
        r["delta_bone_matrix"]=max(abs(x-y)for aa,bb in zip(pose,pose2)for w,t in zip(aa,bb)for x,y in zip(w,t))
        r["state"]=a["state"]
        r["frame"]=a["frame"]
        r["L"]=joints(m,pose,rest,"L")
        r["R"]=joints(m,pose,rest,"R")
        r["tip"]=a["j"]["fist_socket.L"]
        r["elbow"]=a["j"]["forearm.L"]
        r["mirror_tip"]=b["j"]["fist_socket.L"]
        r["mirror_elbow"]=b["j"]["forearm.L"]
        if step in unique:
            hull=list(extract(Posed(metal,pose),6364,12751))
            r["upper"]=collide([x for x in extract(Posed(skin,pose),7581,8609)if max(skin.idx[3*x[0]:3*x[0]+3])<7924],hull)
            r["twill"]=check_sheet(hull,Posed(cloth,pose),0,cloth.count)
            print(step,round(r["L"]["elbow_angle"],2),"upper",r["upper"],"twill",r["twill"],"mirror",r["delta_bone_matrix"],flush=True)
            del hull
        else:
            r["stationary"]=a["m"]==get(1099)["oath"]["m"]and b["m"]==get(1099,1)["oath"]["m"]
            print(step,"freeze unchanged",r["stationary"],flush=True)
        results[step]=r
    (HERE/"counter_e55_arms.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":run()
