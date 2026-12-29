from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cuts
from visual import views
B=cuts.B=cuts.B/'wrist'
assert sys.argv[-1]=='slices'
views(B/'Bolt.glb',B/'clay',620,750)
cuts.matched()
cuts.start(B/'Bolt.blend')
for side in ('L','R'):cuts.evidence(side)
