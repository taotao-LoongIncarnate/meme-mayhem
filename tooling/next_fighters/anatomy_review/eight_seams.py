"""Separate actual block and strike frames from unexplained overlaps. Record only selected visible seams."""
from eight_review import *
def annotate(src,lane,t):
    (q,r),files=two(lane,t)
    result={"files":files,"states":[[q[k]["state"],q[k]["frame"],q[k]["hp"]]for k in ("oath","echo")],
       "equal_full_records":[],"visible":{}}
    for ver in ("first","sixth","seventh"):
        (aa,bb),labels0=two(lane,t,ver)
        if aa==q and bb==r:result["equal_full_records"].append(ver)
    vr=src.pose(q)
    item=volumes(src,vr)
    region={}
    checks=[("metal","upper"),("metal","twill"),("glove","hand"),("glove","head"),("glove","glass"),
           ("metal","head"),("glove","other"),("glove","coat"),("metal","coat")]
    for a,b in checks:
        lines=crossing(item[a],item[b])
        if len(lines):region[a+"_"+b]=lines
    result["count"]={g:len(lines)for g,lines in region.items()}
    # Record camera-space contact on hands, exposed skin or eyewear, not all internal garment layers.
    for seat,pose in enumerate((q,r)):
        factor=np.array([-1 if seat else 1,1,1])
        proj,res=projector(pose)
        posed={g:x*factor for g,x in vr.items()}
        tests={g:x*factor for g,x in region.items()if g not in ("glove_other","glove_coat","metal_coat")}
        result["visible"][seat]=visibility(tests,src,posed,proj)
    if "glove_glass" in result["count"]:
        p,v,f,w,j=src.parts["oath",6]
        tr=vr["oath",6][f[(f.min(1)>=7378)&(f.max(1)<=9840)]]
        check_shell(tr)
        result["inside_main_shell"]={}
        for pi in (0,3,4):
            p,v,f,w,j=src.parts["echo",pi]
            labels=np.array(p.model.joints)[j[np.arange(len(j)),w.argmax(1)]]
            ids=np.where(labels=="head")[0]
            verts=vr["echo",pi][ids]
            votes=inside(verts,tr);ix=np.where(votes==6)[0]
            info=result["inside_main_shell"][pi]={"total_head_driven":len(ids),"inside":len(ix),"unresolved":int(((votes>0)&(votes<6)).sum())}
            if len(ix):
                sample=ix[::max(1,len(ix)//80)]
                depth=nearest(verts[sample],tr)
                pt=int(sample[np.argmax(depth)])
                info.update(vertex=int(ids[pt]),count_measured=len(sample),deepest_tested_mm=float(depth.max()),world=verts[pt].tolist())
    print(lane,t,result["count"],{k:[round(w,1)for w in s["front_span_px"]]for k,s in result["visible"][0].items()},flush=True)
    return result
if __name__=="__main__":
    src=Source();rec={"motion":codes["eighth"],"samples":{}}
    for label,ticks in (("backnext",(203,204,213,226)),("ducknext",(195,226)),("guardnext",(195,226)),
                        ("walknext",(226,)),("lightnext",(200,211,216,217,218)),("jabnext",(222,)),
                        ("sweepnext",(223,224,226))):
        for n in ticks:rec["samples"][label+"_"+str(n)]=annotate(src,label,n)
        out("eight_52d97713_seams.json",rec)
