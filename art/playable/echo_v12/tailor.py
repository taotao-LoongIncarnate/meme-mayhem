# Continuous jeans and raglan shells. No bodies hidden inside clothing.
violet='8a36d3';orchid='b35fff';rib='4c246d';grape='311a4b';coal='262230';ash='3b3746';trim='50485a';milk='fff3e9';silver='e0d9ea';acid='29e3c6'
def spine(p,i):
 return rig.chain_weights(p*.001,B,['pelvis','spine','chest'],.09)
def armw(p,i=0):
 s=tags(1 if p.x>0 else -1)
 x=abs(p.x)
 if x<115:return spine(p,i)
 if x<358:
  k=smooth((x-115)/141)*max(smooth((p.z-1140)/170),smooth((x-264)/89))
  r={a:b*(1-k) for a,b in spine(p,i).items()}
  v=smooth((x-183)/146)
  return {**r,'clavicle'+s:k*(1-v),'upper_arm'+s:k*v}
 return rig.chain_weights(p*.001,B,['clavicle'+s,'upper_arm'+s,'forearm'+s],.082)
def legw(p,i=0):
 s=tags(1 if p.x>=0 else -1)
 if p.z<318:
  # Spread the ankle transition up the back of the leg so the lower ribbing
  # does not turn into a sharp spike when the foot plants.
  return two('shin'+s,'foot'+s,smooth((310-p.z)/155))
 dist=sqrt((p.x/126)**2+(max(0,780-p.z)/140)**2)
 k=smooth((994-p.z)/166)*smooth(dist)
 h=p.z-484
 # A flatter central ramp through the popliteal fold preserves cloth length in deep flexion.
 medial=abs(p.x)-159+.088*h
 back=smooth((106+p.y+.5*(56-medial))/125)
 u=max(-1,min(1,-h/214))
 f=.5+.5*(.93*u+.64*u**3-.57*u**5)
 f=smooth(.5-h/205)*(1-back)+sat(f)*back
 f=f+(1-f)*smooth((385-p.z)/96)
 if f<1.e-5:return two('pelvis','thigh'+s,k)
 return {'pelvis':1-k,'thigh'+s:k*(1-f),'shin'+s:k*f}
def upper():
 lathe('neck • SCM',[(1310,109,92,-4),(1389,92,74,4),(1444,62,63,0),(1495,55,58,-6),(1539,62,67,-13),(1586,82,76,-15)],lambda p,i:mix('a14b46',peach,sat((1572-p.z)/105)),lambda p,i:rig.chain_weights(p*.001,B,['chest','neck','head'],.065),'Skin',28)
 def jersey(p,v,i):
  z=p.z
  p.z+=g((z-1030)/67)*(6*sin(3*v+1.6)+5*sin(6*v))-(10*cos(v) if z>1400 else 0)
  k=5*sin(7*v+z/45)+3*sin(11*v+z/28)+10*sin(z/14+sin(v*3)*1.9+v*2)*g((z-1080)/84)
  p.y-=(k+23*g((z-1036)/54))*cos(v)
  p.x+=k*sin(v)
  return p
 lathe('tee',[(1023,164,124,-5),(1027,177,137,-4),(1030,180,137,-6),(1031,174,124,-5),(1061,181,129,-3),(1090,170,117,1),(1150,152,107,2),(1197,160,119,-6),(1254,186,145,-16),(1300,187,148,-12),(1354,186,129,-3),(1398,160,97,-1),(1428,82,78,-3),(1426,59,58,-4)],lambda p,i:mix('c2b5bf',milk,sat(1-abs(p.x/181)**2)*(.87+.13*sin(p.z/12+p.x/20))),spine,'Canvas',40,2,jersey)
 tube('crew binding',[(79*sin(a*tau/40),-4-79*cos(a*tau/40),1427-12*cos(a*tau/40)) for a in range(40)],7.5,'e6ddee',spine,'Canvas',8,1,loop=True)
def trousers():
 # The two half pelvis strips are welded at front, rear and saddle in finish().
 for s in [-1,1]:
  rows=[];n=32
  for z,x,y,oy in [(1056,174,125,0),(1022,192,139,0),(976,218,150,2),(941,238,166,8),(906,250,176,9),(862,260,171,5)]:
   row=[]
   for j in range(25):
    v=j*pi/24
    k=(6*sin(v*7+z/27)+4*sin(13*v-z/21))*smooth((1050-z)/140)
    row.append(V((s*(x+k)*sin(v),oy-(y+k)*cos(v),z+8*sin(3*v+z/36))))
   rows.append(row)
  row=[V((s*267*sin(j*pi/24),-169*cos(j*pi/24),820+9*sin(j*pi/12))) for j in range(25)]
  for j in range(1,8):row.append(V((0,169*cos(j*pi/8),820-40*sin(j*pi/8))))
  low=[row]
  for z,cx,cy,x,y in [(782,130,-7,138,165),(750,137,-10,139,156),(709,140,-20,142,156),(664,146,-21,138,147),(619,151,-28,127,141),(585,154,-34,124,129),(556,156,-39,120,125),(530,157,-41,118,125),(506,158,-44,116,126),(484,159,-46,114,128),(462,161,-43,112,125),(441,163,-37,111,120),(418,166,-31,112,115),(397,167,-25,114,112),(375,171,-21,114,109),(348,174,-11,112,104),(322,177,-6,107,101),(300,179,0,105,98),(282,182,3,107,99),(267,184,6,101,96),(253,185,6,91,87),(240,185,6,78,76),(230,185,5,69,68),(221,185,4,65,64)]:
   row=[]
   for j in range(n):
    a=(j-4)*tau/n
    v=a+.07*sin(z/81)
    k=7*sin(v*6+z/69)+5*cos(3*v-z/44)+3*sin(11*v+z/58)
    k+=4*sin(v*2+z/22)*g((z-487)/136)+6*cos(z/16-2*v)*g((z-280)/55)
    h=15*sin(v*2+z/82)+7*sin(v*3+z/120+s)+7*cos(v*2-2*z/137)
    f=.8*smooth((810-z)/74)*smooth((218-z)/-69)*(1-.58*g((z-478)/107))
    p=V((s*(cx+(x+k*f)*sp(sin(v),.91)),cy-(y+k*f)*sp(cos(v),.91),z+h*f))
    if z>520:
     reach=smooth((78-p.x*s)/64)*smooth((610-z)/-172)
     p.z-=reach*(26 if z==782 else 14 if z==750 else 4)
     p.x=s*max(6+5*reach,p.x*s)
    row.append(p)
   low.append(row)
  # Intermediate rings keep crease profiles smooth during the deepest crouch.
  source=low
  low=[source[0],source[1]]
  for k in range(1,len(source)-1):
   prev,cur,end,after=source[k-1],source[k],source[k+1],source[min(k+2,len(source)-1)]
   low.append([(.5625*(b+c)-.0625*(a+d)) for a,b,c,d in zip(prev,cur,end,after)])
   low.append(end)
  dense=[rows[0]]
  for a,b in zip(rows,rows[1:]+[low[0][:25]]):
   dense.append([v.lerp(w,.5) for v,w in zip(a,b)])
   dense.append(b)
  rows=dense[:-1]
  shadows=sculpt_leg(rows,low,s)
  pts,faces=grid(rows+[low[0][:25]],False)
  pts2,f2=grid(low)
  offset=len(pts)-25
  pts+=pts2[25:]
  faces+=[tuple(a+offset for a in f) for f in f2]
  def dye(p,i):
   u=p.z
   return mix('151320','433d4c',.53+.081*cos(p.x/23+u/41)+.076*sin(u/35+p.y/39)+.064*sin(p.y/29))*shadows[i]
  mesh('harem • inseam', (pts,faces),dye,legw,'Canvas')
  for colidx in [11,13]:
   tube('side welt',[r[colidx]+s*X*1.4 for r in low],2.4 if colidx==11 else 1.5,trim,legw,'Canvas',5,1)
  def cuff(p,v,i):
   p.x+=s*185+2.5*cos(25*v)*sin(v)
   p.y-=2.5*cos(25*v)*cos(v)
   return p
  lathe('ankle smocking',[(187,54,51,3),(189,65,62,4),(202,69,65,3),(223,72,69,5),(233,74,70,6),(239,64,64,6)],coal,legw,'Canvas',50,1,cuff)
  lathe('sock',[(100,45,56,0),(167,49,50,0),(191,50,52,0),(218,51,53,0)],'33233d',legw,'Canvas',20,1,lambda p,v,i:p+X*s*185)
 lathe('webbing',[(987,203,151,4),(995,206,154,4),(1031,191,139,1),(1039,179,130,1)],black,spine,'Canvas',36)

def jacket(s):
 # Open front wedge. 36-vertex armscye continues into bias-cut sleeve.
 rows=[]
 levels=[(945,236,169,.62),(957,249,179,.62),(981,250,183,.61),(1008,248,186,.59),(1020,263,191,.57),(1045,268,196,.53),(1084,255,189,.49),(1125,248,186,.42),(1171,240,182,.37),(1210,240,191,.34),(1250,243,198,.32),(1290,247,206,.32),(1335,250,202,.34),(1375,249,185,.38),(1415,236,166,.42),(1443,216,149,.50),(1461,175,130,.55),(1472,127,111,.57),(1467,108,100,.61)]
 for i,(z,x,y,a0) in enumerate(levels):
  row=[]
  for j in range(25):
   a=a0+(pi-a0)*j/24
   f=smooth((z-999)/63)*smooth((1467-z)/82)
   k=(8*sin(6*a+z/60)+4*cos(11*a-z/27)+7*sin(3*a-z/22))*f*abs(sin(a))**.38
   offset=(8*sin(2*a+z/53)+7*cos(6*a-z/60))*abs(sin(a))**.45
   p=V((s*(x+k)*sin(a),-(y+k)*cos(a)+7-10*g((z-1260)/160),z+offset-14*cos(a)))
   row.append(p)
  rows.append(row)
 shellshadow=sculpt_body(rows,s)
 pts,faces=grid(rows,False)
 faces=[f for f in faces if not (9<=f[0]//25<15 and 5<=f[0]%25<17)]
 hole=rows[9][5:17]+[r[17] for r in rows[9:15]]+rows[15][17:5:-1]+[r[5] for r in rows[15:9:-1]]
 sleeve=[hole]
 sleeve_curve=[(229,1362,112),(258,1355,122),(309,1330,120),(349,1304,111),(374,1282,109),(395,1265,108),(433,1237,109),(463,1203,102),(494,1180,98),(517,1165,106),(546,1140,112),(571,1118,107),(594,1102,100),(610,1086,103),(630,1069,99),(647,1052,87),(651,1049,73),(658,1044,66),(679,1026,60),(688,1019,56),(684,1023,44),(655,1046,44)]
 for i,(x,z,r) in enumerate(sleeve_curve):
  row=[]
  d=smooth(i/8)
  center=V((s*x,28*sin(pi*i/17)-15*smooth((i-10)/6),z))
  ang=.15+.54*smooth((i+.6)/4)
  u=V((s*sin(ang),0,cos(ang)))
  h=V((s*cos(ang),0,-sin(ang)))
  for j in range(36):
   t=-pi/6-j*tau/36
   f=smooth(i/2)*smooth((17-i)/3)
   a=t+.12*sin(i/2)*f
   fold=(6.5*sin(a*4+i*.7)+3*cos(a*7-i*.38)+5*sin(a*2-i*.86))*f
   if i>=17:fold=1.75*(-1)**j
   elif i>=2:
    # Tension over deltoid and extensors; leave free cloth under arm.
    lower=max(0,-sin(a))
    fold*=.60+.26*lower
    fold+=g((i-5)/3.4)*(6*lower-6*max(0,-cos(a)))
    fold+=g((i-8)/1.55)*(-12*cos(a)+5*lower)
   k=(14*sin(a*2+i*.53)+10*sin(a+i*1.14)+5*cos(a*3+i/2))*f
   p=center-Z*(6*f+4*max(0,-sin(a))*f)+(r+fold)*(u*sin(a)-Y*cos(a))+h*k
   if i<3:p=hole[j].lerp(p,[.44,.79,1][i])
   row.append(p)
  sleeve.append(row)
 sleeve,ks,ss=sleeve_folds(sleeve,s)
 geom,f=grid(sleeve)
 faces.extend([tuple(x+len(pts) for x in face) for face in f])
 split=len(pts);pts+=geom
 def dye(p,i):
  k=ks[(i-split)//36] if i>=split else 0
  if k>=18:return mix('241734','612b85',.63+.32*(-1)**i) if k<22 else '25162d'
  if i<split and i//25<4:return mix(rib,violet,.6+.23*(-1)**i)
  q=.37+.075*cos(p.x/20+p.y/46)+.05*sin(p.z/22-p.x/37)+.16*sat((p.z-1010)/370)
  if i>=split:q-=.16*(k in [5,9,13,17])+.34*sat((54-(p.z-1389+(.77*abs(p.x)-173)))/162)
  return mix('311354','992edb',q)*(ss[i-split] if i>=split else shellshadow[i])
 mesh('flight • continuous', (pts,faces),dye,armw,'Canvas')
 # Inside facing, collar and hem
 def lining(p):
  return V((p.x*.963,p.y*.938,p.z))
 inner=[[lining(p) for p in r] for r in rows]
 mesh('quilt facing',grid([r[:4] for r in inner],False),'56247b',lambda p,i:armw(rows[i//4][i%4]),'Canvas',True)
 edge=[r[0] for r in rows]
 mesh('selvage',grid([edge,[lining(p) for p in edge]],False),rib,armw)
 tube('zip tape',edge,6.5,'4e186a',armw,'Canvas',7,3)
 tube('zip coil',[p+V((-s*4,-3,0)) for p in edge],3.9,silver,armw,'Alloy',6,3)
 for j in range(0,14):
  p,q=edge[j:j+2];n=round((p-q).length/10)
  for i in range(n):
   a=p.lerp(q,i/n)+V((-2*s,-6,0))
   tube('zip tooth',[a-X*s*6,a+X*s*6],2.7,silver,armw,'Alloy',4,1)
 tube('waist welt',rows[3],4,rib,armw,'Satin',6,1)
 tube('waist piping',rows[0],5.5,'61239d',armw,'Satin',6,1)
 for k in [2,17,19,21]:
  tube('sleeve piping',sleeve[ks.index(k)],3.6,grape if k in [17,21] else '7437a0',armw,'Canvas',6,1,loop=True)
 for j in [23,25]:
  tube('arm seam',[r[j] for r in sleeve[:ks.index(17)+1]],2.2,'7131a6',armw,'Canvas',5,1)
 for j in range(15):
  a=.7+j*.15
  tube('hem ribs',[(s*(x+1)*sin(a),7-(y+2)*cos(a),z-14*cos(a)) for z,x,y,_ in levels[:4]],1.9,'64208f',armw,'Canvas',4,1)
 # high turned collar, both surfaces plus piping
 colrows=[]
 for i,(r,ry,z) in enumerate([(114,105,1450),(139,121,1471),(149,137,1505),(150,142,1518),(137,123,1518),(135,114,1505),(129,112,1472),(107,99,1450)]):
  colrows.append([V((s*r*sin(.62+j*(pi-.62)/20),14-ry*cos(.62+j*(pi-.62)/20),z-33*cos(.62+j*(pi-.62)/20))) for j in range(21)])
 mesh('stand collar',grid(colrows,False),lambda p,i:violet if i//21<4 else grape,armw)
 mesh('collar lining',grid([rows[-1][:],[(V(p)*.81+V((0,0,1422))*.19) for p in rows[-1]]],False),rib,armw,'Canvas')
 tube('collar piping',colrows[3],4.2,orchid,armw,'Satin',7,1)
 tube('collar edge',[r[0] for r in colrows[:4]],5.1,orchid,armw,'Satin')
 return rows,edge



