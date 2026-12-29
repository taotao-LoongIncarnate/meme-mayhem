"""Anatomical forearm terminus in wrist coordinates. No visible added layer."""
def interpolate(u,keys):
    for (x,a),(y,b) in zip(keys,keys[1:]):
        if u<=y:return a+(b-a)*min(1,max(0,(u-x)/(y-x)))
    return keys[-1][1]
def fit(x,y,z,wrist):
    # Keep the original dorsal tendon and reduce the volar bulk under the strap.
    radial=interpolate(z,[(-85,1),(-60,.981),(-34,.93),(-10,.882),(8,.85),(22,.76)])
    depth=interpolate(z,[(-85,1),(-60,.983),(-34,.93),(-10,.87),(8,.79),(22,.72)])
    t=interpolate(z,[(-175,0),(-145,.21),(-115,.42),(-90,.60),(-63,.76),(-34,.85),(-10,.92),(8,.955),(22,1)])
    normal=(.867*x-.497*y)/max(1,(x*x+y*y)**.5)
    inside=interpolate(normal,[(-1,0),(-.5,.17),(.5,1),(1,1)])
    floor=interpolate(z,[(-212,0),(-36,.415),(-10,.84),(22,.99)])
    volar=interpolate(z,[(-212,0),(-36,.83),(-10,.93),(22,.999)])
    mix=wrist+(1-wrist)*(floor+(volar-floor)*inside)
    return (x*radial,y*depth,z-6*t),mix
