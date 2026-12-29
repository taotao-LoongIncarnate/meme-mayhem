"""Read raw GLB accessors, independent of Godot import. Run with numpy in an isolated copy."""
from pathlib import Path
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
import sys,struct,json,hashlib
import numpy as np

def read_glb(path):
    raw=path.read_bytes()
    size=struct.unpack_from('<I',raw,12)[0]
    j=json.loads(raw[20:20+size])
    def get(i):
        a=j['accessors'][i]
        b=j['bufferViews'][a['bufferView']]
        typ=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        n={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        arr=np.ndarray((a['count'],n),dtype=typ,buffer=raw,offset=28+size+b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b.get('byteStride',typ.itemsize*n),typ.itemsize))
        return arr.astype(float)/np.iinfo(typ).max if a.get('normalized') else arr
    return j,get

def audit(path):
    j,get=read_glb(path)
    print(path.name,hashlib.sha256(path.read_bytes()).hexdigest())
    for mesh in j['meshes']:
        faces=[]
        for p in mesh['primitives']:
            m=j['materials'][p['material']]
            pos,n,c=[get(p['attributes'][k]) for k in ('POSITION','NORMAL','COLOR_0')]
            t=get(p['indices']).reshape(-1,3)
            # Ordered by position, independent of seam splits, winding and material IDs.
            xyz=pos[t].astype(float)
            xyz[xyz==0]=0.
            faces.extend(tuple(sorted(tuple(v) for v in tri)) for tri in xyz)
            cross=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
            area=np.linalg.norm(cross,axis=1)
            dot=(cross*n[t].mean(axis=1)).sum(axis=1)
            color=c[:,:3]
            srgb=np.where(color<.0031308,12.92*color,1.055*np.power(color,1/2.4)-.055)
            print(m['name'],'n',len(pos),'tris',len(t),'deg',int((area<1e-13).sum()),'opposed',int((dot<-1e-13).sum()),'badN',int((abs(np.linalg.norm(n,axis=1)-1)>.01).sum()),'tiny',int((area<.000003).sum()),'linear',color.mean(axis=0).round(4),'sRGB',srgb.mean(axis=0).round(4),'p50',np.median(srgb,axis=0).round(3))
        print('exact_duplicate_triangles',len(faces)-len(set(faces)))
if __name__ == '__main__':
    for f in sys.argv[1:]: audit(Path(f))
