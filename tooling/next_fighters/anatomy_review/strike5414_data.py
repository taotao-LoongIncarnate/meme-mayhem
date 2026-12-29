"""Read-only 5414d48c data. All coordinates here are world millimetres except projected x,y."""
import os
for key in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):os.environ[key]="1"
from motion70 import *
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from math import tan, radians
import sys
import numpy as np
root=BASE/".runs/next_fighters/motion/strike_5414d48c"
folder=root/".new"
prior=root.parent/"parry_3c773bfe"/".new"
manifest=json.loads((root/"hashes.json").read_bytes())
assert stamp(root/"fighter_motion.gd")["sha256"]==manifest["visual/fighter_motion.gd"]=="5414d48c195f79f7c9a03d9d85c72d817430bb0a97d35a7216adabb33df13c01"
MODELS["Game"]=BASE/"art/playable/oath_v12/lidfit/oath.glb"
SNAPSHOTS["Game"]="406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797"
assert manifest["fighters/oath.glb"]==SNAPSHOTS["Game"] and manifest["fighters/echo.glb"]==SNAPSHOTS["B"]
labels["Game"]="oath"
def read(lane,n,ver="final"):
    return json.loads((folder/f"{ver}.tsv.{lane}.{n}.json").read_bytes())

def out(path,x):
    (HERE/path).write_text(json.dumps(x,ensure_ascii=False,indent=1),encoding="utf8")

def pair(q,r):
    assert r["oath_seat"]!=q["oath_seat"]
    return max(abs(v*(-1 if j<4 else 1)-y[j])for role in ("oath","echo")for x,y in zip(q[role]["m"],r[role]["m"])for j,v in enumerate(x))

def joint(q,last,k,s):
    j=q[k]["j"]
    prior=last[k]["j"]
    a,e,b=[name+"."+s for name in ("upper_arm","forearm","hand")]
    u,v,w=[j[i][:3] for i in (a,e,b)]
    def delta(name):
        old=prior[name]
        cur=j[name]
        return [1000*dist(cur[:3],old[:3]),dist(cur[3:],old[3:]),1000*dist(sub(cur[:3],j["root"][:3]),sub(old[:3],prior["root"][:3]))]
    return {"elbow":delta(e),"hand":delta(b),"upper_lower":[1000*dist(u,v),1000*dist(v,w)],"angle":angle(sub(u,v),sub(w,v))}
def joints_report():
    res={"source":manifest,"provenance":{},"keys":"elbow and hand [world mm, screen px, root-relative mm], upper_lower mm, angle deg",
       "defense":{},"series":{}}
    for n in (1090,1099):
        for s in range(2):
            f="trajectory.tsv.%d.%d.json"%(n,s)
            a,b=[json.loads((d/f).read_bytes())for d in (folder,prior)]
            res["defense"][f]={"equal":a==b,"new":stamp(folder/f),"old":stamp(prior/f)}
    for lane,a,b,k,s in (("wall_0_0",8,32,"oath","L"),("throw_0_40",8,12,"oath","L"),
        ("light_0_30",1,9,"echo","R"),("light_0_31",1,9,"echo","R")):
        result=res["series"][lane]={}
        for n in range(a,b+1):
            ls=[lane,lane.replace("_0_","_1_")]
            q,r=[read(l,n)for l in ls]
            t=joint(q,read(lane,n-1),k,s)
            if "light" in lane:t["other"]=joint(q,read(lane,n-1),"oath","L")
            t["mirror"]=pair(q,r)
            t["time"]=q["step"]
            t["freeze"]=q["freeze"]
            t["hp"]=[q[o]["hp"]for o in ("oath","echo")]
            t["gap_mm"]=1000*q["gap"]
            for l in ls:
                f=f"final.tsv.{l}.{n}.json";res["provenance"][f]=stamp(folder/f)
            if all((folder/f"original.tsv.{lane}.{i}.json").exists()for i in (n,n-1)):
                prev,cur=[read(lane,i,"original")for i in (n-1,n)]
                t["control"]=joint(cur,prev,k,s)
            result[n]=t
            print(lane,n,round(t["angle"],1),*[round(v,1)for v in t["elbow"]],round(t["hand"][1],1),"mirror",t["mirror"],round(t.get("control",{}).get("elbow",[-1])[0],1))
    out("strike5414_steps.json",res)

# The original project skinning convention. Use small primitives and no parallel workers.
class Source:
    def __init__(self):
        self.m={r:Model(k)for k,r in (("Game","oath"),("B","echo"))}
        self.parts={}
        for role,m in self.m.items():
            for n in range(7):
                p=m.mesh(0,n)
                v=np.asarray(p.pos).reshape(-1,3)
                f=np.asarray(p.idx).reshape(-1,3)
                w,j=[np.asarray(m.accessor(p.a[k])).reshape(-1,4)for k in ("WEIGHTS_0","JOINTS_0")]
                self.parts[role,n]=p,v,f,w,j
    def pose(self,q):
        actors={r:np.array(q[r]["m"]).reshape(-1,3,4)for r in self.m}
        vr={}
        for key,(p,v,f,w,j) in self.parts.items():
            role,pi=key
            assert self.m[role].joints==q[role]["names"]
            m=actors[role]
            pts=np.zeros(v.shape)
            for k in range(4):
                active=np.where(w[:,k]>0)[0]
                mm=m[j[active,k]]
                pts[active]+=(np.einsum("ijk,ik->ij",mm[:,:,:3],v[active])+mm[:,:,3])*w[active,k,None]
            vr[key]=pts*1000.
        return vr
    def verify(self,q):
        vr=self.pose(q)
        for key,(p,v,f,w,j)in self.parts.items():
            role,pi=key
            u=Posed(p,[columns(t)for t in q[role]["m"]])
            assert max(dist(u.point(i),vr[key][i])for i in range(0,len(v),659))<1e-6

def projector(q):
    cam=np.array(q["camera"]).reshape(3,4)
    focal=360/tan(radians(q["fov"]/2))
    def project(v):
        camlocal=(v-cam[:,3]*1000)@np.linalg.inv(cam[:,:3]).T
        z=-camlocal[:,2]
        return np.stack((640+focal*camlocal[:,0]/z,360-focal*camlocal[:,1]/z,z),axis=1)
    samples=np.array([j for k in ("oath","echo")for j in q[k]["j"].values()])
    delta=np.linalg.norm(project(samples[:,:3]*1000)[:,:2]-samples[:,3:],axis=1).max()
    assert delta<.005,delta
    return project,float(delta)

if __name__=="__main__":
    joints_report()
    q=read("wall_0_0",10)
    a=Source()
    a.verify(q)
    print("camera px residual",projector(q)[1])
