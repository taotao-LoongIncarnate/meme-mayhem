# Swept double knots. Each flight has a sculpted ridge, darker split and picked-out filament.
mint='1eaf79';sea='0d604c';pine='072e30';foam='abf4c5'
def lock(path,width,axis,c=mint,w='head',thick=.57,line=True,sub=3,n=12):
 points=samples(path,sub)
 rows=[]
 for i,p in enumerate(points):
  t=i/(len(points)-1)
  d=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
  u=V(axis(t) if callable(axis) else axis)
  a=d.cross(u).normalized()
  b=a.cross(d)
  r=max(.38,interp(width,t))
  def around(theta):
   return p+r*(a*cos(theta)+b*thick*sin(theta)*(1+.046*sin(7*theta+2*t)))
  rows.append([around(j*tau/n) for j in range(n)])

 def paint(p,i):
  t=(i//n)/(len(points)-1);f=sin(t*pi)**.55
  a=i%n*tau/n
  base=mix(pine,c,.12+.83*f)
  return mix(base,foam,.15*g((a-1.32+.22*t)/.37)*g((t-.48)/.25))*(.69+.28*sin(a)+.12*cos(a*5))
 mesh('sweep',grid(rows,True,True),paint,w)

def knot(s):
 w='hair'+tags(s)
 ax=V((s*.77,.24,.59 if s>0 else .46)).normalized()
 b=ax.cross(-Y).normalized();f=b.cross(ax)
 o=V((s*146,26,1792))
 tube('coil tie',[o-ax*13,o,o+ax*15,o+ax*26],[58,62,65,52],'251933',w,'Canvas',24,2)
 tube('brass piping',[o+ax*3+62*(cos(a*pi/14)*b+sin(a*pi/14)*f) for a in range(28)],2.2,gold,w,'Alloy',6,1,loop=True)
 ball('gather',o+ax*102,(88,88,89),'237464',w,n=20,l=13,basis=(b,f,ax))
 for i in range(10):
  a=i*tau/10
  def radial(t):return b*cos(a+t)+f*sin(a+t)
  h=108+12*sin(i*4+s)
  z=1+.17*cos(5*i+s)
  path=[o+ax*d+radial(k)*r for d,k,r in [(8,-.23,28),(42,-.22,69),(h,-.03,92*z),(145,.32,81*z),(179,.58,52*z),(192,.94,17),(184,1.26,-6)]]
  lock(path,[11,38,45,41,29,13,.6],lambda t:radial(t*1.51-.43),mix(sea,mint,.39+.29*sin(5*i)),w,.56,i%2==0,3,11)
  if i%3==0:
   tube('flyaway',[o+ax*d+radial(k)*r for d,k,r in [(61,-.23,70),(h,.06,117*z),(174,.41,92*z),(195,.9,55*z),(184,1.2,25)]],[2,4,3,1,.07],mint,w,sub=3)
  if i%2==0 or i==3:
   a+=.27
   spread=14*sin(5*i+s)
   out=210+10*cos(i*3)
   path=[o+ax*d+radial(k)*r for d,k,r in [(19,-.66,41),(49,-.64,86),(99,-.44,105+spread),(157,-.1,105+spread),(out-7,.22,76+spread),(out+3,.48,63+spread),(out-6,.61,42+spread)]]
   lock(path,[9,21,27,27,13,6,.25],lambda t:radial(t*1.35-.68),mix(sea,mint,.6+.31*sin(i*3.3)),w,.49,True,4,11)
   tube('whip',[p+radial((k/6)*1.32-.75)*(7+8*sin(k*pi/6)) for k,p in enumerate(path)],[1,2.6,3.2,2.7,1.7,.7,.1],mint,w,n=5,sub=3)
 # Varied loose curls sweep across the ball of gathered hair, then flick away.
 for i in range(7):
  a=tau*i/7+.19*s
  bend=.75+.29*cos(i*2.7)
  height=13*cos(i*2.51+s)
  shape=[(26,-.56,35),(74,-.52,97),(128,-.23,112+height),(176,.15,91+height),(211,.58,69+height),(221,1.1,45+height),(213,1.67,32)]
  fringe=[o+ax*d+radial(t*bend)*r for d,t,r in shape]
  lock(fringe,[3,10,12+4*sin(i),8,5,2,.2],lambda t:radial(t*1.8-.63),mix(sea,mint,.67+.31*cos(3*i)),w,.56,False,3,7)
  if i%2 or i==0:
   tube('halo curl',[o+ax*(d+2)+radial(t*bend-.04)*(r+8+7*sin(k*pi/6)) for k,(d,t,r) in enumerate(shape)],[.22,1,2,1.7,1,.58,.08],mix(mint,foam,.32),w,n=4,sub=4)
 for i in range(3):
  a=tau*i/3+.5
  path=[o+ax*d+radial(k)*r for d,k,r in [(36,.23,44),(68,.27,85),(105,.54,110),(125,.92,121),(117,1.32,117),(96,1.61,108)]]
  tube('stray',path,[1.3,3,2.6,1.9,1,.1],mint,w,n=5,sub=4)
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
   tube('wisp',[(s*x,y,z) for x,y,z in [(137,52,1725),(177,49,1689),(204+k*6,42,1643),(208,18-k*12,1600),(181,10,1570+k*27)]],[3,5.4,3.4,1.7,.1],mint,n=6,sub=4)
  if s<0:
   lock([(-45,-161,1806),(-122,-163,1813),(-168,-143,1785),(-191,-122,1740),(-181,-114,1695)],[4,15,17,9,.5],-Y,mint)
   tube('wisp',[(-52,-155,1811),(-118,-184,1818),(-182,-166,1789),(-204,-153,1731),(-188,-129,1705)],[2,3,3,1,.15],mint,n=6,sub=4)
  axis=lambda t:(s*sin(t*pi*.65),-cos(t*pi*.65),.38)
  for j in range(5):
   a=j/4
   path=[(s*(9+20*a),-139+235*a,1793+52*sin(a*pi)),(s*61,-138+246*a,1824+50*sin(a*pi)-48*a),(s*124,-108+215*a,1820-92*a),(s*159,-48+146*a,1783-83*a),(s*152,21+53*a,1776)]
   lock(path,[16,44,39,29,7],(s*.55,2*a-1,.71),mix(mint,sea,.74*a),thick=.51)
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
  sweep([(-12,-142,1806),(46,-162,1805),(103,-139,1799),(149,-94,1766),(180,-47,1752)],[8,36,33,17,.4],mint)
  sweep([(7,-140,1806),(88,-119,1821),(147,-72,1793),(173,-15,1791)],[12,26,20,.2],mix(sea,mint,.7))
  sweep([(140,55,1757),(162,65,1700),(169,64,1644),(191,41,1600),(181,21,1578)],[18,20,17,8,.1],sea)
 lock([(-12,-141,1815),(-50,-174,1792),(-97,-181,1752),(-123,-173,1703),(-112,-162,1659)],[7,35,27,12,.01],-Y,mint,thick=.64,sub=4)
 lock([(-21,-151,1818),(-35,-188,1779),(-30,-190,1743),(-13,-184,1721)],[6,24,18,.1],-Y,'48ba8c',sub=4)
 lock([(-28,-147,1813),(10,-173,1784),(45,-163,1760),(55,-146,1741)],[16,21,12,.3],-Y,'23a075',sub=4)
 lock([(-26,-169,1812),(-89,-175,1805),(-145,-149,1762),(-163,-123,1709),(-151,-97,1685)],[8,24,21,8,.4],-Y,'36ba8f',sub=4)
 for path in [[(94,-167,1761),(118,-153,1770),(144,-123,1781)],[(108,-167,1791),(120,-153,1767),(134,-138,1748)]]:
  tube('X pin',path,[3.3,4.4,3.5],gold,m='Alloy',n=8,sub=4)
  for pt in [path[0],path[-1]]:ball('cap',pt,(3.7,3.7,3.7),champ,m='Alloy',n=7,l=4)






