"""Contact regions, optics and the isolated vow hair overlap. Each pair has verified matrix reflection."""
from ten_review import *
from eight_pressure import category
def dominant(src,key):
    p,_,_,w,j=src.parts[key]
    return np.array(p.model.joints)[j[np.arange(len(j)),w.argmax(1)]]
def leg(src,v,role):
    parts={}
    for key in src.parts:
        if key[0]!=role:continue
        labels=dominant(src,key);tri=src.parts[key][2]
        for name in sorted(set(labels.tolist())):
            if not (name.startswith(("shin.","foot.","toe.","thigh."))): continue
            if role=="oath"and not name.endswith(".L"):continue
            # Triangle categories are permitted to overlap for a mixed-weight seam.
            g=tri[(labels[tri]==name).any(1)]
            if len(g):parts[f"p{key[1]}-{name}"]=v[key][g]
    return parts

def faces_by_driver(src,vr,region):
    lines={}
    p,v,f,w,j=src.parts["echo",5]
    tri=f.astype(int)
    target=region.reshape(-1,3)
    a=vr["echo",5][tri]
    tri=tri[((a.min(1)<=target.max(0))&(a.max(1)>=target.min(0))).all(1)]
    if len(tri):
        lbl=category(src,tri)
        for name in sorted(set(lbl.tolist())):
            cut=crossing(region,vr["echo",5][tri[lbl==name]])
            if len(cut):lines["cloth_"+name]=cut
    return lines

def detail(src,qs,vr,g,lines,lane,n):
    selected={k:z for k,z in lines.items()if k.startswith("glove_")}
    selected.update(faces_by_driver(src,vr,g["glove"]))
    for part in ("glove","metal","right"):
        extra=crossing(g[part],g["ownface"])
        if len(extra):selected[part+"_ownface"]=extra
    if lane in (PLEDGE,RUSH) and n in (185,186,187,200):
        o=volumes(src,vr)
        for tag in ("twill","upper"):
            extra=crossing(g["metal"],o[tag])
            if len(extra):selected["metal_"+tag]=extra
    if lane==SWEEP:
        o=leg(src,vr,"oath");e=leg(src,vr,"echo")
        require(o and e,"missing leg region")
        for k,a in o.items():
            for l,b in e.items():
                inter=crossing(a,b)
                if len(inter):selected[k+"/"+l]=inter
    hist={k:len(z)for k,z in selected.items()}
    result={"cuts":hist,"visible":[]}
    for s,q in enumerate(qs):
        factor=np.array([-1 if s else 1,1,1])
        cam,res=projector(q)
        shown=visibility({k:z*factor for k,z in selected.items()},src,{k:v*factor for k,v in vr.items()},cam)
        result["visible"].append(shown)
    if "glove_hair"in selected or "glove_neck"in selected:
        core=g["core"];check_shell(core)
        pi=2 if "glove_hair"in selected else 0
        permitted=["hair.L","hair.R","head"] if pi==2 else ["chest","neck","jaw","head"]
        labels=dominant(src,("echo",pi))
        coords=vr["echo",pi]
        ids=np.where(np.isin(labels,permitted)&((coords>=core.min((0,1)))&(coords<=core.max((0,1)))).all(1))[0]
        votes=inside(coords[ids],core)
        chosen=ids[votes==6]
        data=result["inside"]={"primitive":pi,"uncertain":int(((votes>0)&(votes<6)).sum()),"samples":len(chosen),"regions":dict(Counter(labels[chosen].tolist()))}
        if len(chosen):
            pts=chosen[::max(1,len(chosen)//100)]
            deep=nearest(coords[pts],core);i=int(pts[deep.argmax()])
            data.update(test_count=len(pts),index=i,rest=(1000*src.parts["echo",pi][1][i]).tolist(),
                        max_checked_mm=float(deep.max()),world=coords[i].tolist(),surface=closest(coords[i],core).tolist())
    return result

def run():
    src=Source()
    source=json.loads((HERE/"ten_61156fb1_cuts.json").read_bytes())
    require(source["motion"]==CANDIDATE,"stale geometry")
    output={"motion":CANDIDATE,"rule":"Any face vertex in front aperture for rim; remaining head-driven p4 is side. Bounds in mm refer to full red glove incl trim. Hair/neck depths are a subset.",
            "optics":{},"detail":{}}
    cases={LIGHT:(200,207,211,216,217),SWEEP:(204,212,214,224,226),PLEDGE:(185,186,187,189,190,191,192,193,200),RUSH:(186,187,195,203)}
    for lane in (PLEDGE,RUSH,LIGHT,SWEEP):
        for n in series10[lane]:
            key=lane+"_"+str(n)
            d=source["results"][key]
            qs,meta=both(lane,n)
            require(d["files"]==meta,"file mismatch")
            if n in cases[lane]:a,lines,qs,g,v=scan(src,lane,n)
            else:v=src.pose(qs[0]);g=groups(src,v)
            # A positive support-plane gap suffices for entire surfaces. For possible overlap, explicitly check vertices.
            result=output["optics"][key]={"bounds":{},"unresolved":{}}
            hand=g["glove"].reshape(-1,3)
            for name in ("head","lens","rim","side"):
                verts=g[name].reshape(-1,3)
                low,high=bounds(hand,verts)
                result["bounds"][name]=[low,high]
                if low<=1e-6:
                    check_shell(g["core"])
                    vv=np.unique(verts,axis=0)
                    votes=inside(vv,g["core"])
                    result["unresolved"][name]={"inside":int((votes==6).sum()),"ambiguous":int(((votes>0)&(votes<6)).sum())}
            if n in cases[lane]:
                deco=output["detail"][key]=detail(src,qs,v,g,lines,lane,n)
                print(key,deco["cuts"],"visible",{k:[round(u,1)for u in x["front_span_px"]]for k,x in deco["visible"][0].items()if x["front_samples"]},
                        "inside",deco.get("inside",{}).get("regions"),flush=True)
        out("ten_61156fb1_focus.json",output)
if __name__=="__main__":run()
