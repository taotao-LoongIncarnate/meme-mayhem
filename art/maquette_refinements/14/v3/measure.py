"""Measure three existing GLBs in the same Blender axes. Read-only. Python 3, NumPy."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import numpy as np
import json,struct
from pathlib import Path
from math import sin,cos
D=Path(__file__).resolve().parent
def rx(x):return np.array([[1,0,0],[0,cos(x),-sin(x)],[0,sin(x),cos(x)]])
def ry(x):return np.array([[cos(x),0,sin(x)],[0,1,0],[-sin(x),0,cos(x)]])
def rz(x):return np.array([[cos(x),-sin(x),0],[sin(x),cos(x),0],[0,0,1]])
def measure(root,rotation):
    data=(root/'Ronaldo.glb').read_bytes()
    n=struct.unpack_from('<I',data,12)[0]
    g=json.loads(data[20:20+n])
    def cloud(prefix,mat=None):
        mesh=next(m for m in g['meshes'] if m['name'].startswith(prefix))
        pieces=[]
        for p in mesh['primitives']:
            if mat and g['materials'][p['material']]['name']!=mat:continue
            a=g['accessors'][p['attributes']['POSITION']];v=g['bufferViews'][a['bufferView']]
            assert a['type']=='VEC3' and a['componentType']==5126 and v.get('byteStride',12)==12
            xyz=np.frombuffer(data,dtype='<f4',count=a['count']*3,offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
            pieces.append(xyz[:,[0,2,1]]*np.array([1,-1,1])/.00231)
        return np.vstack(pieces)
    def levels(p,z):return p[np.abs(p[:,2]-z)<.86]
    arm=cloud('04.2  Right')
    widths=[np.ptp(levels(arm,z)[:,0]) for z in [415,467,495]]
    mouth=cloud('01.6','Mouth interior')@rotation

    neck=cloud('01.1')[:,2].min()-cloud('03.3')[:,2].max()
    count=sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'])
    return dict(meshes=len(g['meshes']),triangles=count,mouth_local_span_mm=round(float(np.ptp(mouth[:,0]))*2.31,2),arm_X_span_mm_at_415_467_495=[round(float(w)*2.31,2) for w in widths],jaw_to_highest_collar_Z_mm=round(float(neck)*2.31,2))
original=D.parents[2]/'maquettes'/'ronaldo'
for tag,path,R in [('archive',original,rz(.239)@rx(-.267)@ry(-.018)),('previous',D.parent,rz(.29)@rx(-.312)@ry(-.034)),('v3',D,rz(.29)@rx(-.347)@ry(-.034))]:
    print(tag,json.dumps(measure(path,R)))
