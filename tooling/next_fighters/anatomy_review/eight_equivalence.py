"""Reuse only byte-identical poses across versions, including both cameras and actor state."""
from eight_review import *
result={"versions":codes,"close_entries":{},"older_contact_frames":{}}
base=archive("eighth")
for lane in ("backnext","guardnext","walknext","ducknext"):
    equal=[]
    for t in range(184,195):
        for s in (0,1):
            n=f"eighth.tsv.{lane}_{s}_0.{t}.json"
            sha=hashlib.sha256((raw/n).read_bytes()).hexdigest()
            require(sha==table("eighth")[f"{lane}_{s}_0",t]["sha256"]==base["rows"][str(t)][s],"motion changed before switch")
            equal.append([n,sha])
    result["close_entries"][lane]=equal
for lane,frames in (("lightnext",[210,211,212,214,215,216]),("sweepnext",range(204,214))):
    for t in frames:
        key=lane+"_"+str(t)
        ref=two(lane,t)[1]
        matches=result["older_contact_frames"][key]={"eighth":ref}
        for ver in ("first","sixth","seventh"):
            prior=two(lane,t,ver)[1]
            matches[ver]=all(x[1]==y[1] for x,y in zip(ref,prior))
print("wall entries",sum(map(len,result["close_entries"].values())))
print("matching contact pairs",{tag:sum(x[tag]for x in result["older_contact_frames"].values())for tag in ("first","sixth","seventh")})
out("eight_52d97713_action_identity.json",result)
