from views import *
def mid(q,t):
 a=q.copy();a[:,0]+=200.5-.2*(-q[:,1]-155)
 return cut(a,t,0,0)
def thumb(P,T):
 def axis(t,x,h):
    return np.array([-194+x+5*ease(t/43),-185-11*ease((t+14)/52)+4*ease((t-50)/24)-h,320-t])
 def ahead(pt):
    R=cams[0][1]
    q=(P-pt)@R
    a,b,c=q[T].transpose(1,0,2);b-=a;c-=a
    det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
    keep=np.abs(det)>1e-10;det[~keep]=1
    u=(-a[:,0]*c[:,1]+a[:,1]*c[:,0])/det;v=(-b[:,0]*a[:,1]+b[:,1]*a[:,0])/det
    mask=keep&(u>=0)&(v>=0)&(u+v<=1)
    d=np.sort((a[:,2]+b[:,2]*u+c[:,2]*v)[mask])
    return {'axis':pt.tolist(),'ray_depths':np.round(d,3).tolist(),'outer_surface':np.round(pt+R[:,2]*d[-1],3).tolist()}
 return [ahead(axis(*args)) for args in [(8,10,-4),(16,17,-6),(23,22,-11),(31,25,-13),(38,26,-14),(44,26,-14)]]
def dorsal(P,T):
 def line(x):
    sec=cut(P,T,0,x)[:,:,[0,2,1]]
    ds=np.array([-min(heights(sec,z)) for z in range(315,334)])
    return [x,round(float(np.max(abs(np.diff(np.degrees(np.arctan(np.diff(ds))))))),2),ds.round(3).tolist()]
 return [line(x) for x in [-205,-200,-195,-190,-185]]
def calc(P,T):
 s=mid(P,T);c,_,f=read(old,33);r=mid(c,f)
 sections=[]
 for d in (90,100,110,120,125,130,135,140,145,150,155,160,165,170,175,180,185,190):
    a=cut(P,T,1,-d).reshape(-1,3);top=a[np.argmax(a[:,2])]
    hs=heights(s,-d);seat=heights(r,-d)
    sections.append(dict(d=d,high=top.round(5).tolist(),section=np.round(hs,5).tolist(),seat=np.round(seat,5).tolist(),gap_mm=round((min(hs)-max(seat))*2.21,3) if seat else None))
 sizes={i['d']:i['high'][2] for i in sections}
 return dict(rise_mm=round((sizes[155]-sizes[130])*2.21,3),profiles=sections,dorsal=dorsal(P,T),thumb=thumb(P,T))
mode='fit';q,f=reshape(p),t
print('expected GLB position stream',hashlib.sha256(np.ascontiguousarray(q[:,[0,2,1]]*[U,U,-U],dtype='<f4')).hexdigest())
data={'unit_mm':2.21,'in':digest(old),'out':'estimate','before':calc(p,t),'after':calc(q,f)}
(D/(mode+'_sections.json')).write_text(json.dumps(data,indent=2),'utf8')
for v in ['before','after']:
 print(v,data[v]['rise_mm'],[a[:2] for a in data[v]['dorsal']])
print(data['after']['thumb'])