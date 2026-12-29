"""Small CPU evidence probes. No automatic anatomy verdicts or model writes."""
import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import struct
import sys

from geometry import section_loops, gap, sheet, layer, blend
from glb import Model, Part, require, frame, number, digest


def render(rows,raw):
    """A plain SVG with the actual line segments at a common vertical scale."""
    width=644
    h=268
    total=h*len(rows)+54
    colors=("#144567","#be3859","#078579","#8e51ad","#ae6a15","#2063d0")
    tags=dict(zip(raw,colors))
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{total}" viewBox="0 0 {width} {total}">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<g font-family="sans-serif" font-size="12" fill="#172a3c">']
    for i,tag in enumerate(tags):
        svg.append(f'<text x="{14+103*i}" y="18" fill="{tags[tag]}">{escape(tag[:12])}</text>')
    svg.append('<text x="14" y="40">A planes | B right / D up | measured segments only</text>')
    bounds=[p for r in rows for p in r["bounds"]]
    if bounds:
        lo,hi=min(p[0] for p in bounds),max(p[1]for p in bounds)
        bottom,top=min(p[2] for p in bounds),max(p[3]for p in bounds)
        scale=min(598/max(hi-lo,1e-9),215/max(top-bottom,1e-9))
    for k,row in enumerate(rows):
        y=54+k*h
        svg.append(f'<path stroke="#b4c8d8" d="M0 {y}H644"/>')
        svg.append(f'<text x="14" y="{y+18}">A = {row["plane"]:g} | components {len(row["bounds"])} | non-degree-2 endpoints {row["unpaired"]}</text>')
        for tag,sets in raw.items():
            if not sets[k]:continue
            path="".join(f"M{22+(b-lo)*scale:.4f} {y+34+(top-d)*scale:.4f}L{22+(v-lo)*scale:.4f} {y+34+(top-w)*scale:.4f}" for (b,d),(v,w) in sets[k])
            svg.append(f'<path fill="none" stroke="{tags[tag]}" stroke-width="1.2" d="{path}"/>')
    return "\n".join(svg+["</g></svg>"])


def slices(spec,parts):
    require(set(spec)<={"mode","planes","probes","d_max_above"},"bad slice option")
    levels=[number(q)for q in spec["planes"]]
    require(0<len(levels)<=128 and sorted(set(levels))==levels,"use distinct ascending planes")
    probes=[number(q) for q in spec.get("probes",[])]
    require(len(probes)<=128,"split long probe lists")
    cut=number(spec["d_max_above"]) if "d_max_above" in spec else None
    raw={}
    rows=section_loops(parts,levels,cut,raw)
    for i,row in enumerate(rows):
        row["probe_intersections"]=[]
        for b in probes:
            # Same half-open line rule as anatomy_review/line_probe.py.
            hits={tag:sorted(blend(p,q,(b-p[0])/(q[0]-p[0]))[1] for p,q in sets[i]
                             if (p[0]>b)!=(q[0]>b)) for tag,sets in raw.items()}
            row["probe_intersections"].append({"B":b,"D":hits})
    return {"sections":rows,"no_cut":[r["plane"]for r in rows if not r["bounds"]]},render(rows,raw)


def compare(spec,parts):
    require(set(spec)=={"mode","band"} and set(parts)=={"lower","upper"},
            "contact needs lower, upper and band")
    band=number(spec["band"])
    require(band>=0,"band must be nonnegative")
    lo,a=sheet(parts["lower"])
    hi,b=sheet(parts["upper"])
    result=gap(lo,hi,band)
    result["skipped_projection"]={"lower":a,"upper":b}
    return result,None


def depth(spec,parts):
    require(set(spec)<={"mode","box","sample"} and {"skin","cover"}<=set(parts)
            and set(parts)<={"skin","cover","metal"},"depth requires skin and cover, optional metal")
    box=spec["box"]
    require(len(box)==4 and all(type(x)is int for x in box),"integer box required")
    left,right,bottom,top=box
    w=right-left
    require(w>0 and top>bottom and w*(top-bottom)<=262144,"split large grids")
    layers={k:layer(p,box)for k,p in parts.items()}
    skin=layers["skin"][0]
    cover=layers["cover"][0]
    def detail(i):
        d={tag:{"D":z[i],"triangle":f[i]} if f[i]>=0 else None for tag,(z,f,_) in layers.items()}
        return {"A":left+i%w,"B":bottom+i//w,"layers":d,
                "skin_minus_cover":skin[i]-cover[i] if d["skin"] and d["cover"] else None}
    hits=[i for i in range(len(skin)) if min(layers["skin"][1][i],layers["cover"][1][i])>=0]
    front=[i for i in hits if skin[i]>cover[i] and ("metal" not in layers or skin[i]>layers["metal"][0][i])]
    result={"joint_rays":len(hits),"candidate_front_count":len(front),
            "first_front":detail(front[0]) if front else None,
            "peak":detail(max(hits,key=lambda i:skin[i]-cover[i])) if hits else None,
            "skipped_projection":{k:v[2]for k,v in layers.items()}}
    if "sample" in spec:
        a,b=spec["sample"]
        require(type(a)is int and type(b)is int and left<=a<right and bottom<=b<top,
                "sample must be an integer point inside box")
        result["sample"]=detail((b-bottom)*w+a-left)
    return result,None


def run(plan_path,output):
    require(not output.exists(),"use a fresh output directory")
    raw=plan_path.read_bytes()
    plan=json.loads(raw)
    require(set(plan)=={"model","sha256","side","pose","units","frame","parts","check"},
            "plan requires model, sha256, side, pose, units, frame, parts, check")
    require(all(isinstance(plan[k],str) and plan[k].strip() for k in ("pose","units","side","model","sha256")),
            "record actual side, pose, unit, file and digest")
    require(isinstance(plan["parts"],dict) and 1<=len(plan["parts"])<=6,"select one to six groups")
    require(all(tag and len(tag)<=40 and tag.isprintable()for tag in plan["parts"]),"short labels required")
    m=Model(plan_path.parent/plan["model"],plan["sha256"])
    xf=frame(plan["frame"])
    parts={tag:Part(m,selection,xf)for tag,selection in plan["parts"].items()}
    spec=plan["check"]
    fn={"slices":slices, "contact":compare, "depth":depth}[spec["mode"]]
    result,drawing=fn(spec,parts)
    report={"status":"evidence_only","human_review_required":True,"model_sha256":m.sha,
            "plan_sha256":sha256(raw).hexdigest(),"plan":plan,
            "parts":{k:{"triangles":len(v.ids),"boundary_triangles_omitted":v.cut,"skin_attributes":v.skin}
                     for k,v in parts.items()},"measurement":result}
    require(digest(m.path)==m.sha and plan_path.read_bytes()==raw,"input changed during run")
    encoded=json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2)
    output.mkdir(parents=True)
    if drawing:(output/"sections.svg").write_text(drawing,encoding="utf-8")
    (output/"evidence.json").write_text(encoded,encoding="utf-8")
    return report


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="action",required=True)
    inv=sub.add_parser("inventory")
    inv.add_argument("glb",type=Path)
    batch=sub.add_parser("run")
    batch.add_argument("plan",type=Path)
    batch.add_argument("output",type=Path)
    args=ap.parse_args()
    try:
        if args.action=="inventory":
            print(json.dumps(Model(args.glb).inventory(),ensure_ascii=False,indent=2))
        else:
            run(args.plan,args.output)
            print("Evidence only. Human review required.",args.output/"evidence.json")
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,OSError,EOFError,struct.error,
            AttributeError,ZeroDivisionError) as exc:
        print("No verdict. Invalid input or unsupported layout:",exc,file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
