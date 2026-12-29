"""Read-only comparison of the 7 UI payload files in a game directory."""
from hashlib import sha256
from pathlib import Path
import argparse
root=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser()
ap.add_argument('--game',type=Path,default=root/'game')
args=ap.parse_args()
expected={'CONTROLS.md','visual/overlay.gd','ui/hud.gd','ui/portraits.gd','ui/portraits.gd.uid',
          'ui/portraits.png','ui/portraits.png.import'}
rows=(root/'patch.sha256').read_text('utf8').splitlines()
if len(rows)!=len(expected):
    ap.error('incomplete UI manifest')
failed=[]
for line in rows:
    h,key=line.split('  ',1)
    rel=key.removeprefix('game/')
    if rel not in expected or key!='game/'+rel:
        ap.error('unexpected manifest path '+key)
    expected.remove(rel)
    p=args.game/rel
    if not p.is_file() or sha256(p.read_bytes()).hexdigest()!=h:
        failed.append(rel)
if failed:
    ap.error('missing or different: '+', '.join(failed))
print('PASS 7/7 UI files byte-identical. This does not check the rest of the game.')
