"""Counter e550 / keep the same jacket, glove and punch-axis convention."""
from counter_e55 import *
from collections import defaultdict
from math import ceil


def locate(row):
    hand,glove,tip=[point(row["oath"],n+".L")for n in ("hand","glove","fist_socket")]
    forward=norm(sub(glove,hand))
    u=norm(cross(forward,(0,1,0)))
    v=cross(u,forward)
    def local(p):
        d=sub(p,glove)
        return dot(d,u),dot(d,v),dot(d,forward)
    return local,{"glove":glove,"D":forward,"U":u,"V":v,"hand":local(hand),"tip":local(tip),
                  "chest":local(point(row["echo"],"chest"))}


def grid_intersections(weapon,clothing):
    def boxes(tris):
        for i,tri in tris:
            yield i,tri,tuple((min(row),max(row))for row in zip(*tri))
    def cells(b):
        (a,x),(c,y),(d,z)=b
        for i in range(floor(a/16),floor(x/16)+1):
            for j in range(floor(c/16),floor(y/16)+1):
                for k in range(floor(d/16),floor(z/16)+1):
                    yield i,j,k
    bins=defaultdict(list)
    for i,p,b in boxes(weapon):
        for tag in cells(b):
            bins[tag].append((i,p,b))
    hit=[]
    for j,q,c in boxes(clothing):
        seen=set()
        for tag in cells(c):
            for i,p,b in bins.get(tag,[]):
                if i in seen:continue
                seen.add(i)
                if any(a>y or b0<x for (a,b0),(x,y)in zip(b,c)):continue
                result=proper(p,q)
                if result:hit.append((i,j))
    return {"count":len(hit),"sample":hit[:4]}


def components():
    a,b=Model("Game"),Model("B")
    meshes={tag:((a if role=="oath"else b).mesh(0,pi),role,lo,hi)
            for tag,(role,pi,lo,hi)in keymesh.items()}
    meshes["sleeve"]=(meshes["jacket"][0],"echo",8619,14207)
    meshes["arm"]=(b.mesh(0,0),"echo",8680,11023)
    return meshes


def sections(row,meshes,extras=True):
    xf,frame=locate(row)
    allrows={}
    for tag,(p,role,lo,hi)in meshes.items():
        if not extras and tag in ("sleeve","arm"):continue
        obj=Posed(p,[columns(t)for t in row[role]["m"]])
        tri=[]
        for k,index in enumerate(p.triangles()):
            if not lo<=index[0]<hi:continue
            pts=tuple(xf(obj.point(i))for i in index)
            tri.append((k,pts))
        allrows[tag]=tri
    return allrows,frame


def ranges(rows):
    rays={k:line_profile(rows[k],4)for k in ("jacket","glove","metal")}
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
        out[name]={"all":summary(data),"core":summary(core),"axis":next((d for d in data if d["uv"]==(0,0)),None),
                   "axis_values":[sorted(rays[tag].get((0,0),[]))for tag in (name,"jacket")]}
    return out


def run():
    meshes=components()
    out={"source":expected,"window":{}}
    sheet=Image.new("RGB",(1200,1340),"white")
    pen=ImageDraw.Draw(sheet)
    for j,n in enumerate(unique):
        row=get(n)
        rows,frame=sections(row,meshes)
        rec=out["window"][n]={"frame":frame,"near":{},"rays":ranges(rows)}
        for seat in (0,1):
            scene=get(n,seat)
            hand,glove=[point(scene["oath"],t+".L")for t in ("hand","glove")]
            rec["near"][seat]={k:near(hand,glove,point(scene["echo"],k))for k in ("neck","chest")}
        rec["crossings"]={a+"_"+b:grid_intersections(rows[a],rows[b])for a in ("glove","metal")for b in ("jacket","arm","sleeve")}
        ray=rec["rays"]["glove"]
        print(n,round(min(q[0]for q in rec["near"][0].values()),2),ray["all"]["n"],ray["all"]["exit_rays"],
              "axis",ray["axis"],"worst",(ray["all"]["max_overlap"]or {}).get("overlap"),
              {k:v["count"]for k,v in rec["crossings"].items()},flush=True)
        if n in (1098,1099,1110,1112):
            index=(1098,1099,1110,1112).index(n)
            for ax in (1,0):
                x0,y0=(1-ax)*600+242,index*335+184
                sc=.68
                pen.text((x0-218,y0-172),str(n)+"    |    "+"UV"[ax]+" = 0   |   glove axis >   |   grid 100 mm",font=font,fill="#274154")
                for step in range(-3,5):
                    pen.line((x0+step*100*sc,y0-141,x0+step*100*sc,y0+141),fill="#e3eaf1")
                for step in range(-2,3):
                    pen.line((x0-213,y0+step*100*sc,x0+330,y0+step*100*sc),fill="#e3eaf1")
                for name,color in (("jacket","#0a7882"),("metal","#bc8736"),("glove","#b9354b")):
                    for _,tri in rows[name]:
                        if min(v[ax]for v in tri)>0 or max(v[ax]for v in tri)<0:continue
                        pts=slice_triangle(tri,ax,0)
                        if len(pts)!=2:continue
                        coords=[(x0+q[2]*sc,y0-q[1-ax]*sc)for q in pts]
                        if any(abs(y-y0)>145 or x>x0+335 or x<x0-216 for x,y in coords):continue
                        pen.line(coords,fill=color,width=2)
                pen.line((x0-171,y0,x0+266,y0),fill="#5b687b")
                for k,col in (("hand","#ab4550"),("tip","#ab4550"),("chest","#0a7882"),(None,"#bd4653")):
                    v=frame[k]if k else(0,0,0)
                    x,y=x0+v[2]*sc,y0-v[1-ax]*sc
                    pen.ellipse((x-3,y-3,x+3,y+3),fill=col)
        del rows
    sheet.save(HERE/"counter_e55_axes.png")
    (HERE/"counter_e55_contact.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":run()
