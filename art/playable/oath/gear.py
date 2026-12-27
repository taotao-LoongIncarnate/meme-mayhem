# Spring hammer: local high / away / axis, start at wrist
def wristframe(s):
    suf=side(s)
    axis=(A['palm'+suf]-A['wrist'+suf]).normalized()
    hi=(Z-axis*axis.z).normalized()
    front=axis.cross(hi)*s
    return A['wrist'+suf],frame(hi,-front,axis)
W,M=wristframe(1)
def punch(x,y,z):return W+M@V((x,y,z))
def barrel(profile,c,n=32,k=1,**kw):
    return loft([(h,0,0,a,b) for h,a,b in profile],c,n,o=W,M=M,k=k,**kw)
group('15 | Pressure casing','forearm.L',METAL)
barrel([(-232,123,123),(-228,151,150),(-217,166,165),(-201,170,167),(-178,168,165),(-32,153,152),(-12,151,151),(2,144,144),(6,118,118)],RD,36,paint=lambda p,i,j:[RS,RD,RL,RD,'AE1F24',RD,RL,RD,RS][j])
for z,a in [(-219,169),(-200,170),(-26,156)]:
    barrel([(z-6,a-7,a-7),(z-4,a,a),(z+4,a,a),(z+6,a-7,a-7)],IRON if z==-200 else RL)
barrel([(-4,132,132),(11,133,133),(21,128,128),(23,105,105)],IRON)
barrel([(13,125,125),(20,128,128),(26,125,125),(31,105,105)],SIL)
# hazard ID with clipped diagonal stripes
def sign(x,y,z):
    r=167-.096*(z+190)
    return punch(x,-sqrt(r*r-x*x)+y,z)
def badge_quad(vertices,c,offset):
    ids=[vert(sign(x,offset,z),c) for x,z in vertices]
    face(ids)
for x in range(-96,96,24):
    badge_quad([(x,-176),(x+24,-176),(x+24,-52),(x,-52)],SOLE,-5)
for i in range(3):
    x=-90+55*i
    for j in range(4):
        z=-166+j*26;u=x+j*10
        badge_quad([(u,z),(u+24,z),(u+34,z+26),(u+10,z+26)],GD,-8)
for x in [-96,96]:line([sign(x,-6,z) for z in [-176,-52]],3.6,ED)
for z in [-176,-52]:line([sign(x,-6,z) for x in range(-96,97,16)],3.7,ED)
for x in [-1,1]:
    for z in [-166,-63]:
        oval(sign(x*86,-8,z),(8,7,8),SIL,M,8,4)
for j in range(6):
    t=tau*j/6+.41
    r=166;pos=punch(r*sin(t),-r*cos(t),-187)
    m=M@rot(0,0,t)
    oval(pos,(15,9,15),IRON,m,10,5)
    oval(pos-m@Y*4,(12,9,12),SIL,m,10,5)
    line([pos+m@V((x,-12,x*.45)) for x in [-6,6]],2,IRON,5)
# small nicks in rolled candy-red paint
rng=random.Random(869)
for _ in range(43):
    a=rng.random()*tau;z=rng.choice([-215,-212,-27,-34,-81,-173])+rng.uniform(-4,4)
    r=170 if z<-209 else 156 if z>-40 else 169-.1*(z+180)
    line([punch(r*sin(t),-r*cos(t),z+i) for t,i in [(a,0),(a+rng.random()*.049,rng.random()*2)]],rng.uniform(.48,1.5),SIL,4)
group('16 | Hydraulic return',lambda p:rig.spring_weights(p*.001,P),METAL)
barrel([(-14,75,75),(0,77,77),(42,77,77),(86,75,75),(143,76,76),(201,75,75),(219,72,72)],RD,24)
coil=tube([(*punch(109*sin(t),-109*cos(t),2+201*i/112),17.3) for i,t in enumerate([tau*(3.42*i/112+.18) for i in range(113)])],SIL,10,1,paint=lambda p,i,j:tint(SIL,.72+.26*sin(i*tau/10)))
# Same axial blend on one wire cross-section avoids flattening the wire on release.
for row in coil:
    centroid=sum((V(obj[0][ix]) for ix in row),V())/len(row)
    w=rig.spring_weights(centroid,P)
    for ix in row:obj[3][ix]=w
group('17 | Eight ounce impact','glove.L',METAL)
barrel([(163,82,82),(170,96,96),(180,103,103),(187,100,100)],IRON)
barrel([(166,90,90),(173,96,96),(178,100,100),(187,102,102)],RS)
mat(LEATHER)
# Offset lobes, finger compression grooves, turned palm
def crease(p,t,j):
    a=t-pi*.5
    q=sm((p.z-155)/37)*(1-sm((p.z-294)/55))
    g=max(0,cos(t))**5
    ripple=(sin(t*14+.031*p.z)+.43*sin(t*20-.035*p.z))*(.34+1.38*g)
    p.x+=sin(t)*ripple*q*6
    p.y-=cos(t)*ripple*q*6
    p.y+=g*(9+22*exp(-((p.z-232)/23)**2))*q
    p.y+=max(0,cos(t-.33))**6*max(0,cos((p.z-308)/46+sin(4*t)))**2*sin(17*t+.024*p.z)*5.6
    p.z-=g*12*exp(-((p.z-279)/29)**2)
    p.z+=max(0,p.z-315)*.018*sin(t*4)
    # Radiating pinch lines where leather gathers into the thumb web.
    x,z=p.x,p.z
    v=sqrt((x+12)**2+(z-225)**2)
    if p.y<0:
        phase=atan2(z-225,x+12)
        folds=max(0,cos(19*phase+.022*v))**3
        p.y+=16*folds*sm((v-41)/31)*(1-sm((v-79)/81))*sm(-p.y/91)
    return p
loft([(132,0,4,80,85),(152,-6,4,118,112),(181,-4,7,141,129),(197,-4,12,153,137),(224,-3,16,159,139),(250,-2,14,164,145),(281,0,10,164,154),(307,3,4,151,146),(331,3,1,128,127),(346,4,0,103,106),(355,6,1,65,73),(358,5,1,18,22)],RD,64,3,W,M,.89,crease,lambda p,i,j:tint(dye(RS,'CC282D',sm((j-1)/10)),1+.18*sin(i*2.6+.51*j)*sm((23-j)/9)))
def local_tube(path,c,n=10,steps=2,k=1):
    return tube([(*punch(x,y,z),*r) for x,y,z,*r in path],c,n,steps,M@Y,k=k)
local_tube([(69,-48,164,24,37),(80,-78,184,46,69),(73,-107,212,56,70),(49,-121,244,51,62),(10,-127,259,43,49),(-18,-119,257,33,33),(-45,-108,243,5,7)],'C62A30',20,3,.89)


# Expand the impact shell about the glove anchor but preserve the socket.
for i,v in enumerate(obj[0]):
    local=M.inverted()@(V(v)*1000-W)
    factor=1+.266*sm((local.z-151)/71)
    local.x*=factor;local.y*=factor
    local.z+=2*sm((local.z-260)/89)-36*sm((local.z-119)/56)*(1-sm((local.z-218)/127))
    obj[0][i]=tuple((W+M@local)*.001)
# Fingerless glove
W,M=wristframe(-1)
group('18 | Courier mitt','hand.R',LEATHER)
loft([(-34,0,0,70,76),(-12,0,0,81,78),(10,1,1,89,87),(48,5,2,96,85),(84,1,6,101,70),(116,-1,10,98,66),(134,-3,14,86,56),(141,-5,12,66,48)],BK,20,1,W,M,.76)
barrel([(-62,88,89),(-54,89,91),(-44,92,92),(-6,89,87),(1,87,84),(6,79,78)],LE,24)
for z in [-49,-8]:barrel([(z-2,89,90),(z+2,92,92)],ED,24)
box(punch(0,-85,-28),(87,14,39),LE,6,M)
mat(METAL)
for x in [-31,31]:oval(punch(x,-94,-27),(6,5,6),GD,M,8,5)
mat(LEATHER)
# Scalloped palm reinforcement and overstitched wrist welt.
for a in [-1,1]:
    local_tube([(a*56,-59,8,1),(a*44,-76,23,2.2),(a*37,-81,46,2.3),(a*44,-70,69,2),(a*60,-52,84,1)],ED,6)
for t in range(15):
    a=-1.3+t*.17
    line([punch(92*sin(q),-88*cos(q),-9) for q in [a,a+.075]],1.35,TAN,4)
# segmented metacarpals, leather knuckle pads and exposed curled phalanges
for i,x in enumerate([72,24,-24,-69]):
    d=[6,11,3,-9][i]
    r=[24,24.8,23.4,21.6][i]
    bind({'hand.R':.64,'fingers.R':.36})
    local_tube([(x*.96,27,71,39,r),(x,33,105+d,39,r+1),(x,31,135+d,34,r+1),(x,19,151+d,30,r),(x,9,158+d,25,r)],LE,10,2,.76)
    local_tube([(x,16,152+d,27,r+.9),(x,9,157+d,27,r+1),(x,4,160+d,25,r)],ED,10,1,.79)
    bind('fingers.R');mat(SKIN)
    local_tube([(x,24,141+d,22,r*.92),(x,0,158+d,24,r),(x,-25,164+d,23,r),(x,-51,155+d,22,r*.99),(x,-69,135+d,21,r*.9),(x,-76,110+d,18,r*.86),(x,-73,91+d,15,r*.77),(x,-66,84+d,6,9)],SK,12,2,.84)
    for z,y in [(151,-76),(123,-94)]:
        detail([punch(x+u,y+abs(u)*.34,z+d-.17*abs(u)) for u in [-13,-6,0,8,13]],1.35,'B76045')
    mat(LEATHER)
bind('thumb.R')
local_tube([(60,-11,19,34,34),(76,-26,43,47,44),(85,-43,68,45,41),(86,-59,84,41,38),(78,-73,101,42,37),(75,-78,104,40,34)],LE,14)
local_tube([(80,-71,99,43,37),(77,-75,102,44,38),(74,-79,105,41,36)],ED,14,1)
mat(SKIN)
local_tube([(79,-66,92,26,26),(73,-79,100,30,28),(58,-96,108,31,29),(30,-105,112,29,26),(8,-104,108,23,22),(-5,-99,103,9,11)],SK,14)
oval(punch(19,-130,109),(16,5,15),'F9B692',M@rot(.09,0,.11),12,6,.74)

# One-sided sling and chest pocket
group('19 | Express harness',trunk,LEATHER)
def beltpath(rows,w,thick,c,direction=X):
    tube([(*pt,w,thick) for pt in rows],c,12,2,direction,k=.38)
sling=[(-148,-175,1061),(-162,-179,1136),(-178,-179,1199),(-196,-175,1276),(-194,-203,1370),(-210,-220,1453),(-232,-221,1541),(-259,-166,1641),(-273,-78,1693),(-273,16,1699),(-264,129,1657),(-253,187,1579),(-226,202,1470),(-204,201,1333),(-182,184,1240)]
beltpath(sling,43,17,LE)
for s in [-1,1]:
    line([(x+33*s,y-17-8*s,z) for x,y,z in sling[:6]],1.45,ED)
    for p,q in zip(sling[:6],sling[1:7]):
        for i in [.15,.48,.81]:
            line([V(p).lerp(V(q),i+t)+V((s*32,-17-s*6,0)) for t in [0,.11]],1.1,TAN,4)
bind(trunk(V((-204,-239,1394))))
buckle((-210,-243,1394),rot(-.02,-.17,-.33),98,57)
bind(trunk)
box((-181,-198,1218),(95,24,34),ED,5,rot(0,-.15,-.29))
group('20 | Ticket and sleeve cloth',trunk,CLOTH)
pos=V((181,-206,1395));m=rot(.08,.10,.38)
box(pos,(129,26,173),FOLD,13,m)
box(pos-m@Y*7,(125,25,169),CO,10,m)
for x in [-49,0,49]:
    line([pos+m@V((x,-20,z)) for z in [-72,62]],2,'F89739')
line([pos+m@V((x,-20,-71)) for x in [-49,49]],1.7,ST)
box(pos+m@V((0,-20,62)),(145,16,54),'F4CBA3',6,m)
for x in [-63,63]:line([pos+m@V((x,-28,z)) for z in [42,79]],1.2,'AB684D')
for z in [42,81]:line([pos+m@V((x,-28,z)) for x in [-64,64]],1.3,'AB684D')
# sleeve patch, embroidered folded parcel
bind({'upper_arm.R':.62,'clavicle.R':.38})
from mathutils.bvhtree import BVHTree
garment=parts['08 | Coverall - yoke and sleeves']
def front_bvh(part):return BVHTree.FromPolygons([V(v)*1000 for v in part[0]],part[1])
sleeve=front_bvh(garment)
from mathutils.geometry import barycentric_transform
def patch_binding(p):
    point,n,idx,d=sleeve.ray_cast(V((p.x,-510,p.z)),Y)
    if point is None:return {'upper_arm.R':.61,'clavicle.R':.39}
    f=garment[1][idx]
    pts=[V(garment[0][i])*1000 for i in f]
    for j in range(1,len(f)-1):
        b=barycentric_transform(point,pts[0],pts[j],pts[j+1],X,Y,Z)
        if min(b)>-.01:break
    w={}
    for i,t in zip([f[0],f[j],f[j+1]],b):
        for k,v in rig.normalized(garment[3][i]).items():w[k]=w.get(k,0)+v*max(0,t)
    return w
bind(patch_binding)
def on_sleeve(x,z,y=4):
    p=V((-404,-475,1536))+rot(0,-.34,0)@V((x,0,z))
    hit,n,idx,d=sleeve.ray_cast(p,Y)
    if hit is None:raise RuntimeError('sleeve projection failed')
    return hit-Y*y
surface([[on_sleeve(x,z) for x in range(-60,61,12)] for z in range(-50,51,10)],'F8DFC0',False,False)
for s in [-1,1]:
    line([on_sleeve(s*58,z,6) for z in range(-48,49,8)],1.5,TAN,4)
    line([on_sleeve(x,s*48,6) for x in range(-58,59,8)],1.5,TAN,4)
def stitch(points,c=LE,r=5):
    line([on_sleeve(x,z,9) for a,b in zip(points,points[1:]) for x,z in [V(a).lerp(V(b),t/4) for t in range(5) if t<4 or b==points[-1]]],r,c,6)
stitch([(-45,19),(-4,36),(44,19),(1,2),(-45,19),(-45,-16),(0,-35),(43,-17),(44,19)])
stitch([(0,-35),(1,2)])
stitch([(-19,26),(18,11),(18,-3)])
# belt radio
group('21 | Dispatch set','belt_socket',LEATHER)
pos=V((-170,-194,1084));m=rot(-.09,.21,-.38)
def radio(x,y,z):return pos+m@V((x,y,z))
box(pos,(146,89,215),BK,16,m)
box(radio(0,-40,4),(126,26,193),'413840',9,m)
mat(METAL)
box(radio(0,-54,51),(95,11,55),IRON,4,m)
mat(GLOSS)
box(radio(0,-60,51),(78,6,35),'8BCDAF',2,m)
for i in range(4):
    line([radio(-26+i*8,-64,40),radio(-26+i*8,-64,44+i*4)],1.9,'315B54',4)
for i in range(3):line([radio(-40,-55,12-i*11),radio(13,-55,12-i*11)],3,BK,5)
for i in range(3):
    box(radio(31,-56,12-i*23),(13,6,11),[GD,RD,'95B681'][i],2,m)
for x in [-35,-10,15]:box(radio(x,-55,-60),(17,7,16),IRON,3,m)
mat(LEATHER)
tube([(*radio(43,-8,z),w) for z,w in [(97,14),(124,14),(133,8),(237,7),(240,5)]],BK,9,1)
line([radio(-34,-8,100),radio(-34,-8,130)],14,IRON,10)
# parcel stack bound to dorsal frame. Folded tape, scuffs and printed shipping marks.
group('22 | Cargo rack','pack_socket',LEATHER)
box((0,230,1440),(471,102,474),LE,41)
box((0,265,1421),(444,85,458),ED,32)
box((0,389,1222),(471,273,43),BK,12)
mat(CLOTH)
def parcel(pos,size,m,c):
    pos=V(pos);a,b,h=V(size)/2
    def card(x,y,z):return pos+m@V((x,y,z))
    box(pos,size,c,8,m)
    for s in [-1,1]:
        box(card(s*a*.5,0,h),(a-4,b*2-7,6),tint(c,1.15),2,m)
        box(card(s*a*.64,0,h+3),(51,2*b+2,5),'DFB27B',2,m)
        for d in [-1,1]:
            box(card(s*a*.64,d*b,h-41),(51,6,84),'DCAB73',1.9,m)
            line([card(s*a*.64,d*(b+3),z) for z in [h-79,h]],1.2,'EEC79A',4)
        for y in [-b+7,b-7]:line([card(s*(a-2),y,z) for z in [-h+7,h-6]],1.3,'E6A566',5)
    box(card(-a,28,24),(7,92,67),'FFECCA',3,m)
    for i in range(12):
        line([card(-a-4,3+i*5,z) for z in [14,46]],.6+(i*7%4)*.3,LE,4)
    for z in [1,7]:line([card(-a-4,y,z) for y in [4,46]],1.2,IRON,4)
    for y in [-43,43]:
        line([card(a+1,y,z) for z in [-31,42]],5,LE)
        line([card(a+1,u,w) for u,w in [(y-14,27),(y,44),(y+14,27)]],4,LE)
parcel((0,400,1433),(479,245,377),I,'B8773F')
parcel((-32,380,1702),(389,203,162),rot(0,-.035,.065),'CB8B4D')
mat(LEATHER)
beltpath([(0,248,1239),(0,362,1203),(0,502,1204),(0,532,1231),(0,538,1435),(0,535,1599),(0,508,1654),(0,493,1761),(0,473,1791),(0,365,1798),(0,280,1788),(0,259,1741),(0,247,1590)],39,11,LE)
beltpath([(-189,245,1445),(-247,282,1445),(-251,392,1445),(-248,507,1445),(-225,533,1445),(0,542,1445),(225,533,1445),(248,507,1445),(251,392,1445),(247,282,1445),(189,245,1445)],37,11,LE,Z)
buckle((0,565,1444),rot(z=pi),102,83)
for s in [-1,1]:
    buckle((s*265,402,1446),rot(z=s*pi/2),78,82)
    line([(s*29,548,z) for z in [1249,1412]],1.7,TAN,5)
    line([(x,551,1446+s*27) for x in [-193,193]],1.8,ED,5)

