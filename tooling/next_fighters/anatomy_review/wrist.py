"""Small orthographic depth probe across the exposed palm near the buckle."""
from array import array
from math import ceil, floor
from round2 import Model, local, HERE, json, hot, pal, make, T, S, K, axes
from PIL import Image, ImageDraw

L, R, B, H = 1330, 1490, 42, 104
W = R-L


def layer(part, start, stop):
    z = array("f",[-1e5])*(W*(H-B))
    face = array("i",[-1])*(W*(H-B))
    for side, tri in enumerate(part.triangles()):
        if not start <= tri[0] < stop:
            continue
        a,b,c = [local(part.point(i)) for i in tri]
        x0, x1 = max(L,ceil(min(a[0],b[0],c[0]))), min(R-1,floor(max(a[0],b[0],c[0])))
        y0, y1 = max(B,ceil(min(a[1],b[1],c[1]))), min(H-1,floor(max(a[1],b[1],c[1])))
        if x0 > x1 or y0 > y1:
            continue
        dx,dy = b[0]-a[0],b[1]-a[1]
        ex,ey = c[0]-a[0],c[1]-a[1]
        det = dx*ey-dy*ex
        if abs(det) < 1e-8:
            continue
        for x in range(x0,x1+1):
            for y in range(y0,y1+1):
                u = ((x-a[0])*ey-(y-a[1])*ex)/det
                v = (dx*(y-a[1])-dy*(x-a[0]))/det
                if min(u,v,1-u-v) >= -1e-9:
                    h = a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
                    i = (y-B)*W+x-L
                    if h > z[i]:
                        z[i],face[i] = h,side
    return z, face


def scan(key, im, tx):
    model = Model(key)
    skin,fg = layer(model.mesh(0,0),6400,7581)
    glv,fl = layer(model.mesh(0,6),14550 if key=="O12" else 14521,21000)
    metal,fm = layer(model.mesh(0,5),12751,12927)
    obs=[]
    for i,x in enumerate(skin):
        t,s = i%W+L,i//W+B
        color = "#f5f8fa"
        if glv[i]>-1e4:
            color = "#9bcbd4" if x>-1e4 else "#d7e7ed"
            if x>max(glv[i],metal[i]):
                obs.append({"T":t,"S":s,"Z_skin":round(x,4),"Z_leather":round(glv[i],4),
                            "out":round(x-glv[i],4),"skin_tri":fg[i],"leather_tri":fl[i]})
                color = "#c1365e"
        if metal[i]>max(x,glv[i],-1e4):
            color = "#dda452"
        im.rectangle((tx+(s-B)*3,55+3*(R-1-t),tx+(s-B)*3+2,57+3*(R-1-t)),fill=color)
    model.finish()
    print(key, len(obs), max(obs,key=lambda q:q["out"]) if obs else None)
    if obs:
        print([(a,min(q[a] for q in obs),max(q[a] for q in obs)) for a in ("T","S")])
    return {"input":model.stamp,"observations":obs}


def figure():
    pic=Image.new("RGB",(476,580),"white")
    pen=ImageDraw.Draw(pic)
    report={}
    for key,tx in (("O11",28),("O12",260)):
        report[key]=scan(key,pen,tx)
        pen.text((tx,8),key+"   /   "+report[key]["input"]["sha256"][:8],fill="#223343")
        pen.text((tx,32),"S 42                  103",fill="#223343")
        pen.text((tx-24,55),"1489",fill="#223343")
        pen.text((tx-24,525),"1330",fill="#223343")
    pen.text((26,549),"Red: forearm closer to viewer than glove and buckle",fill="#9e1944")
    pic.save(HERE/"wrist_97c59822.png")
    (HERE/"wrist_97c59822.json").write_text(json.dumps(report,separators=(",",":")),encoding="utf-8")
    make(("O12","wrist_lines",[(0,6,lambda i: pal if i>=14550 else None),
           (0,0,lambda i: hot if 6400<=i<=7580 else None)],
           axes(T,S,K),[1385.5,1397.5,1402.5,1413.5], (23,126,34,122), "Palm side | red forearm vs. leather"))


if __name__ == "__main__":
    figure()
