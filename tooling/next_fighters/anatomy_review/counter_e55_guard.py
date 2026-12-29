"""World-space horizontal and skin evidence around the parry, including the remote side."""
from counter_e55_overlap import *
from collections import defaultdict


def grouped(rows,parts,first,second):
    def index(q):
        axes=tuple((min(a),max(a))for a in zip(*q))
        cells=[range(floor(a/18),floor(b/18)+1)for a,b in axes]
        return axes,[(i,j,k)for i in cells[0]for j in cells[1]for k in cells[2]]
    grid=defaultdict(list)
    for i,p in rows[first]:
        bounds,keys=index(p)
        for key in keys:grid[key].append((i,p,bounds))
    comp=parts[second][0]
    model=comp.model
    w,b=[model.accessor(comp.a[q])for q in ("WEIGHTS_0","JOINTS_0")]
    out={}
    for j,q in rows[second]:
        bounds,keys=index(q)
        used=set()
        for key in keys:
            for i,p,a in grid.get(key,[]):
                if i in used:continue
                used.add(i)
                if any(x>l or y<h for (x,y),(h,l)in zip(a,bounds)):continue
                if not proper(p,q):continue
                terms=Counter()
                for t in comp.idx[j*3:j*3+3]:
                    for l in range(4*t,4*t+4):
                        terms[model.joints[b[l]]]+=w[l]
                tag=terms.most_common(1)[0][0]
                end=out.setdefault(tag,{"count":0,"example":[i,j],"y":[9999,-9999]})
                end["count"]+=1
                end["y"]=[min(end["y"][0],bounds[1][0]),max(end["y"][1],bounds[1][1])]
    return out


def generate():
    parts=components()
    a=Model("Game")
    parts["head"]=(parts["arm"][0],"echo",0,8680)
    parts["far"]=(parts["jacket"][0],"echo",19312,24881)
    parts["Oath_Twill"]=(a.mesh(0,4),"oath",0,22188)
    parts["Oath_upper"]=(a.mesh(0,0),"oath",7581,7924)
    del parts["sleeve"],parts["arm"]
    sheet=Image.new("RGB",(1170,1376),"white")
    pen=ImageDraw.Draw(sheet)
    report={}
    for j,(n,heights)in enumerate([(1089,(1514,1310)),(1096,(1460,1350)),(1099,(1250,1150)),(1110,(1250,1150))]):
        scene=row(n,0)
        records=report[n]={}
        allrows={}
        for tag,(p,role,lo,hi)in parts.items():
            if n>1096 and tag in ("Oath_Twill","Oath_upper","head"):continue
            obj=Posed(p,[columns(v)for v in scene[role]["m"]])
            triangles=[]
            for k,t in enumerate(p.triangles()):
                if lo<=t[0]<hi and (tag!="Oath_upper"or max(t)<hi):
                    triangles.append((k,tuple(obj.point(i)for i in t)))
            allrows[tag]=triangles
        for a0,b0 in ([("glove","far"),("metal","far")] +
                     ([("glove","head"),("metal","head")]if n<=1096 else [])+
                     ([("metal","Oath_Twill"),("metal","Oath_upper")] if n==1089 else [])):
            records[a0+"_"+b0]=grouped(allrows,parts,a0,b0)
        print(n,records,flush=True)
        origin=point(scene["oath"],"glove.L")
        for c,h in enumerate(heights):
            x0,y0=(c*582+269,j*340+185)
            pen.text((x0-258,y0-178),"%s  |   Y = %d mm   |   X right   |   +Z down   |   grid 100 mm"%(n,h),font=font,fill="#183247")
            sc=.55
            for k in range(-4,6):
                pen.line((x0+k*100*sc,y0-151,x0+k*100*sc,y0+145),fill="#e1e6ec")
            for k in range(-2,3):pen.line((x0-253,y0+k*100*sc,x0+302,y0+k*100*sc),fill="#e1e6ec")
            for tag,color in (("Oath_Twill","#cf9d66"),("Oath_upper","#a47047"),("head","#663fa6"),("far","#2380bf"),
                ("jacket","#0b776b"),("metal","#c48216"),("glove","#bf244b")):
                for k,tri in allrows.get(tag,[]):
                    if min(v[1] for v in tri)>h or max(v[1] for v in tri)<h:continue
                    pts=slice_triangle(tri,1,h)
                    if len(pts)!=2:continue
                    coords=[(x0+(x-origin[0])*sc,y0+(z-origin[2])*sc)for x,_,z in pts]
                    if any(abs(y-y0)>148 or x-x0>308 or x0-x>253 for x,y in coords):continue
                    pen.line(coords,fill=color,width=2)
        del allrows
    sheet.save(HERE/"counter_e55_guard.png")
    (HERE/"counter_e55_guard.json").write_text(json.dumps(report,indent=1),encoding="utf-8")


if __name__=="__main__":generate()
