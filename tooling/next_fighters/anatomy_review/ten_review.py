"""Read-only 61156fb1 audit, using the original CPU pose, projection and closed-glove checks."""
from eight_review import *
from eight_fingers import classify
from functools import lru_cache
CANDIDATE="61156fb15b6650b76781ce4dbb3d1a2b9c0b69e08d840388e89dd213f4dad57c"
PR=lab/"review_tenth"
PLEDGE,RUSH="oath.combo-pledge","oath.combo-rush"
LIGHT,SWEEP="lightnext","sweepnext"
series10={PLEDGE:range(184,204),RUSH:range(184,204),LIGHT:[200,201,*range(207,218)],SWEEP:range(195,227)}
@lru_cache(None)
def cert(lane):
    d=json.loads((PR/(lane+".json")).read_bytes())
    versions(d,json.loads((PR/"hashes.json").read_bytes()),stamp(PR/"fighter_motion.gd")["sha256"])
    require(d["motion"]==CANDIDATE,"mismatched 61156fb1 motion")
    return d

def both(lane,t):
    idx=cert(lane)
    meta=[];qs=[]
    for s in (0,1):
        if lane.startswith("oath."):
            name="style10.tsv.%s.oath.%s%s.json"%(lane,t,".flip"if s else"")
            require(idx["paths"][str(t)][s]=="../.new/"+name,"unexpected path")
        else:name=f"tenth.tsv.{lane}_{s}_0.{t}.json"
        blob=(raw/name).read_bytes()
        q=json.loads(blob);sh=hashlib.sha256(blob).hexdigest()
        check_pose(q,s,t,sh,idx["rows"][str(t)][s])
        meta.append([name,sh]);qs.append(q)
    require(pair(*qs)==0,"unequal matrices, split sample")
    for role in ("echo","oath"):
        require(qs[0][role]["names"]==qs[1][role]["names"],"joint order differs")
        for k in ("state","frame","hp"):require(qs[0][role][k]==qs[1][role][k],"state mismatch")
    return qs,meta

def certify():
    before=json.loads((HERE/"eight_52d97713_identity.json").read_bytes())
    wall=cert("wall")
    require(before["oath"]==wall["oath"] and before["echo"]==wall["echo"],"stale prior models")
    record={"motion":CANDIDATE,"models":{k:wall[k] for k in ("oath","echo")},"prior":before["new"],"equal_wall":{},"changed":{},"samples":{}}
    for n in range(184,227):
        pair10=[hashlib.sha256((raw/f"tenth.tsv.wall_{s}_0.{n}.json").read_bytes()).hexdigest()for s in (0,1)]
        require(pair10==wall["rows"][str(n)]==before["actual_pair_hashes"][str(n)],"wall changed")
        record["equal_wall"][n]=pair10
    for lane,times in series10.items():
        if lane in (LIGHT,SWEEP):
            old=json.loads((lab/"review_eighth"/(lane+".json")).read_bytes())
            require(old["motion"]==before["new"],"wrong baseline")
            diff=[int(k)for k,z in cert(lane)["rows"].items()if old["rows"][k]!=z]
            require(set(diff)==set(times),"unexpected changed steps")
            record["changed"][lane]=diff
        previous=None
        for n in times:
            qs,meta=both(lane,n);a=qs[0]
            data=record["samples"][f"{lane}_{n}"]={"files":meta,"mirror":pair(*qs),"camera_fit_px":[projector(q)[1]for q in qs],
               "states":[[a[r][k]for k in ("state","frame","hp")] for r in ("oath","echo")],"freeze":a["freeze"],"gap":a["gap"]}
            if previous and a["step"]==previous["step"]+1:
                data["joint_delta"]={r+s:joint(a,previous,r,s)for r,s in (("oath","L"),("oath","R"),("echo","R"))}
            previous=a
        print(lane,len(times),"pairs",flush=True)
    out("ten_61156fb1_identity.json",record)

def groups(src,vr):
    out0={}
    for role,pi in [("oath",0),("oath",5),("oath",6),("echo",0),("echo",1),("echo",2),("echo",3),("echo",4)]:
        key=role,pi
        p,v,f,w,j=src.parts[key]
        labels=np.array(p.model.joints)[j[np.arange(len(j)),w.argmax(1)]]
        def loc(name,mask):
            out0[name]=vr[key][f[mask]]
        def full(name,lo,hi):loc(name,(f.min(1)>=lo)&(f.max(1)<hi))
        if role=="oath":
            if pi==0:loc("ownface",np.isin(labels,["head","jaw"])[f].any(1))
            if pi==6:
                full("glove",7378,14550)
                full("core",7378,9841)
                full("right",14550,16735)
            if pi==5:full("metal",6364,12751)
        elif pi==0:
            full("hand",8680,11023)
            full("grip",11023,len(v))
            loc("head",np.isin(labels,["head","jaw"])[f].any(1))
            loc("neck",np.isin(labels,["chest","neck"])[f].any(1))
        elif pi==1:loc("eyes",np.isin(labels,["head","jaw"])[f].any(1))
        elif pi==2:
            full("nails",16995,17240)
            loc("hair",np.isin(labels,["head","hair.L","hair.R"])[f].any(1))
        elif pi==3:loc("lens",(labels=="head")[f].any(1))
        elif pi==4:
            front=(np.abs(v[:,0])<=.16)&(v[:,1]>=1.54)&(v[:,1]<=1.81)&(v[:,2]>.128)&(labels=="head")
            loc("rim",front[f].any(1))
            loc("side",(labels=="head")[f].any(1)&~front[f].any(1))
    return out0

def scan(src,lane,n,focus=False):
    qs,meta=both(lane,n);q=qs[0]
    v=src.pose(q)
    g=groups(src,v)
    d={"files":meta,"cuts":{},"closest_bounds":{}}
    lines={}
    ext={k:(ar.reshape(-1,3).min(0),ar.reshape(-1,3).max(0))for k,ar in g.items()}
    for a in ("glove","right","metal","ownface"):
        for b in ("head","neck","eyes","lens","rim","side","hair","hand","nails","grip"):
            label=a+"_"+b
            alo,ahi=ext[a];blo,bhi=ext[b]
            if ((alo>bhi)|(blo>ahi)).any():continue
            inter=crossing(g[a],g[b])
            if len(inter):
                lines[label]=inter;d["cuts"][label]=len(inter)
    if focus:
        for b in ("head","lens","rim","side","hand"):
            d["closest_bounds"][b]=bounds(g["glove"].reshape(-1,3),g[b].reshape(-1,3))
        for a in ("glove","metal"):
            d["closest_bounds"][a+"_head"]=bounds(g[a].reshape(-1,3),g["head"].reshape(-1,3))
    return d,lines,qs,g,v

if __name__=="__main__":
    certify()
    src=Source();src.verify(both(PLEDGE,186)[0][0])
    result={"motion":CANDIDATE,"results":{}}
    first=[(lane,n)for n in (186,185,187)for lane in (PLEDGE,RUSH)]+[(LIGHT,211),(LIGHT,216),(SWEEP,204),(SWEEP,224)]
    all0=[(lane,n)for lane,times in series10.items() for n in times]
    for lane,n in first+[a for a in all0 if a not in first]:
        d,lines,qs,g,v=scan(src,lane,n,(lane,n)in first)
        result["results"][lane+"_"+str(n)]=d
        print(lane,n,d["cuts"],{k:[round(x,1)for x in z]for k,z in d["closest_bounds"].items()},flush=True)
        if (lane,n)==first[-1] or n in (203,217,226):out("ten_61156fb1_cuts.json",result)
    out("ten_61156fb1_cuts.json",result)
