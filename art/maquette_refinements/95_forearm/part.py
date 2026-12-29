import numpy as np, json,struct,hashlib,math
from pathlib import Path
U=.00221
def digest(f):
 with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def read(path,mesh):
 with path.open('rb') as fp:
    fp.seek(12);k=struct.unpack('<I',fp.read(4))[0];fp.seek(20);doc=json.loads(fp.read(k))
    def arr(i):
        a=doc['accessors'][i];view=doc['bufferViews'][a['bufferView']]
        assert 'byteStride' not in view
        fp.seek(k+28+view.get('byteOffset',0)+a.get('byteOffset',0))
        return np.fromfile(fp,{5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*(3 if a['type']=='VEC3' else 1)).reshape(-1,3)
    prim=doc['meshes'][mesh]['primitives'][0];att=prim['attributes']
    flip=lambda a: a[:,[0,2,1]]*[1,-1,1]
    return flip(arr(att['POSITION']))/U,flip(arr(att['NORMAL'])),arr(prim['indices']).astype('i4')
def cut(p,t,axis,d):
 a=t.ravel();b=np.roll(t,-1,1).ravel();v=p[:,axis]-d
 keep=(v[a]<0)!=(v[b]<0);a=a[keep];b=b[keep]
 return (p[a]+(p[b]-p[a])*(v[a]/(v[a]-v[b]))[:,None]).reshape(-1,2,3)
def heights(seg,y):
 a,b=seg.transpose(1,0,2);sel=(a[:,1]<y)!=(b[:,1]<y);a=a[sel];b=b[sel]
 return sorted((a[:,2]+(b[:,2]-a[:,2])*(y-a[:,1])/(b[:,1]-a[:,1])).tolist())
def ease(x):
 x=np.clip(x,0.,1.)
 return (3-2*x)*x*x
def bell(x,w):return np.exp(-(x/w)**2)
def reshape(p):
 x,y,z=p.T;d=-y
 out=p.astype('f8').copy()
 # Forearm load path. Leave chair-facing contact strip and hand untouched.
 rise=3.6*bell(d-129,13.5)+1.69*bell(d-111,19)-7.15*bell(d-162,24.)
 rise*=ease((d-67)/29)*ease((202-d)/19)
 skin=ease((z-325.6)/29)
 out[:,2]+=rise*skin
 # Fold wrist underside toward heel of hand. Protect support and palm.
 region=ease((-x-175)/11)*ease((z-308)/6)
 w=region*ease((d-161)/7)*ease((z-305)/8)*ease((324-z)/10)
 out[:,1]-=2.95*bell(d-169,7.6)*w
 out[:,2]+=region*np.clip((177-d)*.70,-2.05,4.75)*ease((d-161)/7)*ease((189-d)/11)*ease((z-305)/7)*ease((327-z)/14)
 # Dorsal transition only. Estimate the longitudinal span using two bands
 # outside of the cap intersection. Fit in a moving radial frame to preserve
 # the angular cross-section and both projecting styloid contours.
 az=x+194.9+.135*(z-320)
 fwd=d-185.3+.41*(z-320)
 r=np.hypot(az,fwd)
 theta=np.arctan2(az,fwd)
 patch=(z>310)&(z<337)&(np.abs(theta)<1.59)&(r<24)&(r>7)
 bands=patch&(((z>=312)&(z<=318))|((z>=329)&(z<=334)))
 def basis(mask):
    T=theta[mask];L=(z[mask]-323)/10
    return np.column_stack([T**j*L**i for i in range(3) for j in range(7-i)])
 coeff=np.linalg.lstsq(basis(bands),r[bands],rcond=None)[0]
 slope=ease((z-313)/8)*ease((334-z)/7)*ease((1.56-abs(theta))/.58)
 step=(basis(patch)@coeff-r[patch])*slope[patch]
 out[patch,0]+=step*np.sin(theta[patch])
 out[patch,1]-=step*np.cos(theta[patch])
 out[(z<=325.6)&(d<=161)]=p[(z<=325.6)&(d<=161)]
 return out
