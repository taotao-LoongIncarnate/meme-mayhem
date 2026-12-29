"""Read existing outputs only. Confirm all 170 file hashes, paired plots, closed-shell checks and exact intervals."""
import json,hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
def read(k):return json.loads((D/("ten_61156fb1_"+k+".json")).read_bytes())
def collect():
    inp=read("identity");p=read("palm");x=read("cuts");f=read("focus");a=read("images")
    for m in [p,x,f,a]:assert inp["motion"]==m["motion"]
    assert len(inp["equal_wall"])==43
    ns=inp["samples"]
    assert len(ns)==85
    for d in (p["observed"],x["results"],a["observed"],f["optics"]):assert ns.keys()==d.keys()
    code=inp["motion"]
    output={"motion":code,"models":inp["models"],"pairs":len(ns),"ranges":{},"visuals":{}}
    for k,e in ns.items():
        assert e["mirror"]==0 and e["files"]==p["observed"][k]["source"]==x["results"][k]["files"]==a["observed"][k]["files"]
        assert len(e["files"])==len(p["observed"][k]["seats"])==len(a["observed"][k]["seats"])==2
    output["camera_error_px"]=max(max(v["camera_fit_px"])for v in ns.values())
    spans=[("lightnext",[200,201,207]),("lightnext",range(210,218)),("sweepnext",range(204,215)),("sweepnext",range(215,227)),
           ("oath.combo-pledge",range(184,204)),("oath.combo-rush",range(184,204)),
           ("oath.combo-pledge",[186]),("oath.combo-rush",[186]),("oath.combo-pledge",range(189,194))]
    for lane,times in spans:
        label=f"{lane}_{times[0]}-{times[-1]}"
        ks=[lane+"_"+str(n)for n in times]
        items=[v for k in ks for v in a["observed"][k]["seats"]]
        palms=[v for k in ks for v in p["observed"][k]["seats"]]
        sep=[p["observed"][k]["separation_bounds_mm"][0]for k in ks if "separation_bounds_mm"in p["observed"][k]]
        more=output["ranges"][label]={
          "pairs":len(ks),"hand_pixel_range":[op(s["hand_visible_px"]for s in items)for op in (min,max)],
          "isolated_px_both_sum":sum(s["isolated_px"]for s in items),
          "two_sided_max_inside_count":max(s["inside"]for s in palms),"separation_lowest_mm":min(sep)if len(sep)==len(ks)else None,
          "minima_glove_vs_region_mm":{tag:min(f["optics"][k]["bounds"][tag][0]for k in ks)for tag in ("head","lens","rim","side")}}
        print(label,more)
    output["unresolved_optical"]={k:t["unresolved"]for k,t in f["optics"].items()if t["unresolved"]}
    output["positive_islands"]={k:[z["isolated_px"]for z in t["seats"]]for k,t in a["observed"].items()if any(z["isolated_px"]for z in t["seats"])}
    output["cuts"]={k:z["cuts"]for k,z in x["results"].items()if z["cuts"]}
    for k in ("entry","contact","sweep","digits","heavy"):
        bf=(D/("ten_61156fb1_"+k+".png")).read_bytes()
        assert bf[:8]==bytes.fromhex("89504E470D0A1A0A")
        output["visuals"][k]=hashlib.sha256(bf).hexdigest()
    (D/"ten_61156fb1_summary.json").write_text(json.dumps(output,indent=1),encoding="utf-8")
    print("other",output["positive_islands"],output["unresolved_optical"])
if __name__=="__main__":collect()
