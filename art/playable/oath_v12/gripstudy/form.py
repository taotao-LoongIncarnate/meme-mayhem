"""Non-rigid, local wrist-space grip compensation in mm. Same vertices and influences."""
import numpy as np
def smooth(x):
    x=np.clip(x,0.,1.)
    return x*x*(3-2*x)
def bulge(x):return np.exp(-x*x)
def revise(X,reach=20.,lean=8.5,compress=6.,draw=.87,contact=(-.36,-.54),fan=.88):
    Q=X.copy()
    # Deform whole distal hand in one gradient field, so adjacent sidewalls can slide together.
    x,y,z=X.T
    f=smooth((z-99)/38.)
    medial=smooth((8-y)/56)
    Q[:,1]+=compress*medial*f*smooth((y+102)/20.)
    Q[:,1]-=smooth((y-8.)/48.)*f*(1.5+6.*smooth((-x+20)/90.))
    # Raise the proximal metacarpal arch. Don't lengthen the index beyond its partner.
    knuckle=smooth((y+75.)/78.)*smooth((z-46.)/96.)
    outer=smooth((-x+14.)/85.)
    Q[:,2]+=fan*knuckle*(6*bulge((x-40.)/57.)-14*outer)
    Q[:,0]+=draw*smooth((-x-19)/65)*smooth((z-24.)/85.)*(4+5*medial)
    # Dorsal crests of leather over metacarpals, with a roll into the ulnar side.
    Q[:,1]+=smooth((y-19)/30)*bulge((z-119)/57)*fan*(4+4*bulge((x-56)/55))
    # Differential flexion across each proximal phalanx.
    for d in range(4):
        a=slice(320+416*d,736+416*d)
        j=np.arange(416)//16;i=np.arange(416)%16
        back=np.maximum(0,np.sin(i*np.pi/8))**1.7
        bend=bulge((j-11.5)/4.1)
        # Move the cut edge around each phalanx, reducing the flat exposed segments.
        Q[a,2]+=fan*bend*([4,3,-2,-4][d]+back*2.4)
        Q[a,1]+=fan*bend*([-.8,0,1,.6][d]-back*2.)
        aim=bulge((j-6)/4.8)
        Q[a,1]-=aim*([8.,5.,8.,5.][d]+.85*np.cos(i*np.pi/8)+2.4*back)
        Q[a,2]+=aim*back*[3.,2.5,1.8,1.1][d]
        # Glove mouth rolls over knuckles in shallow stagger.
        Q[a,1]-=fan*bulge((j-5)/6.6)*[5,7,4,1][d]*smooth(j/3.)*(.75+back*.25)
    # Broaden the base of the thumb into thenar mass. Oppose it through the IP joint.
    a=slice(1984,2368)
    j=np.arange(384)//16;i=np.arange(384)%16
    lift=smooth((j+.3)/10.5)
    Q[a,2]+=reach*lift-3*smooth((j-15)/8)
    Q[a,0]-=lean*smooth((j+1)/7.5)*(1-.44*smooth((j-12)/9.))
    Q[a,0]+=bulge((j-1.8)/2.2)*4
    Q[a,1]+=lift*(contact[0]*bulge((x[a]-78)/28.)+contact[1]*bulge((x[a]-24)/26.))
    Q[a,1]-=2.25*bulge((j-4.8)/1.8)*bulge((x[a]-90.)/24.)
    # Close the lateral arch without shifting the ulnar heel or the tips.
    turn=(.039+.159*smooth((-x+15.)/83.))*smooth((z-82.)/68.)
    h=Q[:,2]-87.;p=Q[:,1]+8.
    Q[:,1]+=p*(np.cos(turn)-1)-h*np.sin(turn)
    Q[:,2]+=p*np.sin(turn)+h*(np.cos(turn)-1)
    return Q
