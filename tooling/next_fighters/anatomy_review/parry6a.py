"""Exact e550 equality gates and the new parry samples; expected game arm is 406a4aac."""
from counter_e55_guard import *
import counter_e55_view as chart
import json
from pathlib import Path
from math import dist,hypot
compact="compact" in sys.argv
expected_motion=("3c773bfe27d4967f343e644211b079331ab0db7a733850e8c47fc16cab10977e" if compact else "6a0904bba8407fc0c4c05892b1ea5d1f22a171c640dafdd929640e66738724ac")
stem_="parry3c" if compact else "parry6a"
proj=BASE/(".runs/next_fighters/motion/parry_"+expected_motion[:8])
raw=proj/".new"
ident=json.loads((proj/"hashes.json").read_bytes())
assert stamp(proj/"fighter_motion.gd")["sha256"]==ident["visual/fighter_motion.gd"]==expected_motion
assert ident["fighters/oath.glb"]==SNAPSHOTS["M"]and ident["fighters/echo.glb"]==SNAPSHOTS["B"]
seq=list(range(1085,1101))+[1109,1110,1111,1112]


def step(n,s):
    return json.loads((raw/("trajectory.tsv.%d.%d.json"%(n,s))).read_bytes())


def run():
    record={"source":ident,"game_arms":"406a4aac; see counter_e55_arms.json for geometry equivalence",
            "frames":{},"e550_equal":{}}
    names=["chest","upper_arm.L","forearm.L","hand.L","glove.L","fist_socket.L","forearm.R"]
    base=[step(1090,s)for s in range(2)]
    for n in seq:
        actors=[step(n,s)for s in range(2)]
        if compact:
            old=[json.loads((proj.parent/"parry_6a0904bb"/".new"/("trajectory.tsv.%d.%d.json"%(n,s))).read_bytes()) for s in range(2)]
            record.setdefault("changes_vs_6a",{})[n]=[[k for k in a if a[k]!=b[k]] for a,b in zip(actors,old)]
        q=record["frames"][n]={"freeze":actors[0]["freeze"],"state":actors[0]["oath"]["state"],
            "frame":actors[0]["oath"]["frame"],"equal1090":[all(a[k]["m"]==b[k]["m"]for k in ("oath","echo"))
                for a,b in zip(actors,base)]}
        q["mirror"]={key:max(abs(v*(-1 if i<4 else 1)-w)for x,y in zip(actors[0][key]["m"],actors[1][key]["m"])
                     for i,(v,w)in enumerate(zip(x,y)))for key in ("oath","echo")}
        if n in (1088,1089,1090,1091,1096,1097,1098,1099,1100,1109,1110,1111,1112):
            record["e550_equal"][n]=[a==row(n,s)for s,a in enumerate(actors)]
        for s,now in enumerate(actors):
            j=now["oath"]["j"]
            arm=[j[k][:3]for k in names[1:4]]
            r=q[s]={"angle":angle(sub(arm[0],arm[1]),sub(arm[2],arm[1])),
                    "lengths_mm":[dist(x,y)*1000 for x,y in zip(arm,arm[1:])],
                    "near_mm":min(near(point(now["oath"],"hand.L"),point(now["oath"],"glove.L"),point(now["echo"],k))[0]for k in ("neck","chest")),
                    "source":stamp(raw/("trajectory.tsv.%d.%d.json"%(n,s)))}
            if n-1 not in seq:continue
            prev=step(n-1,s)["oath"]["j"]
            for name in names:
                shift=sub(j[name],prev[name])
                relative=sub(shift,sub(j["upper_arm.L"],prev["upper_arm.L"]))
                r[name]={"mm":hypot(*shift[:3])*1000,"px":hypot(*shift[3:]),"relative_mm":hypot(*relative[:3])*1000,"relative_px":hypot(*relative[3:])}
        if 1086<=n<=1099:
            print(n,q["freeze"],q["equal1090"],round(q[0]["angle"],2),round(q[0]["near_mm"],2),[round(q[0][k]["mm"],1)for k in names[1:6]],"elbow_px",round(q[0]["forearm.L"]["px"],1),round(q[1]["forearm.L"]["px"],1))
    print("e550 equivalent",record["e550_equal"])
    (HERE/(stem_+"_steps.json")).write_text(json.dumps(record,indent=1),encoding="utf-8")


def film(tuples,stem):
    chart.row=step
    chart.defaultdict=defaultdict
    crew=chart.models()
    board=Image.new("RGB",(1004,303*(len(tuples)//2)),"white")
    pen=ImageDraw.Draw(board)
    for k,(n,s)in enumerate(tuples):
        tile=chart.draw(crew,n,s,(494,276))
        x,y=4+(k%2)*502,(k//2)*303
        pen.text((x+4,y+3),expected_motion[:8]+"    |    %d    |   seat %d   |   1280 x 720 crop 1x"%(n,s),font=font,fill="#183247")
        board.paste(tile,(x,y+24))
        if k%2:board.save(HERE/stem)
        print("camera",n,s,flush=True)


if __name__=="__main__":
    if "steps"in sys.argv:run()
    if "entry"in sys.argv:film([(1089,0),(1089,1),(1090,0),(1090,1)],stem_+"_entry.png")
    if "swing"in sys.argv:film([(1086,0),(1087,0),(1088,0),(1096,0)],stem_+"_swing.png")
    if "reverse"in sys.argv:film([(1086,1),(1087,1),(1088,1),(1096,1)],stem_+"_reverse.png")
