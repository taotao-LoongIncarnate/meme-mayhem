"""Package previously recorded text only. No game or geometric processing."""
import csv,hashlib,json,math,shutil,sys
from collections import Counter
from pathlib import Path
out=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else out.parent/'after_61156fb1'
d=src/'.new'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def load(f):return json.loads(f.read_bytes())
def put(name,data):(out/name).write_text(json.dumps(data,indent=1,ensure_ascii=False)+'\n',encoding='utf8')
meta=load(src/'inputs.json')
for k,f in [('base','visual/fighter_motion.gd'),('current','current.gd'),('trial','proposal.gd')]:
 assert sha(d/'game'/f)==meta[k],k
for f,h in meta['fixed'].items():
 if f!='visual/fighter_motion.gd':assert sha(d/'game'/f)==h
assert meta['fixed']['visual/fighter_motion.gd']==meta['current']
assert 'REAL 34 samples 456 inspected 138 reused 81 errors 0 duration_ms 10903' in (d/'real.log').read_text()
raw=list(map(json.loads,(d/'real.tsv').read_text().splitlines()))
assert len(raw)==930
records={(r['id'],r['step']):r for r in raw}
assert len(records)==930 and len(set(r['id']for r in raw))==34
index={r['file']:r for r in raw if 'file'in r}
assert len(index)==456
sources=[src/'inputs.json',d/'real.log',d/'real.tsv',d/'game/real.gd',d/'game/freeze_record.gd',d/'game/shell.gd',src/'proposed.diff']
for f,rel in zip(sources,['inputs.json','real.log.txt',None,'replay/real.gd.txt','replay/freeze_record.gd.txt','replay/shell.gd.txt','trial/proposed.diff.txt']):
 if rel:
  target=out/rel
  target.parent.mkdir(exist_ok=True)
  shutil.copyfile(f,target)
put('source_hashes.json',{f.relative_to(src).as_posix():sha(f) for f in sources})
def same_matrices(r,s,reflect=False):
 for role in ('oath','echo'):
  assert len(r[role]['m'])==len(s[role]['m'])==45
  for a,b in zip(r[role]['m'],s[role]['m']):
   if ([-x for x in a[:4]]+a[4:] if reflect else a)!=b:return False
 return True
def pose(r):return load(d/r['file'])
summary=Counter()
def identity(r):return [r[k]for k in ('case','side','n','step','j','keys','oath','echo','freeze','held','gap')]
names=['label','case','side','n','step','offset','key_oath','key_echo','gap_m','oath','action','frame','touched','connected','echo','echo_frame','echo_hp','freeze','held','oath_R_mm','oath_L_mm','echo_R_mm','echo_L_mm','echo_R_x','echo_R_y','echo_R_z','inside','thumb','mixed','lower_bound_mm','mirror_of_or_geometry_source','same_90_as_base','pose_file','pose_sha256']
with (out/'comparison.tsv').open('w',newline='',encoding='utf8')as f,(out/'trial/samples.tsv').open('w',newline='',encoding='utf8')as g:
 writers=[csv.writer(x,delimiter='\t',lineterminator='\n') for x in (f,g)]
 for w in writers:w.writerow(names)
 for r in raw:
  k,t,n,side,label=r['case'],r['step'],r['n'],r['side'],r['label']
  trial=label=='trial'
  full=n==(1 if k=='lightlow' else 15)
  key=f'{k}_{side}_{n}'
  earlier=records.get((r['id'],t-1))
  base=records.get(('base_'+key,t))
  if label!='base'and full:
   assert identity(r)==identity(base)
   summary[label+'_control_matches']+=1
  p=r['points']
  if side:
   twin=records[(r['id'].replace('_1_','_0_'),t)]
   assert all([-x[0],*x[1:]]==y for x,y in zip(p,twin['points'],strict=True))
   summary['point_mirror_rows']+=1
  if r['held']:
   assert earlier and p==earlier['points']
   summary['fixed_held_rows']+=1
  m={};source='';eq='';digest=''
  if 'file' in r:
   rec=pose(r);digest=sha(d/r['file'])
   assert rec['step']==t and rec['oath_seat']==side
   summary['pose_files']+=1
   if side:
    assert same_matrices(rec,pose(twin),True),(r['id'],t)
    summary['matrix_mirror_pairs']+=1
    source=twin['file']
    m=twin.get('metric',{})
   elif 'metric'in r:
    source=r['ref'];m=r['metric']
    if source!=r['file']:
     assert m==index[source]['metric'] and same_matrices(rec,pose(index[source]))
     summary['cached']+=1
    else:summary['direct']+=1
   if label!='base' and full:
    eq=int(same_matrices(rec,pose(base)))
    summary[f'{label}_{k}_same90_{eq}']+=1
  mm=[round(1000*math.dist(p[i],earlier['points'][i]),6) if earlier else '' for i in [0,1,10,11]]
  writers[trial].writerow([label,k,side,n,t,r['j'],*r['keys'],round(r['gap'],9),*r['oath'][:3],int(r['oath'][5]),int(r['oath'][6]),r['echo'][0],r['echo'][2],r['echo'][5],r['freeze'],int(r['held']),*mm,*p[10],*[m.get(x,'') for x in ['inside','thumb','mixed','lower_mm']],source,eq,r.get('file',''),digest])
assert summary['direct']==138 and summary['cached']==81
put('validation.json',summary)
print(summary)

