"""Check actual palm contact both ways, with two independent seat tests, against 61156fb1."""
from ten_review import *
import eight_review as old
def run():
    src=palm_source()
    src.verify(both(PLEDGE,186)[0][0])
    old.two=lambda lane,n,ver:both(lane,n)
    record={"motion":CANDIDATE,"oath":cert(LIGHT)["oath"],"echo":cert(LIGHT)["echo"],
        "meaning":"Confirmed entry into the watertight body only. Deepest is a subsample when all_inside_tested is false.",
        "observed":{}}
    for lane in (LIGHT,SWEEP,PLEDGE,RUSH):
        for n in series10[lane]:
            k=f"{lane}_{n}"
            try:
                data=record["observed"][k]=old.trial(src,lane,n,"tenth")
            except ValueError as e:
                record["observed"][k]={"inconclusive":str(e)}
                print("WARNING",lane,n,e,flush=True);continue
            s=data["seats"]
            print(lane,n,"inside",[z["inside"]for z in s],"projection",[z["projection"]["overlap_px"]for z in s],"bounds",[round(v,2)for v in data.get("separation_bounds_mm",[])],flush=True)
        out("ten_61156fb1_palm.json",record)
if __name__=="__main__":run()
