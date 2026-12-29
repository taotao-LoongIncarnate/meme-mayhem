"""Continuous hand skins in the shared local wrist basis, millimetres.
A wrist loop branches through a four-row thenar opening. Five shared saddle
edges at the distal end turn the metacarpals into four separate 16-edge rings.
"""
def hand(s):
 tag=tags(s)
 U,A,N=[V(v) for v in rig.axes(*B['hand'+tag][:2])]
 wrist=P['wrist'+tag]
 left=s>0
 grip='prop_socket.L'
 handbone='hand'+tag
 front=(P[grip]-wrist).dot(N)+11 if left else 0
 back=front-22
 def F(p):return wrist+U*p[0]+A*p[1]+N*p[2]
 pts=[];fs=[];wt=[];dye=[];blend={};nails=[]
 def pt(p,w,c=peach,f=0):
  i=len(pts)
  pts.append(V(p));wt.append(w);dye.append(col(c))
  if f:blend[i]=f
  return i
 def bridge(a,b):
  assert len(a)==len(b)
  for i in range(len(a)):
   j=(i+1)%len(a)
   fs.append((a[i],a[j],b[j],b[i]))
 def palmweight(y,h):
  if y<25:return two('forearm'+tag,handbone,smooth((y+28)/52))
  if left:return two(handbone,grip,smooth((h-.06)/.91))
  return handbone
 def palmvertex(x,y,z,h,lo=0):
  c=mix('db7860',peach,.67+.25*sat((z+6)/22)-lo)
  return pt((x,y,z),palmweight(y,h),c,.38 if h>.08 else .22)
 # Transverse sections. A dorsal arch, hollow centre and pad on each side.
 palm=[]
 def xyz(r,d,h,j):
  # j is the raw station; h spans palm only. r and d lie in [-1,1].
  if h<=0:
   width,dep,y=[(44,39,-84),(42,36,-53),(37,30,-26),(33,26,-8),(33,25,0)][j]
   # Radius in the lined part of the cuff stays within its 44 mm opening.
   factor=1+smooth((7-y)/55)*(1/sqrt(r*r+d*d)-1)
   return (width*r*factor,y,dep*d*factor)
  if not left:
   wid=interp([33,35,41,47,51,52,51],h)
   x=r*wid+2.1*sin(pi*h)
   y=h*(111+4*r-10*r*r)+3*sin(pi*h)*r
   y-=smooth((h-.43)/.53)*(8*g((r+.78)/.40)+2.3*g((r+.12)/.29))
   y+=5.5*g((h-.66)/.22)*smooth((r-.62)/.39)
   zbase=1.6-3*r*r-4*r*g((h-.71)/.23)
   d0=interp([25,24,22,20,17,15,13.5],h)
   # Heel, thenar, hypothenar; tissue moves into MCP pads toward the fingers.
   pos=g((h-.49)/.27)*(14.9*g((r-.56+.17*sin(h*pi))/.40)+8.6*g((r+.62)/.37)-7*g((r+.085)/.41))
   pos+=11.5*g((h-.43)/.21)*smooth((r-.57)/.37)
   pos+=g((h-.842+.037*r)/.09)*(5.6-2.4*cos(r*4*pi))
   pos-=4*g((h-.70-.06*r+.051*r*r)/.055)
   pos-=5*g((r-.045-.38*(h-.44)**2)/.098)*g((h-.5)/.25)
   pos-=2*g((h-.71+.13*r)/.035)
   neg=g((h-.7)/.32)*(4*(1-r*r)-3.65*cos(4*pi*r))
   # Depress web valleys toward the ulnar side. Fingertips are never welded.
   valley=(1+cos(r*4*pi))*.5
   y+=smooth((h-.83)/.17)*(4.1-9*valley-2.6*abs(r))
   k=d0+(pos if d>0 else neg)
   z=zbase*h+d*(k-3.9*valley*smooth((h-.86)/.14))
   return x,y,z
  # Closed grip. Continuous rotation into the spine of the tablet. Pads stay
  # behind the back plane until clear of the rounded right edge.
  valley=(1+cos(r*4*pi))*.5
  y1=96-48*r
  mid=interp([33,35,38,40,39,34,26,17,6,0],h)
  x0=interp([0,-2,-4,-5,-4,0,6,14,23,28],h)
  y0=interp([0,11,23,36,48,60,71,81,90,96],h)
  skew=interp([0,3,8,15,21,28,34,40,45,48],h)
  y=y0-r*skew
  x=x0+mid*r
  z0=interp([0,-1,-2,-3,-4,-4,-.7,5,14,26],h)
  z0+=smooth((h-.82)/.18)*(3-7*valley)
  turn=smooth((h-.51)/.49)
  thick=interp([25,24,23,22,20,18,16,15,14,13],h)
  pad=6.3*g((r+.63)/.4)*g((h-.5)/.28)+3.2*g((r-.65)/.37)*g((h-.55)/.22)-3*g((r-.1)/.5)*g((h-.55)/.36)
  thick+=(pad if d>0 else 1.6*g((h-.65)/.28)*(1-.7*cos(4*pi*r)))
  x-=d*turn*(thick-2.2*valley*turn)
  x-=max(d,0)*7.6*g((h-.57)/.175)*smooth((r-.14)/.60)
  z=z0+d*thick*(1-turn)
  z-=smooth((h-.65)/.29)*smooth((r-.3)/.6)*2
  return x,y,z
 # A rounded rectangular contour, 16 spans across and 4 deep on each edge.
 for j,h in enumerate([0]*5+[.11,.21,.32,.43,.54,.65,.74,.82,.89,.95,1.]):
  loop=[]
  for i in range(40):
   r=(i/8-1) if i<=16 else (1 if i<20 else ((28-i)/8 if i<=36 else -1))
   d=1 if i<=16 else (1-(i-16)/2 if i<20 else (-1 if i<=36 else -1+(i-36)/2))
   r*=1-.073*d*d*abs(r)**4
   d*=1-.27*abs(r)**4
   loop.append(palmvertex(*xyz(r,d,h,j),h,.11 if abs(d)<.20 else 0))
  if palm:
   for i in range(40):
    # The thumb departs through a side aperture four bands long.
    if 6<=j-1<10 and ((not left and 16<=i<20) or (left and 36<=i<40)):continue
    k=(i+1)%40
    fs.append((palm[-1][i],palm[-1][k],loop[k],loop[i]))
  else:fs.append(tuple(reversed(loop)))
  palm.append(loop)
 last=palm[-1]
 web=[]
 for i in range(5):
  j=i*4
  if i==0:line=[last[k] for k in (0,39,38,37,36)]
  elif i==4:line=last[16:21]
  else:
   a,b=last[j],last[36-j]
   line=[a]
   for d in [.25,.50,.75]:
    p=pts[a].lerp(pts[b],d)
    if left:p.z-=2.1*sin(pi*d)
    else:p.y-=2.1*sin(pi*d)
    line.append(pt(p,grip if left else handbone,'ef8962',.50))
   line.append(b)
  web.append(line)
 if left:
  thumb=[palm[k][0] for k in range(6,11)]+[palm[10][i] for i in [39,38,37]]+[palm[k][36] for k in range(10,5,-1)]+[palm[6][i] for i in [37,38,39]]
 else:
  thumb=[palm[k][16] for k in range(10,5,-1)]+palm[6][17:20]+[palm[k][20] for k in range(6,11)]+palm[10][19:16:-1]
 def skinweight(kind,t):
  if left:
   if kind=='thumb':return two(handbone,grip,smooth(.53+2.7*t))
   return grip
  return two(handbone,('thumb' if kind=='thumb' else 'fingers')+tag,smooth((t+.13)/.52))
 def digit(start,kind,curve,radii,depths,pole,pressure=None):
  # The digits have separate centrelines and asymmetric sides, not a circular profile.
  controls=[V(q) for q in curve]
  L=len(controls)
  def center(f):return interp(controls,f)
  def orientation(t):
   T=(center(t+.003)-center(t-.003)).normalized()
   D=pole(t).cross(T).normalized()
   B=T.cross(D).normalized()
   return B,D,T
  prev=start
  assert len(start)==16
  stations=[]
  for i in range(L-1):
   stations +=[i/(L-1),(i+.5)/(L-1)]
  stations.append(1)
  def profile(t,q):
   b,d,T=orientation(t)
   c=center(t)
   w,z=interp(radii,t),interp(depths,t)
   broad=.90-.22*smooth((t-.51)/.29)
   x=sp(sin(q),broad);v=sp(cos(q),broad)
   x*=1+.055*v
   # Tapered palmar flexion creases fit between PIP and DIP pads.
   if kind=='finger':
    v-=max(0,v)**2*(.095*g((t-.404+.025*x)/.045)+.069*g((t-.652-.01*x)/.039))
   # Slightly flatter dorsal nail bed, teardrop pads and tendinous side walls.
   v*=1-.068*max(0,-v)*smooth((t-.54)/.16)
   p=c+b*(x*w)+d*(v*z)
   if pressure:p=pressure(p,t,x,v)
   return p
  for index,t in enumerate(stations):
   nxt=[]
   for j in range(16):
    q=(j-2)*tau/16
    p=profile(t,q)
    if index==0:p=pts[start[j]].lerp(p,.69)
    # Warm contact and darker sidewalls describe the change in plane.
    a=cos(q)
    pigment=.53+.32*abs(a)+.13*a+.14*g((t-.51)/.18)
    if kind=='bearing':pigment-=.37*max(0,-a)*(g((t-.32+.024*sin(q))/.052)+g((t-.529)/.049))
    if kind=='finger':pigment-=.3*max(0,a)*(g((t-.40+.02*sin(q))/.045)+g((t-.65)/.036))
    c=mix('de7658',peach,pigment)
    nxt.append(pt(p,skinweight(kind,t),c,.49 if index<3 else (.23 if t<.49 else 0)))
   bridge(prev,nxt);prev=nxt
  end=pt(center(1)+orientation(1)[2]*.46,skinweight(kind,1),peach)
  fs.extend([(prev[i],prev[(i+1)%16],end) for i in range(16)])
  # The nail follows the same curved dorsal surface, with a cuticle return.
  rows=[]
  for j in range(7):
   q=j/6
   row=[]
   for i in range(7):
    x=(i/3-1)*(.60-.235*(2*q-1)**4)
    t=.662+.275*q+(.08-.131*q)*x*x
    b,d,T=orientation(t)
    p=profile(t,pi+math.asin(x))
    row.append(F(p-d*(.16+.57*(1-x*x)*sin(q*pi))))
   rows.append(row)
  nails.append((rows,skinweight(kind,.8)))

 for k in range(4):
  j=k*4
  start=last[j:j+5]+web[k+1][1:4]+last[32-j:37-j]+web[k][3:0:-1]
  if not left:
   x,y,L,bias,scale=[(-35.8,100,65,-21,.83),(-12,114,81,-8,.955),(12.4,119,87,5,1.00),(36.5,115,77,19,.99)][k]
   # MCP, PIP and DIP positions are staggered. Distal phalanges curl slightly inward.
   path=[]
   for t,z in [(0,0),(.16,-1.1),(.37,-1.5),(.45,-.7),(.53,.3),(.68,2.4),(.74,3.7),(.83,6),(.92,8.5),(.976,10.5),(1,11)]:
    v=x+bias*t+(.2 if k==3 else -.6)*sin(pi*t)
    path.append((v,y+t*L,z+1.2*(3-k)))
   w=[11.6,10.45,9.78,10.7,10,9.1,9.55,8.95,8.25,5.3,1.2]
   dep=[12.7,10.86,10.3,11.2,9.84,9.2,9.45,9,8.3,5.1,1.32]
   digit(start,'finger',path,[v*scale for v in w],[v*scale for v in dep],lambda t:V((1,0,(k-1.5)*.067)))
  else:
   # Left hand. Shared socket follows the device exactly along the bearing pads.
   y,end,slant,f,gap=[(132.2,-39,5.8,.96,.38),(108.5,-55,1.6,1,.001),(84,-47,-.8,.96,.001),(60.8,-31,-3.5,.83,.93)][k]
   travel=abs(end)
   path=[(27.5,y,33),(28.9,y+.3,41),(26.3,y+.6,51),(20.6,y+1,58),(12,y+1.1,61.3),
         (4,y+slant*.31,62),(-travel*.23,y+slant*.57,61.25),(-travel*.44,y+slant*.84,61.6),
         (end+15,y+slant,front+10*f+.1),(end+9,y+slant,front+9.3*f),(end+4,y+slant,front+9.2*f),(end+.88,y+slant,front+9.5*f),(end,y+slant,front+9.55*f)]
   if k==3:
    path[4:8]=[(12,y+.44,60.2),(5,y-.26,60.7),(-2,y-1.15,60.2),(-9,y-2.36,59.14)]
   # Knuckles turn at different heights over the same hard spine.
   for n in range(1,8):
    a,b,h=path[n]
    k1,k2=[(-1.7,.9),(.36,1.05),(-.4,-.9),(-1.1,-1.23)][k]
    path[n]=(a+k1*g((n-2.8)/1.62),b+k2*g((n-5)/2.0),h+(1.4+.72*k2)*g((n-3.75)/1.25)+1.04*g((n-6)/.64))
   w=[11.3,10.2,10.65,11.1,10.2,9.2,11,9.96,8.95,9.7,8.86,5.05,.95]
   d=[12.5,11.5,11.6,11,10.45,9.7,11.35,10.45,11.15,11.45,10.8,6,.96]
   def contact(p,t,x,v):
    if t>.38 and p.x<11:
     p.z=max(p.z,front+gap+max(0,.15*x*x+.0012*(p.x-end-9)**2-.046))
    return p
   digit(start,'bearing',path,[a*f for a in w],[a*f for a in d],lambda t:-Y,contact)
 if not left:
  path=[(54,52,8),(62,57,12),(67,65,15),(71,73,18),(75,80,21),(81,87,23),(85,92,25),(91,98,27),(97,104,28),(101,108,28.4),(102,109,28.6)]
  digit(thumb,'thumb',path,[17,16.1,14,14.8,13,12.6,13.4,12.4,10,6.4,1.2],[17,16,14.5,15,14,13,13.5,13,10.2,6.8,1.3],lambda t:V((.2+.26*sin(pi*t),-.87,.19-.66*t)))
 else:
  path=[(-49,53,1),(-56,58,5),(-60,65,8),(-60.5,72,12),(-61.5,80,13.6),(-63.4,88,14.1),(-67,95,14),(-73,101,15.76),(-80,104,15.9),(-86,105,15.6),(-89,105,15.3)]
  def oppose(p,t,x,v):
   if t>.25:p.z=min(p.z,back-.001-max(0,.15*x*x+.0012*(p.x+76)**2-.046))
   return p
  digit(thumb,'thumb',path,[17,16,14,14,13.4,14,13,12.9,11.7,8.4,1.4],[15,15,14.7,14.8,13.8,14.2,13.6,13.8,13.52,8.2,1.5],lambda t:V((.18+.58*sin(pi*t)+.36*g(t/.19),1,.10*(1-t))),oppose)
 # Blend only hand-built side transitions. The bearing planes, toe of the
 # fingertips and nail beds stay at the exact CAD dimensions specified above.
 adj=[set() for _ in pts]
 for face in fs:
  for i,j in zip(face,face[1:]+face[:1]):adj[i].add(j);adj[j].add(i)
 for _ in range(3):
  update={i:p.lerp(sum((pts[j] for j in adj[i]),V((0,0,0)))/len(adj[i]),blend[i]) for i,p in enumerate(pts) if i in blend and adj[i]}
  for i,p in update.items():pts[i]=p
 # Round over the shared saddle with three points on each side. The central
 # edge remains continuous skin while the lateral walls diverge independently.
 extra={}
 for line in web[1:4]:
  for j in range(4):
   a,b=line[j:j+2]
   extra[(a,b)]=extra[(b,a)]=set(line[1:-1])
 ledges={}
 old=fs;fs=[]
 for face in old:
  if tuple(face[:2]) not in extra:
   fs.append(face);continue
  a,b,c,d=face
  def edgepoint(i,j):
   if i not in extra[(a,b)]:return i
   key=(i,j)
   if key not in ledges:
    u=pts[i];v=pts[j]
    side=(-Y if left else X)
    inward=1 if side.dot((pts[c]+pts[d]-pts[a]-pts[b]))>0 else -1
    p=u.lerp(v,.19)+side*(inward*1.16)
    ledges[key]=pt(p,wt[i],mix(dye[i],dye[j],.35))
   return ledges[key]
  e,f=edgepoint(a,d),edgepoint(b,c)
  fs.append(tuple(dict.fromkeys([a,b,f,e])))
  fs.append((e,f,c,d))
 # The thumb hole leaves unused vertices in the grid. Compact all attributes together.
 live=sorted(set(j for face in fs for j in face))
 remap={i:j for j,i in enumerate(live)}
 mesh('Palmar arch'+tag,([F(pts[i]) for i in live],[tuple(remap[j] for j in face) for face in fs]),lambda p,i:dye[live[i]],lambda p,i:wt[live[i]],'Skin')
 for rows,w in nails:
  mesh('keratin'+tag,grid(rows,False),lambda p,i:mix('e38c7a','ffcab4',.45+.47*sat(i/39)) if i<42 else 'ffdec8',w,'Satin')
 if left:tablet(U,A,N)









