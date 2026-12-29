"""Echo 5f8bc2be. Static geometry, independent check of both hands."""
from inspect_glb import Model,MODELS,SNAPSHOTS,HERE,stamp,json
from echo_board import (casing,trace_surface,faces,measure,dimensions,loc,edges,
                        clip,turn,area,sub,hypot,blend)
from sections import axes, Q, K, ink, hot, pal, fg, violet, constant, make
from bolt_second import section_loops
from collections import Counter
MODELS["E12"]=MODELS["E11"].parent.parent/"echo_v12/echo.glb"
SNAPSHOTS["E12"]="5f8bc2be27d729ac8feb7638e0261d611650de13c774d0c7b814125632902ab7"
grip=(11663,12064,12465,12866,13267,13604)
opened=(9320,9657,9994,10331,10668,11005)
rc=axes((-Q,-Q,0),(-Q,Q,0),K)
board=((1,2414,2582),(2,18970,19594),(4,5993,7170),(6,0,154))


class Selection:
    """Only keep triangles all of whose vertices belong to a named patch."""
    def __init__(self,p,lo,hi):
        self.p=p
        self.point=p.point
        self.lo,self.hi=lo,hi
        self.count=hi

    def triangles(self):
        for a,b,c in self.p.triangles():
            if self.lo<=a<self.hi and self.lo<=b<self.hi and self.lo<=c<self.hi:
                yield a,b,c


def label(i):
    cuts=grip if i>=11023 else opened
    for k,(a,b) in enumerate(zip(cuts,cuts[1:])):
        if a<=i<b:return (fg,violet,fg,violet,hot)[k]
    if i>=8680:return pal


def views():
    left=[(0,0,lambda i:label(i) if i>=11023 else None),
          (0,1,lambda i:ink if i>=2414 else None),
          (0,2,lambda i:ink if 18970<=i<19306 else None),
          (0,4,lambda i:ink if 5993<=i<6161 else None)]
    right=[(0,0,lambda i:label(i) if 8680<=i<11023 else None)]
    yield ("E12","echo_grip",left,loc,[29.84,1.89,-30.02,-50.90],
           (-192,-38,-74,58),"Board U | through four fingertip support zones")
    yield ("E12","echo_thumb",left,loc,[-13.5,-8.5,-4.35,2.5],
           (-182,-10,-65,55),"Thumb underside | opposing support")
    yield ("E12","echo_open",right,rc,[-96.5,-82.5,-71.5,-59.5],
           (1140,1335,-12,116),"Open hand | across the webbing and thumb")
    yield ("E12","echo_open_palm",right,axes(K,(-Q,Q,0),(-Q,-Q,0)),
           [32.5,41.5,49.5,56.5],(1145,1330,-205,35),"Open hand | depth from back to palm")


def sheets(part,lo,hi):
    xyz={k:loc(part.point(k))for k in range(lo,hi)}
    for j,tri in enumerate(part.triangles()):
        if not lo<=tri[0]<hi:continue
        v=tuple(xyz[k]for k in tri)
        box=tuple((min(x),max(x))for x in zip(*v))
        yield j,v,box


def proper(a,b):
    """Find transverse crossings of two triangles, selecting a usable projection."""
    for k in range(3):
        left=[v[k:]+v[:k]for v in a]
        right=[v[k:]+v[:k]for v in b]
        det=turn(*right)
        if abs(det)<1e-9 or abs(turn(*left))<1e-9:continue
        for u,v in edges(right):
            left=clip(left,lambda p:turn(u,v,p)/det)
            if not left:return False
        p,q,r=right
        d=[p[2]+turn(r,p,w)/det*(q[2]-p[2])+turn(p,q,w)/det*(r[2]-p[2])-w[2]for w in left]
        return min(d)<-1e-6 and max(d)>1e-6
    return None


def intersections(m):
    hits=[]
    untested=0
    counts={}
    hand=list(sheets(m.mesh(),11023,13622))
    for pi,lo,hi in board:
        part=m.mesh(0,pi)
        count=0
        for j,tri,((a,b),(c,d),(e,f)) in sheets(part,lo,hi):
            if a>40 or c>-43:continue
            for i,q,((x,y),(s,t),(u,v))in hand:
                if x>b or y<a or s>d or t<c or u>f or v<e:continue
                count+=1
                result=proper(q,tri)
                if result:hits.append([i,pi,j])
                if result is None:untested+=1
        counts[pi]=count
    return {"skin_vs_case_and_details":hits,"degenerate":untested,"pairs_tested":counts}


def skin_check(m,lo,hi):
    """Test for transverse self-crossings away from triangles sharing a vertex."""
    p=m.mesh()
    pending=[]
    hits=[]
    tested=degen=0
    for j,tri,((a,b),(c,d),(e,f)) in sorted(sheets(p,lo,hi),key=lambda q:q[2][0][0]):
        pending=[r for r in pending if r[0]>=a]
        indices=set(p.idx[3*j:3*j+3])
        for _,s,t,u,v,i,q,ix in pending:
            if s>d or t<c or u>f or v<e or not ix.isdisjoint(indices):continue
            result=proper(tri,q)
            tested+=1
            if result:hits.append([i,j])
            if result is None:degen+=1
        pending.append((b,c,d,e,f,j,tri,indices))
    return {"proper":hits,"pairs_tested":tested,"degenerate":degen}


def run():
    old,m=Model("E11"),Model("E12")
    root=m.path.parent
    p=m.mesh()
    out={"input":m.stamp,"blend":stamp(root/"echo.blend"),"old":old.stamp,
         "reference":{q.name:stamp(q)for q in (root/"local_hand").glob("*.png")}}
    shells=casing(old)
    out["shells"]={}
    for pi,start,source in ((1,2414,2414),(2,18970,19080),(2,19138,19248),(4,5993,5993)):
        key=trace_surface(m.mesh(0,pi),start,168)
        assert key==trace_surface(old.mesh(0,pi),source,168)
        out["shells"][start]={"old_start":source,"source_primitive":pi,"sha256":key}
    out["intersections"]=intersections(m)
    out["skin_check"]={"open":skin_check(m,8680,11023),"grip":skin_check(m,11023,13622)}
    out["layer_bones"]={}
    for pi,lo,hi in ((1,2414,2582),(2,18970,19306),(4,5993,6161)):
        layer=m.mesh(0,pi)
        w,j=[m.accessor(layer.a[k])for k in ("WEIGHTS_0","JOINTS_0")]
        out["layer_bones"][pi]=dict(Counter(m.joints[j[i]]for i in range(lo*4,hi*4)if w[i]>0))
    print(out["intersections"])
    out["digits"]={}
    weights,joints=[m.accessor(p.a[k])for k in ("WEIGHTS_0","JOINTS_0")]
    for k,(a,b) in enumerate(zip(grip,grip[1:])):
        sel=Selection(p,a,b)
        row=measure(sel,a,b-a,shells,-1 if k==4 else 1)
        tri=list(faces(sel,a,b-a))
        sign=-1 if k==4 else 1
        face=max(sign*q[1]for h in shells.values() for q in h)
        support=[clip(clip(t,lambda r:r[1]+130),lambda r:face+.1-sign*r[2]) for t in tri]
        row["support_0.1"]=round(sum(area(q)for q in support),4)
        row["support_0.1_bounds"]=dimensions(support)
        row["first_last"]=[a,b-1]
        row["contact_bones"]=dict(Counter(m.joints[joints[i]]for v in range(a,b)
            if loc(p.point(v))[1]>=-130 and sign*loc(p.point(v))[2]<face+1
            for i in range(4*v,4*v+4) if weights[i]>0))
        out["digits"][a]=row
        print(a,row)
    class OnlyOpen:
        def mesh(self,*args):return Selection(p,8680,11023)
    levels=[t+.5 for t in range(-129,-30)]
    sections=section_loops(OnlyOpen(),list(views())[2],levels,None)
    out["open"]=sections
    count=None
    for row in sections:
        obs=len(row["bounds"]),row["unpaired"]
        if count!=obs:print(row)
        count=obs
    old.finish()
    m.finish()
    (HERE/"echo_contact_5f8bc2be.json").write_text(json.dumps(out,indent=1),encoding="utf-8")
    for case in views():make(case)


if __name__=="__main__":
    run()
