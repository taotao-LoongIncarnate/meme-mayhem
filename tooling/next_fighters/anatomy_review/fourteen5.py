"""Static 14 V5 versus V4B. Only inspect the four hand components."""
from bolt_second import section_loops
from round2 import *
from nails import check as nail_sample
from PIL import Image,ImageDraw,ImageFont
from array import array
import sys
MODELS["14v5"]=STAT/"14/v5/Ronaldo.glb"
SNAPSHOTS["14v5"]="fa527020a2650521c9bbbbcaade20215d498f76bac652598176ccef34dba01e3"
sides={"R":(20,21,-1),"L":(23,24,1)}


def frame(m,side):
    arm,nails,s=sides[side]
    p=m.mesh(nails)
    n=p.count//5
    assert n in (160,168) and not any(max(t)//n!=min(t)//n for t in p.triangles())
    centers=[tuple(sum(row)/n for row in zip(*(p.point(i) for i in range(j*n,(j+1)*n))))for j in range(5)]
    ref=centers[1]
    longitudinal=norm((-s*.47,.883,0.))
    across=norm((s*.883,.47,0.))
    xx=axes(longitudinal,across,K,ref)
    return xx,{"ref":ref,"axis":longitudinal,"across":across,"nail_centres":centers,"nail_local":[xx(c)for c in centers]}


def sections():
    for key in ("14","14v5"):
        m=Model(key)
        record={"input":m.stamp}
        for side,(arm,nails,s) in sides.items():
            xx,r=frame(m,side)
            print(key,side,"tips",[[round(x,1)for x in p]for p in r["nail_local"]],flush=True)
            planes=[v+.31 for v in (0,10,16,22,28,34,40,46,52,58,64,70,76,82,88,94,100,108,120,135,150,165,180,195,210,225,240,255)]
            case=(key,side,[(arm,0,constant(ink))],xx)
            r["cross"]=section_loops(m,case,planes,None)
            print([(row["plane"],len(row["bounds"]),row["unpaired"])for row in r["cross"]],flush=True)
            if key=="14v5":
                r["nails"]=list(nail_sample(m,arm,nails))
                print("nail vertices sampled / embedded",[(p["sampled"],p["inside"])for p in r["nails"]],flush=True)
            record[side]=r
        (HERE/("fourteen_sections_"+m.stamp["sha256"][:8]+".json")).write_text(json.dumps(record,indent=1),encoding="utf-8")


if __name__=="__main__":
    if "sections" in sys.argv:sections()
