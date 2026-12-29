"""仅检查本地交接记录与链接。不会读取发布二进制、启动引擎或重跑 QA。"""
import csv
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, unquote

E = Path(__file__).resolve().parent
C = E.parent
P = C.parents[1]
Q = E / "qa"
R = E / "program"


def need(ok, name):
    if not ok:
        raise SystemExit(f"FAIL {name}")


def read(f):
    return f.read_text("utf-8-sig")


def data(f):
    return json.loads(read(f))


def sha(f):
    need(f.suffix.lower() not in (".exe", ".zip"), f.name)
    return hashlib.sha256(f.read_bytes()).hexdigest()


def sums(f):
    entries = [x.split("  ",1) for x in read(f).splitlines()]
    out = {name:digest for digest,name in entries}
    need(len(out)==len(entries), f.name)
    return out


def main():
    receipt = sums(C/"receipt.sha256")
    for name, value in receipt.items():
        item = C/name
        need(item.resolve().is_relative_to(C) and not name.startswith("game/") and sha(item)==value, name)
    need(sha(C/"receipt.intake.sha256")=="be5109bb9e3033129b1c848a097fad869bff6bba17da824b6949d2fd65f627c9", "prior")
    for name, value in sums(C/"receipt.intake.sha256").items():
        need(receipt[name.replace("README.md","README.intake.md")]==value,name)
    labels = data(E/"validation.json")
    need(not labels["recommended"] and not labels["frames_received"] and labels["rollback"], "status")
    need(labels["status"] in read(C/"README.md") and labels["status"] in read(E/"README.md"), "board")
    need(sha(C/"manifest.json")==labels["source"]==data(Q/"proof.json")["source"],"version")
    need(sha(Q/"identity.json")==sha(R/"source.json")==sha(E/"source/identity.json")==labels["identity"], "source")
    ledgers = {"qa":sums(Q/"evidence.sha256"),"program":sums(R/"report.sha256")}
    need(len(ledgers["qa"])==172 and len(ledgers["program"])==45,"upstream inventory")
    records = data(E/"sources.json")["records"]
    for path, row in records.items():
        group, item = path.split("/",1)
        need(sha(E/path)==row["local"] and (E/path).stat().st_size==row["bytes"],path)
        if item in ledgers[group]:
            need(row["upstream"]==ledgers[group][item],path)
        else:
            need(item in {"report.sha256","evidence.sha256","parry_entry.gd"},path)
    summary = data(Q/"summary.json")
    need(summary["matches_f0d3fa29"] and summary["unmatched"]==0 and
         [summary[k] for k in ("cases","contacts","mirrors","freeze_actor_samples","manual")]==
         [190,270,21470,3616,59],"logic")
    external = read(Q/"external.txt")
    need([int(x) for x in re.findall(r"(?:QA|NIGHT|MENU|EXTRA)_DONE\|(?:\w+\|)?cases=(\d+) failures=0", external)]
         ==[272,43,8,8,19,24,7,4,26],"385+26")
    need("input runs 750 profiles 75 conditions 114" in read(Q/"data-check.txt"),"manual")
    failures = data(Q/"initial/external/failures.json")
    need([x[0] for x in failures]==["hero","clip","385+26"] and "exit=2" in read(Q/"initial/external/ext-save.txt"), "initial")
    for name in ("hero.json","clip.tsv"):
        need(sha(Q/"initial"/name)==sha(Q/"topology"/name)==sha(Q/name),name)
    need("capture_errors=22" in read(Q/"initial/clip.log") and "capture_errors=0" in read(Q/"topology/clip.log")
         and "BATCH_OK" in read(Q/"topology/hero.log"),"retry")
    output = read(Q/"boundary.log")
    samples = re.findall(r"BOUNDARY seat=(\d) n=(\d+) tick=(\d+) frame=(\d+) .*?mm=([\d.]+)",output)
    expected = [(seat,n,t,f,value) for seat in (1,2) for n,t,f,value in
                [(150,171,10,449.89),(30,34,3,419.45),(31,35,3,409.51)]]
    need([(int(a),int(b),int(c),int(d),round(float(v),2)) for a,b,c,d,v in samples] == expected, "6 samples")
    need("samples=6 errors=0 above_400mm=6" in output and "exit=1" in read(Q/"boundary.txt"),"continuity hold")
    rows = list(csv.DictReader(read(Q/"opponent/cover.tsv").splitlines(),delimiter="\t"))
    for step, values in labels["head_gap_px"].items():
        both = {int(r["seat"]):round(float(r["gap_px"]),2) for r in rows if r["region"]=="head" and r["step"]==step}
        need(both=={1:values[0],2:values[1]},step)
    parry = read(R/"parry_entry.log")
    need(len(read(R/"passed.tsv").splitlines())==28 and "PARRY_ENTRY seats=2 frames=22 failures=0" in parry,"27+parry")
    need(all(data(R/"source.json")[key] in parry for key in ("oath","echo","motion")),"combination")
    need(sha(P/labels["anatomy_review"])==labels["anatomy_report_sha256"],"review")
    pkg = P/labels["windows"]["directory"]
    declared = {**sums(pkg/"SHA256.txt"),**sums(pkg/"ZIP-SHA256.txt")}
    for name,value in labels["windows"]["reported_sha256"].items():
        need((pkg/name).is_file() and declared[name]==value,name)
    count = 0
    for page in [C/"README.md", E/"README.md", Q/"README.md", Q/"复现.md", R/"README.md", E/"package/README.md"]:
        for ref in re.findall(r"\]\(([^)]+)\)",read(page)):
            u = urlsplit(ref)
            if u.scheme in ("https","http"):
                continue
            path = (page.parent/unquote(u.path)).resolve()
            need(not u.scheme and not u.netloc and path.is_relative_to(P) and path.exists(),ref)
            count+=1
    print("PASS evidence",len(records),"links",count,"27 + parry; six above threshold; Windows paths only")
    print(labels["status"])


if __name__=="__main__":
    main()
