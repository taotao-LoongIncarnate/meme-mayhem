"""Offline exact record comparison. Never starts Godot or reads a picture."""
from pathlib import Path
import json,sys
expected=json.loads(Path(__file__).with_name("steps.json").read_text(encoding="utf8"))
raw=Path(sys.argv[1]).read_text(encoding='utf-8-sig')
if raw.lstrip().startswith(("{","[")):
    data=json.loads(raw)
    present=data["frames"] if isinstance(data,dict) else data
else:
    present=[json.loads(line[7:]) for line in raw.splitlines() if line.startswith("RECORD ")]
issues=[]
for ref in expected:
    actual=[r for r in present if r['name']==ref['name']]
    if len(actual)!=1:
        issues.append((ref['name'],"count",len(actual)))
        continue
    for k,v in ref.items():
        if actual[0].get(k)!=v:issues.append((ref['name'],k,v,actual[0].get(k)))
for issue in issues:print("DIFF",*issue)
if issues:sys.exit(1)
print("MATCH guard 157, echo 236 | events, history, camera, pose, rail | no pixel check")
