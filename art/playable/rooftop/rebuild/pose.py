"""Direct A-pose -> posed matrices in Blender metres. No mesh edits."""
import numpy as np, math, json, struct
from pathlib import Path
v=lambda *a:np.array(a,dtype=float)
def unit(x):
    assert np.linalg.norm(x)>1e-6
    return x/np.linalg.norm(x)
def axis(y,z):
    y=unit(y); x=unit(np.cross(y,z))
    return np.column_stack([x,y,np.cross(x,y)])
def turn(yaw=0,lean=0,pitch=0):
    # degrees: +Z yaw, world +Y right lean, world +X forward
    a,b,c=np.deg2rad([yaw,lean,pitch])
    ca,cb,cc=np.cos([a,b,c]);sa,sb,sc=np.sin([a,b,c])
    return np.array([[1,0,0],[0,cc,-sc],[0,sc,cc]])@np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])@np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]])
def solve(folder,role):
    bones=json.loads((folder/(role+'.json')).read_text(encoding='utf-8'))['bones']
    R={k:np.array(b['rest']) for k,b in bones.items()}
    P={}
    def head(k):return P[k][:3,3]
    def rot(k):return P[k][:3,:3]
    def fk(k,world=None,at=None,offset=None):
        par=bones[k]['parent']
        if par and par not in P:fk(par)
        P[k]=P[par]@np.linalg.inv(R[par])@R[k] if par else R[k].copy()
        if at is not None:P[k][:3,3]=at
        if world is not None:P[k][:3,:3]=world
        if offset is not None:P[k][:3,:3]=offset@R[k][:3,:3]
        return head(k)
    def length(k,next_b):
        return np.linalg.norm(R[k][:3,3]-R[next_b][:3,3])
    def link(a,b,c,target,pole,ref1,ref2):
        start=fk(a); diff=target-start; d=np.linalg.norm(diff);u=unit(diff)
        l,m=length(a,b),length(b,c)
        assert abs(l-m)<d<l+m,(a,d,l+m,start,target)
        t=(l*l-m*m+d*d)/(2*d)
        joint=start+t*u+math.sqrt(l*l-t*t)*unit(pole-u*(u@pole))
        fk(a,axis(joint-start,ref1));fk(b,axis(target-joint,ref2))
        assert np.linalg.norm(fk(c)-target)<1e-5
    oath=role=='oath'
    center=v(-1.278,0,.668) if oath else v(1.493,0,.568)
    fk('root',at=v(center[0],0,0))
    fk('pelvis',at=center,offset=turn(8 if oath else -10,4 if oath else -3,3))
    for k,ang in zip(('spine','chest','neck','head'),[(16,39,10),(11,25,12),(31,35,10),(51,14,4)] if oath else [(-12,26,8),(-15,24,10),(-28,22,9),(-39,-10,9)]):
        fk(k,offset=turn(*ang))
    for s,tag in ((-1,'.R'),(1,'.L')):
        for bone,shift in [('brow',-.004),('lid',-.001)]:
            k=bone+tag
            fk(k)[...] += rot('head')[:,1]*shift
        eye='eye'+tag;fk(eye)
        P[eye][:3,:3]=rot(eye)@turn(14 if oath else -16,0,3 if oath else 4)
        x,y,yaw=({-1:(-2.035,-.095,-22),1:(-.625,.045,69)} if oath else {-1:(.753,-.115,-23),1:(2.035,.093,56)})[s]
        foot='foot'+tag
        ankle=v(x,y,R[foot][2,3])
        front=turn(yaw)@v(0,-1,0)
        link('thigh'+tag,'shin'+tag,foot,ankle,v(s*(3.05 if s>0 else .72),-1,.88 if s>0 else .22),turn(yaw*.45)@v(0,-1,0),front)
        fk(foot,offset=turn(yaw))
    fk('jaw');P['jaw'][:3,:3]=rot('jaw')@turn(0,0,-3)
    if oath:
        fk('clavicle.L',offset=turn(12,-11,6))
        shoulder=fk('upper_arm.L')
        # Align axis through distal socket. The upper arm rises into a long punch.
        target=v(.697,-.267,1.245)
        elbow=shoulder+length('upper_arm.L','forearm.L')*unit(target-shoulder+v(0,.075,.12))
        u=unit(target-elbow)
        fk('upper_arm.L',axis(elbow-shoulder,v(0,-1,0)))
        for bone in ['forearm.L','hand.L']:fk(bone,axis(u,v(0,-1,.15)))
        dist=np.linalg.norm(target-head('hand.L'))-length('hand.L','glove.L')-length('glove.L','fist_socket.L')
        fk('glove.L')[...] += dist*u
        print('Extra travel',round(dist,4))
        link('upper_arm.R','forearm.R','hand.R',v(-1.78,-.565,1.055),v(-1,.22,-.4),v(0,-1,0),v(-1,-.3,.05))
        fk('hand.R',axis(v(.72,-.64,-.08),v(-1,-.4,.15)))
    else:
        link('upper_arm.R','forearm.R','hand.R',v(.87,-.226,1.117),v(.1,-.6,-.28),v(0,-1,0),v(-.22,-.76,-.25))
        fk('hand.R',axis(v(.155,.01,1),v(-.75,-.66,0)))
        link('upper_arm.L','forearm.L','hand.L',v(1.955,-.531,.905),v(.91,.2,-1),v(.52,-1,0),v(1,-.2,.36))
        fk('hand.L',axis(v(-.055,.32,1),v(-.26,-1,.3)))
    # Spread roll along the chain while preserving elbow, wrist and hand targets.
    for side,rolls in ({'.R':(26,-42)} if oath else {'.L':(62,-130),'.R':(-14,-16)}).items():
        for bone,angle in zip(('upper_arm','forearm'),rolls):
            name=bone+side
            P[name][:3,:3]=rot(name)@turn(0,angle,0)
    for k in R:
        if k not in P:fk(k)
    for k in ['foot.R','shin.R','pelvis','shin.L','foot.L','upper_arm.L','forearm.L','hand.L','upper_arm.R','forearm.R','hand.R','head','eye.L','fist_socket.L','prop_socket.L']:print(k,head(k).round(3))
    return R,P

def measure(folder,role,R,P):
    # Compare independent glTF LBS against Blender after importing this exact GLB.
    data=(folder/(role+'.glb')).read_bytes()
    n=struct.unpack_from('<I',data,12)[0]
    g=json.loads(data[20:20+n])
    def acc(idx):
        a=g['accessors'][idx]; bv=g['bufferViews'][a['bufferView']]
        dt=np.dtype({5121:'u1',5123:'<u2',5126:'<f4'}[a['componentType']])
        cols={'VEC3':3,'VEC4':4}[a['type']]
        val=np.ndarray((a['count'],cols),dtype=dt,buffer=data,offset=n+28+bv.get('byteOffset',0)+a.get('byteOffset',0),strides=(bv.get('byteStride',cols*dt.itemsize),dt.itemsize))
        return val/np.iinfo(dt).max if a.get('normalized') else val
    names=[g['nodes'][i]['name'] for i in g['skins'][0]['joints']]
    assert set(names)==set(R)
    D=np.stack([(P[k]@np.linalg.inv(R[k]))[:3] for k in names])
    coords=[];groups=[]
    for m in g['meshes'][0]['primitives']:
        a=m['attributes']; j=acc(a['JOINTS_0']);w=acc(a['WEIGHTS_0'])
        xyz=acc(a['POSITION'])[:,[0,2,1]].copy()
        xyz[:,1]*=-1
        x=np.column_stack([xyz,np.ones(len(xyz))])
        w=w/w.sum(axis=1,keepdims=True)
        out=sum(np.einsum('nij,nj->ni',D[j[:,i]],x)*w[:,i,None] for i in range(4))
        coords.append(out)
        groups.append(j[np.arange(len(j)),w.argmax(axis=1)])
    coords=np.vstack(coords);groups=np.concatenate(groups)
    stats={}
    for k in ['body','foot.L','foot.R','glove.L','hand.R','prop_socket.L','fingers.R']:
        points=coords if k=='body' else coords[groups==names.index(k)]
        if not len(points):continue
        stats[k]=[points.min(0).tolist(),points.max(0).tolist()]
        print(k,np.round(stats[k],3).tolist())
        if k=='glove.L' and role=='oath':
            normal=unit(v(1,-.52,-.247))
            stats['front']=points[np.argmax(points@normal)].tolist()
            print('front',stats['front'])
        if role=='echo' and k in ['hand.R','fingers.R']:
            normal=unit(v(1,-.52,-.247))
            stats['near'+k]=points[np.argmin(points@normal)].tolist()
    return stats
if __name__=='__main__':
    import sys
    folder=Path(sys.argv[1])
    for role in ('oath','echo'):
        R,P=solve(folder,role)
        measure(folder,role,R,P)
