"""Double-sided local coverage from below, including a downward view beyond the sample."""
from lidfit_probe import *
from math import radians


def r_x(t):return (I,(0,cos(t),sin(t)),(0,-sin(t),cos(t)),(0,0,0))
def r_z(t):return ((cos(t),sin(t),0),(-sin(t),cos(t),0),K,(0,0,0))
I,J,K=ID[:3]


def contacts(parts,pose,side):
    def subpart(tag):
        for key,p,ids in parts:
            if key!=side+tag:continue
            obj=Posed(p,pose)
            it=iter(ids)
            for k,tri in enumerate(zip(it,it,it)):
                xyz=[obj.point(i)for i in tri]
                yield k,xyz,tuple((min(v),max(v))for v in zip(*xyz))
    lid=list(subpart("upper"))
    return {tag:collide(lid,list(subpart(tag)))["crossings"]for tag in ("white","iris","lower")}


def run():
    m=Model("Lid")
    parts=collect(m)
    common=json.loads(source.read_bytes())
    sk=next(p for row in common if row['step']==487 and not row['mirror']
            for p in row["actors"]if p["id"]=="oath")["skeletons"][0]
    out={"glb":m.stamp,"local":[]}
    for side,sgn in [("R",-1),("L",1)]:
        node="eye."+side
        eye=world(sk,node,"rest")
        center=(sgn*77,1904,200)
        for blink,look in [(1,0),(1,.24),(.5,.24),(0,.24)]:
            data=[ID]*len(m.joints)
            data[m.joints.index("lid."+side)]=(*ID[:3],(0,-.032*blink,0))
            data[m.joints.index("jaw")]=mul(mul(world(sk,"jaw","rest"),r_x(-.024*blink)),inverse(world(sk,"jaw","rest")))
            if look:data[m.joints.index(node)]=mul(mul(eye,mul(r_x(look),r_z(-.25))),inverse(eye))
            record={"side":side,"blink":blink,"look":look,"contacts":contacts(parts,data,side),"views":[]}
            for az,el in ([(sgn*54.6,-30.5),(sgn*70,-40)]if blink==1 else [(sgn*54.6,-30.5)]):
                a,e=radians(az),radians(el)
                u=(cos(a),0,-sin(a))
                z=(sin(a)*cos(e),sin(e),cos(a)*cos(e))
                v=cross(z,u)
                def project(pt):
                    q=sub(pt,center)
                    return 2*dot(q,u),-2*dot(q,v),dot(q,z)
                im,w,i=measure(parts,data,side,project,(270,190))
                record["views"].append({"az":az,"el":el,"white":w,"iris":i})
            print(record,flush=True)
            out["local"].append(record)
    p=m.mesh()
    for ri,(lo,hi) in enumerate([(4903,5014),(5191,5346)]):
        cross0=[]
        for tri in p.triangles():
            if lo<=tri[0]<hi:
                q=[p.point(i)for i in tri]
                if min(v[0]for v in q)<-71.1<max(v[0]for v in q):
                    cross0.extend([v[1:]for v in slice_triangle(q,0,-71.1)])
        out[("white","upper")[ri]]=sorted(set(tuple(round(x,4)for x in v)for v in cross0))
    (HERE/"lidfit_local_406a4aac.json").write_text(json.dumps(out,indent=1),encoding="utf-8")


if __name__=="__main__":run()
