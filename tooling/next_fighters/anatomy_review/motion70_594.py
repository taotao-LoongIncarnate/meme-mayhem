"""Narrow 594 crop including the actual other Oath surfaces as occluders."""
from motion70_view import *
from motion70_elbow import profile
from micro_probe import triangles
from bearing import collide


def run(reverse_only=False):
    m=Model("M")
    poses,rest,src=motion(m)
    pose=poses["594"]
    parts=[]
    palette=["skin","shirt","dark","dark","shirt","metal","red"]
    colors.update(shirt=(192,89,22),dark=(68,48,40))
    for pi,tint in enumerate(palette):
        p=m.mesh(0,pi)
        if pi==6:
            left=array("I")
            other=array("I")
            for tri in p.triangles():
                (left if 7378<=tri[0]<14550 else other).extend(tri)
            parts.extend([("red",p,left),("glove",p,other)])
        else:parts.append((tint,p,p.idx))
    obj=joints(m,pose,rest,"L")
    if reverse_only:
        original=profile(obj)
        def outside(pt):
            x,y,z=original(pt)
            return (-x,y,-z)
        tile=draw_panel(parts,pose,outside,(892,436),(660,248),.77)
        tile.save(HERE/"motion70_594_outer.png")
        return
    sk=Posed(m.mesh(),pose)
    metal=Posed(m.mesh(0,5),pose)
    gauntlet=list(triangles(metal,6364,12751))
    source=list(triangles(sk,7581,8609))
    record={"pose":stamp(root/"replay_594.json"),"glb":m.stamp}
    record["skin_vs_armor"]=collide(source,gauntlet)
    upper=[x for x in source if max(sk.p.idx[3*x[0]:3*x[0]+3])<7924]
    record["proximal_skin_vs_armor"]=collide(upper,gauntlet)
    print(record,flush=True)
    pic=Image.new("RGB",(930,710),"white")
    pen=ImageDraw.Draw(pic)
    world,cam,err=real_project("M","594","L",3)
    cam.perspective=True
    record["camera_residual"]=err
    for j,(trans,proj,unit)in enumerate(((world,cam,1),(pose,profile(obj),.7))):
        tile=draw_panel(parts,trans,proj,(912,318),(457,155)if j==0 else (252,212),unit)
        pic.paste(tile,(9,29+354*j))
        pen.text((12,7+j*354),["Oath 594 L | recorded perspective 3x, glove and cloth included, flat colors",
            "Same pose | arm plane, with torso and sleeve"][j],fill="#183247",font=font)
    pic.save(HERE/"motion70_594.png")
    (HERE/"motion70_594.json").write_text(json.dumps(record,indent=1),encoding="utf-8")


if __name__=="__main__":
    import sys
    run("outer" in sys.argv)
