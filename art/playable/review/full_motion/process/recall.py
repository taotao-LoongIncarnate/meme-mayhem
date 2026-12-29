"""Supplementary Echo recall in the same reviewed job environment."""
from pathlib import Path
import os,sys,hashlib,csv,json
assert __debug__ and os.environ.get("NEXT_FIGHTERS_SERIAL_ACTIVE")=="1"
here=Path(__file__).resolve().parent
assert hashlib.sha256((here/'job.py').read_bytes()).hexdigest()=='6cfca8d3cbd020dd6493b4c3de78017494624cae3d0631b0ac8f3e5907f2f92e'
sys.path.append(str(here))
import job as b
assert Path(b.__file__).resolve()==here/'job.py'
np=b.np
b.outdir=b.D/'recall'
base=b.S.parents[1]/'recall_5414d48c'
b.read(b.G/'visual/fighter_motion.gd','motion')
rows=list(csv.DictReader(b.read(base/'index.tsv').decode('utf-8-sig').splitlines(),delimiter='\t'))
assert len(rows)==46 and {(int(z['oath_seat']),int(z['step'])) for z in rows}=={(s,i) for s in range(2) for i in range(155,178)}
model=b.load('echo')
x,n,j,w,t,mat,bones,names,ibm=model
dom=np.array(bones)[j[np.arange(len(j)),w.argmax(1)]]
def mask(keys):return np.isin(dom,keys.split())[t]
hand=mask('hand.R fingers.R thumb.R')
narrow=np.flatnonzero((mat==0)&hand.all(1)),np.flatnonzero((mat==5)&mask('thigh.R shin.R').all(1))
wide=np.flatnonzero(mask('hand.R fingers.R thumb.R palm_socket.R').any(1)),np.flatnonzero(mask('thigh.R shin.R thigh.L shin.L pelvis foot.L foot.R toe.L toe.R belt_socket').any(1))
b.outdir.mkdir(exist_ok=False)
rest={};inv={k:a[:3,3] for k,a in zip(bones,np.linalg.inv(ibm))}
b.audit(model,x,n,np.eye(4),inv,'echo',rest)
b.log['contacts']=[]
b.log['counts']={k:list(map(len,v)) for k,v in [('narrow',narrow),('wide',wide)]}
for z in rows:
    s=int(z['oath_seat']);i=int(z['step'])
    f=base/'.new'/f'trajectory.tsv.{i}.{s}.json'
    raw=b.read(f);assert hashlib.sha256(raw).hexdigest()==z['sha256']
    data=json.loads(raw);a=data['echo']
    assert data['step']==i and data['oath_seat']==s and a['move']=='recall' and a['frame']==int(z['frame'])
    y,nn,world,err=b.skin(model,a)
    na=b.cut(y,t,*narrow);wi=b.cut(y,t,*wide)
    b.log['contacts'].append(dict(seat=s,step=i,frame=a['frame'],face=a['face'],strict_narrow=len(na),strict_wide=len(wi),examples=[(p,b.xyzmm(wi[p])) for p in list(wi)[:4]],bind_err=err))
    if s==0 and i in (160,162):
        tag='echo-'+str(i)
        bones0={k:b.matrix(v)[:3,3] for k,v in a['pose'].items()}
        rec=b.audit(model,y,nn,world,bones0,'echo',rest)
        rec.update(step=i,face=a['face'],frame=a['frame'],source=f.name)
        b.log['samples'][tag]=rec
        b.views(tag,[(y,nn,t)],bones0,float(inv['neck'][1]))
with (b.outdir/'report.json').open('x',encoding='utf8') as f:json.dump(b.log,f,indent=1)
print('max strict pairs',max(a['strict_narrow'] for a in b.log['contacts']),max(a['strict_wide'] for a in b.log['contacts']))
