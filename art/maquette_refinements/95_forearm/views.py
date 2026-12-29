from part import *
from PIL import Image,ImageDraw,ImageFont
import sys
D=Path(__file__).resolve().parent
old=D.parents[1]/'maquettes/geyou/GeYou.glb'
assert digest(old)=='9b3d46accc721b6d2b3399315ccd3db84f2f0237b6b7ee1e947761e1fb97f855'
p,n,t=read(old,37)
def normals(q,t):
 a,b,c=q[t].transpose(1,0,2);cross=np.cross(b-a,c-a)
 v=np.zeros_like(q)
 for col in t.T:np.add.at(v,col,cross)
 return v/np.maximum(np.linalg.norm(v,axis=1)[:,None],1e-8)
def project(az,high,center,span):
 a,b=np.radians(az),np.arctan(high/8)
 if high==999:b=np.pi/2
 right=np.array([np.cos(a),np.sin(a),0])
 norm=np.array([np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b)])
 return center,np.stack([right,np.cross(norm,right),norm],axis=1),span
cams=[project(-20,1.15,[-202,-110,311],246),project(-90,.18,[-202,-110,319],264),project(-20,999,[-202,-110,319],263),project(0,0,[-202,-110,311],240)]
W,H=476,375
def pic(P,T,cam):
 center,R,span=cam
 depth=np.full(W*H,-np.inf,'f4');out=np.zeros((W*H,3),'f4');out[:]=[.019,.032,.044]
 for mid,(pos,nrm,f) in zip((33,34,37,38),[read(old,33),read(old,34),(P,normals(P,T),T),read(old,38)]):
    rgb=np.array({33:[.31,.33,.33],34:[.17,.23,.25],37:[.82,.405,.215],38:[.91,.55,.37]}[mid])
    xy=(pos-center)@R
    sel=(abs(xy[:,0])<span*.55)&(abs(xy[:,1])<span*.46)
    faces=f[sel[f].any(1)]
    xy=xy*[W/span,-W/span,1]+[W*.5-.5,H*.5-.5,0]
    for k in range(0,len(faces),512):
        tri=faces[k:k+512];q=xy[tri]
        l,b=np.ceil(q[:,:,:2].min(1)).clip(0,None).astype(int).T
        r,u=np.minimum([W-1,H-1],np.floor(q[:,:,:2].max(1))).astype(int).T
        dx=(r-l+1).clip(0,None);s=dx*(u-b+1).clip(0,None)
        j=np.repeat(np.arange(len(tri)),s);i=np.arange(len(j))-np.repeat(np.cumsum(s)-s,s)
        x=l[j]+i%dx[j];y=b[j]+i//dx[j]
        a=q[:,1]-q[:,0];c=q[:,2]-q[:,0]
        det=(a[:,0]*c[:,1]-a[:,1]*c[:,0])[j]
        good=abs(det)>1.e-9;det[~good]=1
        X=x-q[j,0,0];Y=y-q[j,0,1]
        U=(X*c[j,1]-Y*c[j,0])/det;V=(Y*a[j,0]-X*a[j,1])/det
        good&=(U>=0)&(V>=0)&(U+V<=1)
        if not good.any():continue
        pix=(x+y*W)[good];j=j[good]
        wt=np.stack([1-U-V,U,V],1)[good]
        z=(q[j,:,2]*wt).sum(1).astype('f4')
        np.maximum.at(depth,pix,z);keep=depth[pix]==z
        v=(nrm[tri[j[keep]]]*wt[keep,:,None]).sum(1)@R
        v/=np.maximum(np.linalg.norm(v,axis=1)[:,None],1e-8)
        diff=.28+.68*np.maximum(0,v@[-.55,.71,.46])+.19*np.maximum(0,v@[.88,.24,.31])
        spec=.12*np.maximum(0,v@[-.32,.43,.842])**24
        out[pix[keep]]=diff[:,None]*rgb+spec[:,None]
 return ((out.reshape(H,W,3).clip(0,1)**.455)*255).astype('u1')
if __name__=='__main__':
 mode=sys.argv[1]
 d=reshape(p)
 assert mode=='fit'
 q,f=d,t
 out=Image.new('RGB',(4*W,2*H))
 for r,(v,tri) in enumerate(((p,t),(q,f))):
    for i,cam in enumerate(cams):out.paste(Image.fromarray(pic(v,tri,cam)),(W*i,H*r))
 out.save(D/(mode+'.png'))
