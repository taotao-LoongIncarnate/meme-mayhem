"""Numerical coverage of the vertex masks, not a raster or shader execution."""
from glb import np, Path, sys, read_glb

def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)

for src in sys.argv[1:]:
    path=Path(src)
    j,get=read_glb(path)
    for surface in j["meshes"][0]["primitives"]:
        name=j["materials"][surface["material"]]["name"]
        if name not in ("01 Twill","echo.Canvas"): continue
        c=get(surface["attributes"]["COLOR_0"])[:,:3]
        # Model Godot's observed 8-bit linear vertex attribute packing.
        c=np.floor(c*255)/255
        rgb=np.where(c<.0031308,12.92*c,1.055*c**(1/2.4)-.055)
        r,g,b=rgb.T
        peak=rgb.max(axis=1)
        if name=="01 Twill":
            mask=smooth(.18,.40,r-b)*smooth(.04,.22,g-b)
            alt=(.12,.83,1.)
            warm=(1.09,1.13,1.02)
        else:
            mask=smooth(.09,.23,b-g)*smooth(.025,.13,b-r)
            alt=(1.13,.71,.13)
            warm=(1.07,1.15,1.05)
        change=mask>.5
        first=rgb+(rgb*warm-rgb)*mask[:,None]
        second=rgb+(peak[:,None]*alt-rgb)*mask[:,None]
        neutral=(peak-rgb.min(axis=1)<.085)
        delta=abs(second-first).max(axis=1)
        print(src,name,"selected/total",change.sum(),len(change),"neutral",neutral.sum(),
              "neutral_delta_over_1pct",(delta[neutral]>.01).sum(),
              "median p1/p2",np.median(first[change],axis=0).round(3),np.median(second[change],axis=0).round(3))
        assert change.mean()>.15 and not (delta[neutral]>.01).any()
        assert np.median(delta[change])>.18
