"""Cold source and reversible patch check. This does not open Godot."""
import argparse, hashlib, json, re, shutil, stat, subprocess, tempfile
from pathlib import Path
if not __debug__: raise RuntimeError("Assertions must be enabled")
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
TARGET = "f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30"
BASE = "9a0c9e3d9592ae08407a31cd12d6f6b1aef10f70ca4bc7b1895292b2ba0ebf78"
PATCH = "374b5a17f761bf7fbb12ef33fa71f69a8bfccec784b839c8523d275d4654d832"

def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def tree(folder):
    result = {}
    for p in folder.rglob("*"):
        if p.is_symlink() or getattr(p.lstat(),"st_file_attributes",0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Unexpected link")
        if p.is_file():
            result[p.relative_to(folder).as_posix()] = checksum(p)
    return result

def fingerprint(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def sums(path):
    rows = path.read_text("utf-8-sig").splitlines()
    data = {name.replace("\\","/"):h.lower() for h,name in (r.split("  ",1) for r in rows)}
    assert len(data) == len(rows)
    return data

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=REPO/"candidates/9a0c9e3d/game", type=Path, help="Clean 9a0c9e3d game tree")
    ap.add_argument("--source", type=Path, default=REPO/"candidates/f0d3fa29")
    args = ap.parse_args()
    src, old = args.source.resolve(strict=True), args.base.resolve(strict=True)
    patch = src/"direct.patch"
    assert checksum(patch)==PATCH
    a,b = tree(old),tree(src/"game")
    assert len(a)==len(b)==104 and a.keys()==b.keys()
    assert a==sums(src/"9a0c9e3d.sha256") and b==sums(src/"rc-pause.sha256")
    assert fingerprint(a)==BASE and fingerprint(b)==TARGET
    changed = {k for k in a if a[k]!=b[k]}
    assert len(changed)==9
    for key, prefix in (("---","a/"),("+++","b/")):
        names = re.findall("^"+re.escape(key)+" (.*)$",patch.read_text("utf8"),re.M)
        assert len(names)==9 and set(names)=={prefix+"game/"+k for k in changed}
    print("SOURCE PASS",len(b),TARGET)
    with tempfile.TemporaryDirectory(prefix="rc-patch-") as w:
        folder=Path(w)
        assert not any(folder.is_relative_to(p) for p in (src,old))
        trial=folder/"game"
        shutil.copytree(old,trial)
        assert tree(trial)==a
        for flags,expected in [([],b),(["--reverse"],a)]:
            for check in [["--check"],[]]:
                subprocess.run(["git","-C",w,"-c","core.autocrlf=false","apply","--no-index",
                                *flags,*check,str(patch)],check=True)
            assert tree(trial)==expected
            print("REVERSE PASS" if flags else "FORWARD PASS",len(expected),fingerprint(expected))
    assert tree(old)==a and tree(src/"game")==b

if __name__=="__main__":
    main()
