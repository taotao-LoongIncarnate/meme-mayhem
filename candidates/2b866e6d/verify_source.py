"""Python 3.11+ · 只读验证。仅显式 --restore 会向全新目录写入纯源。"""
import argparse
import csv
import hashlib
import json
import re
import stat
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE / "game"
PROOF = HERE / "evidence/source"
PARENT = PROOF / "parent-517fed6b"
PIN = "2b866e6d70978f9de056d43542d11a6387bd41737a9a58924aa28e77096f9ab9"
IDENTITY = "8d051111c84e02378fff91bc2df8524c8faec0866d0e86a5b1e4014c493de523"
LISTING = "8d5265b434bcf3a605dafdfada3014f55881087d9885f9acac873ee774d4fb10"
INTAKE = "4cd849daada811e6a502a6e03676d63612181e7f0ab84d51986c7b5f76c36694"


def need(ok, label):
    if not ok:
        raise SystemExit(f"FAIL {label}")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def listing(path):
    result = {}
    for line in path.read_text("utf-8-sig").splitlines():
        value, key = line.split("  ", 1)
        need(key not in result and re.fullmatch("[0-9a-f]{64}", value), key)
        result[key] = value
    return result


def verify_ledgers():
    for file, value in ((HERE / "manifest.json", PIN), (HERE / "intake.json", INTAKE),
                        (PROOF / "identity.json", IDENTITY), (PROOF / "imported.sha256", LISTING)):
        need(digest(file) == value, file.name)
    for name, value in listing(HERE / "receipt.sha256").items():
        path = HERE / name
        need(path.resolve().is_relative_to(HERE) and digest(path) == value, name)
    intake, identity = load(HERE / "intake.json"), load(PROOF / "identity.json")
    need(identity["source"] == intake["qa_fingerprint"] == PIN and not identity["editor_reimport"], "pin")
    need(identity["imported_listing_sha256"] == LISTING, "imported listing")
    expected = load(HERE / "manifest.json")
    canonical = json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()
    need(hashlib.sha256(canonical).hexdigest() == PIN and len(expected) == 141, "canonical manifest")
    need(listing(HERE / "game.sha256") == expected, "game.sha256")
    need(digest(HERE / "game.sha256") == intake["sha256_list"] and
         digest(HERE / "files.tsv") == intake["sha256_table"], "tables")
    with (HERE / "files.tsv").open(encoding="utf8") as table:
        rows = list(csv.DictReader(table, delimiter="\t"))
    need(len(rows) == 141 and {r["path"]:r["sha256"] for r in rows} == expected, "files.tsv")
    sizes = {r["path"]:int(r["bytes"]) for r in rows}
    need(sum(sizes.values()) == intake["bytes"] == 20394909, "bytes")
    for group in ("components", "fonts"):
        for k, v in intake[group].items():
            need(expected[k] == v, k)
    for who in ("oath", "echo"):
        need(expected["fighters/"+who+".glb"] == identity[who] == intake["models"][who]["glb"]["sha256"], who)
    motion = identity["motion_path"]
    need(expected[motion] == intake["motion"]["sha256"] == identity["motion"], "motion")
    need(expected["visual/fighter_surface.gdshader"] == identity["shader"], "shader")
    parent = load(PARENT / "identity.json")
    old = load(PARENT / "manifest.json")
    a, b = listing(PARENT / "imported.sha256"), listing(PROOF / "imported.sha256")
    need(parent["source"] == identity["import_origin"] == digest(PARENT / "manifest.json"), "parent")
    need(parent["imported_listing_sha256"] == identity["parent_imported_listing_sha256"]
         == digest(PARENT / "imported.sha256"), "parent listing")
    need(set(old) == set(expected) and set(a) == set(b) and len(b) == 193, "paths")
    need([k for k in a if a[k] != b[k]] == [motion] and
         [k for k in old if old[k] != expected[k]] == [motion], "single GDScript delta")
    need(all(old[k] == a[k] and expected[k] == b[k] for k in expected), "cached vs source")
    extra = set(b) - set(expected)
    need(len(extra) == 52 and sum(n.startswith(".godot/") for n in extra) == 38, "cache")
    with (PROOF / "textures.tsv").open(encoding="utf8") as table:
        textures = list(csv.DictReader(table, delimiter="\t"))
    need(len(textures) == 9 and all(b["fighters/"+r["asset"]] == r["sha256"] and
         b[r["imported_resource"]] == r["imported_sha256"] for r in textures), "textures")
    summary = load(PARENT / "import-summary.json")
    need(summary["completed_source"] == summary["source"] == parent["source"] and summary["import_exit"] == 0
         and len(summary["parent_tests"]) == 27 and not summary["child_tests_inferred"], "parent only")
    previous = PROOF / "parent-3e938444"
    need(digest(previous / "manifest.json") == intake["canonical_previous"], "previous manifest")
    need(digest(previous / "imported.sha256") == intake["previous_imported_sha256"], "previous cache")
    earlier = load(previous / "manifest.json")
    earlier_imported = listing(previous / "imported.sha256")
    for left, right in ((earlier, expected), (earlier_imported, b)):
        need(left.keys() == right.keys() and [k for k in left if left[k] != right[k]] == [motion], "3e delta")
    for tag, before in (("517fed6b", old), ("3e938444", earlier)):
        with (PROOF / ("from-" + tag + ".tsv")).open(encoding="utf-8-sig") as f:
            delta = list(csv.DictReader(f, delimiter="\t"))
        need(delta == [{"path":motion,"parent_sha256":before[motion],"child_sha256":expected[motion]}], tag)
    author = load(PROOF / "strike_5414d48c.json")
    need(len(author) == 6 and all(expected[k] == v for k,v in author.items()), "motion inputs")
    return expected, sizes


def verify_tree(root, expected, sizes, light):
    need(root.resolve() == root and root.is_dir(), root)
    folders = {d.as_posix() for name in expected for d in Path(name).parents}
    seen = set()
    for x in root.rglob("*"):
        key = x.relative_to(root).as_posix()
        info = x.lstat()
        need(not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
             and not x.is_symlink() and x.resolve() == x, key)
        if x.is_dir():
            need(key in folders, key)
            continue
        need(x.is_file() and key in expected and sizes[key] == info.st_size, key)
        if not light or x.suffix not in (".glb", ".png", ".jpg", ".tres"):
            need(digest(x) == expected[key], key)
        seen.add(key)
        if key.endswith(".uid"):
            need(key[:-4] in expected, key)
        if key.endswith(".import"):
            need(key[:-7] in expected and 'source_file="res://'+key[:-7]+'"' in x.read_text("utf8"), key)
    need(seen == set(expected), "missing files")
    need({k for k in seen if k.endswith(".glb")} == {"fighters/oath.glb", "fighters/echo.glb"}, "models")
    project = (root / "project.godot").read_text("utf8").splitlines()
    for item in ("run/max_fps=60","window/vsync/vsync_mode=1","common/physics_ticks_per_second=60",
                 'theme/custom="res://fonts/game_theme.tres"'):
        need(item in project, item)
    print("PASS", "light" if light else "full", len(seen), sum(sizes.values()), PIN)


def restore(target, expected, sizes):
    need(target.parent.is_dir() and not target.exists() and not target.is_symlink(), "new directory required")
    out = target.resolve()
    need(not out.is_relative_to(HERE), "restore outside candidate")
    out.mkdir()
    for key, value in expected.items():
        src, dst = ROOT / key, out / key
        need(dst.resolve() == dst and dst.is_relative_to(out), key)
        dst.parent.mkdir(parents=True, exist_ok=True)
        hasher = hashlib.sha256()
        with src.open("rb") as reader, dst.open("xb") as writer:
            for chunk in iter(lambda: reader.read(524288), b""):
                hasher.update(chunk)
                writer.write(chunk)
        need(hasher.hexdigest() == value, key)
    verify_tree(out, expected, sizes, False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--light", action="store_true", help="收件后只核清单与小文件，模型、纹理和资源只比大小")
    mode.add_argument("--restore", type=Path, help="从纯源恢复到候选区之外全新的工程目录")
    args = parser.parse_args()
    files, lengths = verify_ledgers()
    verify_tree(ROOT, files, lengths, args.light or bool(args.restore))
    if args.restore:
        restore(args.restore, files, lengths)
