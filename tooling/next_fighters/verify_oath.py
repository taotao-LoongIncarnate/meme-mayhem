"""Verify local art handoff offline. Optional external sources are read only."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import zipfile

from verify_receipt import ROOT, HERE, glb, sha, read, main as verify_previous

OATH = ROOT / "art/playable/oath"
ECHO = ROOT / "art/playable/echo"


class Page(HTMLParser):
    def __init__(self, page, allowed):
        super().__init__()
        self.targets = set()
        self.page, self.allowed = page, allowed
        self.feed(page.read_text("utf8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name not in ("href", "src"):
                continue
            assert value and not re.search(r"[:\\?#]|^/", value), value
            f = (self.page.parent / value).resolve()
            assert f in self.allowed and f.is_file(), (self.page.name, value)
            self.targets.add(f)


def check_native(rows, proof):
    assert len(rows) == 4
    for i, (role, root) in enumerate((("oath", OATH), ("echo", ECHO))):
        local, original = rows[i], rows[i+2]
        assert local["file"] == sha(root / (role+".blend"))
        assert original["file"] == proof["original_native"][role]
        for k in ("geometry", "rigs", "materials", "meshes", "vertices", "bound", "libraries"):
            assert local[k] == original[k], (role, k)
        assert local["libraries"] == 0 and local["bound"] > 0
        assert len(local["rigs"]) == 1 and len(local["rigs"][0]) == 45
        assert set(local["rigs"][0]) == set(read(HERE/"rig"/(role+".json"))["bones"])
        before = {im["name"]:(im["packed"],im["size"]) for im in original["images"]}
        assert len(before) == len(local["images"]) > 0
        for im in local["images"]:
            assert im["relative"] and im["packed"] and min(im["size"]) > 0, im["name"]
            assert before[im["name"]] == (im["packed"], im["size"])
            if role == "oath":
                assert im["adjacent"] == im["packed"]
        print(role, "native readback evidence", local["meshes"], "meshes,", len(before), "packed images")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-zip", type=Path, help="optional original OATH-v1.0.0.zip")
    parser.add_argument("--game", type=Path, help="optional new integration game with fighters/*.glb")
    parser.add_argument("--readback", type=Path, help="optional fresh Blender report of both portable files")
    opt = parser.parse_args()
    verify_previous()
    proof = read(HERE/"receipt-oath-v1.json")
    received = proof["received"]
    assert len(received) == 51 and set(received) == set(proof["source"])
    for name, h in received.items():
        f = OATH/name
        assert f.resolve() == f and OATH in f.parents and f.is_file() and sha(f) == h, name
        if f.suffix == ".py":
            compile(f.read_bytes(),name,"exec")
        if f.suffix in (".md",".html"):
            assert not re.search(r"(?<![a-zA-Z])[a-zA-Z]:[\\/]|\.codex[\\/]",f.read_text("utf8"))
    entries = [(h.lower(), name) for h, name in
               (ln.split("  ",1) for ln in (OATH/"SHA256SUMS.txt").read_text("ascii").splitlines())]
    assert len(entries) == 50 and {name:h for h,name in entries} == {
        n:h for n,h in received.items() if n != "SHA256SUMS.txt"}
    for name,h in proof["evidence"].items():
        f = HERE/name
        assert f.resolve() == f and HERE in f.parents and sha(f) == h, name
    assert glb(OATH/"oath.glb","oath") == (1,7,105330,87359,7)
    assert sha(OATH/"inputs/fighter_rig.py") == sha(HERE/"rig/fighter_rig.py")
    assert proof["source"]["oath.glb"] == received["oath.glb"]
    assert read(OATH/"inspection.json")["degenerate"] == 0
    allowed = {OATH/name for name in received}
    gallery = Page(OATH/"index.html", allowed)
    assert len(gallery.targets) == 23 and sum(f.suffix==".png" for f in gallery.targets)==17
    allowed |= {ROOT/name for name in read(HERE/"receipt-echo-02.json")["received"]}
    landing = Page(HERE/"index.html", allowed | {HERE/"OATH.md"})
    assert {OATH/"index.html",ECHO/"echo_34.png"} <= landing.targets
    print("PASS Oath 51 files, 45 bones, 87359 vertices, 105330 triangles")
    print("HTML unique local links",len(gallery.targets),len(landing.targets))
    rows = read(HERE/"native-oath-echo.json")
    check_native(rows,proof)
    if opt.readback:
        fresh = read(opt.readback)
        assert len(fresh) == 2
        check_native(fresh+rows[2:],proof)
    if opt.game:
        for root, name in [(OATH,"oath.glb"),(ECHO,"echo.glb")]:
            assert sha(opt.game/"fighters"/name) == sha(root/name), name
        print("Matched two integration GLBs. No executable check.")
    if opt.source_zip:
        assert sha(opt.source_zip)==proof["source_zip"]
        with zipfile.ZipFile(opt.source_zip) as archive:
            assert len(archive.infolist()) == 51
            import hashlib
            for name,h in proof["source"].items():
                with archive.open("OATH-v1.0.0/"+name) as stream:
                    assert hashlib.file_digest(stream,"sha256").hexdigest()==h,name
        print("Matched 51 original ZIP entries")


if __name__ == "__main__":
    main()
