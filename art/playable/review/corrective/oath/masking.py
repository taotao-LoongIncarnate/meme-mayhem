from bridge import *
def adjusted(style):
    d=shapes().copy()
    if style=='raw':return d
    x,y,z=X.T
    low,high=d
    rear=smooth((40-z)/80.)
    outside=smooth((-x-225.)/61.)
    center_seam=outside*np.exp(-((z-21.)/48.)**2)
    outer_fold=outside*rear
    # Ease the cuff transition, the medial compression zone remains fully supported in the deep key.
    low*=((.54+.32*outer_fold-.32*center_seam)*smooth((y-283)/50.)*smooth((699-y)/82.))[:,None]
    high*=(1.-.29*center_seam)[:,None]
    if style=='wide':return d
    # Separate anterior lift and medial correction. Keep a broad fold instead of an overgrown front.
    front=smooth((z-5)/79.)*smooth((y-296.)/77.)*smooth((656-y)/93.)
    high*=(1.-.36*front)[:,None]
    # Avoid compression at a stitched pocket-to-seam junction.
    high*=(1.-.28*outside*smooth((y-530)/100.))[:,None]
    if style=='tight':return d
    lo_scale=.2+.8*smooth((y-275.)/61.)
    high*=(1.-outside*(1.-lo_scale))[:,None]
    return d
if __name__=='__main__':
    for k in (894,591):
        s=get(k)
        rows=[('D',*deform(s.m),None)]
        for mode in ['raw','wide','tight','taper']:
            d=adjusted(mode)
            p,n=posed(s,d)
            print(k,mode,detail(s,p,n),max(seam(s,p)['game']['angles'][2:]),flush=True)
            rows.append((mode,p,n,None))
        compare('training-'+str(k),s,rows,vs=('game','side','rear'),size=204,mode='color')

