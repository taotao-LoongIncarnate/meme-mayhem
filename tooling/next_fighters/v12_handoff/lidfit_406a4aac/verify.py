"""只读核对 D 版交接。默认沿用交接时的模型与图像摘要，--full 用于恢复后重算。"""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import argparse
import hashlib
import json
import re

D = Path(__file__).resolve().parent
H = D.parent
P = H.parents[2]
L = P / "art/playable/oath_v12/lidfit"
A = H.parent / "anatomy_review"


def require(ok, reason):
    if not ok:
        raise SystemExit("核验失败 " + str(reason))


def text(f):
    return f.read_text("utf-8-sig")


def load(f):
    return json.loads(text(f))


def sha(f):
    h = hashlib.sha256()
    with f.open("rb") as src:
        for chunk in iter(lambda: src.read(512 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sums(path, start):
    result = {}
    for line in text(path).splitlines():
        expected, rel = line.split("  ", 1)
        f = (start / rel).resolve()
        require(f.is_relative_to(P) and f not in result, rel)
        result[f] = expected
    return result


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("src", "href") and v:
                self.links.append(v)
            elif k == "id":
                self.ids.add(v)


def run(full):
    current = load(H / "current.json")
    old = load(H / "authority.json")
    require(sha(H / "authority.json") == current["previous_sha256"], "历史指针")
    require(sha(H / "SHA256SUMS") == current["previous_receipt_sha256"], "历史清单")
    previous = sums(H / "SHA256SUMS", P)
    batch = sums(D / "SHA256SUMS", P)
    received = load(D / "receipt.json")["files"]
    require(len(received) == 23 and len(batch) > len(received), "交件数")
    for path, hs in batch.items():
        require(path.is_file(), path)
        if full or path.suffix not in {".png", ".glb", ".blend"}:
            require(sha(path) == hs, path)
    local = sums(L / "SHA256SUMS.txt", L)
    require(set(local) == {L / name for name in received}, "收件范围")
    for name, row in received.items():
        path = L / name
        require(batch[path] == local[path] == row["sha256"] and path.stat().st_size == row["bytes"], name)
        if path.suffix in {".glb", ".blend", ".png", ".json"}:
            require(row["author_sha256"] == row["sha256"], name)
    for f, hs in sums(L / "BUILD-INPUTS.sha256", L).items():
        require(f.is_file() and batch.get(f, previous.get(f)) == hs, f)
    oath = current["models"]["oath"]
    echo = current["models"]["echo"]
    require(echo == old["models"]["echo"] and echo["glb"]["sha256"].startswith("30107a1d"), "回响")
    for hero, source in [(echo, previous), (oath, batch)]:
        for kind in ("glb", "blend"):
            row = hero[kind]
            path = P / row["path"]
            require(source[path] == row["sha256"] and path.stat().st_size == row["bytes"], path)
    diff = load(L / "delta.json")
    model = oath["glb"]["sha256"]
    require(diff["before"] == old["models"]["oath"]["glb"]["sha256"] and
            diff["after"] == model and diff["blend"] == oath["blend"]["sha256"], "C → D")
    require(diff["identical_metadata"] and diff["bones"] == 45 and len(diff["textures"]) == 6 and
            diff["vertices"] == 86238 and diff["triangles"] == 104474, "模型属性")
    require((diff["moved_positions"], diff["reweighted_positions"]) == (126, 42), "眼睑")
    require(diff["changed_triangles"] == [7690,7691,7728,7729,8250,8251,8288,8289], "剖分")
    require("direct_peak_commit=296MiB" in text(L / "make.txt"), "原始导出")
    independent = load(P / oath["evidence"])
    extra = load(P / oath["local_evidence"])
    camera = load(L / "camera.json")
    require(independent["glb"]["sha256"] == extra["glb"]["sha256"] == model, "独立证据")
    require(camera["capture"] == independent["trace"]["sha256"] ==
            previous[L.parent / "fitted/micro/inputs/v11-trace.json"], "轨迹")
    require(camera["samples_per_axis"] == 4, "作者采样")
    for mirror in (True, False):
        rows = {x["step"]: x for x in independent["frames"] if x["side"] == "R" and x["mirror"] == mirror}
        require(rows[487]["white_px2"] == rows[487]["iris_px2"] == 0, "487")
        require([round(rows[65][k], 2) for k in ("white_px2", "iris_px2")] == [134.94,48.83], "65")
        author = [x for x in camera["samples"] if x["step"] == 487 and x["source"] == model and
                  x["side"] == ".R" and x["mirror"] == mirror]
        require(len(author) == 1 and all(author[0]["projected_px2"][k] == 0 for k in ("white","iris")), "作者 487")
    for side in ("R","L"):
        closed = [x for x in load(L / "angles.json")[model[:8]+" ."+side] if x["blink"] == 1]
        require(len(closed) == 10 and all(x["visible_white"] == x["iris"] == 0 for x in closed)
                and any(abs(x["az"]) == 58 and x["el"] == -32 for x in closed), side)
        rows = [x for x in extra["local"] if x["side"] == side]
        shut = [x for x in rows if x["blink"] == 1]
        require({x["look"] for x in shut} == {0,0.24} and
                all(x["contacts"]["lower"] > 0 and x["views"] and
                    all(v["white"] == v["iris"] == 0 for v in x["views"]) for x in shut), "全闭重叠")
        require(any(x["blink"] == .5 and x["look"] > 0 and x["contacts"]["iris"] > 0 for x in rows), "半闭横穿")
    links = Links()
    links.feed(text(H / "index.html"))
    count = 0
    for doc in [H / "index.html", D / "README.md", L / "README.md", L / "QUEUE.md"]:
        refs = links.links if doc.suffix == ".html" else re.findall(r"\]\(([^)]+)\)",text(doc))
        for ref in refs:
            url = urlsplit(ref)
            if url.scheme in ("http","https"):
                continue
            f = (doc.parent / unquote(url.path)).resolve()
            require(not url.scheme and not url.netloc and f.is_relative_to(P) and f.exists(),ref)
            if ref.startswith("#"):
                require(ref[1:] in links.ids,ref)
            count += 1
    print("PASS",len(received),"received",len(batch),"locked",count,"links","full" if full else "light")
    print("487 R 0 / 0 both directions | 65 R 134.94 / 48.83 | 2 x 10 closed | internal contacts retained")
    print(model,echo["glb"]["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="重算本批所有文件，不遍历历史模型")
    run(parser.parse_args().full)
