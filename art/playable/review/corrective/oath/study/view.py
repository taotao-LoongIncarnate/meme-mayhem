"""Fixed camera CPU leg projection. Lower body only. Forward, plan and plane directions."""
from audit import *
def axes(s):
    A=s.j['foot.R'];K=s.j['shin.R'];F=s.j['toe.R'];H=s.j['thigh.R']
    up=np.array([0.,1.,0.]);f=unit((F-A)*[1,0,1]);out=-np.cross(up,f)
    ke=unit(np.cross(K-A,H-K))
    if ke@out<0:ke=-ke
    return A,K,H,F,up,f,out,ke
def cut(s,x,n,v):
    A,K,H,F,up,f,out,ke=axes(s)
    if v=='game':
        p=screenpos(x,s)
        mid=np.array([318.,-553.,0.])+[-640,360,0] if s.step==894 and s.actor.get('face')==1 else screenpos((.57*A+.43*K)[None,:],s)[0]
        return p,n@s.cam[:3,:3].T,mid,178 if s.step==894 else 190
    if v=='side':z=out
    if v=='rear':z=unit(out-.86*f+.21*up)
    if v=='knee':z=ke
    if v=='front':z=unit(f+.15*out)
    if v=='shin':z=unit(np.cross(K-A,up)); z=z if z@out>0 else -z
    h=unit(np.cross(up,z));basis=np.column_stack([h,np.cross(z,h),z])
    c=A+f*120+up*213
    return (x-c)@basis,n@basis,np.zeros(3),876
def draw(s,x,n,v,mask=None,size=316,mode='color',data=False):
    p,nn,mid,span=cut(s,x,n,v)
    if mask is None:mask=part!=6
    ix=np.where(mask)[0]
    b=screen.raster(p,T,ix,mid,span,0,size)
    if data:return b
    m=SimpleNamespace(t=T,c=C)
    return screen.shade(m,p,nn,b,mode)
def compare(stem,s,layers,vs=('game','side','rear','knee'),size=286,mode='color'):
    pad=10
    board=Image.new('RGB',(pad+(size+pad)*len(vs),pad+(size+36)*len(layers)),'#121a23')
    pen=ImageDraw.Draw(board);font=ImageFont.truetype('arialbd.ttf',15)
    for j,(tag,x,n,mask)in enumerate(layers):
        for i,v in enumerate(vs):
            ox=pad+i*(size+pad);oy=pad+j*(size+36)
            pen.text((ox+2,oy),tag+'   /   '+v.upper(),font=font,fill=('#a8bacc' if j==0 else '#efa75a'))
            board.paste(draw(s,x,n,v,mask,size,mode),(ox,oy+24))
    board.save(stem+'.png')
def side_intersections(s,x,n,verbose=True):
    a,b=intersect(x,trouser,shoe)
    details={}
    for name,mask in [('boot',boot),('cuff',cuff)]:
        end=280 if name=='boot' else 294
        ix=mask[a[:,1]]
        triangles=T[a[ix,1]]
        pts=b[ix]
        side=np.ptp(X[triangles,1],axis=1)>.01
        details[name]=dict(cap_pairs=int((~side).sum()),side_pairs=int(side.sum()),lid_top=int((X[triangles,1].min(1)>end-.01).sum()))
        if verbose and side.any():print(name,X[triangles[side]].mean(1).round(1)[:8])
    return details
def laceview(s,x,n,view='game',size=464):
    b=draw(s,x,n,view,part!=6,size,data=True)
    r=draw(s,x,n,view,shoe,size,data=True)
    face=r[1];visible=b[1]
    def obs(mask):
        selected=(face>=0)&mask[face]
        denom=int(selected.sum())
        covered=int((selected&cloth[visible]).sum())
        return [denom,covered,round(covered/max(1,denom),4)]
    return {name:obs(mask)for name,mask in [('lace',lace),('eyelets',eyelet),('collar',cuff),('upper',boot)]}
if __name__=='__main__':
    s=get(894)
    x,n=deform(s.m)
    print(side_intersections(s,x,n),side_intersections(s,X,N))
    for v in ('game','side','rear','knee'):print(v,laceview(s,x,n,v))
    print(axes(s))
    compare('diagnostic',s,[('894 D',x,n,None),('894 shoe only',x,n,shoe),('894 trouser',x,n,cloth)])

