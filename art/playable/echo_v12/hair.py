# Swept double knots. Each flight has a sculpted ridge, darker split and picked-out filament.
mint='1eaf79';sea='0d604c';pine='072e30';foam='abf4c5'
def lock(path,width,axis,c=mint,w='head',thick=.57,line=True,sub=3,n=12):
 points=samples(path,sub)
 n=min(n,10 if max(width)>23 else 8)
 prev=None
 rows=[]
 for i,p in enumerate(points):
  t=i/(len(points)-1)
  d=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
  u=V(axis(t) if callable(axis) else axis)
  a=d.cross(u).normalized()
  if prev is not None:
   transported=(prev-d*d.dot(prev)).normalized()
   if a.dot(transported)<0:a=-a
   a=transported.lerp(a,.46).normalized()
  prev=a
  b=a.cross(d)
  r=max(.86,interp(width,t))
  if 0<i<len(points)-1:
   # Keep the ellipse within the local radius of curvature.
   left=p-points[i-1];right=points[i+1]-p
   bend=(right.normalized()-left.normalized()).length
   if bend>.06:
    cap=(left.length+right.length)*.47/bend
    r=min(r,max(.80*r,cap))
  def around(theta):
   return p+r*(a*cos(theta)+b*thick*sin(theta)*(1+.032*sin(4*theta+.92*t)))
  rows.append([around(j*tau/n) for j in range(n)])

 def paint(p,i):
  t=(i//n)/(len(points)-1);f=sin(t*pi)**.55
  a=i%n*tau/n
  base=mix(pine,c,.05+.87*f)
  return mix(base,foam,(.045+.078*g((t-.51)/.17))*g((a-1.23+.26*t)/.42))*(.69+.30*sin(a)+.065*cos(a*4+t))
 # Replace tiny terminal caps and their sliver quads with a single shared tip.
 pts,faces=grid(rows[:-1],True)
 end=len(pts)
 pts.append(points[-1])
 faces.extend([(end-n+i,end-n+(i+1)%n,end) for i in range(n)])
 faces.append(tuple(reversed(range(n))))
 mesh('sweep',(pts,faces),paint,w)

def knot(s):
 w='hair'+tags(s)
 ax=V((s*.77,.26,.63 if s>0 else .51)).normalized()
 b=ax.cross(-Y).normalized();f=b.cross(ax)
 o=V((s*151,26,1794))
 tube('coil tie',[o-ax*15,o+ax*5,o+ax*20,o+ax*32],[57,64,66,53],'251933',w,'Canvas',20,2)
 tube('brass piping',[o+ax*6+64*(cos(a*pi/14)*b+sin(a*pi/14)*f) for a in range(28)],2,gold,w,'Alloy',5,1,loop=True)
 # Core fills the pole and shadow side. Outer ribbons spiral in a common direction.
 ball('gather',o+ax*117,(94,95,91),'155d4a',w,n=18,l=11,basis=(b,f,ax))
 def radial(a):return b*cos(a)+f*sin(a)
 for i in range(11):
  a=i*tau/11+s*.11
  k=sin(i*2.31+s)
  path=[o+ax*z+radial(a+d)*r for z,r,d in [(17,28,-.35),(57,77,-.25),(106,96+4*k,0),(158,89+6*k,.36),(194,62,.66),(210,30,1),(206,4,1.19)]]
  lock(path,[7,32,39,36,30,16,.65],lambda t:radial(a-.41+1.65*t),mix(sea,mint,.51+.24*k),w,.53,True,3,12)
 # Lift a secondary lock clear of the mass before narrowing the tip.
 for i in range(8):
  a=i*tau/8+(.12 if s>0 else .31)
  extra=sin(i*2.47+s)*12
  curl=cos(i*3.19+s)*13
  travel=[(24,23,-.9),(54,78,-.69),(102,112+extra*.36,-.43),(159,113+extra,-.09),(205+curl,88+extra,.31),(217+curl,61+extra,.64),(205+curl,40+extra,.84)]
  path=[o+ax*z+radial(a+d)*r for z,r,d in travel]
  lock(path,[5,19,28,27,15,6,.25],lambda t:radial(a-.97+1.89*t),mix(sea,mint,.62+.21*sin(2.4*i)),w,.47,True,4,10)
  if i in (1,6):
   # Tangential flyaway curves clear the surface for their entire visible section.
   path=[o+ax*z+radial(a+d-.11)*r for z,r,d in [(48,64,-.77),(90,113,-.55),(136,135+extra,-.24),(185,126+extra,.1),(228+curl,93+extra,.41),(222+curl,65+extra,.78)]]
   lock(path,[3.8,7.4,8,6.8,4.5,.84],lambda t:radial(a-.94+1.65*t),mix(mint,sea,.31),w,.69,False,4,9)
def hair():
 rows=[]
 for i in range(17):
  row=[]
  for j in range(48):
   a=tau*j/48
   t=.01+(1.65-.72*cos(a))*i/16
   row.append((173*sin(t)*sin(a),7-179*sin(t)*cos(a),1701+170*cos(t)))
  rows.append(row)
 mesh('coiffure',grid(rows,True,True),lambda p,i:mix(pine,sea,sat((p.z-1580)/246)))
 for s in [-1,1]:
  knot(s)
  for k in [0,1]:
   tube('wisp',[(s*x,y,z) for x,y,z in [(137,52,1725),(177,49,1689),(204+k*6,42,1643),(208,18-k*12,1600),(181,10,1570+k*27)]],[4,5.8,4.9,3.2,.5],mint,n=6,sub=4)
  if s<0:
   lock([(-45,-161,1806),(-122,-163,1813),(-168,-143,1785),(-191,-122,1740),(-181,-114,1695)],[4,15,17,9,.5],-Y,mint)
   lock([(-75,-155,1812),(-128,-171,1818),(-181,-158,1785),(-196,-138,1745),(-186,-129,1716)],[4,9,8,4,.52],-Y,sea,thick=.72,sub=5,n=9)
  axis=lambda t:(s*sin(t*pi*.65),-cos(t*pi*.65),.38)
  for j in range(5):
   a=j/4
   path=[(s*(9+20*a),-139+235*a,1793+52*sin(a*pi)),(s*61,-138+246*a,1824+50*sin(a*pi)-48*a),(s*117,-108+215*a,1828-44*a),(s*148,-48+132*a,1803-29*a),(s*(162+14*a),21+44*a,1786+6*a)]
   lock(path,[16,42,31,15,4],(s*.55,2*a-1,.71),mix(mint,sea,.74*a),thick=.51)
  # Parted back hair follows the vault all the way to the nape.
  for j in range(9):
   a=j/8+.017*sin(j*5+s)
   flow=[]
   for t in [0,.14,.33,.54,.75,1]:
    angle=(-.79+2.17*a)*(1-t**1.22)+.66*t**1.22-.15*sin(pi*t)
    az=(1.02-.46*abs(a-.47))*t+(.085+.07*a)*sin(t*pi)
    q=V((s*sin(az),cos(az)*cos(angle),cos(az)*sin(angle)))
    flow.append(V((q.x*176,6+q.y*181,1701+q.z*172)))
   axis_back=lambda t:(s*sin(t),cos(t)*cos((-.79+2.17*a)*(1-t)+t*.66),cos(t)*sin((-.79+2.17*a)*(1-t)+t*.66))
   lock(flow,[3,21,24,19,13,1],axis_back,mix(sea,mint,.32+.18*cos(j*5)),thick=.36,sub=2,n=8)
  def sweep(pts,size,c,th=.58):
   lock([(s*x,y,z) for x,y,z in pts],size,axis,c,thick=th,sub=4)
  sweep([(2,-131,1801),(68,-149,1795),(120,-117,1761),(145,-73,1706),(141,-49,1651)],[11,37,34,17,1],sea)
  sweep([(-12,-142,1806),(46,-162,1805),(103,-139,1799),(149,-94,1766),(180,-47,1752)],[8,36,34,20,.4],mint)
  sweep([(7,-140,1806),(88,-119,1821),(147,-72,1793),(173,-15,1791)],[12,26,20,.2],mix(sea,mint,.7))
  sweep([(140,55,1757),(162,65,1700),(169,64,1644),(191,41,1600),(181,21,1578)],[18,20,17,8,.1],sea)
 lock([(-12,-141,1815),(-50,-174,1792),(-97,-181,1752),(-123,-173,1703),(-112,-162,1659)],[7,35,27,12,.01],-Y,mint,thick=.64,sub=4)
 lock([(-21,-151,1818),(-35,-188,1779),(-30,-190,1743),(-13,-184,1721)],[7,26,19,.2],-Y,'48ba8c',sub=4)
 lock([(-28,-147,1813),(10,-173,1784),(45,-163,1760),(55,-146,1741)],[16,21,12,.3],-Y,'23a075',sub=4)
 lock([(-26,-169,1812),(-89,-175,1805),(-145,-149,1762),(-163,-123,1709),(-151,-97,1685)],[8,24,21,8,.4],-Y,'36ba8f',sub=4)
 for path in [[(94,-167,1761),(118,-153,1770),(144,-123,1781)],[(108,-167,1791),(120,-153,1767),(134,-138,1748)]]:
  tube('X pin',path,[3.3,4.4,3.5],gold,m='Alloy',n=8,sub=4)
  for pt in [path[0],path[-1]]:ball('cap',pt,(3.7,3.7,3.7),champ,m='Alloy',n=7,l=4)





