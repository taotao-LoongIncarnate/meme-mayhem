"""Selected new poses only, same 70a3375c flat geometric projections."""
from motion45 import *


def arm():
    m,poses,rest,r=start("M")
    pose=poses["594"]
    obj=joints(m,pose,rest,"L")
    colors.update(shirt=(192,89,22),dark=(68,48,40))
    parts=[]
    for pi,tint in enumerate(("skin","shirt","dark","dark","shirt","metal","red")):
        p=m.mesh(0,pi)
        if pi==6:
            left=array("I")
            other=array("I")
            for tri in p.triangles():
                (left if 7378<=tri[0]<14550 else other).extend(tri)
            parts.extend([("red",p,left),("glove",p,other)])
        else:parts.append((tint,p,p.idx))
    world,cam,err=real_project("M","594","L",3)
    cam.perspective=True
    plane=profile(obj)
    def back(pt):
        x,y,z=plane(pt)
        return -x,y,-z
    print("camera",err,flush=True)
    pic=Image.new("RGB",(930,3*390),"white")
    pen=ImageDraw.Draw(pic)
    for k,(trans,proj,scale0,ctr)in enumerate(((world,cam,1,(457,175)),(pose,plane,.7,(252,292)),(pose,back,.7,(660,292)))):
        tile=draw_panel(parts,trans,proj,(912,355),ctr,scale0)
        pic.paste(tile,(9,30+390*k))
        pen.text((12,8+390*k),"452592d9    Oath    594 L   |   "+["seat 0, camera 3x","elbow plane","reverse elbow plane"][k],
                font=font,fill="#183247")
        print(k,flush=True)
    pic.save(HERE/"motion45_594.png")


def echo_arm():
    m,poses,rest,r=start("B")
    w,h=400,195
    pic=Image.new("RGB",(3*w+12,5*(h+22)+38),"white")
    pen=ImageDraw.Draw(pic)
    pen.text((8,6),"Echo   /   452592d9     |    joint displacement plane     |    orthogonal wrist crop    |    whole arm incl. prop",
                 fill="#203646",font=font)
    last=None
    for i,(side,name)in enumerate((("L","282"),("L","hit"),("L","894"),("R","release"),("R","seal"))):
        if last!=side:parts=select(m,side)
        last=side
        pose=poses[name]
        obj=joints(m,pose,rest,side)
        y=36+i*(h+22)
        pen.text((6,y),name+"  "+side+"     shift %.2f   |  forearm %.1f"%(obj["wrist_shift"],obj["lower"]),
                fill="#203646",font=font)
        for j in range(3):
            project=orthogonal(obj,j==1)
            tile=draw_panel(parts,pose,project,(w,h),(210,100)if j<2 else (247,98),1.22 if j<2 else .46,j==2)
            pic.paste(tile,(4+j*(w+2),y+20))
        print(name,side,flush=True)
    pic.save(HERE/"motion45_echo.png")


if __name__=="__main__":
    for item in sys.argv[1:]:
        {"oath":arm,"echo":echo_arm}[item]()
