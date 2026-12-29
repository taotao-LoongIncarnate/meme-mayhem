"""Python 3.10+，只读核验或恢复到全新目录。无需 Blender、Godot、联网或第三方库。"""
import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import zipfile
from pathlib import Path, PureWindowsPath
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INDEX = HERE / "manifest.json"
ZIP = ROOT / "dist/.runs/restore-sculpt-041461/sculpt-041461.zip"
BASE = "art/maquette_refinements/"
FACE = BASE + "face_audit/"
MOTION = ".runs/next_fighters/motion/contact_fix/"
V2 = ".runs/next_fighters/skill-forward-art/v2/"
SKILL = "tooling/skills/fighter-sculpt-review/"
GAME = "candidates/eab22801/game/"
HOME = "tooling/next_fighters/sculpt_handoff/"


def require(condition, msg):
    if not condition:
        raise SystemExit("核验失败  " + str(msg))


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(512 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def sha(path):
    with path.open("rb") as stream:
        return digest(stream)


def safe(key):
    parts = key.split("/")
    require(not re.search(r'[:\\\x00-\x1f]', key) and
            all(x not in ("", ".", "..") and not x.endswith((" ", ".")) and
                not PureWindowsPath(x).is_reserved() for x in parts), key)
    return key


def file_at(root, key):
    path = root / safe(key)
    require(path.resolve() == path and path.is_file(), key)
    return path


class Links(HTMLParser):
    def __init__(self, root, page, known):
        super().__init__()
        self.root, self.page, self.known = root, page, known
        self.local = self.fragment = 0
        self.targets, self.ids = set(), set()

    def handle_starttag(self, tag, attrs):
        for attr, value in attrs:
            if not value:
                continue
            if attr == "id":
                self.ids.add(value)
            if attr not in ("href", "src"):
                continue
            url = urlsplit(value)
            if url.scheme in ("http", "https", "data", "mailto"):
                continue
            require(not url.scheme and not url.netloc, value)
            if value.startswith("#"):
                self.fragment += 1
                self.targets.add(unquote(url.fragment))
                continue
            path = (self.page.parent / unquote(url.path)).resolve()
            key = path.relative_to(self.root).as_posix()
            require(key in self.known, key)
            self.local += 1


def static_glb(path):
    with path.open("rb") as src:
        magic, version, size, n, kind = struct.unpack("<4sIII4s", src.read(20))
        require((magic, version, size, kind) == (b"glTF", 2, path.stat().st_size, b"JSON")
                and 0 < n <= 16 * 1024**2, path.name)
        doc = json.loads(src.read(n))
        length, kind = struct.unpack("<I4s", src.read(8))
        require(kind == b"BIN\x00" and src.tell() + length == size, path.name)
    require(not doc.get("animations") and not doc.get("skins") and
            not any("audio" in x.lower() for x in doc.get("extensionsUsed", [])), path.name)
    require(all("uri" not in item for k in ("images", "buffers") for item in doc.get(k, [])), path.name)
    triangles = 0
    for mesh in doc["meshes"]:
        for part in mesh["primitives"]:
            require(part.get("mode", 4) == 4 and not part.get("targets") and
                    not any(k.startswith("JOINTS") for k in part["attributes"]), path.name)
            count = doc["accessors"][part["indices"]]["count"]
            require(count % 3 == 0, path.name)
            triangles += count // 3
    return [len(doc["meshes"]), len(doc["materials"]), triangles]


def verify(root, manifest, full):
    entries = manifest["payload"]
    known = {**entries, **manifest["references"]}
    paths = known if full else entries
    for name, expected in paths.items():
        path = file_at(root, name)
        require(path.stat().st_size == expected["bytes"] and sha(path) == expected["sha256"], name)
    print("SHA-256", len(entries), "外部引用", len(paths) - len(entries), "/", len(known) - len(entries))

    def read(key):
        return file_at(root, key).read_text("utf-8-sig")

    def load(key):
        return json.loads(read(key))

    def match(key, expected):
        require(known[key]["sha256"] == expected, key)

    def table(folder, checks):
        for name, value in checks.items():
            match(folder + name, value)

    for name, (folder, prefix, spec) in manifest["static"].items():
        log = load(folder + "validation.json")
        table(folder, log["sha256"])
        actual = static_glb(root / folder / (prefix + ".glb"))
        require(actual == spec, name)
        for key in ("native", "imported_glb" if name == "14" else "glb"):
            require([log[key][k] for k in ("meshes", "materials", "triangles")] == spec, key)
        if name == "14":
            require(log["static"] and log["no_actions_drivers_nla_skins_morphs_sounds"]
                    and log["per_object_geometry_and_material_counts_match"], name)
            table(folder + "first/", log["first"])
            table("art/concepts/", log["concept_sha256"])
        else:
            require(log["readback_match"] and all(not log[k] for k in
                    ("actions", "armatures", "tracks", "drivers", "sounds", "external_glb_dependencies")), name)
            change = load(folder + "changes.json")
            for ext in ("blend", "glb"):
                match(folder + prefix + "." + ext, change[ext])
                match("art/maquettes/" + prefix.lower() + "/" + prefix + "." + ext, change[ext + "_original"])
        print(name, prefix, actual)
    audit = load(FACE + "manifest.json")
    table(FACE, audit["sha256"])
    require(len(audit["numbered_items"]) == 18, "18")
    for num, source in audit["numbered_items"].items():
        proof = load(FACE + num + "/evidence.json")
        require(proof["source"] == source, source)
        match(source, proof["sha256"][Path(source).name])
    review = "art/playable/review/"
    media = load(review + "manifest.json")
    for item in media.values():
        match(review + item["path"], item["sha256"])
    match("art/playable/concepts/reference.png", media["ref"]["sha256"])
    acceptance = load(V2 + "acceptance.json")
    table(V2, acceptance["evidence"])
    match(SKILL + "scripts/review.py", acceptance["skill"])
    match(V2 + "fighter-sculpt-review.zip", acceptance["pack"])
    match(HOME + "fighter-sculpt-review.zip", acceptance["pack"])
    with zipfile.ZipFile(root / HOME / "fighter-sculpt-review.zip") as z:
        require(len(z.infolist()) == 6 and {SKILL + x.split("/", 1)[1] for x in z.namelist()} ==
                {x for x in entries if x.startswith(SKILL)}, "skill")
        for item in z.infolist():
            with z.open(item) as stream:
                match("tooling/skills/" + safe(item.filename), digest(stream))
    updated = load(MOTION + "acceptance.json")["updated"]
    release = load(MOTION + "release.json")
    for key in entries:
        if key.startswith(MOTION) and key != MOTION + "release.json":
            match(key, release[key[len(MOTION):]])
    match(MOTION + "fighter_motion.gd", updated["motion"])
    require(updated["motion"] == acceptance["motion"] and updated["motion"].startswith("38e88d29")
            and read(MOTION + "gate.txt").strip().endswith("VIOLATIONS 0"), "motion")
    for hero in ("oath", "echo"):
        match(GAME + "fighters/" + hero + ".glb", updated[hero])
        match("art/playable/" + hero + "/" + hero + ".glb", updated[hero])
    match(GAME + "combat/duel.gd", updated["combat"])
    require(known[GAME + "visual/fighter_motion.gd"]["sha256"].startswith("2feab2cf"), "retake02")
    total = pages = 0
    for key in entries:
        if not key.endswith(".html"):
            continue
        links = Links(root, root / key, known)
        links.feed(read(key))
        links.close()
        if key == FACE + "index.html":
            require(links.local + links.fragment == audit["link_count"] and
                    not (links.targets - links.ids - {""}), "face links")
        total += links.local
        pages += 1
    print("HTML", pages, "本地文件链接", total, "参考媒体", len(media), "技能证据", len(acceptance["evidence"]))
    print("PASS" if full else "PASS 仅恢复包内容，外部引用只核对清单声明，未检查原文件")


def archive(path, manifest, dest):
    expected = (path.parent / "SHA256SUMS").read_text("utf-8").splitlines()
    require(sha(path) + "  " + path.name in expected, "ZIP SHA-256")
    require(sha(INDEX) + "  manifest.json" in expected, "manifest SHA-256")
    rows = {**manifest["payload"], HOME + "manifest.json": {"sha256": sha(INDEX), "bytes": INDEX.stat().st_size}}
    with zipfile.ZipFile(path) as z:
        require(len(z.infolist()) == len(rows) == len({safe(x).casefold() for x in z.namelist()})
                and set(z.namelist()) == set(rows), "ZIP paths")
        for item in z.infolist():
            row = rows[item.filename]
            require(item.file_size == row["bytes"] and (item.external_attr >> 28) != 10, item.filename)
            with z.open(item) as stream:
                require(digest(stream) == row["sha256"], item.filename)
        print("ZIP CRC + SHA-256 PASS", len(rows))
        if dest:
            require(not dest.exists() and not dest.is_symlink() and dest.parent.is_dir(), "目标必须是已有父目录中的新目录")
            dest.mkdir()
            dest = dest.resolve()
            for item in z.infolist():
                out = dest / item.filename
                out.parent.mkdir(exist_ok=True, parents=True)
                require(out.resolve() == out, item.filename)
                with z.open(item) as src, out.open("xb") as target:
                    shutil.copyfileobj(src, target, 512 * 1024)
            require(sha(dest / HOME / "manifest.json") == sha(INDEX), "manifest")
            verify(dest, manifest, False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    opt = parser.add_mutually_exclusive_group()
    opt.add_argument("--archive", nargs="?", const=ZIP, type=Path, help="只核恢复包")
    opt.add_argument("--payload", action="store_true", help="只核增量文件")
    parser.add_argument("--restore", type=Path, help="与 --archive 合用，解至新目录再核对")
    args = parser.parse_args()
    manifest = json.loads(INDEX.read_text("utf-8"))
    if args.archive:
        archive(args.archive, manifest, args.restore)
    else:
        require(args.restore is None, "--restore 需要 --archive")
        verify(ROOT, manifest, not args.payload)
