"""One side only, stream existing GLB. In-memory differential over the same indexed surface."""
"""One hand, one GLB at a time. Small CPU material check. No Blender, attachments or jobs."""
import numpy as np,json,struct,mmap,sys,math
from pathlib import Path
from PIL import Image
B=Path(__file__).resolve().parent;D=B/'wrist'

import hashlib
from PIL import ImageDraw
from fingers import Form,subdiv,s,bell,unit
side=sys.argv[1];assert side in ('L','R')
L=side=='L';dst=D/'studies'
with (D/'Bolt.glb').open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
assert sha==json.loads((D/'wrist.json').read_text())['glb'] and sha.startswith('2d342dd7')
from fingers import Form,subdiv,s,bell,unit
def detail(g):
    # Shape the separate cage rows before subdivision. No weld or displacement texture.
    L=g.left
    v=(np.array(g.v)-g.C)@np.linalg.inv(g.M).T
    palm=np.unique(np.array([q for q,k in zip(g.f,g.tag) if k==0]))
    x,y,z=v[palm].T
    inner=s((-y-.15)/4.8);outer=s((y-1)/5)
    y+=inner*(2.19*bell(x-2,7.2)*bell(z-1,10)
         -1.64*bell(x+10+.4*z,6.8)*bell(z+6,9.4)
         -1.3*bell(x-12+.24*z,5.9)*bell(z+5,13)
         +.92*bell(z-6+.28*x,1.78)*bell(x,15.4)
         -.64*bell(z-11+.22*x,3.1)*bell(x,17)
         +.80*bell(x+3+.33*z,1.7)*bell(z+5,8))
    for i,bone in enumerate(g.kn):
        y+=outer*(1.22*bell(x-bone,3.3)*bell(z-14-g.rise[i],3.05)
                   +.49*bell(x-bone*(.79+.013*z),1.44)*bell(z-5,9.5))
    v[palm,1]=y
    for finger in range(1,6):
        faces=[q for q,k in zip(g.f,g.tag) if k==finger]
        rings=np.array([q[3] for q in faces if len(q)==4]).reshape(-1,20)
        tip=faces[-1][-1];i=finger-1
        guide=np.array(g.guides[finger])
        thumb=i==4
        T=np.array([2,4,6,9,12,14,15.5,17,18.5,20,22,24.5,26,27.5,29,30.5,32,33,33.6,34.3,36,38.5,39.8,40.5,41.1,41.75,42.4,42.85]) if not thumb else np.linspace(0,42.85,len(rings))
        for j,(indices,k,center) in enumerate(zip(rings,T,guide)):
            pts=v[indices].copy()
            if thumb and j<5:
                # The carpometacarpal root descends along the thenar pad.
                pts[:,1]-=.98*bell(j-1.6,2)*bell(pts[:,0]+18,8)*s(-pts[:,1]/6)
                v[indices]=pts
                continue
            a=unit(pts[7]+pts[8]-pts[17]-pts[18])
            b=unit(pts[12]+pts[13]-pts[2]-pts[3])
            b=unit(b-np.dot(a,b)*a)
            X=(pts-center)@a;Y=(pts-center)@b
            if not thumb:
                P=bell(k-16.4,2.7);D=bell(k-29.4,2.25)
                # Broader PIP and DIP, flatter shaft facets, narrowing terminal phalanx.
                sx=1-.078*bell(k-10.6,3)+.027*P-.069*bell(k-24.6,3.6)+.042*D-.123*s((k-30)/9)
                off=.56*P+.52*D-.38*bell(k-23.5,3.8)-.39*bell(k-11,2.8)
                depth=1-.13*bell(k-13,3.7)+.056*P-.113*bell(k-25.8,3)+.067*D-.119*s((k-29)/10)
                pad=.53*bell(k-8.5,3.3)+.52*bell(k-22.7,2.95)+.59*bell(k-37,3.25)
                pad-=.36*bell(k-18,1.34)+.31*bell(k-31.5,1.22)
                shift=np.zeros(3)
                if L:
                    # Asymmetric curl. Distal little finger comes inward with the palm arch.
                    shift[0]=[-.06,-.22,-.63,-1.43][i]*s((k-15)/27)
                    shift[1]=[-1.25,-.21,.15,.52][i]*s((k-21)/22)
                    shift[2]=[1.46,.34,-.37,-1.1][i]*s((k-20)/22)
                    shift[2]+=.48*bell(k-16.2,3.1)
                    shift[1]-=.59*bell(k-29.4,3.24)
                else:
                    shift[0]=[-.62,0.,.08,-.55][i]*s((k-20)/22)
                    shift[1]=[.12,.26,-.02,-.33][i]*s((k-16)/20)
                shift*=s(k/5.)
            else:
                P=bell(j-8.6,1.25)
                sx=1+.08*bell(j-5,1.8)+.04*P-.084*s((j-9)/5)
                off=.46*P-.18*bell(j-11,1.4);pad=.36*bell(j-14,2.5)
                depth=1+.10*bell(j-5,1.8)+.08*P-.091*s((j-10)/5)
                shift=np.array([.55,-.55,-1.04])*s((j-10)/8) if L else np.zeros(3)
            dy=Y*(depth-1)+off*s((Y+.45)/2.5)-pad*s(-Y/2.75)
            # Delicate raised plate; shoulders run around the nail rather than across it.
            amount=bell(k-37.6,3.8) if not thumb else bell(j-13.7,2.45)
            dy+=amount*s(Y/2.5)*(.135*bell(X,1.7)-.18*bell(abs(X)-2.7,.73))
            weight=.76 if L or thumb else .48
            v[indices]=pts+weight*(np.outer(X*(sx-1),a)+np.outer(dy,b))+shift
        v[tip]+=shift
    g.v=list(g.C+v@g.M.T)
    return g

def arm():
    with np.load(B/'study'/('arm_'+side+'.npz'),allow_pickle=False) as data:
        it,ma,lab=data['t'],data['a'],data['l']
        p=np.full(data['p'].shape,np.nan);normal=p.copy()
    t=np.empty_like(it);mats=[]
    filename=D/'Bolt.glb'
    with filename.open('rb') as file:
        stream=mmap.mmap(file.fileno(),0,access=mmap.ACCESS_READ)
        size=struct.unpack_from('<I',stream,12)[0];doc=json.loads(stream[20:20+size])
        def arr(i):
            ac=doc['accessors'][i];view=doc['bufferViews'][ac['bufferView']]
            return np.ndarray((ac['count'],3) if ac['type']=='VEC3' else (ac['count']//3,3),{5123:'<u2',5125:'<u4',5126:'<f4'}[ac['componentType']],stream,28+size+view.get('byteOffset',0)+ac.get('byteOffset',0))

        assert not doc.get('animations') and not doc.get('skins')
        node=next(o for o in doc['nodes'] if o['name'][:2]==('17' if L else '15'))
        for j,pr in enumerate(doc['meshes'][node['mesh']]['primitives']):
            ids=np.unique(it[ma==j])
            p[ids]=arr(pr['attributes']['POSITION'])
            normal[ids]=arr(pr['attributes']['NORMAL'])
            t[ma==j]=ids[arr(pr['indices'])]
            mats.append(doc['materials'][pr['material']])
        assert np.isfinite(p).all()
    return p[:,[0,2,1]]*[1,-1,1]/.00238,normal[:,[0,2,1]]*[1,-1,1],t,ma,lab,mats
p,n,t,ma,lab,mats=arm()
g=Form(L);g.palm();detail(g);base=subdiv(g)[0]
delta0=np.linalg.norm(p[-len(base):]-base,axis=1)
assert np.max(delta0[np.abs(base[:,2]-(581 if L else 487))>11])<.001
