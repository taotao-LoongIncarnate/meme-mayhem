"""只读检查。默认核对交接摘要、大小、版本、差分与入口，不重开模型。"""
from pathlib import Path
import argparse
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def check(ok, message):
    if not ok:
        raise SystemExit("核对失败 " + str(message))


def sha(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(256 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def key(path):
    return path.resolve().relative_to(ROOT).as_posix()


def main(full):
    db = load(HERE / "sources.json")
    roles = load(HERE / "authority.json")["models"]
    deps = load(HERE / "dependencies.json")
    check(set(roles) == {"oath", "echo"}, "角色数")
    checks = {}
    for line in (HERE / "SHA256SUMS").read_text("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        x = ROOT / name
        check(key(x) == name and x.is_file() and name not in checks, name)
        checks[name] = digest
        if name in db:
            check(x.stat().st_size == db[name]["bytes"] and digest == db[name]["sha256"], name)
        if full or x.suffix not in (".png", ".blend", ".glb"):
            check(sha(x) == digest, name)
    check(set(db) <= checks.keys(), "收件范围")
    for name, digest in deps.items():
        f = ROOT / name
        check(f.is_file() and key(f) == name, name)
        if full or f.suffix != ".png":
            check(sha(f) == digest, name)
    for role, row in roles.items():
        for ext in ("glb", "blend"):
            ref = row[ext]
            name = ref["path"]
            check(db[name]["group"] == "authority" and db[name]["bytes"] == ref["bytes"]
                  and checks[name] == ref["sha256"], name)
        src = load(ROOT / row["evidence"])["source"]
        check(all(src[k] == row["glb"][k] for k in ("sha256", "bytes")), role)

    oath = (ROOT / roles["oath"]["glb"]["path"]).parent
    echo = (ROOT / roles["echo"]["glb"]["path"]).parent
    for file in [oath / "BUILD-INPUTS.sha256", oath / "SHA256SUMS.txt", echo / "ASSETS.txt",
                 echo.parent / "BEARING_INPUTS.txt", echo.parent / "WRIST_INPUTS.txt", echo.parent / "ASSETS.txt"]:
        for line in file.read_text("utf-8-sig").splitlines():
            expected, path = line.split("  ", 1)
            check(checks[key(file.parent / path)] == expected, path)
    a = load(ROOT / roles["oath"]["evidence"])
    delta = load(oath / "review/changes.json")
    check(delta["old"] == checks[key(oath.parent / "oath.glb")] and delta["new"] == a["source"]["sha256"], "B/C")
    check(delta["moved_positions"] == 120 and len(delta["poses"]) == 28 and not delta["failures"], "28")
    check(a["trace_sha256"] == checks[key(oath / "inputs/v11-trace.json")], "历史轨迹")
    for photo, item in a["review"].items():
        check(checks[key(oath / "review" / photo)] == item["sha256"], photo)
    for pose in ("594", "1099", "1100"):
        check(all(a[pose][part]["crossings"] == 0 for part in ("plate", "stud1", "stud2")), pose)
    b = load(ROOT / roles["echo"]["evidence"])
    weight = load(echo / "weights.json")
    check(b["comparison"]["sha256"] == weight["sha"] == checks[key(echo.parent / "echo.glb")], "旧掌垫")
    for filename, digest in weight["files"].items():
        check(checks[key(echo / filename)] == digest, filename)
    check(weight["affected"] == len(b["changed"]) == 27 and weight["changed_bytes"] == 168
          and sorted(x["glb"] for x in weight["changed_vertices"]) == sorted(b["changed"]), "掌垫点")
    frames = weight["frames"]
    check(len(frames) == 120 and all(not any(v["device"].values()) for v in frames.values()), "120")
    check({k for k,v in frames.items() if any(v["initial"].values())} == {"seal", "release", "ninth", "894"}, "原4键")
    for name, count in zip(("seal", "release", "ninth", "894"), (30, 24, 24, 24)):
        check([sum(v["crossings"] for v in b[name][step]["case"].values()) for step in ("old", "new")]
              == [count, 0], name)
    check(checks[key(echo / "live_motion.json")] == b["motion"]["sha256"] ==
          checks[key(echo.parent / "live_motion.json")], "26")
    check("Sampled 26 poses" in (echo / "headless.txt").read_text("utf-8"), "Godot")
    check(len(list((echo / "wrist_views").glob("*.png"))) == 30, "30")
    links = 0
    for name in checks:
        if name.endswith(".md"):
            md = ROOT / name
            for link in re.findall(r"\]\(([^)]+)\)", md.read_text("utf-8-sig")):
                if link.startswith(("https:", "http:", "#")):
                    continue
                target = (md.parent / link.split("#")[0]).resolve()
                check(target.is_relative_to(ROOT) and target.exists(), (name, link))
                links += 1
    print("PASS", "全量文件摘要" if full else "收件记录与轻量复核", len(checks), "依赖", len(deps), "链接", links)
    print("Oath 28 + 3 | Echo 27 vertices / 168 bytes / 120 keys / 4 pairs of poses | 30 views")
    for name in roles:
        print(name, roles[name]["glb"]["path"], roles[name]["glb"]["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="恢复后才需逐件重算，包括模型和图像")
    main(parser.parse_args().full)
