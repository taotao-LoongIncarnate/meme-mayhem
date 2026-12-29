"""Verified sample reader and selected palm checks for 52d97713. Keep the older observations intact."""
from return_review import *
import csv
from functools import lru_cache
codes={"first":"a2b44f01337b1115ba54dee6ae87081c00560913b845dd0ce79b7a27ebc2d40d",
       "sixth":"25aae6aa1f96b0344e2c7299fad3892abd1c6088fcaee72ed8aa7e4462bffb0a",
       "seventh":"edc6884b3c7e76ebb78ed7f24d66c85c1756d012f5cda9ecd207580ae024d398",
       "eighth":"52d977132a92420d2c80650df52d9c1462657d3e852626d089438217dbc1eac4"}
@lru_cache(None)
def table(ver):
    cert=archive(ver)
    require(cert["motion"]==codes[ver],"motion version")
    rows={}
    fn=lab/(ver+"_index.tsv")
    with fn.open(encoding="utf-8-sig")as f:
        for row in csv.DictReader(f,delimiter="\t"):
            key=row["name"],int(row["step"])
            assert key not in rows
            rows[key]=row
    return rows

def two(lane,t,ver="eighth"):
    pair0=[];meta=[]
    for s in (0,1):
        row=table(ver)[f"{lane}_{s}_0",t]
        name=f"{ver}.tsv.{lane}_{s}_0.{t}.json"
        require(name==row["filename"],"wrong lane")
        contents=(raw/name).read_bytes()
        sh=hashlib.sha256(contents).hexdigest()
        q=json.loads(contents)
        check_pose(q,s,t,sh,row["sha256"])
        require([q["oath"]["state"],q["echo"]["state"]]==[row["move"],row["state1"]],"state changed")
        require([q["oath"]["frame"],q["echo"]["frame"]]==[int(row["f0"]),int(row["f1"])],"frame changed")
        require(abs(q["gap"]-float(row["gap"]))<1e-8 and q["freeze"]==int(row["freeze"]),"gap or freeze mismatch")
        meta.append([name,sh])
        pair0.append(q)
    require(pair(*pair0)==0,"both poses must be assessed separately")
    return pair0,meta

def compare():
    baseline=json.loads((HERE/"return_a2b44f01_samples.json").read_bytes())["index"]
    c=archive("eighth")
    assert baseline["oath"]==c["oath"]and baseline["echo"]==c["echo"]
    res={"new":c["motion"],"old":baseline["motion"],"oath":c["oath"],"echo":c["echo"],
        "review_source":"return_a2b44f01_samples.json","actual_pair_hashes":{}}
    for t in range(184,227):
        h=[hashlib.sha256((raw/f"eighth.tsv.wall_{s}_0.{t}.json").read_bytes()).hexdigest()for s in (0,1)]
        require(h==c["rows"][str(t)]==baseline["rows"][str(t)],"wall records differ")
        res["actual_pair_hashes"][t]=h
    print("motion",c["motion"],"identical full poses",2*len(res["actual_pair_hashes"]))
    out("eight_52d97713_identity.json",res)

def palm_source():
    src=Source()
    src.parts={k:v for k,v in src.parts.items()if k in (("oath",6),("echo",0))}
    return src

def trial(src,lane,t,ver="eighth",find_depth=False):
    (a,b),meta=two(lane,t,ver)
    v,ix,hand,tri,proj=assess(src,a)
    r,jx,h1,t1,cam1=assess(src,b)
    require(np.array_equal(ix,jx),"hand regions diverge")
    p,_,_,w,j=src.parts["echo",0]
    bones=np.array(p.model.joints)[j[np.arange(len(j)),w.argmax(1)]][8680:11023]
    result={"source":meta,"state":[v["oath"],v["echo"]],"seats":[v,r],"gap_mm":1000*a["gap"],
            "hp":[a[k]["hp"]for k in ("oath","echo")],"face":[a[k]["face"]for k in ("oath","echo")],
            "freeze":a["freeze"],"regions_inside":dict(Counter(bones[ix].tolist()))}
    if len(ix)==0:
        result["separation_bounds_mm"]=bounds(hand,tri.reshape(-1,3))
    else:
        samples=ix if find_depth else np.unique(np.r_[ix[::max(1,len(ix)//80)],ix[ix==10956]])
        depth=nearest(hand[samples],tri)
        imax=int(samples[depth.argmax()])
        x=hand[imax];y=closest(x,tri)
        require(abs(dist(x,y)-dist(h1[imax],closest(h1[imax],t1)))<1e-5,"right and left distances diverge")
        result["deepest_checked"]={"vertex":imax+8680,"region":str(bones[imax]),"all_inside_tested":len(samples)==len(ix),
                "samples":len(samples),"depth":dist(x,y),"point0":x.tolist(),"nearest0":y.tolist(),
                "pixel0":proj(x[None,:])[0,:2].tolist(),"pixel1":cam1(h1[imax,None,:])[0,:2].tolist()}
    return result

def series(src,spec,name):
    out0={"versions":codes,"samples":{}}
    for ver,lane,ticks in spec:
        for n in ticks:
            label=f"{ver}_{lane}_{n}"
            rec=out0["samples"][label]=trial(src,lane,n,ver,ver=="sixth")
            z=rec["seats"][0]
            if rec["regions_inside"]or n in (195,203,204,226):
                print(label,z["inside"],round(rec["gap_mm"],2),z["projection"]["overlap_px"],
                    [round(v,3)for v in rec.get("separation_bounds_mm",[])],round(rec.get("deepest_checked",{}).get("depth",0),3),flush=True)
        out("eight_52d97713_"+name+".json",out0)

if __name__=="__main__":
    src=palm_source()
    src.verify(two("backnext",203)[0][0])
    if "back"in sys.argv:
        compare()
        series(src,[("sixth","backnext",(203,204)),("eighth","backnext",(203,204))],"back")
    if "neutral"in sys.argv:
        series(src,[("eighth",lane,range(195,227))for lane in ("guardnext","ducknext","walknext")]+[
          ("eighth","backnext",[n for n in range(195,227)if n not in (203,204)]),
          ("eighth","low",[191,193,195,197,200,210,217,226]),
          ("eighth","lean",[211,212,213,214,223,224,225,226])],"neutral")
    if "breaks"in sys.argv:
        series(src,[("eighth","lightnext",[195,199,200,204,211,213,214,215,216,217,218,222,226]),
            ("eighth","jabnext",[195,200,216,217,220,221,222,223,226]),
            ("eighth","sweepnext",[195,204,217,223,224,226]),
            ("eighth","thrownext",[195,196,200,213,226])],"actions")
