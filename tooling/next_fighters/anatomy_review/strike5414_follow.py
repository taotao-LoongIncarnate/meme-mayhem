"""Pinned two-seat palm regression. Exit 0 sampled outside, 1 inside, 2 inconclusive."""
import sys,re,json,hashlib
from argparse import ArgumentParser
def fail(why):
    print(json.dumps({"status":"INCONCLUSIVE","reason":str(why)},ensure_ascii=False),file=sys.stderr)
    raise SystemExit(2)
if not __debug__:fail("disable -O: this project also uses assertion guards")
try:
    from strike5414_touch import *
    from strike5414_section import closest
except Exception as exc:
    fail("project dependency unavailable or changed: "+repr(exc))

def require(ok,message):
    if not ok:raise ValueError(message)

def versions(index,metadata,source_hash):
    require(index["motion"]==metadata["visual/fighter_motion.gd"]==source_hash,"motion or hash list does not match independent pose index")
    for k,role in (("Game","oath"),("B","echo")):
        require(index[role]==metadata["fighters/"+role+".glb"]==SNAPSHOTS[k],role+" mesh is not the reviewed layout; re-identify vertex regions")

def check_shell(tri):
    require(tri.shape==(4140,3,3)and np.isfinite(tri).all(),"missing glove rows or non-finite shell")
    u,idx=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    f=idx.reshape(-1,3)
    edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    pairs,cnt=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    require(len(pairs)==6210 and (cnt==2).all()and len(u)-len(pairs)+len(f)==2,"open or nonmanifold glove")
    require(len(np.unique(edges,axis=0))==len(edges),"inconsistent shell winding")
    require((np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-8).all(),"collapsed glove face")
    return len(u)

def masks(camera,glove,hand):
    """Compare two regions only; no full-scene visibility assumption or back-face culling."""
    rect=(0,0,1280,720)
    depths=[]
    for vertices,faces in (glove,hand):
        pts=camera(vertices)
        require(np.isfinite(pts).all()and np.min(pts[:,2])>0,"invalid camera depth")
        z=np.full(720*1280,np.inf,dtype=np.float32)
        for pix,depth,_ in hits(pts,faces,rect):np.minimum.at(z,pix,depth)
        depths.append(z)
    a,b=depths
    both=np.isfinite(a)&np.isfinite(b)
    return {"overlap_px":int(both.sum()),"hand_in_front_px":int((both&(b<a)).sum()),
            "glove_in_front_px":int((both&(a<b)).sum())}

def check_pose(q,side,tick,actual,wanted):
    require(actual==wanted,"pose fingerprint mismatch for tick %s seat %s"%(tick,side))
    require(q["oath_seat"]==side and q["step"]==tick,"wrong seat or simulation step")
    for role in ("echo","oath"):
        a=q[role];m=np.array(a["m"])
        require(a["role"]==role and len(a["names"])==len(set(a["names"]))and
                m.shape==(len(a["names"]),12)and np.isfinite(m).all(),"invalid actor or bone data")
    require(0<q["fov"]<180 and np.isfinite(q["camera"]).all(),"invalid camera")
    projector(q)

def gather(args,index):
    data={};provenance={}
    require("{side}"in args.pattern and len(set(args.ticks))==len(args.ticks),"ambiguous filename pattern or repeated step")
    for tick in args.ticks:
        row=index["rows"].get(str(tick))
        require(isinstance(row,list)and len(row)==2,"missing independently registered pair for "+str(tick))
    for seat in (0,1):
        for path in args.poses.glob(args.pattern.format(side=seat)):
            buf=path.read_bytes()
            q=json.loads(buf)
            t=q["step"]
            if t not in args.ticks:continue
            sha=hashlib.sha256(buf).hexdigest()
            check_pose(q,seat,t,sha,index["rows"][str(t)][seat])
            require((seat,t)not in data,"ambiguous input")
            data[seat,t]=q
            provenance.setdefault(t,{})[seat]={"file":path.name,"sha256":sha}
    for t in args.ticks:
        require((0,t)in data and (1,t)in data,"missing seat for "+str(t))
        require(pair(data[0,t],data[1,t])==0,"non-mirrored pair; review both independently")
    return data,provenance

def assess(src,q):
    proj,res=projector(q)
    vr=src.pose(q)
    def region(role,pi,lo,hi):
        f=src.parts[role,pi][2].astype(np.int32,copy=False)
        f=f[(f.min(1)>=lo)&(f.max(1)<hi)]-lo
        v=vr[role,pi][lo:hi]
        require(len(v)==hi-lo and len(f)>0 and np.isfinite(v).all(),"empty hand/glove selection")
        return v,f
    shell=region("oath",6,7378,9841)
    hand=region("echo",0,8680,11023)
    tri=shell[0][shell[1]]
    n=check_shell(tri)
    votes=inside(hand[0],tri)
    require(np.isin(votes,[0,6]).all(),"ray test disagrees; inspect the boundary")
    ix=np.where(votes==6)[0]
    screen=masks(proj,shell,hand)
    if len(ix)==0:
        require(len(crossing(tri,hand[0][hand[1]]))==0,"surface crossing without an interior sample")
    return {"projection":screen,"camera_error_px":res,"unique_glove_positions":n,"inside":len(ix),
            "source_tick":q["step"],"oath":[q["oath"]["state"],q["oath"]["frame"]],
            "echo":[q["echo"]["state"],q["echo"]["frame"]]},ix,hand[0],tri,proj

def inspect(src,data,steps,profile):
    decisions={}
    for t in steps:
        a=profile[t]
        sides={}
        baseline=None
        for side in (0,1):
            view,ix,points,tri,project=assess(src,data[side,t])
            require(a["count"]==len(ix)and a["ray_disagreements"]==0,"historical counts or mirrored test disagree")
            if baseline is not None:require(np.array_equal(ix,baseline),"different hand points in mirrored scenes")
            baseline=ix
            if len(ix):
                label,group=max(a["bones"].items(),key=lambda z:z[1].get("mm_median_p95_max",[-1])[-1])
                i=group["vertex"]-8680
                require(i in ix,"missing witness")
                x=points[i];y=closest(x,tri);depth=dist(x,y)
                require(depth>1e-5 and abs(depth-group["mm_median_p95_max"][-1])<1e-5,"inconsistent or ambiguous contact")
                view["deepest"]={"bone":label,"vertex":i+8680,"point_mm":x.tolist(),"nearest_surface_mm":y.tolist(),
                    "depth_mm":depth,"screen_xy":project(x[None,:])[0,:2].tolist()}
                view["status"]="ENTERED"
            else:
                vis=view["projection"]
                view["status"]="PROJECTION_ONLY"if vis["overlap_px"]else"NO_OVERLAP"
            sides[side]=view
        decisions[t]=sides
    return decisions

def run():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--motion",type=Path,required=True)
    parser.add_argument("--poses",type=Path,required=True)
    parser.add_argument("--pattern",default="final.tsv.wall_{side}_0.*.json")
    parser.add_argument("--ticks",type=int,nargs="+",required=True)
    parser.add_argument("--name",required=True)
    parser.add_argument("--index",type=Path,default=HERE/"strike5414_pose_index.json",help="independent motion, mesh and per-seat pose hashes")
    args=parser.parse_args()
    require(re.fullmatch("[0-9A-Za-z_]{2,48}",args.name),"unsafe output name")
    dst=HERE/("strike_touch_"+args.name+".json")
    require(not dst.exists(),"choose a fresh --name")
    metadata=json.loads((args.motion/"hashes.json").read_bytes())
    idx=args.index.read_bytes()
    index=json.loads(idx)
    versions(index,metadata,stamp(args.motion/"fighter_motion.gd")["sha256"])
    data,sources=gather(args,index)
    src=Source()
    src.verify(data[0,args.ticks[0]])
    meta={"motion":metadata,"folder":str(args.poses),"pairs":sources,"index_sha256":hashlib.sha256(idx).hexdigest()}
    report=selected(src,((t,data[0,t])for t in args.ticks),None,meta)
    report["seats"]=inspect(src,data,args.ticks,report["steps"])
    entered=any(info["inside"]for pair0 in report["seats"].values()for info in pair0.values())
    report["status"]="ENTERED" if entered else "OUTSIDE_SAMPLED"
    with dst.open("x",encoding="utf8")as f:json.dump(report,f,indent=1,allow_nan=False)
    print(json.dumps({"status":report["status"],"report":str(dst)},ensure_ascii=False))
    return int(entered)

if __name__=="__main__":
    try:sys.exit(run())
    except Exception as exc:fail(repr(exc))
