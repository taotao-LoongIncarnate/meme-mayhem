"""本批增量核对。只读，不导入工程，不遍历历史库。"""
import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

D = Path(__file__).resolve().parent
BOARD = D.parent
ROOT = BOARD.parents[2]


def require(ok, message):
    if not ok:
        raise SystemExit("核验失败 " + str(message))


def read(path):
    return path.read_text("utf-8-sig")


def load(path):
    return json.loads(read(path))


def key(path):
    return path.resolve().relative_to(ROOT).as_posix()


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for buf in iter(lambda: src.read(524288), b""):
            h.update(buf)
    return h.hexdigest()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src") and v:
                self.links.append(v)
            elif k == "id":
                self.ids.add(v)


def links(doc):
    html = Links()
    if doc.suffix == ".html":
        html.feed(read(doc))
        html.close()
    else:
        html.links = re.findall(r"\]\(([^)]+)\)", read(doc))
    n = 0
    for ref in html.links:
        url = urlsplit(ref)
        if url.scheme in ("http", "https"):
            continue
        require(not url.scheme and not url.netloc, ref)
        if ref.startswith("#"):
            require(unquote(url.fragment) in html.ids, ref)
        else:
            file = (doc.parent / unquote(url.path)).resolve()
            require(file.is_relative_to(ROOT) and file.exists(), (doc.name, ref))
        n += 1
    return n


def main(light):
    for line in read(D / "SHA256SUMS").splitlines():
        expected, name = line.split("  ", 1)
        require(key(ROOT / name) == name and sha(ROOT / name) == expected, name)
    manifest = load(D / "files.json")
    files = manifest["files"]
    prior = manifest["prior_sha256_not_rehashed"]
    pins = load(BOARD / "current.hands_04_14.json")
    require(pins["scope"] == "static-only" and pins["count_change"] == 0, "用途")
    selected = pins["preferred"]
    require(set(selected) == {"04", "14"}, "编号")
    checked = 0
    for name, row in files.items():
        x = ROOT / name
        require(key(x) == name and x.is_file() and x.stat().st_size == row["bytes"], name)
        if not light or x.suffix not in (".blend", ".glb", ".npz", ".png"):
            require(sha(x) == row["sha256"], name)
            checked += 1
    for name in [*prior, *manifest["references_only"]]:
        require(key(ROOT / name) == name and (ROOT / name).is_file(), name)
    for item in selected.values():
        for kind in ("blend", "glb"):
            row = files[item[kind]["path"]]
            require(row["role"] == "preferred" and row["sha256"] == item[kind]["sha256"], kind)
        require(item["review"] in files and item["previous_glb"] in prior, item["version"])
    bolt = (ROOT / selected["04"]["glb"]["path"]).parent
    v5 = (ROOT / selected["14"]["glb"]["path"]).parent
    review = (ROOT / selected["14"]["review"]).parent
    for folder, receipt in ((bolt, "manifest.json"), (v5, "fingerprints.json")):
        doc = load(folder / receipt)
        for name, digest in {**doc["sha256"], **doc.get("reference_sha256", {})}.items():
            path = key(folder / name)
            actual = prior.get(path) if path in prior else files[path]["sha256"]
            require(actual == digest, path)
    change = load(bolt / "knuckle.json")
    geom = change["R"]
    binary = load(bolt / "binary_check.json")
    before = load(bolt.parent / "binary_check.json")
    test = load(bolt / "checks.json")
    require(change["input"] == before["sha256"], "04 来源")
    for suffix in ("glb", "blend"):
        require(change[suffix] == binary["sha256"][suffix] == selected["04"][suffix]["sha256"], suffix)
        require(change["input"][suffix] == prior[key(bolt.parent / ("Bolt." + suffix))], suffix)
    require(before["arms"]["L"] == binary["arms"]["L"] and binary["unchanged_other_meshes"] == 32
            and load(bolt.parent / "diff_L.json")["target_glb"] == change["input"]["glb"], "04 左臂")
    require(not any([change["animation_tracks"], binary["glb_animations"], binary["glb_skins"],
                     geom["outside_region_vertices_changed"], geom["disjoint_face_intersections"],
                     geom["zero_area"], test["protected_palm_vertices_changed"], test["protected_palm_triangles_changed"]]), "04 静态及局部边界")
    require(geom["changed_per_finger"] == [1000] * 4 and test["changed"] == geom["vertices_moved"] == 4000
            and round(geom["max_delta_mm"], 3) == 1.113, "04 四指")
    require(test["source_glb"] == change["input"]["glb"] and test["target_glb"] == change["glb"], "04 图版")
    for name, widths in (("clay0", [36, 35, 33, 30]), ("clay1", [34, 33, 32, 28])):
        require([row[1] for row in test[name]["65"][:4]] == widths, name)
    require(doc["extra_blender_readback"] is False, "14 复验边界")
    edges = load(review / "fourteen_edges_fa527020.json")
    nails = load(review / "fourteen_nails_fa527020.json")
    sections = load(review / "fourteen_sections_fa527020.json")
    require(edges["glb"]["sha256"] == nails["glb"]["sha256"] == sections["input"]["sha256"]
            == selected["14"]["glb"]["sha256"], "14 版本")
    for side in ("Right", "Left"):
        proof = load(v5 / "proof" / (side + ".json"))
        require(proof["input"] == prior[key(v5.parent / "v4/Ronaldo.blend")]
                and proof["output"] == files[key(v5 / "proof" / (side + ".npz"))]["sha256"]
                and proof["script"] == files[key(v5 / "single.py")]["sha256"]
                and proof["nonadjacent_intersections"] == 0, side)
        bands = edges[side[0]]
        require(len(bands) == 10 and all(q["crossings"] == 0 and q["tested"] > 0 for q in bands), side)
        require(len(nails[side[0]]) == 5, side)
        for plate in nails[side[0]]:
            count = sum(row["inside"] for row in plate["rings"])
            require(0 < count < sum(row["n"] for row in plate["rings"]), plate["name"])
    pages = [BOARD / "index.hands_04_14.html", D / "README.md", bolt / "index.html", bolt / "README.md",
             v5 / "README.md", review / "14_V5_静态双手.md"]
    count = sum(links(page) for page in pages)
    print(f"PASS 04 + 14 | files {len(files)} | SHA-256 {checked} | local links {count} | pages {len(pages)}")
    print("04 4000, left unchanged | V5 10+10 bands, 5+5 nails | static only")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--light", action="store_true", help="已有交接摘要时只核大文件大小，复核文档与关联")
    main(parser.parse_args().light)
