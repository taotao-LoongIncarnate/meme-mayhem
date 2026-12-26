"""Check the versioned candidate and its probes from a clean checkout."""
from pathlib import Path
import hashlib, json
if not __debug__: raise RuntimeError("Run without optimization")
here = Path(__file__).resolve().parent
root = here.parents[2]
def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
files = {}
for row in (here/"SHA256SUMS").read_text("utf8").splitlines():
    h,p = row.split("  ",1)
    path = root/p
    assert p not in files and path.resolve().is_relative_to(root) and path.is_file(),p
    assert digest(path)==h,p
    files[p] = h
game = root/"candidates/f0d3fa29/game"
rows = {p.relative_to(game).as_posix():digest(p) for p in game.rglob("*") if p.is_file()}
fingerprint = hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":")).encode()).hexdigest()
meta = json.loads((here/"verification.json").read_text("utf8"))
assert len(rows)==104 and fingerprint==meta["source"]=="f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30"
exe = root/meta["executable"]
assert exe.resolve().is_relative_to(root)
if exe.is_file():
    assert digest(exe)==meta["sha256"]=="51635092d7c64be0228e7251449eac016ca330abc2d4507e8566f7411344ac9a"
    print("EXE SHA256 PASS",meta["sha256"])
else:
    print("No local EXE. Checking tracked sources and records only.")
print("MANIFEST PASS",len(files),"SOURCE",fingerprint)
