"""Eight close-pressure samples. Attribute cloth crossings by face, then test each camera for depth."""
from eight_review import *
ticks=(211,212,213,214,223,224,225,226)
def part(src,vr,key,lo,hi):
    p,v,f,w,j=src.parts[key]
    return f[(f.min(1)>=lo)&(f.max(1)<hi)].astype(int)
def category(src,tri):
    p,v,f,w,j=src.parts["echo",5]
    a=np.array(p.model.joints)
    weights=np.zeros((len(tri),len(a)),dtype=np.float32)
    for i in range(3):
        ids=tri[:,i]
        for k in range(4):
            np.add.at(weights,(np.arange(len(tri)),j[ids,k]),w[ids,k])
    return a[np.argmax(weights,axis=1)]
def physical(src,vr):
    # Main closed red shell only; all outer components still participate in line and ray tests.
    G=("oath",6);C=("echo",5)
    gf=part(src,vr,G,7378,14550)
    a=vr[G]
    primary=a[gf[gf.max(1)<=9840]]
    check_shell(primary)
    cloth=part(src,vr,C,19312,24881)
    pts=vr[C]
    cnt=inside(pts[19312:24881],primary)
    ii=np.where(cnt==6)[0]+19312
    stats={"main_shell_enclosed_cloth_vertices":len(ii),"uncertain_cloth":int(((cnt>0)&(cnt<6)).sum())}
    if len(ii):
        d=nearest(pts[ii],primary)
        i=int(ii[d.argmax()])
        stats["deepest_sample"]={"v":i,"depth_mm":float(d.max()),"xyz_mm":pts[i].tolist(),"surface_mm":closest(pts[i],primary).tolist()}
    lbl=category(src,cloth)
    lines={};parts={}
    for title,mask0 in (("main",gf.max(1)<=9840),("additional",gf.min(1)>9840)):
        target=a[gf[mask0]]
        for role in np.unique(lbl).tolist():
            cut=crossing(target,pts[cloth[lbl==role]])
            if not len(cut):continue
            tag=title+"/"+role
            lines[tag]=cut
            parts[tag]=len(cut)
    # Separate the right hand, left hand, main jacket, and near right sleeve explicitly.
    for label,k,i,j in [("right_hand",("echo",0),8680,11023),("left_hand",("echo",0),11023,13622),
                     ("body",C,425,1905),("right_fabric",C,8619,14207)]:
        stats["other_"+label]=len(crossing(a[gf],vr[k][part(src,vr,k,i,j)]))
    if lines:alllines=np.concatenate(list(lines.values()),axis=0)
    else:alllines=np.empty((0,2,3))
    stats.update(per_primary_bone=parts,crossings=len(alllines))
    return stats,alllines

def evaluate(src,pose,extra=False):
    q,r=pose
    vr=src.pose(q)
    stats,lines=physical(src,vr)
    maps=[]
    for seat,x in enumerate(pose):
        proj,err=projector(x)
        world=vr if seat==0 else {k:v*np.array([-1,1,1])for k,v in vr.items()}
        actual=lines if seat==0 else lines*np.array([-1.,1.,1.])
        save={}
        if len(actual):
            data=visibility({"cloth":actual},src,world,proj,save)["cloth"]
            data["projection"]=outline(actual,proj)
        else:data={"samples":0,"front_samples":0,"front_mm":0.,"front_span_px":[0,0]}
        data["camera_error_px"]=err
        stats["seat"+str(seat)]=data
        if extra or len(actual):
            pts,ok=save.get("cloth",(np.empty((0,2)),np.zeros(0,dtype=bool)))
            maps.append({"uv":pts.round(3).tolist(),"front":np.where(ok)[0].tolist()})
    return stats,maps

def run(versions):
    src=Source();result={"versions":{},"steps":{}}
    cache={}
    for n in ticks:
        for ver in versions:
            pose,inputs=two("lean",n,ver)
            result["versions"][ver]=codes[ver]
            key=tuple(row[1]for row in inputs)
            name=ver+"_"+str(n)
            if key in cache:
                stats,maps=cache[key]
            else:
                stats,maps=evaluate(src,pose)
                cache[key]=stats,maps
            result["steps"][name]={"files":inputs,"measure":stats}
            if ver=="eighth":
                result["steps"][name]["markers"]=maps
            print(name,stats["crossings"],stats["per_primary_bone"],stats.get("deepest_sample",{}).get("depth_mm"),[(stats["seat"+str(s)]["front_samples"],round(stats["seat"+str(s)].get("depth_mm_percentiles",[0])[0],2))for s in (0,1)],flush=True)
    out("eight_52d97713_pressure.json",result)
if __name__=="__main__":run(sys.argv[1:]or["sixth","eighth"])
