"""Companion check for the blue near-side sleeve and exposed arm in both seats."""
from parry6a_depth import *
if __name__=="__main__":
    assert compact, "Use compact to select the final gesture only."
    pieces=components()
    pairs=[("glove","sleeve"),("metal","sleeve"),("glove","arm"),("metal","arm")]
    out={"source":ident,"units":"mm, projected separation bounds, unrounded",
         "slices":{k:[v[1],v[2],v[3]] for k,v in pieces.items()if k in {"glove","metal","sleeve","arm"}},
         "last_index":"exclusive"}
    for n in range(1086,1091):
        m,r=step(n,0),step(n,1)
        for who in ("oath","echo"):
            assert all(v*(-1 if i<4 else 1)==w for x,y in zip(m[who]["m"],r[who]["m"]) for i,(v,w) in enumerate(zip(x,y)))
        verts={}
        for name in out["slices"]:
            p,role,lo,hi=pieces[name]
            data=Posed(p,[columns(x)for x in m[role]["m"]])
            verts[name]=choose(data,lo,hi)
        q=out[n]={x+"_"+y:witness(verts[x],verts[y])for x,y in pairs}
        print(n,{k:round(v["lower"],2)for k,v in q.items()},flush=True)
        if any(w["lower"]<=0 for w in q.values()):
            faces,_=sections(m,pieces)
            for x,y in pairs:
                item=q[x+"_"+y]
                if item["lower"]<=0:item["proper_crossings"]=grid_intersections(faces[x],faces[y])
    (HERE/"parry3c_sleeve.json").write_text(json.dumps(out,indent=1),encoding="utf-8")
