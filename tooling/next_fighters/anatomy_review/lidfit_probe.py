"""Local eye area of the supplied lidfit export. No original model runs or edits."""
from motion70_view import *
from echo_board import slice_triangle
from inspect_glb import WT
from math import sin,cos,atan2,asin
from bearing import collide
from fitted_review import ID
root=WT/"8e98"/BASE.name/"art/playable/oath_v12"
source=root/"fitted/micro/inputs/v11-trace.json"
MODELS["Lid"]=root/"lidfit/oath.glb"
SNAPSHOTS["Lid"]="406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797"
tags=("other","Rwhite","Riris","Rupper","Rlower","Lwhite","Liris","Lupper","Llower")
from collections import defaultdict
colors.update(other=(12,12,12))
for s in ("R","L"):
    colors.update({s+"white":(243,243,243),s+"iris":(0,255,255),s+"upper":(255,90,0),s+"lower":(160,52,32)})


def collect(m):
    panel=[]
    for part in (0,1,3):
        p=m.mesh(0,part)
        buckets=defaultdict(lambda:array("I"))
        for a,b,c in p.triangles():
            if max(p.pos[i*3+1]for i in (a,b,c))<1.77 or max(p.pos[i*3+2]for i in (a,b,c))<.096:continue
            tag="other"
            if part==0 and 4903<=a<5789:
                side="R"if a<5346 else"L"
                pos=(a-4903)%443
                tag=side+("white"if pos<111 else "lower"if pos<288 else "upper")
            if part==1 and 2334<=a<3310:
                tag=("R"if a<2822 else"L")+"iris"
            buckets[tag].extend((a,b,c))
        panel.extend((s,p,row)for s,row in buckets.items())
    for tag,p,row in panel:
        if tag!="other":print(tag,len(row)//3)
    return panel


def world(sk,j,basis):
    if not j:return ID
    return mul(world(sk,sk["parents"][j],basis),sk[basis][j])


def record(sk,m):
    return [mul(world(sk,j,"local"),inverse(world(sk,j,"rest")))for j in m.joints]


def realcam(row,sk,side,sz,mag):
    cam=mul(inverse(row["camera_world"]),sk["skeleton_world"])
    f=.5*row["size"][1]/tan(radians(.5*row["fov"]))
    target=sk["projected"]["eye."+side]
    def project(pt):
        v=transform(cam,scale(pt,.001))
        return mag*(800-f*v[0]/v[2]-round(target[0])),mag*(450+f*v[1]/v[2]-round(target[1])),v[2]
    project.perspective=True
    expected=project(scale(world(sk,"eye."+side,"local")[3],1000))
    err=dist(scale(expected[:2],1/mag),tuple(x-round(x)for x in target))
    return project,err


def measure(parts,pose,side,project,wh):
    # Omit contralateral coded eye surfaces from scattering into the count.
    panel=[(tag if tag.startswith(side)else "other",p,idx)for tag,p,idx in parts]
    im=draw_panel(panel,pose,project,wh,tuple(x/2 for x in wh),1.)
    pix=im.load()
    white=iris=0
    for y in range(im.height):
        for x in range(im.width):
            r,g,b=pix[x,y]
            if r==g==b and r>72:white+=1
            if not r and g==b and g>75:iris+=1
    return im,white,iris


def sample():
    m=Model("Lid")
    parts=collect(m)
    rep={"glb":m.stamp,"trace":stamp(source),"frames":[]}
    assert rep["trace"]["sha256"].startswith("b88815bf")
    mag=6
    wh=(36*mag,36*mag)
    board=Image.new("RGB",(4*224,2*260),"white")
    pen=ImageDraw.Draw(board)
    for row in json.loads(source.read_bytes()):
        if row["step"]not in (65,487):continue
        sk=next(p for p in row["actors"]if p["id"]=="oath")["skeletons"][0]
        matrices=record(sk,m)
        for i,side in enumerate(("R","L")):
            lid="lid."+side
            target,err=realcam(row,sk,side,wh,mag)
            im,white,iris=measure(parts,matrices,side,target,wh)
            hit={"step":row["step"],"mirror":row["mirror"],"side":side,
                "blink":dist(sk["local"][lid][3],sk["rest"][lid][3])/.032,"err":err,
                "white_px2":white/mag**2,"iris_px2":iris/mag**2}
            rep["frames"].append(hit)
            print(hit,flush=True)
            x,y=(i+2*int(row["mirror"]))*224,260*int(row["step"]==487)
            board.paste(im,(x+4,y+22))
            pen.text((x+5,y+1),str(row["step"])+"   "+side+"   mirror "+str(int(row["mirror"])),fill="#183247",font=font)
            pen.text((x+5,y+239),"White %.2f   Iris %.2f"%(white/mag**2,iris/mag**2),fill="#183247",font=font)
    board.save(HERE/"lidfit_406a4aac.png")
    (HERE/"lidfit_406a4aac.json").write_text(json.dumps(rep,indent=1),encoding="utf-8")


if __name__=="__main__":sample()
