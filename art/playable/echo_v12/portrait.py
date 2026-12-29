# V11. One continuous crown, nose, malar pad, perioral area and eyelid mesh.
# Apertures are built into the flow of the horizontal rows. Lips return into the mouth.
def facey(x,z):
 s=1 if x>0 else -1
 x=abs(x)
 rx,f,b=section(z)
 ca=sqrt(max(0,1-(x/rx)**2))
 y=-(f+b)*.5-(f-b)*.5*ca**.72
 # Broad malar pad extends right underneath the eyelid, with a narrower outer lobe.
 y-=ca*(16*g((x-81)/51)*g((z-1655-s*3)/37)+5*g((x-94)/28)*g((z-1626-s*6)/27)
        +6*g((x-53)/53)*g((z-1720)/22)+4*g((x-37)/37)*g((z-1653)/26))
 # The septum, tip and alae overlap in depth; the bridge continues up into the brow.
 y-=ca*(17*g(x/18)*g((z-1671)/47)+23*g(x/20)*g((z-1645)/16)
        +12*g((x-18)/11)*g((z-1639)/11)+1.9*g((x-7)/5)*g((z-1617)/13))
 # Continuous cylindrical muzzle over both dental arches with a short, soft chin pad.
 y-=ca*(6*g(x/45)*g((z-1544)/19)+11*g(x/61)*g((z-1596)/39)+3*g(x/33)*g((z-1619)/19))
 return y
def smiles(t):
 a=abs(t)
 return 1615+12*t+5*a**3-15*(1-t*t),1615+12*t+5*a**3-51*(1-t*t)**.88
def orbit(s,t):
 f=max(0,sin(pi*t))**.79
 return 1676+25*t+f*(21 if s>0 else 17),1676+25*t-11*f
def eyeco(s,x,z,d=0):
 # Corneoscleral bulge falls off directly at the canthi instead of overhanging.
 u=sat((x-24.6)/86.1)
 y=-157.4+(x-64)*.37+.0068*(x-64)**2+.007*(z-1690)**2
 blend=smooth(min(u,1-u)*4.2)
 return V((s*x,(facey(s*x,1676+25*u)-1.4)*(1-blend)+y*blend-d,z))
def lash(s,t,up=1,d=0):
 return eyeco(s,24.6+86.1*t,orbit(s,t)[0 if up else 1],d)
def jawgain(t):return max(0,1-t*t)**.84
def mouth(t,f,d=0):
 x=t*82
 u,b=smiles(t);z=u*(1-f)+b*f
 return V((x,facey(x,z)-(2+4*jawgain(t))-d,z))
def mask():
 # Local coordinates k and h index columns across the face and rows from chin to crown.
 heights=[1520,1521,1523,1526,1530,1535,1540,1546,1551,1555,1558,1560,1562,1564,1574,1587,1600,1602,1604,1607,1610,1614,1618,1622,1626,1630,1633,1636,1639,1642,1645,1648,1651,1655,1659,1663,1667,1670,1672,1674,1684,1695,1705,1707,1710,1714,1719,1725,1732,1740,1750,1761,1772,1784,1795,1805,1814,1822,1829,1834,1838,1840,1841]
 n=96
 rows=[];colors=[];weights=[]
 for h in heights:
  row=[]
  for k in range(-36,60):
   s=1 if k>0 else -1
   j=abs(k)
   t=min(j/20,1)*s;u=sat((j-6)/21)
   mu,ml=smiles(t)
   eu,el=orbit(s,u)
   m=smooth((30-j)/10)
   e=smooth((j-1)/5)*smooth((34-j)/7)
   def mapped(v,lo,hi,a,b):return a+(v-lo)*(b-a)/(hi-lo)
   # Adaptive vertical spacing. Do not bunch the bridge between the inner corners.
   if h<=1564:dm=(ml-1564)*smooth((h-1522)/42)
   elif h<1600:dm=mapped(h,1564,1600,ml,mu)-h
   else:dm=(mu-1600)*(1-smooth((h-1600)/53))
   if h<=1674:de=(el-1674)*smooth((h-1620)/54)
   elif h<1705:de=mapped(h,1674,1705,el,eu)-h
   else:de=(eu-1705)*(1-smooth((h-1705)/48))
   z=h+m*dm+e*de
   rx,f,b=section(z)
   if j<36:
    # Preserve the exact aperture locations; taper the outer columns toward the temple.
    xx=min(110.7,rx*.86)
    if j<=27:x=s*xx*j/27
    else:x=s*rx*sin(math.asin(xx/rx)+(pi/2-math.asin(xx/rx))*(j-27)/9)
    if 1564<=h<=1600 and j<=20:x=k*4.1
    if 1555<=h<1564 and j<=20:x=k*4.1*min(1,xx/110.7+(h-1555)/9*(1-xx/110.7))
    y=facey(x,z)
    # Continuous V-shaped contour following the closed outline of the lips.
    q=jawgain(t)
    dz=(h-1600 if h>=1600 else 1564-h)
    if dz>=0 and m>0:
     y-=m**2*((2+4*q)*g(dz/14)+q*(3.2 if h>=1600 else 4.2)*g((dz-(2 if h>=1600 else 4))/(4.3 if h>=1600 else 7.7)))
    ec=0
    if e and 1630<=h<=1740:
     upper=h>=1705
     dh=h-1705 if upper else 1674-h
     if dh>=0 and 6<=j<=27:
      pad=sin(pi*u)**.58
      ec=(1-smooth(dh/(29 if upper else 40)))
      ref=lash(s,u,upper,0)
      target=ref.y-(1.4+(5.9+2.15*g((dh-9)/6))*pad if upper else 1.2+3.4*pad)
      # Fade the displacement, not the evaluation x. This keeps temple columns on their own meridian.
      taper=smooth(min(u,1-u)*7.5)
      y=y+(target-y)*ec*(taper+(1-taper)*g(dh/5))
    p=V((x,y,z))
    c=foundation(p,0)
    if dz>=0:c=mix(c,'a93948' if h>=1600 else 'ed6c65',g(dz/(3.2 if h>=1600 else 5.7))*m)
    c=mix(c,'be674d' if h>1680 else 'ed9067',.35*ec)
    jw=.91*smooth((1610-z)/50)*smooth((100-abs(x))/72)
    if h<=1564:jw=jw+(q-jw)*m*smooth((h-1524)/40)
    if h>=1600:jw*=1-m
    if h>=1660:jw=0
    weight=two('head','jaw',sat(jw))
    if h>=1705 and h<=1725 and j>=6 and j<=27:
     f1=max(0,min(1,(eu-el)/32))
     weight=two('head','lid'+tags(s),f1*(1-smooth((h-1705)/19)))
   else:
    a=pi/2+pi*(k-36)/24
    p=V((rx*sin(a),-(f+b)*.5-(f-b)*.5*cos(a),z))
    c=foundation(p,0);weight='head'
   row.append(p);colors.append(c);weights.append(weight)
  rows.append(row)
 pts,faces=grid(rows,True,True)
 def keep(face):
  if len(face)!=4:return True
  a=face[0];j=a%n-36;z=heights[a//n]
  return not (1564<=z<1600 and -20<=j<20 or 1674<=z<1705 and (-27<=j<-6 or 6<=j<27))
 faces=[f for f in faces if keep(f)]
 # Edge rings turn into actual recessed openings and receive the same jaw/lid weights.
 for h,lo,hi,depth in [(1564,-20,20,10),(1600,-20,20,10)]+[(h,a,b,5) for h in (1674,1705) for a,b in ((-27,-6),(6,27))]:
  idx=n*heights.index(h)+lo+36
  edge=list(range(idx,idx+hi-lo+1))
  for frac in [.23,1]:
   nex=[]
   for j in range(hi-lo+1):
    k=idx+j
    nex.append(len(pts));pts.append(pts[k]+Y*(frac*depth))
    colors.append(mix(colors[k],wine if h<1630 else 'a45a49',frac))
    weights.append(weights[k])
   faces.extend([(a,b,d,c) for a,b,c,d in zip(edge,edge[1:],nex,nex[1:])])
   edge=nex
 o=mesh('Cranial flow', (pts,faces),lambda p,i:colors[i],lambda p,i:weights[i],'Skin')
 bm=bmesh.new();bm.from_mesh(o.data)
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000005)
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data);bm.free()
 for s in [-1,1]:
  tube('nostril',[(s*x,facey(s*x,z)-.9,z) for x,z in [(8,1633),(12,1634),(16,1634),(20,1632)]],[.3,1.4,1.25,.1],'a94440',m='Skin')
  for x,z,r in [(92,1640,1.5),(101,1644,1.8),(109,1639,1.3),(96,1633,1.1),(114,1645,.8),(80,1638,1.1)]:
   ball('freckle',(s*x,facey(s*x,z)-.34,z),(r,r*.42,r),'b85449',m='Skin',n=6,l=4)

def smile():
 rows=[[mouth(i/20,j/9,-7) for i in range(-19,20)] for j in range(10)]
 pts,fs=grid(rows,False)
 a=len(pts)
 pts.extend([mouth(-1,0,-7),mouth(1,0,-7)])
 for i in range(9):
  fs.extend([(a,i*39,i*39+39),(a+1,i*39+77,i*39+38)])
 mesh('buccal cavity',(pts,fs),lambda p,i:mix('270d22','931a38',(i//39/9)**3),lambda p,i:two('head','jaw',sat(i//39/9)*jawgain(min(abs(p.x)/82,1))),'Skin')
 for side in (0,1):
  slots=[-1,-.74,-.55,-.38,-.2,0,.2,.38,.55,.74,1]
  for a,b in zip(slots,slots[1:]):
   rows=[]
   for j in range(6):
    f=j/5;row=[]
    for h in range(5):
     k=h/4;t=(a+(b-a)*(.006+.988*k))*(.953 if not side else .91)
     rnd=abs(k*2-1)**4
     offset=(.402 if not side else .24)+.138*abs(t)-.042*rnd
     row.append(mouth(t,1.05-f*offset if side else -.046+f*offset,-2.7-.87*rnd-.89*f**5))
    rows.append(row)
   mesh('incisor',grid(rows,False),lambda p,i:mix('fff9e4','ac6964',.48*abs(p.x/80)**3+.12*abs(i%5/2-1)**4+.22*(i//5==0)),lambda p,i:two('head','jaw',side*jawgain(min(1,abs(p.x)/82))),'Enamel')
 for s in [-1,1]:
  c=mouth(s,0,0)
  tube('dimple',[c+V((s*x,y,z)) for x,y,z in [(-3,-1,-6),(0,0,0),(2,1,5),(1,2,8)]],[.4,1.55,1,.1],wine,m='Skin')




