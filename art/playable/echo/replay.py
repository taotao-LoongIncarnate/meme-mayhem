"""Extract two original contact samples for repeatable offline inspection."""
from pathlib import Path
import os,json
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
import numpy as np
D=Path(__file__).resolve().parent
log=D/'contact-source.json'
def matrix(r):
 return np.array([x+[int(i==3)] for i,x in enumerate(r)]).T
def pack(mat):
 return mat[:3,:].T.tolist()
data={}
for row in json.loads(log.read_bytes()):
 if row['mirror'] or row['step'] not in (282,894):continue
 body=next(a for a in row['actors'] if a['id']=='echo')
 sk=body['skeletons'][0]
 def total(k):
  m=matrix(sk['rest'][k])
  par=sk['parents'][k]
  return total(par)@m if par else m
 wd=matrix(sk['skeleton_world'])
 deltas={k.replace('_L','.L').replace('_R','.R'):pack(np.linalg.inv(wd)@matrix(m)@np.linalg.inv(total(k))) for k,m in sk['world'].items()}
 wd[:3,3]=0
 data[str(row['step'])]=dict(skin=deltas,world=pack(wd))
(D/'contact.json').write_text(json.dumps(data),encoding='utf8')

