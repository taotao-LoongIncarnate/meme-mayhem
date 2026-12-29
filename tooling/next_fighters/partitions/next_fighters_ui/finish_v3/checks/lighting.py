"""Numeric probes on skinned GLB triangle centers. No rendering, occlusion or image filtering."""
from source import Path,np,json,sys,read
import re, hashlib
base=Path(sys.argv[1])
dest=Path(__file__).resolve().parents[1]
ref=base/'visual/fighter_surface.gdshader'
assert hashlib.sha256(ref.read_bytes()).hexdigest().startswith('b73f0b63')
for src in [ref,dest/'visual/fighter_surface.gdshader']:
    s=src.read_text()
    print('shader',hashlib.sha256(src.read_bytes()).hexdigest(),[(op,s.count(op)) for op in ['texture(','fwidth(','pow(','normalize(']])
    assert s.count('texture(')==s.count('fwidth(')==s.count('sampler2D')==1
    assert all(x not in s for x in ['SCREEN_TEXTURE','hint_screen_texture','EMISSION','ALPHA','discard;'])
styles={k:tuple(map(float,v.split(","))) for k,v in re.findall(r'"(\w+)": Vector4\((.*?)\)',(base/'visual/fighter_material.gd').read_text())}
poses=json.loads((dest/'evidence/pose.json').read_text())
records=[json.loads(s) for s in (dest/'evidence/records.jsonl').read_text().splitlines() if s]
Y=np.array([.2126,.7152,.0722])
def sat(v):return np.clip(v,0,1)
def smooth(a,b,v):
    t=sat((v-a)/(b-a))
    return t*t*(3-2*t)
def unit(x):return x/np.maximum(1e-10,np.linalg.norm(x,axis=-1,keepdims=True))
def dot(x,y):return (x*y).sum(axis=-1,keepdims=True)
def dye(c,k,v3):
    col=np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
    peak=col.max(axis=1,keepdims=True)
    r,g,b=np.split(col,3,axis=1)
    fine=peak*0
    if k==1:col=col+smooth(.08,.38,r-b)*peak*([-.004,.042,.082] if v3 else [-.006,.055,.088])
    if k==2:col=col*(1+smooth(.18,.40,r-b)*smooth(.04,.22,g-b)*[.09,.13,.02])
    if k==3:
        col=col*(1+smooth(.09,.23,b-g)*smooth(.025,.13,b-r)*[.07,.15,.05])
        col+=(1-smooth(.14,.42,peak))*[.024,.032,.049]
    if k==4:
        mint=smooth(.045,.22,g-r)
        strand=mint*smooth(.61,.76,g)*(1-smooth(.79,.85,g))
        col=col+mint*(1-.46*peak)*[.115,.082,.101]
        col+=([.235,.595,.48]-col)*strand*.74
        if v3:
            h=c-[.138,.582,.307]
            w=c-[.013,.429,.189]
            fine=1-smooth(.00005,.00021,np.minimum(dot(h,h),dot(w,w)))
            col+=([.172,.51,.41]-col)*fine*.86
            fine=np.maximum(fine,1-smooth(.16,.25,peak))
    return np.hstack([col+(1-smooth(.03,.30,peak))*[.022,.023,.035],fine])
def response(v3,n0,view,grad,paint,style,tex):
    k,amp,power,strength=style
    nv=dot(n0,view)
    f=sat(abs(nv))
    edge=1-f
    gloss_colour=np.array([.96,.97,1])
    tol=.075 if v3 else .11
    n=n0*(2*smooth(-tol,tol,nv)-1)
    stab=1/(1+(1.62 if v3 else 1.45)*grad)
    weave=.20+.80*tex
    if v3 and k in [2,3]:weave+=.17*(tex-(.89 if k==2 else .79))
    c=paint[:,:3]*weave
    fine=paint[:,3:4]
    if v3:
        x,y=np.split(n[:,:2]-view[:,:2]*f,2,axis=1)
        side=np.clip(view[:,0:1]*3.7,-1,1)
        sun=smooth(.035,.86,.86*y+.73*side*x+.09*abs(x))
        key=unit(view+[.27,.88,-.17])
        direct=sat(.19+.81*dot(n,key))
        lit=direct*(1.19-.19*direct)
        under=smooth(.08,.82,-n[:,1:2])
        tone=((1-lit)*[.51,.49,.63]+lit*[1.105,1.07,1.035])*(1-.105*under)
        if k==1:tone+=4*lit*(1-lit)*[.105,.024,.012]+under*[.075,.037,.019]
        tone+=([.88,.90,.94]-tone)*fine*.72
    else:
        key=np.array([.34,.68,.65])
        lit=smooth(-.36,.93,dot(n,key))
        sun=smooth(.14,.86,dot(n,[-.76,.64,-.19]))
        tone=(1-lit)*[.54,.518,.63]+lit*[1.08,1.048,1.025]
        tone+=np.maximum(n[:,0:1],0)*(1-lit)*[.047,.09,.135]
    gloss=sat(dot(n,unit(view+key)))**power
    if k==5:
        tone*=1-.11*stab
        gloss+=.76*(1-smooth(.035,.26,abs(n[:,1:2]-.27)))
        gloss_colour=.58*gloss_colour+.42*c
    detail=stab*(1-.96*fine)
    rgb=c*tone+gloss_colour*amp*gloss*detail
    if v3:
        amber=sun*(.24+2.15*edge**2)
        sky=edge*(1-sun)*(.31+.21*n[:,1:2])
        rgb+=strength*detail*(amber*[1,.686,.397]+sky*[.51,.55,.86])
        rgb+=.0+(1-lit)*.022*(1-c)*[1,.023/.022,.034/.022]
    else:
        rgb+=strength*stab*sun*(.24+edge)*[1,.674,.396]
    b=np.maximum(rgb-.8,0)
    return (np.minimum(rgb,.8)+b/(1+3.6*b))*255
def analyze(role):
    pitch=np.arctan(.137)
    rot=np.array([[1,0,0],[0,np.cos(pitch),np.sin(pitch)],[0,-np.sin(pitch),np.cos(pitch)]])
    for name,v,n,col,tris,bones,j,w in read(base/'fighters'/(role+'.glb'),True):
        key=name.lower().replace('.',' ').split()[1]
        if key not in styles or key in ('enamel','stubble'):continue
        k=styles[key][0]
        tex={'canvas':201.3,'warm':244.9,'twill':226.3,'hide':231.8,'chestnut':242.8,'brushed':244.7}.get(key,255)/255
        c=np.floor(col[:,:3]*255)/255
        paint=[dye(c,k,i)[tris].mean(axis=1) for i in [0,1]]
        for rec in records:
            mark=rec['name']
            skin=np.array([poses[mark][role][bone] for bone in bones])
            m=sum(skin[j[:,i]]*w[:,i,None,None] for i in range(4))
            pos=(np.einsum('ij,ijk->ik',v,m[:,:3])+m[:,3]-rec['camera'])@rot
            norm=unit(np.einsum('ij,ijk->ik',n,m[:,:3])@rot)
            view=-unit(pos[tris].mean(axis=1))
            nt=norm[tris]
            center=unit(nt.mean(axis=1))
            front=dot(center,view)[:,0]
            xy=pos[:,:2]/(-pos[:,2:3])*360/np.tan(np.pi/10)
            tangents=xy[tris[:,1:]]-xy[tris[:,0:1]]
            a,b=tangents[:,0,0],tangents[:,0,1]
            u,d=tangents[:,1,0],tangents[:,1,1]
            det=a*d-b*u
            e1=nt[:,1]-nt[:,0]
            e2=nt[:,2]-nt[:,0]
            grad=np.linalg.norm(abs(d[:,None]*e1-b[:,None]*e2)+abs(a[:,None]*e2-u[:,None]*e1),axis=1)[:,None]/np.maximum(1e-6,abs(det[:,None]))
            rgb=[response(i,center,view,grad,paint[i],styles[key],tex) for i in [0,1]]
            assert all(np.isfinite(r).all() and (r>=0).all() and (r<=255).all() for r in rgb)
            sel=(front>0)&(abs(det)>.002)
            regions={key:sel}
            if key=='satin':
                regions={'mint':sel&(c[tris].mean(axis=1)[:,1]>c[tris].mean(axis=1)[:,0]+.02)&(paint[1][:,3]<.01),'fine':sel&(paint[1][:,3]>.99)&(paint[1][:,1]>.32)}
            if key=='canvas':
                r,g,b=paint[1][:,:3].T
                regions={'violet':sel&(b>g+.21)&(b>r+.09),'trouser':sel&(b<.35)&(g<.3)}
            for region,s in regions.items():
                # Weight by projected area. Back and hidden parts can overlap, no z-buffer.
                weights=abs(det[s])
                outline=s&(front<.42)&(center[:,1]>.20)
                out=[]
                for values in rgb:
                    y=values[s]@Y
                    order=np.argsort(y)
                    quant=np.interp([.1,.5,.9],np.cumsum(weights[order])/weights.sum(),y[order])
                    edge=np.average(values[outline],axis=0,weights=abs(det[outline]))
                    clipped=100*np.average(values[s].max(axis=1)>=254.5,weights=weights)
                    out.append([*map(int,np.rint(quant)),*map(int,np.rint(edge)),round(clipped,3)])
                print(mark,region,s.sum(),'edge',outline.sum(),'V2',out[0],'V3',out[1])
for role in ['oath','echo']:analyze(role)
