"""2-D silhouettes & transverse sections. Geometry only, no renderer or GUI."""
from fourteen5 import *
from echo_board import slice_triangle
from bisect import bisect_left,bisect_right
from math import degrees,acos,dist
from collections import Counter
font=ImageFont.load_default(size=15)


def profile():
    canvas=Image.new("RGB",(4*342,880),"white")
    pen=ImageDraw.Draw(canvas)
    level=[34.31,46.31,64.31,76.31,82.31,88.31,120.31,180.31,195.31]
    pen.text((10,4),"14   |   static mesh, projected footprint and transverse skin sections   |   T = 0 at middle nail   |   GLB x 1000",fill=ink,font=font)
    for j,side in enumerate(("R","L")):
        arm,nails,s=sides[side]
        for k,key in enumerate(("14","14v5")):
            m=Model(key)
            xx,frame0=frame(m,side)
            x=342*(j*2+k)+12
            pen.text((x,30),side+"     "+("V4B" if k==0 else "V5")+"   /   "+m.stamp["sha256"][:8],fill=ink,font=font)
            points=[]
            sections=[[]for h in level]
            for part in (arm,nails):
                p=m.mesh(part)
                xyz=array("d")
                for i in range(p.count):xyz.extend(xx(p.point(i)))
                def pt(i):return tuple(xyz[3*i:3*i+3])
                for tri in p.triangles():
                    a,b,c=tri
                    if min(xyz[3*a],xyz[3*b],xyz[3*c])>211:continue
                    q=[pt(i)for i in tri]
                    if max(v[0] for v in q)<=211:
                        pen.polygon([(x+182+1.6*u,78+1.6*t)for t,u,v in q],fill=("#90aaba"if part==arm else hot))
                    if part!=arm:continue
                    low,high=min(v[0]for v in q),max(v[0]for v in q)
                    for l in range(bisect_left(level,low),bisect_right(level,high)):
                        cut=slice_triangle(q,0,level[l])
                        if len(cut)==2:sections[l].append(cut)
                del xyz
            for l,segs in enumerate(sections):
                h=level[l]
                pos=433+47*l
                pen.text((x,pos+6),str(int(h)),fill=grey,font=font)
                if h in (64.31,82.31,180.31):
                    pen.line([(x+10,78+1.6*h),(x+302,78+1.6*h)],fill="#cf773a",width=1)
                for seg in segs:
                    pen.line([(x+196+1.48*u,pos+19-.75*(v-10))for _,u,v in seg],fill=ink,width=1)
    canvas.save(HERE/"fourteen_profiles_fa527020.png")


def classify():
    r=json.loads((HERE/"fourteen_edges_fa527020.json").read_bytes())
    result={}
    m=Model("14v5")
    for side,(arm,nails,s)in sides.items():
        p=m.mesh(arm)
        xx,_=frame(m,side)
        pairs={}
        for row in r[side]:
            for deg,length,j,k,i,h in row['max_dihedral']:
                if deg<24:continue
                a,b,c=[p.point(q) for q in p.idx[3*j:3*j+3]]
                vv=norm(cross(sub(b,a),sub(c,a)))
                v=next(p.point(q)for q in p.idx[3*k:3*k+3]if q not in (i,h))
                pairs[str(j)+"/"+str(k)]={"degrees":deg,"length":length,"indices":[i,h],
                 "local":xx(p.point(i)),"other_in_front":dot(vv,sub(v,a))}
        result[side]=pairs
    (HERE/"fourteen_sharp_fa527020.json").write_text(json.dumps(result,indent=1),encoding="utf-8")


if __name__=="__main__":classify();profile()
