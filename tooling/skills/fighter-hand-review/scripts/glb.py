"""Read-only, bounded adaptation of anatomy_review/inspect_glb.py."""
from array import array
from hashlib import sha256
from math import isfinite
from pathlib import Path
from struct import unpack
import json
import sys

from geometry import dot, norm, sub


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def number(value):
    require(type(value) in (int, float) and isfinite(value), "finite number required")
    return value


def vector(value):
    require(isinstance(value, list) and len(value)==3, "three coordinates required")
    return tuple(number(q) for q in value)


def lookup(values, i):
    require(type(i) is int and 0<=i<len(values), "index outside supplied table")
    return values[i]


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def frame(config):
    require(set(config)=={"origin","axes","scale"}, "frame needs origin, axes, scale")
    origin = vector(config["origin"])
    scale = number(config["scale"])
    axes = [vector(v) for v in config["axes"]]
    require(scale>0 and len(axes)==3 and all(dot(a,a)>1e-18 for a in axes),
            "positive scale and three nonzero axes required")
    axes = [norm(a) for a in axes]
    require(all(abs(dot(axes[i],axes[j]))<1e-5 for i,j in ((0,1),(1,2),(0,2))),
            "axes must be perpendicular")
    def transform(q):
        p = sub(tuple(scale*x for x in q),origin)
        return tuple(dot(p,a) for a in axes)
    return transform


class Model:
    def __init__(self, path, expected=None):
        self.path=Path(path)
        self.sha=digest(self.path)
        require(expected is None or self.sha==expected, "SHA-256 changed. Re-identify hand and axes.")
        size=self.path.stat().st_size
        with self.path.open("rb") as f:
            magic,v,n,length,tag=unpack("<4sIII4s", f.read(20))
            require(magic==b"glTF" and v==2 and n==size and tag==b"JSON"
                    and length<4*1024*1024, "expected GLB 2.0 and small JSON header")
            self.j=json.loads(f.read(length))
            self.bin_size,kind=unpack("<I4s",f.read(8))
            self.offset=f.tell()
            require(kind==b"BIN\0" and self.offset+self.bin_size==size,
                    "one embedded BIN chunk required")
        buffers=self.j["buffers"]
        require(len(buffers)==1 and not buffers[0].get("uri")
                and buffers[0]["byteLength"]<=self.bin_size, "one internal buffer required")

    def inventory(self):
        result=[]
        for i,mesh in enumerate(self.j["meshes"]):
            nodes=[n.get("name","") for n in self.j["nodes"] if n.get("mesh")==i]
            for j,p in enumerate(mesh["primitives"]):
                a=lookup(self.j["accessors"],p["attributes"]["POSITION"])
                c=lookup(self.j["accessors"],p["indices"])["count"] if "indices" in p else None
                mat=lookup(self.j["materials"],p["material"]).get("name","") if "material" in p else ""
                result.append({"mesh":i,"primitive":j,"nodes":nodes,"material":mat,
                               "vertices":a["count"],"index_count":c,
                               "raw_min":a.get("min"),"raw_max":a.get("max")})
        return {"file":self.path.name,"sha256":self.sha,"parts":result}

    def translation(self, mesh):
        nodes=self.j["nodes"]
        ids=[i for i,n in enumerate(nodes) if n.get("mesh")==mesh]
        require(len(ids)==1, "need one baked node for the selected mesh")
        i=ids[0]
        seen=set()
        t=[0,0,0]
        while True:
            require(i not in seen,"cycle in node hierarchy")
            seen.add(i)
            n=nodes[i]
            require(not any(k in n for k in ("matrix","weights","extensions"))
                    and n.get("rotation",[0,0,0,1])==[0,0,0,1]
                    and n.get("scale",[1,1,1])==[1,1,1],
                    "bake selected node/parents in a review copy first")
            t=[x+y for x,y in zip(t,vector(n.get("translation",[0,0,0])))]
            parents=[k for k,n in enumerate(nodes) if i in n.get("children",[])]
            require(len(parents)<=1, "ambiguous mesh parent")
            if not parents:return t
            i=parents[0]

    def accessor(self, i, position):
        a=lookup(self.j["accessors"],i)
        buf=lookup(self.j["bufferViews"],a["bufferView"])
        require(not a.get("sparse") and not a.get("normalized") and buf["buffer"]==0
                and not buf.get("extensions"),"need dense uncompressed internal data")
        n=3 if position else 1
        require(a["type"]==("VEC3" if position else "SCALAR"),"bad accessor type")
        fmt=({5126:"f"} if position else {5121:"B",5123:"H",5125:"I"}).get(a["componentType"])
        require(fmt and sys.byteorder=="little","float32 positions, unsigned indices, little endian required")
        data=array(fmt)
        count=a["count"]
        size=n*data.itemsize
        start=buf.get("byteOffset",0)
        local=a.get("byteOffset",0)
        length=buf["byteLength"]
        require(all(type(q) is int and q>=0 for q in (start,local,count,length)) and
                buf.get("byteStride",size)==size and 0<count*size<=8*1024*1024 and
                local+count*size<=length and start+length<=self.bin_size, "invalid or large accessor, use a local crop")
        with self.path.open("rb") as f:
            f.seek(self.offset+start+local)
            data.fromfile(f,count*n)
        return data


def ranges(spec,key,count):
    rows=spec.get(key,[[0,count]])
    require(isinstance(rows,list) and 0<len(rows)<=1024, "nonempty range list required")
    for row in rows:
        require(isinstance(row,list) and len(row)==2 and all(type(x)is int for x in row)
                and 0<=row[0]<row[1]<=count, "bad "+key+" range")
    return rows


class Part:
    def __init__(self,model,spec,transform):
        require(set(spec)<=set(("mesh","primitive","vertices","faces")), "unknown selection field")
        mesh=lookup(model.j["meshes"],spec["mesh"])
        p=lookup(mesh["primitives"],spec["primitive"])
        require(p.get("mode",4)==4 and not p.get("targets") and "indices" in p
                and not p.get("extensions") and not mesh.get("weights"),"indexed static/bind triangles required")
        self.skin="JOINTS_0" in p["attributes"]
        delta=model.translation(spec["mesh"])
        raw=model.accessor(p["attributes"]["POSITION"],True)
        idx=model.accessor(p["indices"],False)
        n=len(raw)//3
        require(len(idx)%3==0 and max(idx)<n,"invalid triangle indices")
        vertices=ranges(spec,"vertices",n)
        faces=ranges(spec,"faces",len(idx)//3)
        self.ids=array("I")
        self.ix=array("I")
        self.xyz=array("d")
        self.cut=0
        lookup_id={}
        for j in range(len(idx)//3):
            if not any(a<=j<b for a,b in faces):continue
            tri=idx[3*j:3*j+3]
            inside=sum(any(a<=v<b for a,b in vertices)for v in tri)
            if inside!=3:
                if inside:self.cut+=1
                continue
            self.ids.append(j)
            for v in tri:
                if v not in lookup_id:
                    lookup_id[v]=len(self.xyz)//3
                    q=transform(tuple(x+y for x,y in zip(raw[3*v:3*v+3],delta)))
                    require(all(isfinite(x)for x in q),"invalid transformed point")
                    self.xyz.extend(q)
                self.ix.append(lookup_id[v])
        require(self.ids,"empty selection")

    def triangles(self):
        stream=iter(self.ix)
        yield from zip(self.ids,zip(stream,stream,stream))

    def point(self,i):
        return tuple(self.xyz[3*i:3*i+3])
