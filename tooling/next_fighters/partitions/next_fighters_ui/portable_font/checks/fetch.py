"""Optional, only for restoring the pinned upstream files. No dependency on local OS fonts."""
from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
import sys
from build import SHA

BASE="https://raw.githubusercontent.com/google/fonts/a85815a42757630ce188fdad368c2dfc444d4773/ofl/notosanssc/"
out=Path(sys.argv[1])
out.mkdir(exist_ok=True,parents=True)
for name,digest in SHA.items():
    dest=out/name
    if dest.exists():
        if sha256(dest.read_bytes()).hexdigest()!=digest:
            raise SystemExit("Different existing file. Use an empty folder: "+name)
        print("verified",name)
        continue
    with urlopen(BASE+("NotoSansSC%5Bwght%5D.ttf" if name.endswith(".ttf") else name),timeout=90) as r:
        data=r.read(21000000)
    if sha256(data).hexdigest()!=digest: raise SystemExit("Wrong upstream hash for "+name)
    with dest.open("xb") as f: f.write(data)
    print("restored",name)
