"""Static sections of 04, wrist revision 2d342dd7. No scene evaluation."""
from round2 import *
from array import array
from echo_board import slice_triangle
from collections import Counter
MODELS["04B"]=STAT/"04_hands/wrist/Bolt.glb"
SNAPSHOTS["04B"]="2d342dd7caa4bf001a96f760ec7dc7b47e5f235bc5aacb59025fc939e05f71e8"
P=(352.13,1517.54,-123.52)
AL=norm((46.19,54.35,0.))
BL=norm((54.35,-46.19,-13.78))
DL=cross(BL,AL)


def views():
    lead=[(15,0,constant(ink)),(15,1,constant(hot))]
    trail=[(14,0,constant(ink)),(14,1,constant(hot))]
    yield ("04B","lead_B",lead,axes(AL,BL,DL,P),[1.5,7.5,14.5,21.5],
           (-58,132,-125,41),"04 wrist revision | tangential through finger tips")
    yield ("04B","lead_long_B",lead,axes(BL,AL,DL,P),[0.12,23.8,48.0,72.7],
           (-106,69,-118,37),"04 wrist revision | from finger tip into palm")
    yield ("04B","trail_B",trail,axes(J,I,K),[993.5,1006.5,1017.5,1030.5],
           (-475,-282,180,341),"04 wrist revision | trailing hand")
    yield ("04B","wrist_L_B",lead,axes(J,I,K),[1350.5,1395.5,1410.5,1430.5],
           (270,465,-263,-87),"04 lead | forearm through wrist to palm")
    yield ("04B","wrist_R_B",trail,axes(J,I,K),[1055.5,1085.5,1115.5,1138.5],
           (-466,-271,135,305),"04 trail | palm through wrist to forearm")


def section_loops(model, case, planes, cut):
    """Joined skin and nail cross-sections; count actual contours, not faces."""
    from bisect import bisect_left, bisect_right
    segments=[[]for _ in planes]
    for idx,pi,_ in case[2]:
        part=model.mesh(idx,pi)
        xform=case[3]
        xyz=array("d")
        for i in range(part.count):
            xyz.extend(xform(part.point(i)))
        for a,b,c in part.triangles():
            ix=[3*a,3*b,3*c]
            lo=min(xyz[i]for i in ix)
            hi=max(xyz[i]for i in ix)
            if hi<planes[0] or lo>planes[-1]:
                continue
            for k in range(bisect_left(planes,lo),bisect_right(planes,hi)):
                pts=slice_triangle([xyz[i:i+3]for i in ix],0,planes[k])
                if len(pts)!=2:
                    continue
                a0,b0=[(round(pt[1],5),round(pt[2],5)) for pt in pts]
                if a0!=b0:
                    segments[k].append((a0,b0))
        del xyz,part
    result=[]
    for h,seg in zip(planes,segments):
        graph={}
        for a,b in seg:
            graph.setdefault(a,set()).add(b)
            graph.setdefault(b,set()).add(a)
        unpaired=sum(len(v)!=2 for v in graph.values())
        loops=[]
        while graph:
            pending=[next(iter(graph))]
            pts=[]
            while pending:
                v=pending.pop()
                if v in graph:
                    pts.append(v)
                    pending.extend(graph.pop(v))
            xs,ys=zip(*pts)
            loops.append([round(min(xs),3),round(max(xs),3),round(min(ys),3),round(max(ys),3)])
        loops.sort()
        result.append({"plane":h,"bounds":loops,"unpaired":unpaired,
                       "fingers_in_band":sum(b[3]>cut for b in loops)if cut is not None else None})
    return result


def check():
    model=Model("04B")
    report={"glb":model.stamp, "blend":stamp(model.path.with_suffix(".blend")),
            "basis":[P,AL,BL,DL],"finger_band":"lead_B only: loop D max > -10"}
    assert report["blend"]["sha256"].startswith("333cd148")
    for i,c in enumerate(views()):
        if i==1:continue
        plane_sets={0:[j+.5 for j in range(1,22)],2:[j+.5 for j in range(993,1031)],
                    3:[j+.5 for j in range(1345,1440,4)],4:[j+.5 for j in range(1055,1145,4)]}
        rows=section_loops(model,c,plane_sets[i],-10 if i==0 else None)
        report[c[1]]=rows
        print(c[1],Counter((len(r["bounds"]),r["unpaired"],r["fingers_in_band"])for r in rows))
        print(rows[0],rows[-1])
    model.finish()
    (HERE/"bolt_second_2d342dd7.json").write_text(json.dumps(report,indent=1),encoding="utf-8")


if __name__=="__main__":
    import sys
    if "loops" in sys.argv:check()
    for view in views():
        if view[1] in sys.argv:
            make(view)
