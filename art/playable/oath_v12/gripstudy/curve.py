"""Compress the void underneath the flexed proximal phalanx; preserve contact on both pads."""
import numpy as np
from form import smooth,bulge,revise as base
def revise(X,arch=10.,roll=.64,angle=.56,**kw):
    Q=base(X,reach=15.,lean=9.,fan=.82,contact=(-1.12,-.57),**kw)
    x,y,z=Q.T.copy()
    # Bring the proximal joints down over the palmar pads, keeping dorsal thickness.
    distal=smooth((z-93)/53.)*smooth((x+66)/46.)
    knuckle=smooth((y+68.)/109.)
    Q[:,2]-=arch*distal*(1-.63*knuckle)
    Q[:,2]+=2.2*bulge((z-105)/18.)*bulge((y+4)/30.)*smooth((x-12)/66.)
    # Roll index and little finger over the two outer metacarpals. Fill the web opening.
    Q[:,1]-=smooth((x+34)/58.)*roll*bulge((y+2)/28.)*bulge((z-102)/37.)*(3.8+7*bulge((x-72)/35.))
    Q[:,1]+=smooth((x+50)/40.)*roll*bulge((y+70)/38.)*smooth((z-88)/38.)*(5+4*bulge((x-70)/40.))
    # Thumb IP bent obliquely across the index. Head of middle phalanx stays clear.
    across=smooth((-y-59.)/45.)
    Q[:,2]+=angle*across*(14.5*bulge((x-4)/38.)-8*bulge((x-96)/35.))*smooth((z-65.)/48.)
    Q[:,1]+=angle*across*(6*bulge((x-10)/38.)-3*bulge((x-92)/24.))*smooth((z-65.)/48.)
    # CMC is a broader saddle. Keep the dorsal bank voluminous.
    j=np.arange(384)//16
    Q[1984:,2]+=4.5*bulge((j-11)/6)*smooth((-y[1984:]-100.)/20.)-3*bulge((j-5)/4)*smooth((-y[1984:]-100.)/20.)
    Q[1984:,1]-=6*bulge((j-9)/4.5)*smooth((-y[1984:]-96.)/28.)
    # Raise the dorsal tendon ridge on a broad foundation, respecting glove outlets.
    Q[:,1]+=7*bulge((x-73)/30.)*bulge((z-121)/38.)*smooth((y-17.)/35.)
    Q[1568:1984,1]-=1.25*smooth((np.arange(416)//16-18)/6.)
    # Keep the nail set into the bent joint, let the IP arc bear most outward pressure.
    Q[1984:,2]-=3*smooth((j-12)/8)*smooth((-y[1984:]-97)/22.)
    Q[1984:,1]+=1.8*smooth((j-12)/8)*smooth((-y[1984:]-96)/22.)
    # Raise the covered thenar bank under the web and ease thumb stall into the soft joint.
    Q[1984:,0]+=4.6*bulge((j-1.9)/2.1)*smooth((x[1984:]-96)/27)
    Q[1984:,2]+=5.8*bulge((j-4.7)/2.8)*smooth((-y[1984:]-90)/26)
    # Raise a palm pad underneath the inward turn of digits II-IV. Forearm and strap unchanged.
    Q[:,2]+=4.6*smooth((z-62)/44)*bulge((z-103)/46)*bulge((y+36)/24)*smooth((x+54)/56)
    Q[:,1]-=3.5*bulge((y+5)/20)*bulge((z-101)/38)*smooth((x-22)/44)
    # Never touch the wrist mounting or forearm overlap.
    Q=X+(Q-X)*smooth((X[:,2:3]-16.)/32.)
    return Q
