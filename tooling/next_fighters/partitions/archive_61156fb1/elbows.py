from pathlib import Path
import csv,json,math,sys
out=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else out.parent/'after_61156fb1'
d=src/'.new'
labels=['oath','echo']
with (out/'lowguard.tsv').open('w',encoding='utf8',newline='') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n')
 w.writerow(['label','side','step','pose_sha256']+[k+'_'+a for k in labels for a in ['x','y','z','px','py','distance_mm','distance_px']])
 by_name={row['pose_file']:row['pose_sha256'] for t in ['comparison.tsv','trial/samples.tsv'] for row in csv.DictReader((out/t).open(encoding='utf8'),delimiter='\t')}
 prev={}
 for r in map(json.loads,(d/'real.tsv').open()):
  if r['case']!='lightlow' or r['n']!=1 or r['step']not in (151,152):continue
  a=json.loads((d/r['file']).read_bytes())
  row=[r['label'],r['side'],r['step'],by_name[r['file']]]
  for i,k in enumerate(labels):
   x=r['points'][10*i]
   q=a[k]['j']['forearm.R']
   assert abs(q[0]-x[0]-r[k][3])<0.000001 and q[1:3]==x[1:3]
   p=q[3:5];start=r['step']==151
   row+=x+p+(['',''] if start else [math.dist(x,prev[k][0])*1000,math.dist(p,prev[k][1])])
   prev[k]=(x,p)
  w.writerow(row)
  if not r['side'] and r['step']==152:print(r['label'],row[9:11],row[-2:])
