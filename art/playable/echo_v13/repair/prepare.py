"""Collect only Echo matrices; no pose edits, no model duplication."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent
N=Path('.runs/next_fighters/motion')
Q=Path('candidates/2b866e6d/evidence/qa/hero-bones')
out={};src={}
def read(path):
 data=path.read_bytes()
 src[str(path)]=hashlib.sha256(data).hexdigest()
 return json.loads(data)
for root,steps in [(N/'strike_5414d48c/.new',[594,282,894,1089]),(N/'recall_5414d48c/.new',[162,155,160,166,173,177]),(Q,[234,236])]:
 for step in steps:
  e=read(root/f'trajectory.tsv.{step}.0.json')['echo']
  out[str(step)]={k:e[k] for k in ('skeleton_to_world','m','names','pose','rest','state','frame')}
data={'live':read(D.parent/'live_motion.json'),'capture':out,'previous':read(D.parent/'limits.json'),'source':src}
assert len(data['live'])==26 and len(out)==12
with (D/'poses.json').open('x',encoding='utf8') as f:json.dump(data,f,separators=(',',':'))
with (D/'origins.sha256').open('x',encoding='utf8') as f:
 for name,sha in src.items():print(sha,' ',name,file=f)
