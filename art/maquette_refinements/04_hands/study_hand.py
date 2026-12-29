"""Local hand study. No external geometry, Blender process, background jobs or network."""
from pathlib import Path
import numpy as np
import struct,sys,json,hashlib
from fingers import Form,subdiv
from visual import packed,raster,save,read
assert sys.argv[1:] in [['L'],['R']]
S=sys.argv[1];L=S=='L'
D=Path(__file__).resolve().parent/'study';D.mkdir(exist_ok=True)
def local_geom():
    g=Form(L);g.palm()
    p,f,group,nail,rim=subdiv(g)
    if not L:f=f[:,::-1]
    t=np.vstack([f[:,[0,1,2]],f[:,[0,2,3]]])
    p=packed(p)*.00238
    a,b,c=p[t].transpose(1,0,2);cross=np.cross(b-a,c-a)
    assert (np.linalg.norm(cross,axis=1)>0).all()
    n=np.zeros_like(p)
    for j in range(3):np.add.at(n,t[:,j],cross)
    n/=np.linalg.norm(n,axis=1)[:,None]
    return p,n,t,np.tile(group,2),np.tile(nail,2)
def write(path,p,n,t,group,nail):
    buf=bytearray()
    d=dict(asset=dict(version='2.0'),nodes=[dict(mesh=0,name='04 '+S+' | wrist section study')],scenes=[dict(nodes=[0])],scene=0,meshes=[dict(primitives=[])],materials=[],bufferViews=[],accessors=[])
    def add(data,kind):
        a=np.ascontiguousarray(data,'<u2' if kind==2 else '<f4')
        i=len(d['accessors'])
        view={'buffer':0,'byteOffset':len(buf),'byteLength':a.nbytes,'target':34963 if kind==2 else 34962}
        d['bufferViews'].append(view);buf.extend(a.tobytes());buf.extend(bytes((-len(buf))%4))
        rec={'bufferView':i,'count':int(a.size if kind==2 else len(a)),'componentType':5123 if kind==2 else 5126,'type':'SCALAR' if kind==2 else 'VEC3'}
        if kind==0:rec.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        d['accessors'].append(rec);return i
    for k in [0,1]:
        ix,tri=np.unique(t[nail==k],return_inverse=True)
        assert len(ix)<65535
        rgb=[.235,.085,.042,1] if not k else [.58,.281,.166,1]
        d['materials'].append(dict(name=['skin study','nail study'][k],pbrMetallicRoughness=dict(baseColorFactor=rgb,roughnessFactor=.52,metallicFactor=0)))
        d['meshes'][0]['primitives'].append(dict(attributes=dict(POSITION=add(p[ix],0),NORMAL=add(n[ix],1)),indices=add(tri,2),material=k))
    d['buffers']=[dict(byteLength=len(buf))]
    js=json.dumps(d,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    with path.open('wb') as stream:
        stream.write(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf),len(js),b'JSON'))
        stream.write(js);stream.write(struct.pack('<I4s',len(buf),b'BIN\0'));stream.write(buf)
def proof(path,geo):
    doc,get=read(path);pieces=[]
    for pr in doc['meshes'][0]['primitives']:
        a=pr['attributes'];p=get(a['POSITION']);n=get(a['NORMAL']);t=get(pr['indices'])
        expected=geo[0].astype('f4')[geo[2][geo[4]==pr['material']]]
        assert np.array_equal(p[t],expected)
        pieces.append((p/.00238,n,t,'hand'))
    target=[155,621,-70] if L else [-155,439,111]
    def shot(deg):
        s,c=np.sin(np.radians(deg)),np.cos(np.radians(deg))
        return raster(pieces,[[c,0,s],[0,1,0],[-s,0,c]],(428,532),target,98 if L else 106)
    angles=[0,90,180,30,-90,-48] if L else [180,-90,0,145,90,-32]
    img=np.hstack([shot(i) for i in angles])
    save(D/('Study_'+S+'.png'),np.vstack([img[:,:1284],img[:,1284:]]))
    print(S,hashlib.sha256(path.read_bytes()).hexdigest(),len(geo[0]),len(geo[2]),'section at wrist, no other inputs')
path=D/('Study_'+S+'.glb')
geo=local_geom()
write(path,*geo)
proof(path,geo)
