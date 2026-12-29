"""CPU diagnostic views of posed arm triangles. No lighting/material evaluation."""
from motion70 import *
from PIL import Image,ImageDraw,ImageFont
from math import tan,radians,ceil,floor
from array import array

colors={"skin":(216,145,97),"cloth":(103,131,159),"glove":(89,76,94),
        "metal":(229,166,83),"red":(184,52,55),"shell":(70,155,158)}
background=(239,244,248)
font=ImageFont.load_default(size=15)
light=norm((-.4,-.6,.7))


def select(m,side):
    right=side=="R"
    selected=[]
    if m.key=="B":
        parts=[(0,"skin",8680,11023),(5,"cloth",8619,14207)] if right else [
           (0,"skin",11023,13622),(5,"cloth",19312,24881),(1,"shell",2414,2582),
           (2,"shell",18970,19306),(4,"shell",5993,6161)]
    else:
        parts=[(0,"skin",6553,7581),(0,"skin",8609,10749),
               (5,"metal",12751,12927),(6,"glove",14550,16735)]if right else [
               (0,"skin",7581,8609),(6,"red",7378,14550),(5,"metal",6364,12751)]
    for pi,tint,lo,hi in parts:
        p=m.mesh(0,pi)
        use=set(range(lo,hi))
        if tint=="cloth":
            w,j=[m.accessor(p.a[k])for k in ("WEIGHTS_0","JOINTS_0")]
            bones={"upper_arm."+side,"forearm."+side}
            use={i for i in use if sum(w[k]for k in range(i*4,i*4+4)
                                     if m.joints[j[k]]in bones)>.48}
        faces=array("I")
        for a,b,c in p.triangles():
            if a in use and b in use and c in use:faces.extend((a,b,c))
        selected.append((tint,p,faces))
    return selected


def orthogonal(obj,other=False):
    w,f=obj["wrist"],obj["elbow"]
    x=norm(sub(obj["forearm_end"],f))
    if obj["transverse"]>1:
        y=sub(w,obj["forearm_end"])
    else:y=sub(obj["prop"],w)
    z=norm(cross(x,y))
    y=norm(cross(z,x))
    if other:y,z=z,scale(y,-1)
    return lambda pt:(dot(sub(pt,w),x),-dot(sub(pt,w),y),dot(sub(pt,w),z))


def real_project(key,step,side,mag):
    ctx=json.loads((root/("replay_"+step+".json")).read_bytes())["0/"+step]
    actor=ctx[labels[key]]
    c=inverse(columns(ctx["camera"]))
    center=actor["j"]["hand."+side]
    world=tuple(columns(v)for v in actor["m"])
    focus=transform(c,center[:3])
    focal=360/tan(radians(ctx["fov"]/2))
    def project(pt):
        u=transform(c,scale(pt,.001))
        return (mag*focal*(-u[0]/u[2]+focus[0]/focus[2]),
                mag*focal*(u[1]/u[2]-focus[1]/focus[2]),mag*235*u[2])
    residual=max(dist(project(scale(v[:3],1000))[:2],scale(sub(v[3:],center[3:]),mag))
                 for v in actor["j"].values())/mag
    return world,project,residual


def draw_panel(inputs,pose,project,wh,center,unit,device=True):
    w,h=wh
    tile=Image.new("RGB",wh,background)
    zbuf=array("d",[-float("inf")])*(w*h)
    pixels=tile.load()
    for tint,p,indices in inputs:
        if not device and tint=="shell":continue
        skin=Posed(p,pose)
        points={}
        for i in set(indices):
            x,y,z=project(skin.point(i))
            points[i]=(x*unit+center[0],y*unit+center[1],z*unit)
        it=iter(indices)
        for a,b,c in zip(it,it,it):
            q,r,s=points[a],points[b],points[c]
            if min(q[0],r[0],s[0])>w or max(q[0],r[0],s[0])<0:continue
            if min(q[1],r[1],s[1])>h or max(q[1],r[1],s[1])<0:continue
            n=geometry((q,r,s))
            if abs(n[2])<1e-7:continue
            if n[2]<0:n=scale(n,-1)
            k=.47+.58*max(0,dot(norm(n),light))
            color=tuple(round(ch*k)for ch in colors[tint])
            top,mid,bottom=sorted((q,r,s),key=lambda p:p[1])
            # Perspective-correct depth on game views, affine in arm-local crops.
            if getattr(project,"perspective",False):
                top,mid,bottom=((x,y,-1/z)for x,y,z in (top,mid,bottom))
            def edge(a,b,y):
                u=(y-a[1])/(b[1]-a[1])
                return (a[0]+u*(b[0]-a[0]),a[2]+u*(b[2]-a[2]))
            for y in range(max(0,ceil(top[1]-.5)),min(h,ceil(bottom[1]-.5))):
                one=edge(top,bottom,y+.5)
                two=edge(top,mid,y+.5)if y+.5<mid[1]else edge(mid,bottom,y+.5)
                (x0,z0),(x1,z1)=(one,two)if one[0]<=two[0]else (two,one)
                if x1-x0<1e-10:continue
                dz=(z1-z0)/(x1-x0)
                for x in range(max(0,ceil(x0-.5)),min(w,ceil(x1-.5))):
                    z=z0+(x+.5-x0)*dz
                    offset=y*w+x
                    if z>zbuf[offset]:
                        pixels[x,y]=color
                        zbuf[offset]=z
        del skin,points
    return tile


def local_views():
    m=Model("B")
    poses,rest,src=motion(m)
    for side,labels0 in (("L",("idle","light","release","282","894")),("R",("idle","light","seal","release","894"))):
        parts=select(m,side)
        w,h=400,195
        pic=Image.new("RGB",(3*w+12,len(labels0)*(h+22)+38),"white")
        pen=ImageDraw.Draw(pic)
        pen.text((8,6),"Echo "+side+"   /   70a3375c     |    joint displacement plane     |    orthogonal wrist crop    |    whole arm incl. prop",
                 fill="#203646",font=font)
        for i,label in enumerate(labels0):
            pose=poses[label]
            obj=joints(m,pose,rest,side)
            y=36+i*(h+22)
            pen.text((6,y),label+"    shift %.2f   |  forearm %.1f"%(obj["wrist_shift"],obj["lower"]),
                     fill="#203646",font=font)
            for j in range(3):
                project=orthogonal(obj,j==1)
                tile=draw_panel(parts,pose,project,(w,h),(210,100)if j<2 else (247,98),1.22 if j<2 else .46,j==2)
                pic.paste(tile,(4+j*(w+2),y+20))
        pic.save(HERE/("motion70_"+side+".png"))
        del parts,pic


def film_views():
    rows=(("B","L","282"),("B","L","894"),("B","R","894"),
          ("M","R","594"),("M","L","594"),("M","R","1099"),("M","R","1100"))
    pic=Image.new("RGB",(850,224*len(rows)+38),"white")
    pen=ImageDraw.Draw(pic)
    pen.text((10,6),"Replay   |   recorded camera at 1x   |   3x crop    |    CPU triangles, selected arm only",
             fill="#203646",font=font)
    group=None
    for k,(key,side,step) in enumerate(rows):
        if group!=(key,side):
            group=(key,side)
            m=Model(key)
            parts=select(m,side)
        y=34+k*224
        pen.text((5,y),labels[key]+"  "+side+"  /  "+step,fill="#203646",font=font)
        for v in (1,3):
            pose,project,res=real_project(key,step,side,v)
            project.perspective=True
            if v==1:print(key,step,side,"joint residual",res,flush=True)
            wh=(280,198)if v==1 else (560,198)
            tile=draw_panel(parts,pose,project,wh,(wh[0]//2,99),1)
            pic.paste(tile,(4 if v==1 else 288,y+22))
    pic.save(HERE/"motion70_camera.png")


if __name__=="__main__":
    import sys
    if "camera" in sys.argv:film_views()
    if "local" in sys.argv:local_views()
