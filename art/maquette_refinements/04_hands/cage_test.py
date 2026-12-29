"""Tiny internal cage test, no Blender and no external mesh. Not a model readback."""
from fingers import *
from visual import raster,packed,B
from PIL import Image
def preview(L):
 m=Form(L);m.palm();v,f,tag,ma,c=subdiv(m)
 if not L:f=f[:,::-1]
 t=np.r_[f[:,[0,1,2]],f[:,[0,2,3]]]
 a,b,c=v[t].transpose(1,0,2);n=np.cross(b-a,c-a)
 normal=np.zeros_like(v)
 for j in range(3):np.add.at(normal,t[:,j],n)
 normal/=np.linalg.norm(normal,axis=1)[:,None]
 def one(a):
    s,c=np.sin(np.radians(a)),np.cos(np.radians(a))
    return raster([(packed(v),packed(normal),t,0)],np.array([[c,0,s],[0,1,0],[-s,0,c]]),(172,216),[155,620,-70] if L else [-155,439,111],93 if L else 105)
 return np.hstack([one(d) for d in ([0,30,90,180,-68] if L else [180,148,0,-90,43])])

if __name__=='__main__':
    Image.fromarray(np.vstack([preview(1),preview(0)])).save(B/'cage_test.png')