"""Small table of reprojected anchors and measured triangle contacts. No model or scene loaded."""
from pathlib import Path
import json,hashlib
import csv,math
def trace(p):
 out=[]
 for z in csv.DictReader((p/'index.tsv').read_text(encoding='utf-8-sig').splitlines(),delimiter='\t'):
  s,i=int(z['oath_seat']),int(z['step'])
  raw=(p/'.new'/('trajectory.tsv.%d.%d.json'%(i,s))).read_bytes()
  assert hashlib.sha256(raw).hexdigest()==z['sha256']
  q=json.loads(raw);j=q['echo']['j']
  def nearest(n):
   def vec(k):return j[k][:n]
   def sub(a,b):return [u-v for u,v in zip(a,b)]
   h=vec('fingers.R')
   def foot(u,v):
    a=vec(u);b=vec(v);e=sub(b,a)
    t=max(0,min(1,sum(x*y for x,y in zip(sub(h,a),e))/sum(x*x for x in e)))
    diff=sub(h,[x+t*y for x,y in zip(a,e)])
    return math.hypot(*diff),diff
   return min(foot('thigh.R','shin.R'),foot('shin.R','foot.R'))
  length,delta=nearest(3)
  center={k:j[k][3:] for k in ('fingers.R','thigh.R','shin.R','foot.R')};orig=j;j=center;px=nearest(2)[0];j=orig
  out.append([s,i,int(z['frame']),int(z['freeze']),int(z['echo_face']),round(length*1000,2),round(delta[2]*1000,2),round(px,2)])
 return out

if __name__=='__main__':
 d=Path(__file__).resolve().parents[1]
 rows=trace(d.parents[3]/'.runs/next_fighters/motion/recall_5414d48c')
 data=json.loads((d/'recall/report.json').read_bytes())
 contacts={(a['seat'],a['step']):a for a in data['contacts']}
 assert len(contacts)==len(rows)==46
 with (d/'anchors.tsv').open('x',encoding='utf-8',newline='') as f:
  w=csv.writer(f,delimiter='\t')
  w.writerow('oath_seat step frame freeze echo_face anchor_axis_world_mm delta_world_z_mm anchor_axis_screen_px narrow wide'.split())
  for row in rows:
   a=contacts[tuple(row[:2])]
   assert row[2]==a['frame'] and row[4]==a['face']
   w.writerow(row+[a['strict_narrow'],a['strict_wide']])
