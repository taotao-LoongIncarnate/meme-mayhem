"""Numerical spot checks only. No rasterization, GPU, textures or image output."""
from glb import Path, sys, np, read_glb
import re

def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3.-2.*t)

def material(root):
    shader=(root/"visual/fighter_surface.gdshader").read_text(encoding="utf-8")
    source=(root/"visual/fighter_material.gd").read_text(encoding="utf-8")
    assert shader.count("texture(")==1 and shader.count("sampler2D")==1
    assert shader.count("fwidth(")==1 and "EMISSION" not in shader
    assert "next_pass" not in source and "ALPHA" not in shader
    return {k:tuple(map(float,v.split(","))) for k,v in re.findall(r'"(\w+)": Vector4\((.*?)\)', source)}

def swatches(glb):
    j,get=read_glb(glb)
    for p in j["meshes"][0]["primitives"]:
        name=j['materials'][p['material']]['name']
        if name not in ["echo.Satin","echo.Enamel"]: continue
        v=get(p['attributes']['POSITION'])
        c=np.floor(255*get(p['attributes']['COLOR_0'])[:,:3])/255
        if name=="echo.Enamel":
            selected=((c-[1,.871,.433])**2).sum(axis=1)<.0009
            assert selected.sum()==70
            assert v[selected,1].min()>1.70 and v[selected,2].min()>.18
        else:
            r,g,b=np.where(c<.0031308,12.92*c,1.055*c**(1/2.4)-.055).T
            selected=smooth(.045,.22,g-r)*smooth(.61,.76,g)*(1-smooth(.79,.85,g))>.01
            assert selected.sum()>0 and v[selected,1].min()>1.50
        print(name,"selected",int(selected.sum()),"bounds",v[selected].min(axis=0).round(3),v[selected].max(axis=0).round(3))

def response(n,base,profile,second,gradient=.06):
    # Front-facing hemisphere, VIEW=(0,0,1). Gradient models a slowly changing normal.
    k,amplitude,exponent,rim=profile
    nv=n[:,2:3]
    n=n*(smooth(-.11,.11,nv)*2-1)
    key=np.array([.34,.68,.65]) if second else np.array([.30,.61,.73])
    h=key+[0,0,1]
    gloss=np.clip(n@(h/np.linalg.norm(h))[:,None],0,1)**exponent
    edge=1-nv
    if second:
        stable=1/(1+1.45*gradient)
        sun=smooth(.14,.86,n@np.array([[-.76],[.64],[-.19]]))
        lit=smooth(-.36,.93,n@key[:,None])
        tone=(1-lit)*[.54,.518,.63]+lit*[1.08,1.048,1.025]
        tone+=np.maximum(n[:,0:1],0)*(1-lit)*[.047,.090,.135]
        glint=np.array([.96,.97,1.])
        if k==5:
            tone*=1-.11*stable
            gloss+=.76*(1-smooth(.035,.26,abs(n[:,1:2]-.27)))
            glint=.58*glint+.42*base
        rgb=base*tone+glint*gloss*amplitude*stable
        rgb+=rim*sun*(.24+edge)*stable*[1.,.674,.396]
    else:
        lit=smooth(-.48,.94,n@key[:,None])
        sun=smooth(-.18,.83,n@np.array([[-.68],[.68],[-.27]]))
        tone=(1-lit)*[.59,.59,.69]+lit*[1.065,1.046,1.015]
        glint=1+(base-1)*(.64 if k==5 else .08)
        rgb=base*tone+glint*amplitude*gloss/(1+1.7*gradient)
        rgb+=rim*edge*(.18+1.4*sun)*[1.,.79,.57]
    bright=np.maximum(rgb-.8,0)
    return np.minimum(rgb,.8)+bright/(1+3.6*bright)

if __name__=="__main__":
    here=Path(__file__).resolve().parents[1]
    old=material(Path(sys.argv[1]))
    new=material(here)
    swatches(Path(sys.argv[2]))
    angle=np.arange(0,360,3)*np.pi/180
    z=np.linspace(.015,1,70)
    phi,nz=np.meshgrid(angle,z)
    radius=np.sqrt(1-nz*nz)
    normals=np.stack([np.cos(phi)*radius,np.sin(phi)*radius,nz],axis=2).reshape(-1,3)
    print("Samples per base",len(normals),"same input RGB after vertex grading, variable normal only")
    print("Y p10/p50/p95, peak component, upper-left edge median R, in 0-255 display codes")
    sunset=(normals[:,0]<-.48)&(normals[:,1]>.32)&(normals[:,2]<.38)
    for label,base in [("skin",[.94,.63,.52]),("warm",[.77,.51,.415]),("brushed",[.61,.57,.56]),
                       ("hide",[.72,.105,.155]),("satin",[.19,.63,.51]),("canvas",[.49,.18,.65]),
                       ("canvas",[.99,.96,.94]),("twill",[.88,.45,.115]),("chestnut",[.41,.15,.07])]:
        values=[]
        for v,profiles in enumerate((old,new)):
            rgb=response(normals,np.array(base),profiles[label],bool(v))
            assert np.isfinite(rgb).all() and rgb.min()>=0 and rgb.max()<1
            y=rgb@np.array([.2126,.7152,.0722])
            values.append(np.rint(255*np.r_[np.percentile(y,[10,50,95]),rgb.max(),np.median(rgb[sunset,0])]).astype(int))
        print(label,base,values[0],"->",values[1])
        assert abs(values[1][1]-values[0][1])<18
    print("PASS")
