"""Profile the selected elbows on the current matrices. No engine execution."""
from motion70_view import *
from echo_second import skin_check
from micro_probe import compare,triangles


def profile(obj):
    w,f,u=obj["wrist"],obj["elbow"],obj["shoulder"]
    x=norm(sub(w,f))
    z=norm(cross(x,sub(u,f)))
    y=norm(cross(z,x))
    def project(pt):
        r=sub(pt,f)
        return dot(r,x),-dot(r,y),dot(r,z)
    return project


def run():
    m=Model("M")
    poses,rest,src=motion(m)
    p=m.mesh()
    out={"source":m.stamp,"motion":stamp(src)}
    panel=Image.new("RGB",(1090,314*4+40),"white")
    pen=ImageDraw.Draw(panel)
    pen.text((10,6),"Oath   /   elbow plane   |   left: selected arm + gauntlet   |   right: underlying arm section, sleeve omitted",
             fill="#203646",font=font)
    row=0
    for side,lo,hi in (("L",7581,8609),("R",6553,7581)):
        parts=select(m,side)
        for key in ("282","594","1099","1100"):
            posed=Posed(p,poses[key])
            posed.idx=p.idx
            class Wrapper:
                def mesh(self):return posed
            a=skin_check(Wrapper(),lo,hi)
            q=joints(m,poses[key],rest,side)
            summary=out[key+side]={"elbow_angle":q["elbow_angle"],"tested":a["pairs_tested"],
                "crossings":len(a["proper"]),"sample":a["proper"][:3]}
            if side=="R":
                arm=list(triangles(posed,6553,7581))
                summary["fittings"]={tag:compare(arm,list(triangles(
                   Posed(m.mesh(0,pi),poses[key]),start,end)))for tag,pi,start,end in (
                       ("plate",6,16387,16439),("stud1",5,12751,12839),("stud2",5,12839,12927))}
            print(key,side,summary,flush=True)
            if (key,side)not in (("282","L"),("594","L"),("594","R"),("1099","R")):continue
            for j in (0,1):
                selected=parts if j==0 else [t for t in parts if t[0]=="skin" and t[2][0]<8609]
                tile=draw_panel(selected,poses[key],profile(q),(539,282),(178,183),.40)
                panel.paste(tile,(4+542*j,62+314*row))
            pen.text((9,36+314*row),key+" "+side+"   |    %.2f deg"%q["elbow_angle"],fill="#203646",font=font)
            row+=1
    panel.save(HERE/"motion70_elbow.png")
    (HERE/"motion70_elbow.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":
    run()
