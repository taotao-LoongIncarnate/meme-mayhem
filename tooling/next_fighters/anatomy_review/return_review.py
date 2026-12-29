"""Stream two authenticated wall samples at a time, only the posed glove body and right hand."""
from strike5414_follow import *
from math import dist
lab=BASE/".runs/next_fighters/motion/return_lab"
raw=lab/".new"
def archive(tag):
    p=lab/("review_"+tag)
    metadata=json.loads((p/"hashes.json").read_bytes())
    i=json.loads((p/"wall.json").read_bytes())
    versions(i,metadata,stamp(p/"fighter_motion.gd")["sha256"])
    return i

def load2(tag,t,i):
    data=[]
    for s in (0,1):
        f=raw/f"{tag}.tsv.wall_{s}_0.{t}.json"
        src=f.read_bytes()
        q=json.loads(src)
        check_pose(q,s,t,hashlib.sha256(src).hexdigest(),i["rows"][str(t)][s])
        data.append(q)
    require(pair(*data)==0,"asymmetric sample requires both sets")
    return data

def bounds(a,b):
    # Positive separation of projected vertex intervals = provable lower bound, vertex distance upper bound.
    u=a.mean(0)-b.mean(0)
    best=0.;upper=np.inf
    for k in range(36):
        if np.linalg.norm(u)<1e-8:break
        axis=u/np.linalg.norm(u)
        x=a[np.argmin(a@axis)]
        y=b[np.argmax(b@axis)]
        best=max(best,float((x-y)@axis))
        d=np.linalg.norm(x-y)
        if d<upper:upper=d;v=y
        direction=x-y-u
        step=np.clip(-u@direction/max(1e-14,direction@direction),0,1)
        u=u+step*direction
        if step<1e-9:break
    for k in range(4):
        x=a[np.argmin(((a-v)**2).sum(1))]
        v=b[np.argmin(((b-x)**2).sum(1))]
    return [best,float(np.linalg.norm(x-v))]

def run(tag):
    src=Source()
    src.parts={k:v for k,v in src.parts.items()if k in (("oath",6),("echo",0))}
    p,v,f,w,j=src.parts["echo",0]
    labels=np.array(p.model.joints)[j[np.arange(len(j)),w.argmax(1)]][8680:11023]
    idx=archive(tag)
    record={"index":idx,"role":"Oath left / Echo right. Counts and index 10956 are exact vertex samples. Separation values are lower/upper bounds.",
        "samples":{}}
    old=None
    for t in range(184,227):
        q,r=load2(tag,t,idx)
        if t==184:src.verify(q)
        l,ix,hand,tri,project=assess(src,q)
        right,jx,h1,t1,cam1=assess(src,r)
        require(np.array_equal(ix,jx),"interior indices differ across seats")
        v=record["samples"][t]={"poses":[l,right],"bones_inside":dict(Counter(labels[ix].tolist()))}
        if old:v["arm"]=joint(q,old,"oath","L")
        old=q
        contact=0
        k=10956-8680
        if k in ix:
            x=hand[k];y=closest(x,tri)
            contact=dist(x,y)
            require(abs(contact-dist(h1[k],closest(h1[k],t1)))<1e-5,"unequal reflected distance")
            v["vertex_10956"]={"position":x.tolist(),"nearest":y.tolist(),"inside_mm":contact}
        if not len(ix):
            v["separation_bounds"]=bounds(hand,tri.reshape(-1,3))
        print(tag,t,len(ix),round(contact,2),l["projection"]["overlap_px"], [round(z,2)for z in v.get("separation_bounds",[])],flush=True)
    out("return_"+idx["motion"][:8]+"_samples.json",record)

if __name__=="__main__":
    for tag in sys.argv[1:]:run(tag)
