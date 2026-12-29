"""World-space Echo torso versus Oath glove, using the recorded actor scales."""
from motion0b import *
from echo_board import slice_triangle
from nails import hits
from collections import defaultdict
from math import ceil
keymesh={"jacket":("echo",5,425,1905),"glove":("oath",6,7378,14550),"metal":("oath",5,6364,12751)}


def rowget(step,seat):
    return json.loads((trace/("trajectory.tsv.%d.%d.json"%(step,seat))).read_bytes())


def point(actor,bone):return scale(actor["j"][bone][:3],1000)


def near(a,b,x):
    d=sub(b,a)
    t=max(0,min(1,dot(sub(x,a),d)/dot(d,d)))
    return dist(tuple(u+t*v for u,v in zip(a,d)),x),t


def line_profile(tris,unit):
    rods=defaultdict(list)
    for idx,tri in tris:
        x,y,z=zip(*tri)
        for u in range(ceil(min(x)/unit),floor(max(x)/unit)+1):
            for v in range(ceil(min(y)/unit),floor(max(y)/unit)+1):
                d=hits((unit*u,unit*v),*tri)
                if d is not None:rods[unit*u,unit*v].append(d)
    return rods


def run():
    echo=Model("B")
    oath=Model("M")
    rep={"hashes":expected,"glb":[echo.stamp,oath.stamp],"metric":{}}
    for n in [594,602,604,607,609,1099,1100]:
        for seat in (0,1):
            row=rowget(n,seat)
            a,b=row["oath"],row["echo"]
            hand,glove=[point(a,j+".L")for j in ("hand","glove")]
            pairs={k:near(hand,glove,point(b,k))for k in ("neck","chest")}
            rep["metric"][str(n)+"/"+str(seat)]=pairs
            print(n,seat,pairs,flush=True)
    row=rowget(1099,0)
    a,b=row["oath"],row["echo"]
    hand,glove,tip=[point(a,k+".L")for k in ("hand","glove","fist_socket")]
    direction=norm(sub(glove,hand))
    shift=norm(cross(direction,(0,1,0)))
    up=cross(shift,direction)
    def local(v):
        q=sub(v,glove)
        return dot(q,shift),dot(q,up),dot(q,direction)
    rep["frame"]={"glove":glove,"D":direction,"U":shift,"V":up,"chest":local(point(b,"chest")),
                  "hand":local(hand),"tip":local(tip)}
    allrows={}
    for name,(role,pi,lo,hi) in keymesh.items():
        model=echo if role=="echo"else oath
        part=Posed(model.mesh(0,pi),[columns(v)for v in row[role]["m"]])
        faces=[]
        for k,t in enumerate(part.triangles()):
            if not lo<=t[0]<hi:continue
            xyz=tuple(local(part.point(i))for i in t)
            faces.append((k,xyz))
        allrows[name]=faces
        print(name,len(faces),[tuple(round(f(v),2)for f in (min,max))for v in zip(*(q for _,tri in faces for q in tri))])
    units=4
    rays={k:line_profile(faces,units)for k,faces in allrows.items()}
    out={}
    for name in ("glove","metal"):
        data=[]
        for uv,hit in rays[name].items():
            wall=rays["jacket"].get(uv,[])
            if len(wall)<2:continue
            front,back=min(wall),max(wall)
            entry,exit0=min(hit),max(hit)
            if front<exit0 and entry<back:
                data.append({"uv":uv,"jacket":[front,back],"object":[entry,exit0],"front_depth":exit0-front,
                             "overlap":min(back,exit0)-max(entry,front),"remaining":back-exit0})
        core=[d for d in data if hypot(*d["uv"])<70]
        def summary(rr):
            return {"n":len(rr),"exit_rays":sum(d["remaining"]<0 for d in rr),
                "lowest_margin":min(rr,key=lambda d:d["remaining"],default=None),
                "max_overlap":max(rr,key=lambda d:d["overlap"],default=None)}
        out[name]={"all":summary(data),"core":summary(core),"axis":next((d for d in data if d["uv"]==(0,0)),None)}
        print(name,out[name])
    rep["sections"]=out
    (HERE/"motion0b_1099.json").write_text(json.dumps(rep,indent=1),encoding="utf-8")
    sheet=Image.new("RGB",(1160,710),"white")
    pen=ImageDraw.Draw(sheet)
    for idx,(ax,plane)in enumerate(((1,0),(0,0),(1,55),(1,-55))):
        x0,y0=(idx%2)*580+302,(idx//2)*355+190
        sc=.88
        pen.text((x0-286,y0-180),"1099   /   "+"UV"[ax]+" = "+str(plane)+"   |   fist axis >    |    100 mm grid",font=font,fill="#274154")
        for s in range(-3,4):pen.line((x0+sc*s*100,y0-148,x0+sc*s*100,y0+148),fill="#e3eaf1")
        for s in range(-1,2):pen.line((x0-285,y0-sc*s*100,x0+266,y0-sc*s*100),fill="#e3eaf1")
        for name,color in (("jacket","#0a7882"),("metal","#bc8736"),("glove","#b9354b")):
            for _,tri in allrows[name]:
                if min(p[ax]for p in tri)>plane or max(p[ax]for p in tri)<plane:continue
                pts=slice_triangle(tri,ax,plane)
                if len(pts)!=2:continue
                coords=[(x0+q[2]*sc,y0-q[1-ax]*sc) for q in pts]
                if any(abs(y-y0)>149 or x>x0+266 or x<x0-285 for x,y in coords):continue
                pen.line(coords,fill=color,width=2)
        pen.line((x0-178,y0,x0+125,y0),fill="#5b687b")
        for k,col in (("hand","#ab4550"),("tip","#ab4550"),("chest","#0a7882"),(None,"#bd4653")):
            v=rep["frame"][k]if k else(0,0,0)
            x,y=x0+v[2]*sc,y0-v[1-ax]*sc
            pen.ellipse((x-3,y-3,x+3,y+3),fill=col)
    sheet.save(HERE/"motion0b_1099.png")


if __name__=="__main__":run()
