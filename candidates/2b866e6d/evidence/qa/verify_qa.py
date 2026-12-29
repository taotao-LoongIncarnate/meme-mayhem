"""核对 2b 的归档文字、矩阵与接收凭据，不打开游戏、模型或图片。"""
import csv
import hashlib
import json
import math
import re
from pathlib import Path

D = Path(__file__).resolve().parent
ROOT = D.parents[3]

def require(ok, name):
    if not ok:
        raise SystemExit(f"FAIL {name}")

def read(name):
    return (D / name).read_text("utf-8-sig")

def data(name):
    return json.loads(read(name))

def rows(name):
    with (D / name).open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t")

def digest(name):
    path = D / name
    require(path.resolve().is_relative_to(D) and path.suffix not in (".png",".blend",".glb",".exe",".zip"),name)
    with path.open('rb') as inp:
        return hashlib.file_digest(inp,'sha256').hexdigest()

def matrix_product(a,b):
    b = b + [0,0,0,1]
    return [sum(a[4*i+k]*b[4*k+j] for k in range(4)) for i in range(3) for j in range(4)]

def error(a,b):
    return max(abs(x-y) for x,y in zip(a,b,strict=True))

def listing(name):
    return {s[66:]:s[:64] for s in read(name).splitlines()}

local = listing("local.sha256")
origin = listing("evidence.sha256")
archive = data("archive.json")
require(len(origin)==259 and digest("evidence.sha256")==archive["origin_sha256"], "upstream ledger")
links=0
for key,h in local.items():
    if key.endswith(".png"):
        require(key=="sleeve/armpit/atlas.png" and (D/key).stat().st_size==archive["atlas_bytes"],key)
    else:
        require(digest(key)==h,key)
    if key.endswith(".md"):
        for link in re.findall(r"\]\(([^)]+)\)",read(key)):
            path = (D/key).parent / link
            require(path.resolve().is_relative_to(ROOT) and path.exists(),link)
            links+=1
for key in archive["selected"]:
    require(local[key]==archive["adaptations"].get(key,origin[key]),key)
ident=data("../source/identity.json")
require(ident==data("identity.json") and digest("manifest.json")==ident["source"] and
        digest("imported.sha256")==ident["imported_listing_sha256"],"release")
bones=data("hero-bones/verified.json")
require(bones["motion"]==ident["motion"] and bones["source"]==ident["source"] and
        bones["models"]==[ident["oath"],ident["echo"]],"bone provenance")
index=list(rows("hero-bones/index.tsv"))
require(len(index)==40,"bone index")
capture={f["step"]:f for f in data("../frames/frames.json")["frames"]}
maximum=mirror=0.0
count=0
for step in [*range(155,160),*range(234,239)]:
    for seat in [0,1]:
        key=f"hero-bones/trajectory.tsv.{step}.{seat}.json"
        sample=data(key)
        require(sample["step"]==step and sample["oath_seat"]==seat and sample["clock"]==step-64,key)
        require(sample["output_px"]==[1280,720] and sample["fov"]==36,key)
        if seat==0:
            first=sample
            if step in capture:
                shot=capture[step]
                require(all(sample[k]==shot[k] for k in ("events","combo_inputs","clock","freeze")),key)
                require(error(sample["camera_global"][3::4],shot["camera"])<1e-5,key)
        for i,role in enumerate(("oath","echo")):
            part=sample[role]
            matching=[r for r in index if int(r["step"])==step and int(r["oath_seat"])==seat and r["actor"]==role]
            require(len(matching)==1 and matching[0]["sha256"]==origin[key] and
                    matching[0]["combo_inputs"]==sample["combo_inputs"],key)
            require(len(part["names"])==len(set(part["names"]))==len(part["bind"])==len(part["m"])==45,key)
            if step in capture:
                actor=capture[step]["players"][i]
                require(part["move"]==actor["attack"] and part["frame"]==actor["frame"] and
                        part["state"]==actor["state"],key)
            for j,name in enumerate(part["names"]):
                world=part["world"][name]
                require(error(matrix_product(part["skeleton_to_world"],part["pose"][name]),world)<1e-5,key)
                require(error(matrix_product(world,part["bind"][j]),part["m"][j])<1e-5,key)
                pos=world[3::4]
                require(error(pos,part["j"][name][:3])<1e-5,name)
                if seat:
                    mirror=max(mirror,error([-pos[0],*pos[1:]],first[role]["j"][name][:3]))
                view=sample["world_to_camera"]
                x,y,z=[sum(a*b for a,b in zip(view[j:j+4],pos+[1])) for j in (0,4,8)]
                scale=360/(-z*math.tan(math.radians(sample["fov"]/2)))
                maximum=max(maximum,error([640+x*scale,360-y*scale],part["j"][name][3:]))
                count+=1
require(count==1800 and maximum<0.000159 and mirror<1e-7,"projection")
advance=[r for r in rows("paired-peaks.tsv") if r["phase"]=="advance"]
peak=max(float(r["new_peak_mm"]) for r in advance)
require(sum(float(r["old_peak_mm"])>400 for r in advance)==6 and round(peak,3)==385.361,"advance")
require(len(list(rows("style.tsv")))==104 and "above_400mm=0" in read("boundary.log"),"motion screen")
require(read("additional/ranges.log").count("FAIL ")==6 and "errors=6" in read("additional/ranges.log"),"initial")
require("trials=104 paused=842 errors=0" in read("retimed/ranges.log") and
        len(list(rows("retimed/pause.tsv")))==14 and len(list(rows("retimed/range-summary.tsv")))==104,"retimed")
require("REGRESSION 385 PASS" in read("external.txt") and "EXTRA_DONE|cases=26 failures=0" in read("external.txt")
        and "checks=85 lessons=11 errors=0" in read("independent.log"), "external QA")
require("input runs 750 profiles 75 conditions 114" in read("data-check.txt") and
        data("summary.json")["cases"]==190 and len(list(rows("contacts.tsv")))==270,"combat")
for name in ("CUFF_INPUTS.txt","CUFF_SOURCE.txt"):
    for rel, expected in listing("sleeve/"+name).items():
        file=(D/"sleeve"/rel).resolve()
        require(file.is_relative_to(ROOT) and file.is_file(),rel)
        if file.suffix==".glb":
            require(expected==ident["echo"],rel)
        elif file.suffix==".png":
            require(expected==capture[236]["png_sha256"],rel)
        else:
            require(hashlib.sha256(file.read_bytes()).hexdigest()==expected,rel)
region=data("sleeve/armpit/trace.json")["frames"]["236.0"]
require(region["box"]["materials"]=={"Canvas":1290} and region["pink"]["materials"]=={"Canvas":478}
        and region["fold"]["pairs"]==15,"sleeve")
print(f"PASS {len(archive['selected'])}/259 locally indexed QA entries, {links} links, {count} joints, max {maximum:.9f} px, mirror {mirror:.9g} m, peak {peak:.3f} mm, 6 prior failures + 104 retimed cases, Canvas 1290/1290")
