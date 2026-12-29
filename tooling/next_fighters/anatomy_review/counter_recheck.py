"""Lightweight, selected-frame wrapper over e550's independent checks.

Pass the motion output directory plus explicit frame numbers. Keep both seats'
trajectory.tsv.STEP.SEAT.json in --poses, or use the standard .new directory.
Model layouts are pinned to the known arm variants. No game code is executed.
"""
import argparse
from counter_e55_guard import *
import counter_e55_view as chart
from pathlib import Path
from hashlib import sha256


def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("steps",nargs="+",type=int)
    parser.add_argument("--poses",type=Path)
    parser.add_argument("--film",action="store_true")
    args=parser.parse_args()
    path=args.directory
    source=json.loads((path/"hashes.json").read_bytes())
    motion_hash=stamp(path/"fighter_motion.gd")["sha256"]
    assert source["visual/fighter_motion.gd"]==motion_hash
    assert source["fighters/oath.glb"]in (SNAPSHOTS["Game"],SNAPSHOTS["M"])
    assert source["fighters/echo.glb"]==SNAPSHOTS["B"]
    poses=args.poses or path/".new"
    def read0(n,s):
        return json.loads((poses/("trajectory.tsv.%s.%s.json"%(n,s))).read_bytes())
    parts=components()
    a=Model("Game")
    parts["head"]=(parts["arm"][0],"echo",0,8680)
    parts["far"]=(parts["jacket"][0],"echo",19312,24881)
    parts["Oath_Twill"]=(a.mesh(0,4),"oath",0,22188)
    parts["Oath_upper"]=(a.mesh(0,0),"oath",7581,7924)
    del parts["sleeve"],parts["arm"]
    chart.row=read0
    chart.defaultdict=defaultdict
    for n in args.steps:
        scenes=[read0(n,s)for s in (0,1)]
        s0,s1=scenes
        asymmetry=[]
        for s,scene in enumerate(scenes):
            assert scene["oath_seat"]==s and scene["step"]==n
            for who in ("oath","echo"):
                assert scene[who]["names"]==parts["glove"if who=="oath"else"head"][0].model.joints
        for who in ("oath","echo"):
            asymmetry.append(max(abs(v*(-1 if i<4 else 1)-w)for x,y in zip(s0[who]["m"],s1[who]["m"])
                                 for i,(v,w)in enumerate(zip(x,y))))
        state={"source":source,"crossing_y":"punch-axis V, relative to glove.L; GLB x 1000",
               "input":{s:stamp(poses/("trajectory.tsv.%s.%s.json"%(n,s)))for s in (0,1)},
               "used_arm_model":a.stamp,"mirrored_matrix_errors":asymmetry}
        for seat in ([0]if max(asymmetry)<1e-6 else[0,1]):
            q=scenes[seat]
            stuff,_=sections(q,parts)
            # The proximal-band check requires all three vertices below 7924.
            skin=parts["Oath_upper"][0]
            stuff["Oath_upper"]=[t for t in stuff["Oath_upper"]if max(skin.idx[t[0]*3:t[0]*3+3])<7924]
            pairs=[("glove","head"),("metal","head"),("glove","far"),("metal","far"),
                   ("metal","Oath_Twill"),("metal","Oath_upper"),("glove","jacket")]
            result={x+"_"+y:grouped(stuff,parts,x,y)for x,y in pairs}
            palm=point(q["oath"],"hand.L")
            glove=point(q["oath"],"glove.L")
            state[seat]={"crossings":result,"near":{name:near(palm,glove,point(q["echo"],name))for name in ("neck","chest")}}
            print(n,seat,{k:sum(t["count"]for t in v.values())for k,v in result.items()},flush=True)
            del stuff
        key="counter_review_"+motion_hash[:12]+"_"+str(n)+"_"+state["input"][0]["sha256"][:8]
        (HERE/(key+".json")).write_text(json.dumps(state,indent=1),encoding="utf-8")
        if args.film:
            # Apply each frame's own true camera; pose-equivalent pairs can be skipped by caller.
            views=chart.models()
            pic=Image.new("RGB",(1004,303),"white")
            pen=ImageDraw.Draw(pic)
            for seat in (0,1):
                tile=chart.draw(views,n,seat,(494,276))
                pen.text((4+502*seat,3),motion_hash[:8]+"   |   "+str(n)+"   |   seat "+str(seat),font=font,fill="#183247")
                pic.paste(tile,(4+502*seat,24))
            pic.save(HERE/(key+".png"))
            del views,pic


if __name__=="__main__":run()
