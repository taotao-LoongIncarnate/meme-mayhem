"""Attach only the sparse delta to one untouched GLB import. Does not save a character."""
from pathlib import Path
import numpy as np
from mathutils import Vector
from scenario_parts import write_shape_key
from leg import ASSET
C=np.array([[1,0,0],[0,0,-1],[0,1,0]],dtype=float)
KEY='LAB_Knee_R_121'
def retrieve(ob):
    p=np.empty(3*len(ob.data.vertices),np.float32)
    ob.data.vertices.foreach_get('co',p)
    return p.reshape(-1,3).astype(float)
def install(ob,delta_path):
    if ob.type!='MESH' or len(ob.data.vertices)!=77383:raise ValueError('Expected original Echo d887dacd GLB import, merge_vertices=False')
    if ob.data.shape_keys:raise ValueError('Use only a fresh imported copy with no prior shape keys')
    x=retrieve(ob)
    tf=np.array(ob.matrix_world)
    p=(x@tf[:3,:3].T+tf[:3,3])@C
    d=np.load(delta_path,allow_pickle=False)
    assert str(d['asset_sha256'])==ASSET
    ids=d['indices']; assert len(ids)>0 and np.max(np.abs(p[ids]-d['rest_xyz']))<2e-6,'Vertex order differs. Do not bind by index.'
    target=x.copy()
    target[ids]+=d['delta_xyz']@C.T@np.linalg.inv(tf[:3,:3]).T
    key=write_shape_key(ob,KEY,target,value=0.)
    vals=np.empty(x.shape,np.float32);key.data.foreach_get('co',vals.ravel())
    assert abs(vals-target).max()<1e-6
    assert np.array_equal(x,retrieve(ob))
    target[ids]=x[ids]+d['rear_xyz']@C.T@np.linalg.inv(tf[:3,:3]).T
    fold=write_shape_key(ob,'LAB_Popliteal_R',target,value=0.)
    fold.data.foreach_get('co',vals.ravel())
    assert abs(vals-target).max()<1e-6 and np.array_equal(x,retrieve(ob))
    return key,fold
