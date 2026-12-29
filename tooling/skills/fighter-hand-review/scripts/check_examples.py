"""Write a tiny procedural GLB and portable example plans to a new folder."""
from copy import deepcopy
from pathlib import Path
from struct import pack
import json
import sys
from xml.etree.ElementTree import fromstring

from glb import Model, require, digest
from hand_review import run


def blocks(end):
    ring=[(-2,-3),(2,-3),(2,-1),(end,-1),(end,1),(2,1),(2,3),(-2,3)]
    xyz=[(x,y,z)for z in (-1,1) for x,y in ring]
    caps=[(0,1,2),(0,2,3),(0,3,4),(0,4,7),(4,5,6),(4,6,7)]
    tri=[(c,b,a)for a,b,c in caps]+[(a+8,b+8,c+8)for a,b,c in caps]
    for i in range(8):
        j=(i+1)%8
        tri.extend([(i,j,j+8),(i,j+8,i+8)])
    return xyz,tri


def plane(level=0,tilt=0,offset=0):
    return ([(x+offset,y,level+x*tilt)for x,y in [(-2,-2),(2,-2),(2,2),(-2,2)]],
            [(0,1,2),(0,2,3)])


def fixture(path):
    """A notch, a bridge and flat surfaces. No human mesh or external resource."""
    data=bytearray()
    views=[]
    primitives=[]
    accessors=[]
    for xyz,faces in (blocks(-1),blocks(1.5),plane(),plane(.04),plane(2),plane(0,1),
                      plane(-.25),plane(offset=8)):
        for points,typ,fmt,code in ((xyz,"VEC3","f",5126),(faces,"SCALAR","I",5125)):
            values=[v for t in points for v in t]
            b=pack("<"+str(len(values))+fmt,*values)
            views.append({"buffer":0,"byteOffset":len(data),"byteLength":len(b)})
            accessors.append({"bufferView":len(views)-1,"componentType":code,"type":typ,
                              "count":len(points)if code==5126 else len(values)})
            if typ=="VEC3":
                accessors[-1].update(min=list(map(min,zip(*points))),max=list(map(max,zip(*points))))
            data.extend(b)
        primitives.append({"attributes":{"POSITION":len(accessors)-2},"indices":len(accessors)-1})
    header={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],
            "nodes":[{"mesh":0,"name":"synthetic","translation":[3,4,0]}],
            "meshes":[{"primitives":primitives}],"buffers":[{"byteLength":len(data)}],
            "accessors":accessors,"bufferViews":views}
    j=json.dumps(header,separators=(",",":")).encode()
    j+=b" "*(-len(j)%4)
    path.write_bytes(pack("<4sIII4s",b"glTF",2,28+len(j)+len(data),len(j),b"JSON")+
                     j+pack("<I4s",len(data),b"BIN\0")+data)


def exercise(folder):
    folder.mkdir(parents=True)
    glb=folder/"test.glb"
    fixture(glb)
    inventory=Model(glb).inventory()
    require(len(inventory["parts"])==8,"bad inventory")
    frame={"origin":[3,4,0],"axes":[[1,0,0],[0,1,0],[0,0,1]],"scale":1}
    base={"model":glb.name,"sha256":inventory["sha256"],"side":"synthetic",
          "pose":"static test","units":"unit","frame":frame}
    summary={}
    def probe(name,parts,check,override=None,reject=False):
        plan=deepcopy(base)
        plan["parts"]={tag:{"mesh":0,"primitive":p}for tag,p in parts.items()}
        plan["check"]=check
        if override:override(plan)
        path=folder/(name+".json")
        path.write_text(json.dumps(plan,indent=2),encoding="utf-8")
        try:
            report=run(path,folder/name)
        except ValueError as e:
            if not reject:raise
            require(not (folder/name).exists(),"invalid plan produced evidence")
            summary[name]={"rejected":str(e)}
            return
        require(not reject and report["human_review_required"],"review gate lost")
        require(report["model_sha256"]==inventory["sha256"],"wrong input identity")
        result=summary[name]=report["measurement"]
        if check["mode"]=="slices":
            fromstring((folder/name/"sections.svg").read_text(encoding="utf-8"))
        return result
    section={"mode":"slices","planes":[-1.5,0.5,1.75],"probes":[0]}
    for name,p,expected in (("normal",0,[1,2,2]),("bridge",1,[1,1,2])):
        rows=probe(name,{"skin":p},section)["sections"]
        require([len(r["bounds"])for r in rows]==expected and all(not r["unpaired"]for r in rows),
                "root and distal notch not distinguished")
        expected_hits=[]if p==0 else [-1.,1.]
        require(rows[1]["probe_intersections"][0]["D"]["skin"]==expected_hits,"bad directional chord")
    rotated=probe("rotated",{"skin":0},section,
                  lambda p:p["frame"].update(axes=[[2,0,0],[0,0,-1],[0,1,0]]))
    require(len(rotated["sections"][1]["bounds"])==2,"local axes not preserved")
    contact={"mode":"contact","band":.10}
    for name,p,expected in (("near",3,.04),("hover",4,2),("cross",5,-2),("negative",6,-.25)):
        result=probe(name,{"lower":2,"upper":p},contact)
        require(abs(result["directional_gap"]-expected)<1e-6,"wrong gap")
        require(bool(result["crossing_pairs"])==(name=="cross"),"occlusion / intersection conflated")
        if name=="near":require(abs(result["near_projected_pair_area"]-16)<1e-6,"patch area")
        if name=="hover":require(result["near_projected_pair_area"]==0,"false contact")
        if name=="negative":require(result["negative_projected_pair_area"]==16,"sign ambiguity")
    none=probe("off_axis",{"lower":2,"upper":7},contact)
    require(none["directional_gap"] is None,"unmeasurable gap silently accepted")
    depth={"mode":"depth","box":[-2,3,-2,3],"sample":[1,0]}
    for name,pi,observed in (("occluded",4,25),("covered",6,0),("intersecting",5,10)):
        result=probe(name,{"skin":pi,"cover":2},depth)
        require(result["candidate_front_count"]==observed,"wrong number of visible rays")
    mask=probe("masked",{"skin":3,"cover":2,"metal":4},depth)
    require(mask["candidate_front_count"]==0,"metal should occlude skin")
    for name,change in (
        ("wrong_hash",lambda p:p.update(sha256="0"*64)),
        ("bad_frame",lambda p:p["frame"].update(axes=[[1,0,0],[1,1,0],[0,0,1]])),
        ("bad_selection",lambda p:p["parts"]["skin"].update(vertices=[[0,9999]])),
        ("empty",lambda p:p["parts"]["skin"].update(vertices=[[0,2]])),
        ("bad_plane_order",lambda p:p.update(check={"mode":"slices","planes":[2,0]}))):
        probe(name,{"skin":0},section,change,True)
    require(digest(glb)==inventory["sha256"],"source changed")
    (folder/"summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print("Verified",len(summary),"probes in",folder)


if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("Usage: check_examples.py NEW_DIRECTORY")
    exercise(Path(sys.argv[1]))
