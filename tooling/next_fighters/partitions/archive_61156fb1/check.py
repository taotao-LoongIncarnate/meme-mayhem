"""Optional offline verification of the archived tables. No engine needed."""
from pathlib import Path
import csv, math, hashlib, json
p=Path(__file__).resolve().parent
def table(name):
 with (p/name).open(encoding='utf8',newline='') as f:return list(csv.DictReader(f,delimiter='\t'))
source=json.loads((p/'source_hashes.json').read_bytes())
for src,rel in [('inputs.json','inputs.json'),('.new/real.log','real.log.txt'),('proposed.diff','trial/proposed.diff.txt')]+[('.new/game/'+n+'.gd','replay/'+n+'.gd.txt')for n in ['real','shell','freeze_record']]:
 assert hashlib.sha256((p/rel).read_bytes()).hexdigest()==source[src],rel
records=table('comparison.tsv')+table('trial/samples.tsv')
assert len(records)==930 and len(set(x['pose_file']for x in records if x['pose_file']))==456
d={(x['label'],x['case'],int(x['n']),int(x['side']),int(x['step'])):x for x in records}
assert len(d)==930
for s in (0,1):
 for case,n,lo,hi in [('lightlow',1,150,158),('lightguard',15,164,188),('sweepguard',15,164,208)]:
  turns={k:[d[k,case,n,s,t] for t in range(lo,hi+1)] for k in ('base','current','trial')}
  for a,b,c in zip(*turns.values(),strict=True):
   for field in ('step','key_oath','key_echo','gap_m','oath','action','frame','touched','connected','echo','echo_frame','echo_hp','freeze','held'):
    assert a[field]==b[field]==c[field]
   assert all(a[f]==b[f] for f in ('inside','thumb','mixed'))
   if int(b['inside'] or '0'):assert b['same_90_as_base']=='1'
   if case!='lightlow' and c['inside']:assert int(c['inside'])==0
  assert [int(r['step']) for r in turns['current'] if int(r['inside'] or '0')]=={'lightlow':[],'lightguard':list(range(169,178)),'sweepguard':list(range(174,184))}[case]
  if case=='lightlow':
   for k,arms in [('base',['echo_R_mm']),('current',['oath_R_mm','echo_R_mm']),('trial',['oath_R_mm'])]:
    assert [(int(r['step']),arm)for r in turns[k]for arm in ('oath_R_mm','oath_L_mm','echo_R_mm','echo_L_mm') if float(r[arm]or 0)>400]==[(152,arm)for arm in arms]
elbows={(x['label'],int(x['side']),int(x['step'])):x for x in table('lowguard.tsv')}
for (label,side,t),x in elbows.items():
 r=d[label,'lightlow',1,side,t]
 assert x['pose_sha256']==r['pose_sha256']
 if t==152:
  for hand in ('oath','echo'):
   points=[[float(row[hand+'_'+axis]) for axis in 'xyz']for row in (elbows[label,side,151],x)]
   assert abs(math.dist(*points)*1000-float(r[hand+'_R_mm']))<1e-6
print('930 step rows, 456 pose fingerprints. Reproduced failures retained, 400 mm limit unchanged.')
