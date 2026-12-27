"""Restore the shared launcher only if missing. Run once in the main project."""
from pathlib import Path
import hashlib
import json

here = Path(__file__).resolve().parent
root = here.parents[1]
src = here/"tools/run_serial.py.source"
dst = root/".runs/next_fighters/tools/run_serial.py"
expected = json.loads((here/"receipt-echo-02.json").read_text("utf8"))["received"][src.relative_to(root).as_posix()]
if dst.resolve() != dst or hashlib.sha256(src.read_bytes()).hexdigest() != expected:
    raise SystemExit("Check source and destination")
if dst.exists():
    print("Existing shared launcher retained")
else:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("xb") as f:
        f.write(src.read_bytes())
    print("Restored shared launcher. All worktrees must use this one file.")
