"""Crossing-only follow-up over the uninspected steps, reuse the seven full-view measurements."""
from return_review import *
def run(tag):
    idx=archive(tag); h=idx["motion"][:8]
    evidence=json.loads((HERE/("return_"+h+"_layers.json")).read_bytes())
    require(evidence["motion"]==idx["motion"],"motion changed")
    src=Source()
    src.parts={k:v for k,v in src.parts.items()if k in [("oath",0),("oath",4),("oath",5),("oath",6),("echo",0)]}
    table={"motion":idx["motion"],"samples":{}}
    for t in range(184,227):
        v=table["samples"][t]={}
        if str(t)in evidence["samples"]:
            old=evidence["samples"][str(t)]["counts"]
            v["method"]="full_layers"
            for tag0 in ("metal_upper","metal_twill","glove_hand","metal_hand"):v[tag0]=old[tag0]
            continue
        q,r=load2(tag,t,idx)
        vr=src.pose(q)
        def select(key,lo=0,hi=999999):
            f=src.parts[key][2]
            return vr[key][f[(f.min(1)>=lo)&(f.max(1)<hi)]]
        metal=select(("oath",5),6364,12751)
        hand=select(("echo",0),8680,11023)
        v["method"]="focused"
        for name,a,b in (("metal_upper",metal,select(("oath",0),7581,7924)),("metal_twill",metal,select(("oath",4))),
            ("glove_hand",select(("oath",6),7378,14550),hand),("metal_hand",metal,hand)):
            v[name]=len(crossing(a,b))
        if any(v[name]for name in v if name!="method"):print(t,v)
    print("max counts",{k:max(a[k]for a in table["samples"].values())for k in ("metal_upper","metal_twill","glove_hand","metal_hand")})
    out("return_"+h+"_inner.json",table)
if __name__=="__main__":run(sys.argv[1])
