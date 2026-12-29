"""Selected actual actor projections, sampled geometry, no GUI."""
from motion0b_contact import *
import motion70_view as vis


def run():
    m,b=Model("M"),Model("B")
    colors.update(suit=(80,146,172),steel=(117,140,144),silk=(42,75,108),light=(217,230,221),blue=(31,105,186))
    left=select(m,"L")
    view=[]
    for pi,name in enumerate(("skin","light","silk","light","steel","suit","blue")):
        p=b.mesh(0,pi)
        faces=array("I")
        for t in p.triangles():
            if max(p.pos[3*i+1]for i in t)<.57:continue
            faces.extend(t)
        view.append((name,p,faces))
    board=Image.new("RGB",(1072,700),"white")
    pen=ImageDraw.Draw(board)
    for j,seat in enumerate([0,1]):
        row=rowget(1099,seat)
        a,c=row["oath"],row["echo"]
        camera=inverse(columns(row["camera"]))
        f=360/tan(radians(row["fov"]/2))
        poses={"M":[columns(t)for t in a["m"]],"B":[columns(t)for t in c["m"]]}
        vis.Posed=lambda p,pose:Posed(p,poses[p.model.key])
        anchor=point(c,"chest")
        d=transform(camera,scale(anchor,.001))
        def proj(pt):
            x,y,z=transform(camera,scale(pt,.001))
            return 2*f*(d[0]/d[2]-x/z),2*f*(y/z-d[1]/d[2]),235*z
        proj.perspective=True
        tile=draw_panel(view+left,None,proj,(522,319),(248 if seat else 290,166),1)
        board.paste(tile,(8+532*j,26))
        pen.text((8+532*j,6),"1099    seat %d   |   recorded camera 2x   |    clothed opponent + striking arm"%seat,fill="#203646",font=font)
        print(seat,"camera",flush=True)
        if seat==0:
            def overhead(pt):
                q=sub(pt,anchor)
                return q[0],q[2],q[1]
            # Show body depth at the strike. Exclude higher clothes/arms only in this crop.
            trunk=[]
            for name,p,faces in view:
                if name=="suit":
                    ids=array("I")
                    for t in p.triangles():
                        if 425<=t[0]<1905:ids.extend(t)
                    trunk.append((name,p,ids))
            tile=draw_panel(trunk+left,None,overhead,(522,319),(304,164),.51)
            board.paste(tile,(8,375))
            pen.text((8,352),"1099   |   overhead    |    selected jacket and striking arm",fill="#203646",font=font)
    vis.Posed=Posed
    ctx,pose,rest,r=read(m,594)
    q=joints(m,pose,rest,"L")
    frame=profile(q)
    def reverse(pt):
        x,y,z=frame(pt)
        return -x,y,-z
    twill=m.mesh(0,4)
    tile=draw_panel([("cloth",twill,twill.idx)]+left,pose,reverse,(522,319),(341,241),.42)
    board.paste(tile,(540,375))
    pen.text((540,352),"594    |    reverse elbow plane   |   Twill and left arm",fill="#203646",font=font)
    board.save(HERE/"motion0b_camera.png")


if __name__=="__main__":run()
