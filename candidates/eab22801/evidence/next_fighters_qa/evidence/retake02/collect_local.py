"""Verify inputs and gather retake02 evidence; does not start Godot."""
from pathlib import Path
import sys,json,csv,collections,shutil
qa=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(qa))
from run import manifest,digest,fingerprint,checkbook,GOLD,need,OLD
from import_guard import additions
sha="eab22801856c7a8cdaafb219cc49625ebf85996c5d700eefb9b6413a5215c2cc"
src,repo,run,out=map(lambda s:Path(s).resolve(),sys.argv[1:5])
m=manifest(src)
base=manifest(repo/"candidates/f0d3fa29/game")
checkbook(repo/"tooling/movebook")
need(len(m)==141 and fingerprint(m)==sha and fingerprint(base)==OLD,"source pin")
need(m==json.loads((src.parent/"manifest.json").read_text(encoding="utf8")) and
     digest(src.parent/"manifest.json")==sha,"manifest")
def listing(name):
    return {line[66:]:line[:64] for line in ((qa/"support" if name=="fonts-02.sha256" else src.parent)/name).read_text(encoding="utf8").splitlines()}
need(m==listing("game.sha256"),"file listing")
fonts={k:v for k,v in listing("fonts-02.sha256").items() if k.startswith("fonts/")}
need(len(fonts)>0 and fonts=={k:v for k,v in m.items() if k.startswith("fonts/")},"font checks")
v=run/"visual"
manual=run/"reg/manual"
for d in [manual,v]:
    frozen=manifest(d/("game" if d==manual else "stage"))
    need(additions(d/("game" if d==manual else "stage"),m,frozen)==json.loads((d/"generated.json").read_text(encoding="utf8")),"import changed")
for d in ["reg","visual","updated"]:
    need(m==manifest(run/d/"game"),"source copy "+d)
for p,h in GOLD.items():need(digest(manual/p)==h,p)
summary=json.loads((v/"summary.json").read_text())
old=json.loads((qa/"evidence/f0d3fa29.json").read_text())
for k in ["event_order","case_bytes","trajectory","manual","cases","contacts","freeze_actor_samples"]:
    need(summary[k]==old[k],"baseline "+k)
need(summary["mirrors"]==21470 and summary["matches_f0d3fa29"] and not summary["missing"] and not summary["unmatched"],"visual regression")
lines=(run/"reg/manual.txt").read_text(encoding="utf8").splitlines()
need("PASS MOVEBOOK eab22801" in lines,"movebook")
issues=(run/"reg/external.txt").read_text(encoding="utf8").splitlines()
need(any("batches" in r and "SCRIPT ERROR" in r for r in issues),"legacy evidence")
paths=["probe.log","upper.log","cases.tsv","summary.json","coverage.tsv","variants.tsv","review.tsv","peaks.tsv","support.tsv","contacts.tsv","poses.tsv","ending.tsv","sweep.tsv","upper.tsv","guard_impact.log"]
if not out.is_dir(): out.mkdir(parents=True)
need(not out.is_relative_to(src) and not out.is_relative_to(repo),"private output only")
def store(dest,text):
    path=out/dest
    data=text.encode()
    if path.exists():need(path.read_bytes()==data,"will not overwrite "+dest)
    else:path.write_bytes(data)
store("manual.txt","\n".join(x for x in lines if not x.startswith("Work:"))+"\n")
store("legacy.txt","\n".join(x for x in issues if x.startswith(("SCRIPT ERROR","   at: showcase","QA_DONE","STEP base","RuntimeError: base")))+"\n")
def read(path):
    return list(csv.DictReader(path.open(encoding='utf-8-sig'),delimiter='\t'))
contacts=read(v/"contacts.tsv")
proof={"sha256":sha,"file_count":len(m),"list_sha256":digest(src.parent/"game.sha256"),"fonts":fonts,
       "old":OLD,"core_match":{k:m[k] for k in ["combat/duel.gd","combat/brain.gd","input/local_controls.gd"] if m[k]==base[k]},
       "assets":{k:m[k] for k in ["fighters/oath.glb","fighters/echo.glb","visual/fighter_motion.gd","visual/fighter_material.gd","visual/fighter_surface.gdshader"]},
       "frames_sha256":digest(v/"frames.jsonl"),"kinds":dict(collections.Counter(r["kind"] for r in contacts)),
       "manual":GOLD}
need(len(proof["core_match"])==3,"combat drift")
store("proof.json",json.dumps(proof,indent=2)+"\n")
print("INTEGRITY",sha,len(m),len(fonts),proof["kinds"])
for file in paths:
    if (out/file).exists():need(digest(out/file)==digest(v/file),file)
    else:shutil.copyfile(v/file,out/file)
for file in GOLD:
    if (out/file).exists():need(digest(out/file)==GOLD[file],file)
    else:shutil.copyfile(manual/file,out/file)
def preserve(path):
    dest=out/path.name
    if dest.exists():need(digest(dest)==digest(path),path.name)
    else:shutil.copyfile(path,dest)
for name in ["night_trajectory","steps","face","plume","vows","clip"]:
    path=v/(name+".log")
    log=path.read_text(encoding="utf8")
    need(not any(s in log for s in ("ERROR:","WARNING:","FAIL ")),name)
    preserve(path)
for name in ["steps","plume","vows","clip","elbow"]:preserve(v/(name+".tsv"))
for file in ["trajectory.json","contacts.json","replay.csv"]:preserve(v/".runs/verification"/file)
external=(run/"updated/external.txt").read_text(encoding="utf8")
need(external.count("\nPASS|")==411 and all(k in external for k in ("REGRESSION 385 PASS","EXTRA_DONE|cases=26 failures=0","SOURCE_UNCHANGED")),"external")
store("external.txt","\n".join(x for x in external.splitlines() if x.startswith(("PASS|","STEP ","PROBE ","SNAPSHOT ","QA_DONE","BASELINE|","NIGHT_DONE","MENU_DONE","REGRESSION ","EXTRA_DONE","SOURCE_UNCHANGED")))+"\n")
preserve(run/"updated/paced/visual.patch")
preserve(run/"updated/paced/timing.patch")
