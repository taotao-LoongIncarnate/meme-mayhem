"""Bundle the stable hand-off without build scratch or the isolated Godot project."""
from pathlib import Path
import hashlib,json,zipfile
d=Path(__file__).resolve().parent
asset=d/'echo.glb'
report=json.loads((d/'audit.json').read_text())
digest=hashlib.sha256(asset.read_bytes()).hexdigest()
assert digest==report['sha256'] and digest in (d/'STABLE.md').read_text(encoding='utf8')
log=d/'headless.log'
text=log.read_text(encoding='utf8')
assert 'ERROR' not in text and 'Sampled 15 poses' in text and log.stat().st_mtime>=asset.stat().st_mtime
assert len(report['live_motion.json'])==15
files=sorted(p for p in d.iterdir() if p.is_file() and p.suffix in {'.gd','.ps1','.py','.glb','.blend','.png','.json','.md'})+[log]
out=d/'Echo_stable.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for path in files:z.write(path,'echo/'+path.name)
with zipfile.ZipFile(out) as z:
 assert not z.testzip()
 assert hashlib.sha256(z.read('echo/echo.glb')).hexdigest()==digest
 print(len(files),out.stat().st_size,digest)

