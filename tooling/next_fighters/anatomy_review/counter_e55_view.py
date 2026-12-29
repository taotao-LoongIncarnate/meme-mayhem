"""Unlit-material IDs on the exact actor matrices, clipped to the hand/torso area."""
from counter_e55 import *
import motion70_view as vis
entry=root/"entry_1088_1091"
tints={"Game":["skin","ivory","dark","dark","twill","metal","glove"],
        "B":["other","ivory","ink","shine","silver","cloth","cyan"]}
colors.update(ivory=(231,217,188),dark=(78,48,30),twill=(186,102,42),other=(224,162,122),
              ink=(41,65,108),shine=(112,212,225),silver=(124,154,159),cloth=(71,137,167),cyan=(29,179,195))
def row(n,s):
    return json.loads((entry/("trajectory.tsv.%d.%d.json"%(n,s))).read_bytes())if n<1096 else get(n,s)


def trace_joint(n,s):
    record=row(n,s)
    actor=record["oath"]
    return {k:actor["j"][k]for k in ["root","chest","clavicle.L","upper_arm.L","forearm.L","hand.L","fist_socket.L","forearm.R"]}


def inspect():
    data={"source":expected,"entry":{}}
    for s in (0,1):
        poses={n:trace_joint(n,s)for n in (1088,1089,1090,1091,1096,1097,1098,1099,1100,1109,1110,1111,1112)}
        deltas={}
        for n,q in poses.items():
            if n-1 not in poses:continue
            old=poses[n-1]
            stats={}
            for k,v in q.items():
                diff=sub(v,old[k])
                rel=sub(diff,sub(q["upper_arm.L"],old["upper_arm.L"]))
                stats[k]={"millimeters":hypot(*diff[:3])*1000,"px":hypot(*diff[3:]),
                          "relative_to_shoulder_mm":hypot(*rel[:3])*1000,"relative_to_shoulder_px":hypot(*rel[3:])}
            deltas[n]=stats
        data["entry"][s]={"coords":poses,"delta":deltas,
            "1090_equals_1096":row(1090,s)["oath"]["m"]==row(1096,s)["oath"]["m"],
            "sources":{n:stamp(entry/("trajectory.tsv.%d.%d.json"%(n,s)))for n in range(1088,1092)}}
        print(s,deltas[1090],flush=True)
    (HERE/"counter_e55_joints.json").write_text(json.dumps(data,indent=1),encoding="utf-8")


def models():
    view=[]
    for key in ("Game","B"):
        m=Model(key)
        for pi,name in enumerate(tints[key]):
            p=m.mesh(0,pi)
            groups=defaultdict(lambda:array("I"))
            for t in p.triangles():
                if max(p.pos[3*i+1]for i in t)<.70 or min(p.pos[3*i+1]for i in t)>2.05:continue
                tag="red"if key=="Game"and pi==6 and 7378<=t[0]<14550 else name
                groups[tag].extend(t)
            view.extend((tag,p,faces)for tag,faces in groups.items())
    return view


def draw(view,n,s,size):
    ctx=row(n,s)
    viewmat=inverse(columns(ctx["camera"]))
    f=360/tan(radians(ctx["fov"]/2))
    pose={key:[columns(t)for t in ctx[labels[key]]["m"]]for key in ("B","Game")}
    vis.Posed=lambda p,unused:Posed(p,pose[p.model.key])
    def proj(pt):
        x,y,z=transform(viewmat,scale(pt,.001))
        return -f*x/z,45+f*y/z,z
    proj.perspective=True
    tile=draw_panel(view,None,proj,size,(size[0]/2,size[1]/2),1.)
    vis.Posed=Posed
    return tile


def display(view,keys,seats,path):
    a,b=494,276
    board=Image.new("RGB",((a+8)*2,(b+27)*(len(keys)*len(seats)//2)),"white")
    pen=ImageDraw.Draw(board)
    for k,(n,s)in enumerate((n,s)for n in keys for s in seats):
        tl=draw(view,n,s,(a,b))
        x=4+k%2*(a+8)
        y=k//2*(b+27)
        pen.text((x+3,y+4),"e5504d66   |    %d    |   seat %d   |   1280 x 720 crop 1x"%(n,s),font=font,fill="#183247")
        board.paste(tl,(x,y+24))
        print(n,s,flush=True)
    board.save(HERE/path)


if __name__=="__main__":
    from collections import defaultdict
    if "entry" in sys.argv:inspect()
    view=models()
    if "entry" in sys.argv:display(view,[1089,1090],[0,1],"counter_e55_entry.png")
    if "swing" in sys.argv:display(view,[1096,1097,1098,1099,1110,1112],[0],"counter_e55_swing.png")
    if "mirror" in sys.argv:display(view,[1099,1109],[0,1],"counter_e55_pause.png")
