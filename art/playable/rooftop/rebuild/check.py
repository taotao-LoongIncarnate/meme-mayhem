"""Measure LBS edge lengths on both posed GLBs. No mesh changes."""
import sys,os,struct,json,contextlib,io
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
import pose
base=Path(__file__).resolve().parent
folder=base.parent/'assets'
def audit(role):
    with contextlib.redirect_stdout(io.StringIO()):
        R,P=pose.solve(folder,role)
    data=(folder/(role+'.glb')).read_bytes()
    n=struct.unpack_from('<I',data,12)[0]
    g=json.loads(data[20:20+n])
    def acc(idx):
        a=g['accessors'][idx]; bv=g['bufferViews'][a['bufferView']]
        dt=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        cols={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        val=np.ndarray((a['count'],cols),dtype=dt,buffer=data,offset=n+28+bv.get('byteOffset',0)+a.get('byteOffset',0),strides=(bv.get('byteStride',cols*dt.itemsize),dt.itemsize))
        return val/np.iinfo(dt).max if a.get('normalized') else val
    names=[g['nodes'][i]['name'] for i in g['skins'][0]['joints']]
    D=np.stack([(P[k]@np.linalg.inv(R[k]))[:3] for k in names])
    bones=json.loads((folder/(role+'.json')).read_text())['bones']
    result={'joint_delta_deg':{},'legs':{},'edges':{}}
    for k in names:
        par=bones[k]['parent']
        if not par:continue
        a,b=(D[names.index(i)][:,:3] for i in (k,par))
        result['joint_delta_deg'][k]=round(float(np.degrees(np.arccos(np.clip(((a.T@b).trace()-1)/2,-1,1)))),2)
    ratios=[];groups=[];feet={}
    for m in g['meshes'][0]['primitives']:
        a=m['attributes'];j=acc(a['JOINTS_0']);w=acc(a['WEIGHTS_0'])
        xyz=acc(a['POSITION'])[:,[0,2,1]].copy();xyz[:,1]*=-1
        x=np.column_stack([xyz,np.ones(len(xyz))])
        w=w/w.sum(axis=1,keepdims=True)
        out=sum(np.einsum('nij,nj->ni',D[j[:,i]],x)*w[:,i,None] for i in range(4))
        dom=j[np.arange(len(j)),w.argmax(axis=1)]
        for tag in ['.L','.R']:
            pts=out[np.isin(dom,[names.index(k+tag) for k in ['foot','toe']])]
            if len(pts):feet.setdefault(tag,[]).append(pts)
        tris=acc(m['indices']).reshape(-1,3)
        ed=np.concatenate([tris[:,[0,1]],tris[:,[1,2]],tris[:,[2,0]]])
        a,b=ed.T
        norm=lambda p:np.linalg.norm(p[a]-p[b],axis=1)
        dl=norm(xyz);keep=dl>=.005
        ratios.append(norm(out)[keep]/dl[keep]);groups.append(dom[a][keep])
    ratios=np.concatenate(ratios);groups=np.concatenate(groups)
    for k in names:
        r=ratios[groups==names.index(k)]
        if len(r):
            small=int((r<.55).sum());big=int((r>1.65).sum())
            if small+big>0:result['edges'][k]=dict(n=len(r),short=small,long=big,p01=round(float(np.percentile(r,1)),3),p99=round(float(np.percentile(r,99)),3))
    for tag in ['.L','.R']:
        ankle=P['foot'+tag][:3,3];knee=P['shin'+tag][:3,3];hip=P['thigh'+tag][:3,3]
        toe=P['toe'+tag][:3,3]
        points=np.vstack(feet[tag])
        heading=lambda d:round(float(np.degrees(np.arctan2(d[0],-d[1]))),2)
        pole=pose.unit(ankle-hip)
        perp=(knee-hip)-((knee-hip)@pole)*pole
        result['legs'][tag]={'min_z_m':float(points[:,2].min()),'sole_centers_z_m':float(points[points[:,2]<.003,2].mean()),'foot_yaw':heading(toe-ankle),'knee_yaw':heading(perp)}
    return result
report={r:audit(r) for r in ['oath','echo']}
for r,s in report.items():
    print(r,s['legs'])
    print('rot>75',[(k,v) for k,v in s['joint_delta_deg'].items() if v>75])
    print('edges',s['edges'])
out=base.parent/'evidence'
(out/'deformation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
