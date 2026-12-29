"""Only split 193–197 from the original four-joint path. This cannot prove skin clearance."""
from strike5414_data import *
def run():
    fn=folder/"final.tsv"
    record={"source":stamp(fn),"note":"World millimetres. Proxies only after the last sampled skin.",
            "taps":{"fist_socket.L":27,"hand.L":21,"echo_forearm.R":54},"sides":{}}
    for s in (0,1):
        lane=f"wall_{s}_0"
        src=[json.loads(v)for v in fn.open()if v.startswith('["'+lane+'"')]
        rows={x[2]:x for x in src if 193<=x[2]<=197}
        points=record["sides"][s]={}
        for key,index in record["taps"].items():
            root0=9 if key.startswith("echo")else 8
            for n,x in rows.items():
                p=[(x[index+k]+(x[root0]if not k else 0))*1000 for k in range(3)]
                points.setdefault(n,{"state":x[3],"frame":x[5]})[key]=p
                points[n][key+"_relative_193"]=dist(p,points[193][key])
                if n==193:
                    sample=read(lane,32)
                    j=sample["echo"if root0==9 else"oath"]["j"][key.replace("echo_","")]
                    assert dist(p,[q*1000 for q in j[:3]])<.001
        for n,r in points.items():print(s,n,r["state"],r["frame"],[round(r[k+"_relative_193"],3)for k in record["taps"]])
    out("strike5414_tail.json",record)
if __name__=="__main__":run()
