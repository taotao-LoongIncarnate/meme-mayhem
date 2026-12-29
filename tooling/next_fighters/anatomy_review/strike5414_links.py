"""Match all supplied cancel poses and examine continuous handoff, including the forced hold."""
from strike5414_cross import *
import csv
lp=root.parent/"links_5414d48c"
def files():
    return {d["file"]:(lp/".new"/d["file"],d["sha256"])for d in csv.DictReader((lp/"index.tsv").open(encoding="utf-8-sig"),delimiter="\t")}

def terms(x):return x[15:18],x[18:21],x[51:54],x[54:57]
def verify(data):
    rec={"source":manifest,"rows":{}}
    source={}
    for ver in ("final","orig"):
        t=folder/("links_"+ver+".tsv")
        rec[ver]=stamp(t)
        source[ver]={}
        for line in t.open():
            if "_31"not in line:continue
            col=json.loads(line)
            source[ver][col[0],col[2]]=col
    for tag,(path,sha)in data.items():
        assert stamp(path)["sha256"]==sha
        _,_,lane,tick,_=tag.split(".");tick=int(tick)
        q=json.loads(path.read_bytes())
        x=source["final"][lane,tick]
        assert tick==q["step"] and x[5]==q["echo"]["frame"] and x[6]==q["freeze"] and x[11]==q["oath"]["hp"]
        residual=[]
        for (r,s),v in zip((("echo","L"),("echo","R"),("oath","L"),("oath","R")),terms(x)):
            j=q[r]["j"]
            rel=sub(j["forearm."+s][:3],j["root"][:3])
            residual.append(1000*dist(rel,v))
        assert max(residual)<.001,residual
        frame=rec["rows"][tag]={"input":sha,"frame":q["echo"]["frame"],"tick":tick,"hp":x[11],"freeze":q["freeze"],"elbow_error_mm":residual}
        name=tag.replace("_0_","_1_")
        if name!=tag and name in data:
            match=json.loads(data[name][0].read_bytes())
            assert pair(q,match)==0
            frame["mirror"]=0
        prev=f"links_final.tsv.{lane}.{tick-1}.json"
        if prev not in data:continue
        last=json.loads(data[prev][0].read_bytes())
        for r in ("echo","oath"):
            for s in ("L","R"):frame[r+s]=joint(q,last,r,s)
        frame["hold"]=all(q[k]["m"]==last[k]["m"]for k in ("oath","echo"))
        for ver,db in source.items():
            if (lane,tick)in db and (lane,tick-1)in db:
                frame[ver+"_elbow_mm"]=[dist(a,b)*1000 for a,b in zip(terms(db[lane,tick-1]),terms(db[lane,tick]))]
        print(lane,tick,x[5],"elbow mm",round(frame["echoR"]["elbow"][2],2),"px",round(frame["echoR"]["elbow"][1],1),"angle",round(frame["echoR"]["angle"],1),"hand px",round(frame["echoR"]["hand"][1],1),"old",round(frame.get("orig_elbow_mm",[0,0])[1],1),"hold",frame["hold"])
    out("strike5414_cancel_steps.json",rec)
def capture(data,src):
    for typ in ("cancel","second"):
        files0=[]
        if typ=="cancel":
            for route,times in ((12,(43,44,45)),(13,(44,45,46))):
                for n in times:
                    for s in (0,1):
                        tag=f"links_final.tsv.link{route}_{s}_31.{n}.json"
                        files0.append((f"5414d48c    /  link{route}_{s}_31    /   tick {n}",data[tag][0]))
        else:
            for n in range(41,49):
                tag=f"links_final.tsv.link6_0_31.{n}.json"
                files0.append((f"5414d48c    /  link6_0_31    /   tick {n}",data[tag][0]))
        board(src,files0,typ,2,(416,220))
def geo(data,src):
    rec={"source":manifest,"samples":{}}
    for tag,(path,_)in data.items():
        if "_1_"in tag or tag.endswith(".48.json"):continue
        q=json.loads(path.read_bytes())
        v=rec["samples"][tag]=examine(src,q)
        print(tag,{k:t for k,t in v["counts"].items()if t},{k:[round(t,2)for t in m["front_span_px"]]for k,m in v["visibility"].items()})
    out("strike5414_cancel_geom.json",rec)
if __name__=="__main__":
    data=files()
    verify(data)
    src=Source()
    if "geo"in sys.argv:geo(data,src)
    if "view"in sys.argv:capture(data,src)
