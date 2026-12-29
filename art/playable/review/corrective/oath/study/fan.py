from pressure import *
def fan(load=1.,release=.74,contour=.66,thigh=1.,hem=.58,fold=1.,medial=0.):
    ref,j,w=pressure(load,release,contour,0.,hem,0.)
    x,y,z=X.T
    mask=np.zeros(len(X));mask[vert(cloth)]=1.
    G=lambda a:np.exp(-a*a)
    crest=mask*smooth((-x-228)/54.)*smooth((y-310)/63.)*smooth((663-y)/61.)*smooth((44-z)/86.)
    t=y-437.-.46*z+.08*(x+282)
    u=y-512.+.42*z-.03*(x+274)
    v=y-570.+.30*z
    g=9*G((t+19.)/28.)-6.5*G((t-14.)/20.)+5*G((t-38)/23.)
    b=7.5*G((u-11.)/26.)-5*G((u+15)/20.)-4*G((v-3)/27.)
    d=(g+b)*crest*fold
    ref[:,0]-=d
    ref[:,2]+=d*np.clip((z-4)/115.,-1.,.7)
    # Ease the lateral edge of the hamstring, avoiding the compression ridge along the midline.
    c=mask*smooth((-x-229)/44.)*smooth((-z-6.)/69.)*G((y-607+.15*(x+267))/55.)*smooth((y-507.)/54.)*smooth((691.-y)/40.)*thigh
    ref[:,2]-=17*c
    ref[:,1]-=6*c
    # Reduce projection of the inner crease by a small amount near the midline, if enabled.
    shift=mask*smooth((x+94.)/38.)*smooth((-z-4.)/45.)*G((y-659.)/58.)*smooth((y-579.)/45.)*smooth((769-y)/60.)*medial
    ref[:,2]-=7.*shift
    ref[:,1]-=2.*shift
    return ref,j,w
if __name__=='__main__':
    from crest import test_crest
    test_crest([('D',None),('A',()),('B',(1.,.77,.66,1.6,.78,1.25,.96))],'fan1',size=300,f=fan,mode='color')

