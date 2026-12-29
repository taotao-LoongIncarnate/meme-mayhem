"""只读本轮记录。不解码图像，不打开程序包，不启动引擎。"""
import csv
import hashlib
import json
from pathlib import Path
import re

E = Path(__file__).resolve().parent
P = E.parent
ROOT = P.parent.parent

def need(test, detail):
    if not test:
        raise SystemExit(f"FAIL {detail}")

def text(path):
    return path.read_text("utf-8-sig")

def load(path):
    return json.loads(text(path))

def checks(path):
    return {row[66:]: row[:64] for row in text(path).splitlines()}

def digest(path):
    need(path.suffix.lower() not in (".png", ".zip", ".exe", ".glb", ".blend"), path)
    return hashlib.sha256(path.read_bytes()).hexdigest()

def table(path):
    return list(csv.DictReader(text(path).splitlines(), delimiter="\t"))

ledger = checks(P/"receipt.sha256")
links = 0
for name, value in ledger.items():
    file = P/name
    need(file.resolve().is_relative_to(P) and digest(file)==value, name)
    if file.suffix == ".md":
        for link in re.findall(r"\]\(([^)]+)\)", text(file)):
            path = (file.parent/link).resolve()
            need(path.is_relative_to(ROOT) and path.exists(), link)
            links += 1
prior = checks(P/"receipt.intake.sha256")
for name, value in prior.items():
    if name in ("README.md","evidence/README.md"):
        name = name.replace(".md", ".intake.md")
    need(ledger.get(name)==value, name)
identity = load(E/"source/identity.json")
state = load(E/"validation.json")
frames = E/"frames"
idx = load(frames/"capture-index.json")
program = E/"program"
need(identity==idx["identity"]==load(program/"source.json"), "identity")
need(identity["source"]==state["source"]==digest(P/"manifest.json") and
     identity["motion"]==state["motion"], "version")
src = load(E/"sources.json")["files"]
for k,v in src.items():
    need(ledger["evidence/"+k]==v["local_sha256"], k)
for folder,name,count in [("frames","SHA256SUMS.txt",18),("program","report.sha256",53)]:
    original=checks(E/folder/name)
    need(len(original)==count, folder)
    for k,h in original.items():
        if folder+"/"+k in src:
            need(src[folder+"/"+k]["source_sha256"]==h,k)
manifest = checks(E/"source/imported.sha256")
inputs = load(frames/"inputs.json")
need({k for k,v in inputs.items() if manifest.get(k[5:])!=v}=={"init","game/cpu_capture.gd"}, "capture inputs")
pre = load(frames/"preflight.json")
actual = load(frames/"frames.json")["frames"]
need(len(actual)==len(pre["frames"])==len(idx["images"])==3,"three frames")
for row, logical, image in zip(actual,pre["frames"],idx["images"]):
    fn=image["png"]
    need({k:v for k,v in row.items() if k not in ("method","renderer","png_sha256")}==logical,fn)
    need(image["sha256"]==row["png_sha256"]==checks(frames/"SHA256SUMS.txt")[fn],fn)
    need((E/fn).stat().st_size==image["bytes"] and load(frames/(row["name"]+".received.json"))==
         [image["sha256"],image["bytes"]],fn)
passed=table(program/"passed.tsv")
need(len(passed)==27 and all(r["last_line"] in text(program/(r["test"]+".log")) for r in passed),"27 tests")
for name,tail in [("boundary","samples=6 errors=0 above_400mm=0"),("parry_entry","seats=2 frames=22 failures=0"),
                  ("strike_sweep","runs=362 pairs=4984 mirrored_mm=0.0 held=1934 drift_mm=0.0 cancels=260 errors=0"),
                  ("initial-strike_sweep","errors=3")]:
    need(tail in text(program/(name+".log")),name)
author=E/"motion/links_5414d48c"
need(load(author/"validation.json")==state["links"] and len(table(author/"index.tsv"))==20,"links")
reg=load(E/"review/strike5414_regression.json")
for step,depth in state["issues"][0]["depth_mm"].items():
    for seat in ("0","1"):
        need(round(reg["seats"][step][seat].get("deepest",{}).get("depth_mm",0),2)==depth,step)
win=state["windows"]
listed=checks(E/"package/SHA256.txt") | checks(E/"package/ZIP-SHA256.txt")
for fn,entry in win["reported_files"].items():
    need(listed[fn]==entry["sha256"] and (ROOT/win["directory"]/fn).stat().st_size==entry["bytes"],fn)
need(sum(line.startswith("res://") for line in text(E/"package/导出资源清单.txt").splitlines())==104,"package")
print(f"PASS {len(ledger)} text hashes, {links} links, 3 frame receipts, 27+3 program checks, 20 supplemental samples, 2 package sizes. No binary readback.")
