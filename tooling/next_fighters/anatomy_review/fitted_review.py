"""One small CPU read of the palm and the 594 sample. No engine or asset writes."""
from round2 import *
from wrist import layer, W, L, B
from contacts12 import sheet, gap, seam, clip, turn, edges
from inspect_glb import unpack
from echo_board import slice_triangle
from PIL import Image,ImageDraw,ImageFont

MODELS["Fit"]=MODELS["O12"].parent/"fitted/oath.glb"
SNAPSHOTS["Fit"]="c467f9ad91d2ee97e418fae4c465731463497e5d6d9d68e4f71ccc61044771a0"
ROOT=MODELS["Fit"].parent
ID=(I,J,K,(0,0,0))


def transform(m,p,offset=True):
    x,y,z=p
    return tuple(m[0][i]*x+m[1][i]*y+m[2][i]*z+(m[3][i] if offset else 0) for i in range(3))


def mul(a,b):
    return tuple(transform(a,v,k==3) for k,v in enumerate(b))


def inverse(m):
    a,b,c,p=m
    det=dot(a,cross(b,c))
    assert abs(det)>1e-6
    n=tuple(tuple(q/det for q in col) for col in zip(cross(b,c),cross(c,a),cross(a,b)))
    return (*n,transform(n,tuple(-q for q in p),False))


def mats(m,sk):
    skin=m.j["skins"][0]
    a=m.j["accessors"][skin["inverseBindMatrices"]]
    buf=m.j["bufferViews"][a["bufferView"]]
    assert a["type"]=="MAT4" and a["componentType"]==5126 and buf.get("byteStride",64)==64
    assert not a.get("sparse") and a["count"]==len(m.joints)==len(sk["local"])
    ib={}
    with m.path.open("rb") as f:
        f.seek(m.offset+buf.get("byteOffset",0)+a.get("byteOffset",0))
        for key in m.joints:
            data=unpack("<16f",f.read(64))
            ib[key]=tuple(data[i:i+3] for i in range(0,16,4))
    def world(name,kind):
        if not name: return ID
        return mul(world(sk["parents"][name],kind),sk[kind][name])
    test=[mul(world(j,"rest"),ib[j]) for j in m.joints]
    err=max(abs(x-y) for v in test for c,d in zip(v,ID) for x,y in zip(c,d))
    assert err<1e-4,err
    posed={j:mul(world(j,"local"),ib[j])for j in m.joints}
    remove_hand=inverse(posed["hand.R"])
    return [mul(remove_hand,posed[j]) for j in m.joints],err


class Posed:
    def __init__(self,p,transforms):
        self.p=p
        self.triangles=p.triangles
        self.w=p.model.accessor(p.a["WEIGHTS_0"])
        self.j=p.model.accessor(p.a["JOINTS_0"])
        self.cache={}
        self.transforms=transforms

    def point(self,i):
        if i not in self.cache:
            raw=self.p.pos[3*i:3*i+3]
            out=[0.,0.,0.]
            for k in range(4*i,4*i+4):
                if self.w[k]>0:
                    p=transform(self.transforms[self.j[k]],raw)
                    for t in range(3):out[t]+=1000*self.w[k]*p[t]
            self.cache[i]=tuple(out)
        return self.cache[i]


def trace(path):
    raw=path.read_bytes()
    match=b'"step":594}'
    waves={}
    while match in raw:
        i=raw.index(match)+len(match)
        frame=json.loads(raw[raw.rfind(b'{"actors":',0,i):i])
        waves[frame["mirror"]]=next(p for p in frame["actors"] if p["id"]=="oath")["skeletons"][0]
        raw=raw[i:]
    assert set(waves)=={True,False}
    return waves


def part_changes():
    old,m=Model("O12"),Model("Fit")
    out={}
    for pi in (0,5,6):
        p,q=old.mesh(0,pi),m.mesh(0,pi)
        assert p.count==q.count and p.idx==q.idx
        result={"indices_equal":True,"vertices":p.count}
        for key,n in (("POSITION",3),("WEIGHTS_0",4),("JOINTS_0",4)):
            x,y=[t.model.accessor(t.a[key]) for t in (p,q)]
            diff=[i for i in range(p.count) if x[n*i:n*i+n]!=y[n*i:n*i+n]]
            result[key]=[len(diff),min(diff),max(diff)] if diff else [0]
        out[pi]=result
    old.finish()
    m.finish()
    return out


def palm(get):
    skin,fs=layer(get(0),6400,7581)
    glv,fg=layer(get(6),14550,21000)
    metal,fm=layer(get(5),12751,12927)
    def detail(i):
        return {"T":i%W+L,"S":i//W+B,"skin":round(skin[i],5),"leather":round(glv[i],5),
                "out_Z":round(skin[i]-glv[i],5) if min(skin[i],glv[i])>-1e4 else None,
                "triangles":[fs[i],fg[i],fm[i]]}
    hits=[i for i in range(len(skin)) if min(glv[i],skin[i])>-1e4]
    front=[i for i in hits if skin[i]>max(glv[i],metal[i])]
    zone=[i for i in front if 1380<=i%W+L<=1418 and 68<=i//W+B<=86]
    return {"old_point":detail((71-B)*W+1402-L),"joint_rays":len(hits),
            "skin_in_front":len(front),"front_in_old_box":len(zone),
            "peak":detail(max(hits,key=lambda i:skin[i]-glv[i])) if hits else None}


def fingers(p):
    def group(i,axis):
        return list(sheet(p,limits[i],limits[i+1],axis))
    out={}
    for i in range(3):
        out[names[i]+"_thumb_Z"]=gap(group(i,2),group(4,2))
        out[names[i+1]+"_"+names[i]+"_T"]=gap(group(i+1,0),group(i,0))
    return out


def crossed(get):
    """Intersection evidence in palm space. Include all forearm below wrist cutoff.

    Split the radial overlap separately by the actual palm, strap and buckle.
    Only nondegenerate TS projections and strictly transverse crossings count.
    """
    arm=get(0)
    tris=[]
    for i,tri in enumerate(arm.triangles()):
        if not 6400<=tri[0]<7581:continue
        v=tuple(local(arm.point(t)) for t in tri)
        if abs(turn(*v))<1e-8:continue
        box=tuple((min(q),max(q)) for q in zip(*v))
        if box[2][0]>180 or box[2][1]<-100:continue
        tris.append((i,box,v))
    hand=get(6)
    out={}
    for name,other in (("palm",sheet(hand,14550,15989,2)),
                       ("strap",sheet(hand,15989,16735,2)),("stud",sheet(get(5),12751,12927,2))):
        hit=[]
        for ((a,b),(c,d),(e,f)),rs,den,j in other:
            for i,((x,y),(s,t),(u,v)),poly in tris:
                if a>y or b<x or c>t or d<s or e>v or f<u:continue
                for l,r in edges(rs):
                    poly=clip(poly,lambda q:turn(l,r,q)/den)
                    if not poly:break
                if not poly:continue
                p0,p1,p2=rs
                distances=[]
                for q in poly:
                    z=p0[2]+turn(p2,p0,q)/den*(p1[2]-p0[2])+turn(p0,p1,q)/den*(p2[2]-p0[2])
                    distances.append(z-q[2])
                if min(distances)<-1e-6 and max(distances)>1e-6:
                    line=[]
                    for (p,t0),(q,t1) in edges(list(zip(poly,distances))):
                        if (t0<=0)!=(t1<=0):
                            line.append([round(r+(s-r)*t0/(t0-t1),4)for r,s in zip(p,q)])
                    hit.append([i,j,line])
        pts=[q for i,j,line in hit for q in line]
        box=[(min(k),max(k))for k in zip(*pts)]
        zone=[(i,j,line) for i,j,line in hit if any(1380<=t<=1418 and 68<=s<=86 and z>60 for t,s,z in line)]
        out[name]={"pairs":len(hit),"box":box,"old_zone_endpoints_pairs":len(zone),
                   "min_S_pair":min(hit,key=lambda r:min(p[1] for p in r[2])) if hit else None,
                   "sample":zone[:2]}
    return out


def section(pic,col,row,get):
    """Two old/fitted sections, each in the same palm orientation and scale."""
    t,x0,x1,y0,y1=[(1402.,42.,104.,38.,121.),(1363.08,84.,153.,55.,138.)][row]
    xoff,yoff=col*365,54+row*378
    sc=3.8
    pen=ImageDraw.Draw(pic)
    def px(x,y):
        return xoff+52+sc*(x-x0), yoff+31+sc*(y1-y)
    for x in range(10*((int(x0)+9)//10),int(x1)+1,10):
        pen.line([px(x,y0),px(x,y1)],fill="#dae2eb")
        u,v=px(x,y0)
        pen.text((u-6,v+4),str(x),fill=ink)
    for y in range(10*((int(y0)+9)//10),int(y1)+1,10):
        pen.line([px(x0,y),px(x1,y)],fill="#dae2eb")
        u,v=px(x0,y)
        pen.text((u-27,v-6),str(y),fill=ink)
    pen.text((xoff+42,yoff+3),("97c59822","c467f9ad")[col]+("   Bind","   594 / trace b88815bf")[row]+
             "   T "+str(t),fill=ink,font=ImageFont.load_default(size=14))
    for pi,lo,hi,tint in [(6,14550,15989,pal),(6,15989,16735,ink),(5,12751,12927,gold),(0,6400,7581,hot)]:
        p=get(pi)
        for tri in p.triangles():
            if not lo<=tri[0]<hi:continue
            pts=slice_triangle([local(p.point(i)) for i in tri],0,t)
            if len(pts)!=2:continue
            for ax,bound,sign in ((1,x0,1),(1,x1,-1),(2,y0,1),(2,y1,-1)):
                a,b=[(q[ax]-bound)*sign for q in pts]
                if max(a,b)<0:break
                if (a<0)!=(b<0):
                    pts[int(b<0)]=[c+(d-c)*a/(a-b) for c,d in zip(*pts)]
            else:
                pen.line([px(x,y)for _,x,y in pts],fill=tint,width=2)
    x,y=px(*[(71,86.50239),(121.4541,112.2961)][row])
    pen.ellipse((x-6,y-6,x+6,y+6),outline="#542ed9",width=1)


def run():
    diag=Image.new("RGB",(730,810),"white")
    pen=ImageDraw.Draw(diag)
    pen.text((18,3),"Oath | palm S vs. Z    GLB x 1000    grid 10    |    matching planes, cropped",fill=ink,
             font=ImageFont.load_default(size=15))
    for i,(tint,label) in enumerate(((hot,"Forearm"),(pal,"Glove"),(ink,"Cuff"),(gold,"Stud"),("#542ed9","Probe"))):
        pen.text((20+i*134,26),label,fill=tint,font=ImageFont.load_default(size=14))
    path=ROOT/"inputs/v11-trace.json"
    entry=stamp(path)
    assert entry["sha256"]=="b88815bf92d617d1899b9b1a872963403019f370d045ede4af512c2f08370d4e"
    poses=trace(path)
    report={"trace":entry,"trace_path":path.name,"changes":part_changes(),
            "blend":stamp(ROOT/"oath.blend")}
    for key in ("O12","Fit"):
        m=Model(key)
        result=report[key]={"input":m.stamp}
        tr,err=mats(m,poses[False])
        other,_=mats(m,poses[True])
        result["max_rest_identity_error"]=err
        result["max_mirror_matrix_delta"]=max(abs(x-y)for a,b in zip(tr,other)
                                               for s,r in zip(a,b)for x,y in zip(s,r))
        for state,ms in (("bind",None),("594",tr)):
            def get(pi):
                p=m.mesh(0,pi)
                return p if ms is None else Posed(p,ms)
            info=result[state]={"palm":palm(get)}
            section(diag,int(key=="Fit"),int(state=="594"),get)
            info["cross"]=crossed(get)
            print(info["cross"],flush=True)
            print(key,state,info["palm"],flush=True)
            if key=="Fit":
                info["digits"]=fingers(get(0))
                print(info["digits"],flush=True)
        if key=="Fit":
            a,va=seam(m,0,8609,10749)
            b,vb=seam(m,6,14550,15989)
            shared=va.keys()&vb.keys()
            result["cuffs"]=[len(a),len(b),len(a&b),len(shared),
                             sum(va[q]==vb[q] and len(va[q])==1 for q in shared)]
        m.finish()
    assert stamp(path)==entry
    diag.save(HERE/"fitted_c467f9ad.png")
    (HERE/"fitted_c467f9ad.json").write_text(json.dumps(report,indent=1),encoding="utf-8")


if __name__=="__main__":
    run()
