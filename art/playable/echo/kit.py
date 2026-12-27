def hand(s):
 tag=tags(s)
 U,A,N=[V(v) for v in rig.axes(*B['hand'+tag][:2])]
 wrist=P['wrist'+tag]
 def F(x,y,z):return wrist+U*x+A*y+N*z
 grip='prop_socket.L'
 handbone='hand'+tag
 def palmw(p,i):
  y=(p-wrist).dot(A)
  if y<36:return two('forearm'+tag,handbone,smooth((y+34)/70))
  if s>0:return two(handbone,grip,.93*smooth((y-36)/68))
  return two(handbone,'fingers.R',.5*smooth((y-96)/28))
 def skin(p,i):
  y=(p-wrist).dot(A)
  return mix('f69472',peach,.3+.68*g((y-61)/45))
 rows=[]
 for y,rx,rz,z in [(-86,45,41,-1),(-61,41,37,0),(-26,33,30,0),(-1,29,26,0),(17,30,24,0),(39,40,25,0),(64,47,25,-1),(85,50,23,-1),(102,48,20,-1),(114,41,17,0),(120,20,10,0)]:
  row=[]
  for j in range(20):
   t=j*tau/20
   x=rx*sp(cos(t),.8);d=rz*sp(sin(t),.80)
   q=g((y-73)/44)*sat(d/15)
   d+=q*(6*g((x-26)/13)-4*g(x/18)+2*g((x+30)/12))
   if s<0:row.append(F(x,y-9*g((x+35)/13)*smooth((y-65)/35),z+d))
   else:
    f=smooth((y-27)/88)
    row.append(F(x*(1-f*.48)+f*18,y+.2*x*f,d+f*6))
  rows.append(row)
 mesh('palm',grid(rows,True,True),skin,palmw,'Skin')
 def digit(name,ctrl,rad,w,nail,normal,tangent,pad=True):
  pts=[F(*q) for q in ctrl]
  def padcolour(p,i):
   t=i//10/(3*(len(pts)-1))
   if name=='grasp':
    return mix('d76e57',peach,.36+.61*sat(((p-wrist).dot(N)-57)/15)-.18*g((t-.59)/.053))
   return mix('f39778',peach,.74+.15*cos(i//10))
  tube(name,pts,rad,padcolour,w,'Skin',10,3)
  o=F(*nail)
  a,b=V(tangent),V(normal)
  def world(v):return (v.x*U+v.y*A+v.z*N).normalized()
  a=world(a);b=world(b)
  ball('nail',o,(6.3,8.2,1.7),'ffc4ae',w,'Satin',10,5,(a.cross(b),a,b),.75)
 if s<0:
  for i,(x,dx,y,h) in enumerate([(34,18,105,86),(11,4,108,97),(-12,-10,105,91),(-33,-23,98,72)]):
   ph=[(x+dx*t,y+h*t,z+i*.4) for t,z in [(-.14,1),(.08,0),(.39,-1),(.62,1),(.84,5),(1,8),(1.05,9)]]
   w=lambda p,i:two(handbone,'fingers.R',smooth(((p-wrist).dot(A)-y+8)/38))
   rad=[13,12.4,11.2,10.1,9.6,7,.25]
   digit('phalanges',ph,[a*(.88 if i==3 else 1) for a in rad],w,(x+dx*.88,y+h*.89,-3+i*.35),(0,.21,-1),(dx/h,1,.21))
   for t,z in [(.39,9.8),(.66,12.1)]:
    tube('palmar crease',[F(x+dx*t+k,y+t*h+sin(k*.27),z+i*.4-.036*k*k) for k in [-7,-4,1,5,7]],[.1,.7,.76,.55,.1],'d58061',w,'Skin',4,1)
  w=lambda p,i:two(handbone,'thumb.R',smooth(((p-wrist).dot(U)-21)/42))
  digit('thenar + thumb',[(14,39,1),(27,52,7),(48,66,16),(68,85,21),(85,98,24),(96,106,25),(101,109,25)],[19,22,17,14,12,9,.45],w,(86,91,16),(.32,-.65,-.72),(.82,.58,0))
  for path in [[(-37,92,14),(-23,86,20),(0,87,19),(19,90,23),(33,97,16)],[(-34,68,17),(-15,72,19),(1,75,20),(12,78,23)],[(32,79,22),(13,67,23),(7,51,23),(14,32,25)]]:
   tube('life line',[F(*p) for p in path],[.06,.84,.79,.2],'dc8869',palmw,'Skin',5,2)
 else:
  # Finger pads lie on the display's outward face. The thumb braces its reverse.
  for i,(yy,end) in enumerate([(130,-36),(107,-54),(84,-46),(63,-24)]):
   arc=[5,1,-1,-5][i]
   h=yy+arc
   mid=end*.48+4
   ph=[(12,yy-21,1),(25,yy-12,12),(31,yy-5,32),(26,yy-2,52),(14,yy+1,61),(1,yy+2,64),(mid,h+1,64),(end+13,h,61),(end+5,h-1,60),(end,h-2,59),(end-3,h-2,59)]
   gw={grip:.965,'fingers.L':.035}
   f=[.96,1,.96,.88][i]
   digit('grasp',ph,[r*f for r in [15,15,12,13,11.8,10.5,11.4,9.7,9.1,6,.4]],gw,(end+9,h-.5,60.5+f*9.6),(-.1,0,1),(-1,-.08,-.1))
   for x0,y0,z0,r in [(mid,h+1,64,11.2),(12,yy+1,61,11.8)]:
    for dx in [-1.6,1.6]:
     tube('knuckle',[F(x0+dx+.04*k*k,y0+k,z0+r*f-.046*k*k+.2) for k in [-6,-3,0,3,6]],[.06,.43,.51,.5,.06],'cf775e',gw,'Skin',4,1)
  digit('counter thumb',[(-5,38,3),(-19,53,9),(-31,71,11),(-45,87,15),(-62,102,16),(-69,107,16)],[18,18,15,13,10,.1],{grip:.88,'thumb.L':.12},(-56,98,5),(0,0,-1),(-.7,.7,0))
  tablet(U,A,N)
def tablet(u,a,n):
 o=P['prop_socket.L']-u*133+a*8
 w='prop_socket.L'
 def pt(x,y,z):return o+u*x+a*y+n*z
 for z,width,h,d,r,c,m in [(0,287,238,20,21,'282238','Satin'),(2,289,239,8,21,'7d7289','Alloy'),(6,286,237,10,21,'28263c','Satin'),(-10,271,221,2,15,'152037','Enamel')]:
  panel('slate',pt(0,0,z),u,a,width,h,d,r,c,w,m,segments=6)
 for x in [-117,117]:
  for y in [-91,91]:
   ball('torx',pt(x,y,11),(5.3,5.3,1.9),black,w,'Alloy',9,4,(u,a,n))
   tube('slot',[pt(x-2,y-2,13),pt(x+2,y+2,13)],.69,trim,w,'Alloy',4,1)
 # continuous cast arrow, chip + spanner inlay, worn edges
 cyan='1efaff'
 rows=[]
 for j in range(37):
  t=3.86+4.27*j/36
  rows.append([pt(-4+cos(t)*r*1.21,4+sin(t)*r,z) for r,z in [(40,11),(58,11),(58,14),(40,14)]])
 mesh('undo',grid(rows,True,True),cyan,w,'Signal')
 p=[(-50,47),(1,78),(-2,17)]
 mesh('arrow',grid([[pt(x,y,z) for x,y in p] for z in [11,14]],True,True),cyan,w,'Signal')
 for size,z,c in [(48,12,gold),(36,14,coal),(28,16,trim)]:
  panel('chip',pt(-88,-62,z),u,a,size,size,3,5,c,w,'Alloy',segments=2)
 for side in [-1,1]:
  for i in range(-2,3):
   for x,y,dx,dy in [(-88+i*9,-62,0,side),(-88,-62+i*9,side,0)]:
    tube('pins',[pt(x+dx*22,y+dy*22,13),pt(x+dx*31,y+dy*31,13)],2.45,gold,w,'Alloy',5,1)
 tube('spanner',[pt(70,44,13),pt(95,69,13)],6,gold,w,'Alloy',7,1)
 tube('jaw wrench',[pt(100+13*cos(i*.24+1.57),72+13*sin(i*.24+1.57),13) for i in range(21)],5,gold,w,'Alloy',7,1)
 for x,y in [(-111,110),(-140,51),(83,-112),(72,113),(-70,-111)]:
  tube('nick',[pt(x,y,11),pt(x+3,y+2,11),pt(x+9,y+2,11)],[.06,.87,.01],'b2a0aa',w,'Alloy',4,2)
 for i in range(6):
  panel('readout',pt(-49,-66+22*i,-12),u,a,103+19*(i%3),5,1,1,acid if i%2 else '475479',w,'Satin',segments=1)

def details(s,rows,edge):
 shoe(s);hand(s)
 # Fitted welt pocket aligns with the actual biased front panels
 path=[]
 for k in [8,7,6,5]:
  row=rows[k];j=(8-k)*.89+1.2
  path.append(row[int(j)].lerp(row[int(j)+1],j%1)+V((s*3,-4,0)))
 up=V((s*.65,-.75,0))
 tube('pocket facing',path,6,grape,armw,'Canvas',8,3,up,3.2)
 tube('pocket tape',[v+up*6 for v in path],4.2,acid,armw,'Canvas',8,3,up,3.7)
 for v in [path[0],path[-1]]:
  ball('snap',v+up*11,(6,5,6),gold,armw,'Alloy',8,4)
 # gusseted cargo
 u=V((.74,s*.675,0));n=u.cross(Z);o=V((s*252,-130,685))
 def bend(p,x,y,z):return p-n*(x*x/374+y*y/1320)+n*2.3*sin(x/12+y/38)
 for off,h,w,d,c in [(0,242,169,38,coal),(0,222,152,54,ash)]:
  panel('bellows',o,u,Z,w,h,d,13,c,legw,bend=bend)
 for t in [-1,1]:
  tube('pleat',[bend(o+u*t*34+Z*y+n*28,34*t,y,25) for y in range(-101,100,25)],3.3,coal,legw,'Canvas',6,2)
  tube('pocket seam',[bend(o+u*t*62+Z*y+n*28,62*t,y,25) for y in range(-101,100,25)],1.6,trim,legw,'Canvas',5,2)
 panel('flap',o+Z*82+n*26,u,Z,176,77,19,11,'423a4b',legw,bend=lambda p,x,y,z:bend(p,x,y+82,z))
 tube('pocket lip',[bend(o+u*x+Z*50+n*36,x,50,30) for x in range(-80,81,20)],2.3,trim,legw,'Canvas',5)
 ball('pocket stud',o+Z*68+n*34,(8,8,8),black,legw,'Alloy',8,4)
 # Curved patch follows the posterior seat and shares its skinning falloff.
 def pocket(u,v,extra=0):
  x=(115+u*56)*(1-.06*v)
  z=944-v*111-17*(1-abs(u))*v**4
  a=math.asin(x/(242+18*v))
  y=8+(166+13*sin(v*pi*.86))*cos(a)
  return V((s*x,y+12+extra,z))
 patch=[[pocket(j/4,i/6) for j in range(-4,5)] for i in range(7)]
 mesh('seat pocket',grid(patch,False),'363045',legw,'Canvas')
 border=patch[0][:-1]+[row[-1] for row in patch[:-1]]+patch[-1][:0:-1]+[row[0] for row in patch[:0:-1]]
 mesh('seat gusset',grid([border,[p-26*Y for p in border]]),coal,legw,'Canvas')
 for j in [-1,1]:
  tube('seat welt',[pocket(j,i/6,1) for i in range(7)],2,trim,legw,'Canvas',5,1)
 for j in [0,1]:
  tube('seat welt',[pocket(i/4,j,1) for i in range(-4,5)],3 if j==0 else 2,trim,legw,'Canvas',5,1)
 if s<0:
  panel('buckle',(0,-156,1006),X,Z,59,35,12,7,'b3926d','pelvis','Alloy')
  panel('leather',(0,-162,1006),X,Z,43,21,4,4,coal,'pelvis')
  a=edge[2]-Y*7
  panel('slider',a,X,Z,24,27,16,5,silver,spine,'Alloy')
  tube('pull',[a+V((11*cos(i*pi/9),-9,-18+19*sin(i*pi/9))) for i in range(18)],3.5,silver,spine,'Alloy',6,1,loop=True)
  o=a+V((4,-59,-74))
  def swing(p,i):
   k=smooth((933-p.z)/93)
   return two('pelvis','thigh.R',k*.41)
  lift=(0,.68,.73)
  for dx in [-6,6]:
   tube('zip web loop',[a+V((dx,-8,-26)),a+V((dx,-17,-32)),o+V(lift)*42+X*dx],3.1,'b94cde',swing,'Canvas',6,3)
  panel('tag',o,X,lift,39,99,11,4,orchid,swing,'Canvas')
  panel('tag ink',o-Y*6,X,lift,21,82,2,2,silver,swing)
  for j in [-3,-2,0,2,3]:
   tube('tag bars',[o+V((x,-9+j*7,j*7)) for x in [-6,6]],1.75,rib,swing,'Canvas',4,1)

def panel(name,o,u,v,width,height,depth,r,c,w,m='Canvas',bend=None,segments=3):
 u=V(u).normalized();v=V(v).normalized()
 h=u.cross(v).normalized();v=h.cross(u)
 r=min(width/2-.1,height/2-.1,r)
 b=min(r*.66,depth*.42)
 rows=[]
 for z,cut in [(-depth/2,b),(-depth/2+b,0),(depth/2-b,0),(depth/2-b*.3,b*.3),(depth/2,b),(depth/2,b+.38*(min(width,height)/2-b))]:
  row=[]
  for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
   for j in range(segments+1):
    a=(i+j/segments)*pi/2;k=max(.1,r-cut)
    x=sx*(width/2-max(cut+.1,r))+k*cos(a)
    y=sy*(height/2-max(cut+.1,r))+k*sin(a)
    p=V(o)+x*u+y*v+z*h
    row.append(bend(p,x,y,z) if bend else p)
  rows.append(row)
 return mesh(name,grid(rows,True,True),c,w,m)
def shoe(s):
 t=tags(s)
 def W(p,i):return two('foot'+t,'toe'+t,smooth((-p.y-126)/90))
 def loc(x,y,z):return V((s*(185+x),y,z))
 def sole(z,x,f,b,roll=0):
  row=[]
  for i in range(32):
   a=i*tau/32
   u=sp(sin(a),.74);v=sp(cos(a),.74)
   y=(b-f)*.5-v*(b+f)*.5
   k=x*(.93+.08*sin(v*3)+.06*v)
   row.append(loc(k*u-6*v,y,z+roll*max(v,0)**7))
  return row
 for name,c,levels in [
 ('rubber','decdd1',[(0,79,241,87,8.5),(4,85,248,92,5),(11,86,250,92,5),(25,86,250,92,6),(39,85,246,90,6),(43,79,242,88,6)]),
 ('foxing',milk,[(27,86,250,92,6),(32,87,250,92,6),(39,86,248,90,6),(45,80,244,87,6)]),
 ('pinstripe',rib,[(18,86,250,92,6),(20,87,251,93,6),(23,87,251,93,6)]),
 ('hi-top','653299',[(35,80,242,86,6),(65,78,231,83,5),(77,74,213,81,6),(89,72,181,78,4),(105,68,123,76,3),(123,67,78,74,0),(146,66,71,72,0),(158,68,71,73,0),(163,62,65,66,0),(160,49,53,56,0)]),
 ('cuff piping','b982d6',[(148,66,72,72,0),(154,69,73,74,0),(159,68,72,73,0)])]:
  rows=[sole(*l) for l in levels]
  mesh(name,grid(rows,True,True),c,W,'Canvas' if name=='hi-top' else 'Satin')
 rows=[[row[i%32]+V((s*2.5*sin(i*pi/16),-3,1.8)) for i in range(-7,8)] for row in [sole(*l) for l in [(39,80,245,87,6),(65,79,232,83,4),(78,75,215,79,6),(88,65,186,36,5),(91,51,167,-37,4),(90,39,141,-64,4)]]]
 mesh('toe bumper',grid(rows,False),milk,W,'Satin')
 path=[(-170,93),(-145,99),(-119,111),(-95,125),(-80,144),(-72,163)]
 tongue=[[loc(x,y+9*(x/40)**2,z-6*(x/40)**2) for x in range(-40,41,10)] for y,z in path+[(-63,174)]]
 mesh('tongue',grid(tongue,False),violet,W,'Canvas')
 for sign in [-1,1]:
  tube('binding',[loc(sign*45,y+7,z-6) for y,z in path],4.8,'a65ac0',W,'Satin',6,2)
  for i,(y,z) in enumerate(path[:-1]):
   a=loc(34*sign,y,z)
   ball('eyelet',a,(7,6,6),champ,W,'Alloy',n=8,l=5)
   y2,z2=path[i+1]
   b=loc(-sign*34,y2,z2)
   tube('laces',[a,(a+b)/2+V((0,-6,10+sign*3)),b],4.4,milk,W,'Canvas',6,2)
  tube('bow',[loc(x*sign,y,z) for x,y,z in [(0,-87,141),(31,-101,159),(55,-99,155),(46,-100,140),(4,-89,138),(30,-121,126),(53,-136,100)]],4.4,milk,W,'Canvas',6,3)
 tube('bottom lace',[loc(-34,-170,92),loc(0,-174,99),loc(34,-170,92)],4.7,milk,W,'Canvas')
 tube('heel seam',[loc(0,y,z) for y,z in [(86,43),(81,78),(75,109),(74,156)]],4,'9650b3',W)
 for y in [-106,-86]:ball('vent',loc(78,y,61),(3.7,5,5),gold,W,'Alloy',n=8,l=4)







