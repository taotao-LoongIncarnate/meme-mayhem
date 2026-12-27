# Cross sections from centreline over mental eminence, jowl, orbit & temporal arch.
def jawskin(p):
    return mix('head','jaw',sm((1834-p.z)/67)*sm((90-p.y)/158))
group('01 | Mandible - malar - vault',jawskin,SKIN)
# z, width, y at x / width = 0 .17 .33 .5 .66 .8 .91 .97 1, posterior depth
mask=[
(1667,89,-175,-175,-173,-172,-165,-155,-145,-131,-110,-45),
(1673,137,-222,-221,-219,-215,-209,-200,-180,-144,-98,4),
(1685,161,-264,-266,-262,-255,-245,-225,-195,-145,-75,32),
(1707,174,-280,-281,-278,-267,-255,-231,-191,-142,-63,47),
(1735,171,-275,-276,-270,-261,-245,-213,-176,-123,-58,66),
(1751,172,-255,-255,-251,-245,-224,-201,-163,-111,-47,75),
(1763,166,-232,-232,-229,-225,-216,-194,-154,-99,-37,87),
(1774,159,-222,-222,-221,-218,-210,-189,-148,-87,-22,96),
(1791,153,-205,-206,-204,-201,-193,-180,-144,-80,-20,110),
(1812,150,-200,-201,-200,-195,-182,-177,-146,-83,-23,122),
(1830,152,-207,-211,-211,-200,-180,-177,-154,-97,-20,130),
(1844,158,-217,-216,-211,-202,-191,-183,-162,-111,-23,138),
(1860,164,-211,-207,-202,-197,-192,-181,-164,-113,-27,141),
(1873,166,-208,-203,-198,-193,-185,-176,-153,-98,-25,142),
(1887,166,-211,-198,-197,-196,-186,-170,-144,-91,-25,144),
(1906,163,-215,-202,-196,-190,-179,-161,-139,-90,-25,146),
(1921,161,-215,-213,-201,-190,-182,-164,-144,-96,-29,146),
(1939,164,-214,-219,-214,-202,-189,-169,-145,-96,-33,142),
(1955,168,-205,-210,-210,-202,-190,-167,-136,-90,-29,138),
(1983,170,-196,-197,-195,-187,-172,-151,-126,-88,-25,130),
(2016,158,-171,-170,-165,-159,-145,-123,-102,-71,-22,110),
(2047,116,-128,-127,-124,-114,-105,-94,-74,-50,-18,83),
(2065,68,-78,-77,-74,-70,-64,-55,-47,-37,-16,45),
(2070,21,-34,-33,-32,-31,-29,-26,-24,-20,-16,2)]
rows=[]
for z,w,*ys in cat(mask,2):
    r=[V((u*w,y,z)) for u,y in cat(list(zip((0,.17,.33,.5,.66,.80,.91,.97,1),ys[:-1])),2)]
    r+=[V((w*cos(i*pi/20),lerp(ys[-2],ys[-1],sin(i*pi/20)),z)) for i in range(1,11)]
    r=[V((x,y,z+sm((1835-z)/138)*sm((y+243)/205)*50)) for x,y,z in r]
    rows.append(r+[V((-x,y,h)) for x,y,h in reversed(r[1:-1])])
def blush(p,i,j):
    x,y,z=p;x=abs(x)
    cheek=exp(-((x-115)/55)**2-((z-1857)/34)**2)*sm(-y/150)
    beard=sm((1815-z)/80)*sm((y+296)/130)
    shade=exp(-((z-1913)/30)**2-((x-73)/56)**2)*sm(-y/90)
    return tint(dye(dye(SK,'C36653',.63*cheek),'955647',beard*.7),1-.5*shade-.20*sm((1710-z)/24))
surface(rows,SK,paint=blush)
for fidx,ids in enumerate(obj[1]):
    x,y,z=sum((V(obj[0][k]) for k in ids),V())*(1000/len(ids))
    if z<1755+80*(sm((abs(x)-85)/65)) and y<-61 and z>1676:obj[4][fidx]=6
# crooked convex bridge and faceted upturned nose
bind('head')
loft([(1840,0,-228,16,7),(1846,0,-244,32,23),(1853,0,-253,42,32),(1864,0,-255,44,40),(1876,0,-252,42,44),(1888,0,-242,36,39),(1895,0,-231,31,30),(1909,0,-214,23,24),(1929,0,-202,18,17),(1941,0,-200,12,7)],SK,24,2,k=.97,paint=lambda p,i,j:dye(SK,'DC7151',sm((-p.y-226)/49)*.78))
for s in (-1,1):
    oval((s*43,-231,1859),(25,29,18),CHEEK,rot(0,s*.16),16)
    oval((s*46,-254,1854),(15,8,6.5),SC,rot(.42,-s*.26),12)
    oval((s*45,-259,1853),(11,5,4.8),'6F2A22',rot(.42,-s*.26),10)
    detail(mirrored([(8,-211,1944),(12,-213,1957),(20,-205,1970)],s),1.8,'BE7056')
    detail(mirrored([(105,-187,1869),(127,-179,1864),(140,-165,1854)],s),1.6,'AB523D')
    detail(mirrored([(119,-181,1875),(131,-173,1873),(142,-159,1867)],s),1.5,'B26347')
    # ear shell with inset bowl and antihelix
    m=rot(-.16,s*.12,s*.91)
    cen=V((s*172,-64,1866))
    ear=[]
    for scale,y in [(0.12,21),(.79,16),(1,0),(.96,-14),(.79,-21),(.65,-17),(.58,-9),(.44,-4),(.12,-4)]:
        ear.append([cen+m@V((42*scale*sin(a)*(1+.19*cos(a)),y,59*scale*cos(a))) for a in [tau*i/20 for i in range(20)]])
    surface(ear,SK,paint=lambda p,i,j:[SC,CHEEK,SK,SK,SK,CHEEK,SC,'913D31','79322A'][j])
    tube([(*(cen+m@V((s*x,y,z))),r) for x,y,z,r in [(-13,-13,-18,4),(0,-13,-13,7),(10,-13,2,6),(12,-14,19,5),(4,-16,25,4),(-10,-15,18,.5)]],CHEEK)
# Smile. Separate jaw and dental arcades. Contoured commissures with cheek rolls.
def grin(u):
    a=abs(u)
    return V((122*u,-228+49*a*a,1805+22*a**2.6+2*u))
def mouth(u,v):
    p=grin(u);p.z+=v*(34-30*abs(u)**3)
    p.y+=5*v*v
    return p
bind(lambda p:mix('head','jaw',sm((1816-p.z)/35)))
surface([[mouth(i/20,v) for i in range(-20,21)] for v in [-1,-.76,-.4,0,.43,.8,1]],CAV,False,False,paint=lambda p,i,j:dye('260F16','7E3031',sm((1795-p.z)/22)))
for top in [-1,1]:
    bind('jaw' if top<0 else 'head')
    tube([(*mouth(i/15,top),4+4*(1-abs(i/15)),(5.8 if top<0 else 4)*(1-.6*abs(i/15))) for i in range(-15,16)],LIP if top<0 else SC,8,1)
    mat(GLOSS)
    for s in [-1,1]:
        bounds=[0,.234,.45,.64,.79,.91] if top>0 else [0,.19,.39,.57,.72,.84]
        for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
            u=(a+b)/2*s;h=(27 if top>0 else 21)*(1-.63*abs(u)**2)
            p=grin(u);p.z+=-6+top*(h/2+.45)
            p.y-=2 if top>0 else -.6
            box(p,((b-a)*122*sqrt(1+(.85*u)**2)+.8,13,h),dye(WHITE,'C58F73',abs(u)**3*.74+(.18 if top<0 else 0)),2.6,rot(-.04,-u*abs(u)*.36,atan2(104*u,122)))
    mat(SKIN)
bind('jaw')


bind('head')
for s in (-1,1):
    tube(mirrored([(107,-187,1849,5,5),(121,-173,1842,10,14),(129,-166,1827,6,14),(127,-168,1811,3,8),(121,-179,1800,.4,.6)],s),CHEEK)
    detail(mirrored([(102,-199,1844),(117,-189,1836),(123,-184,1828),(120,-186,1815)],s),2.7,'83372C')
# eyes: lower lid climbs the cheek; upper follows the aggressive inward cant
for s in [-1,1]:
    suf=side(s);group('02 | Focus '+suf,'head',SKIN)
    def eye(u,v):
        w=max(.046,sin(pi*u)**.78)
        return V((s*(30+94*u),-207+34*u*u-w*(10-8*v*v),1894+25*u+(14*v-2)*w))
    surface([[eye(i/20,v) for i in range(21)] for v in [-1,-.55,0,.55,1]],WHITE,False,False,s<0)
    for f in [-1,1]:
        bind((lambda p:mix('head','lid'+suf,max(.065,sin(pi*clamp((abs(p.x)-30)/94))**.8))) if f>0 else 'head')
        tube([(*(eye(i/14,f)+V((0,8-(14*sin(pi*i/14) if f>0 else 0),5*f))),5+8*sin(pi*i/14),2+5.8*sin(pi*i/14)) for i in range(15)],'C0694F' if f>0 else SK,8,1)
        tube([(*(eye(i/14,f)-Y*(19*sin(pi*i/14)**.8 if f>0 else 0)),.45+(3.6 if f>0 else 1.55)*sin(pi*i/14)**.5) for i in range(15)],INK if f>0 else SC,6,1)
    # A sliding skin apron covers the iris when the mobile lid descends.
    mobile=[]
    for v in [0,.22,.48,.78,1]:
        row=[]
        for j in range(17):
            u=j/16
            w=max(.065,sin(pi*u)**.8)
            p=eye(u,1)+V((0,w*(-19+21*sm((v-.46)/.54))+1*v,1+v*(6+12*w)))
            row.append(vert(p,dye('BC674A',SK,v),mix('head','lid'+suf,(1-v)*w)))
        if mobile:join(mobile[-1],row,False,s<0)
        mobile.append(row)
    bind('eye'+suf);mat(GLOSS)
    pos=eye(.419,0)
    m=rot(-.02,0,.25*s)
    oval(pos,(12.8,3.15,12.5),'442020',m,16)
    oval(pos+m@V((0,-2.1,0)),(9.1,2.4,10.2),'1E0F16',m,16)
    oval(pos+m@V((-3,-4.4,4)),(3.8,1.1,3.8),'FFFFFF',m,10,5)
    bind('brow'+suf);mat(LOCKS)
    brow=[(10,-224,1928,3,3),(19,-222,1919,10,11),(37,-221,1926,15,18),(66,-214,1946,16,21),(92,-202,1960,13,19),(112,-186,1963,10,15),(134,-160,1956,7,11),(145,-145,1945,1,2)]
    tube(mirrored(brow,s),HD,12,3,k=.72,paint=lambda p,i,j:dye(HD,'7B331C',.32*sm((p.z-1938)/21)))
    detail(mirrored([(34,-236,1929),(68,-229,1954),(97,-213,1967),(128,-176,1965)],s),1.9,HA)
    # moustache: tip turns back, layered swept striations
    group('03 | Handlebar '+suf,'head',LOCKS)
    whiskers=[(0,-239,1831,10,12),(14,-240,1839,17,19),(36,-238,1840,21,22),(65,-231,1838,22,21),(97,-217,1838,20,19),(124,-202,1844,16,15),(148,-193,1849,10,10),(157,-192,1861,6,6),(153,-194,1870,2.2,2.2),(147,-196,1872,.3,.3)]
    tube(mirrored(whiskers,s),HA,14,3,paint=lambda p,i,j:dye(HD,'873319',.74*sm((p.z-1811)/35)+.13*cos(i*2.7)))
    for h in [-.64,-.28,.14,.52,.78]:
        path=[(s*x,y-a*sqrt(1-h*h)*1.016,z+h*b) for x,y,z,a,b in whiskers[1:-1]]
        detail(path,1.6,'562015' if h<.3 else 'A64B26')

# crown cap with a cut-in widow's peak and occipital taper
group('04 | Nape and temples','head',LOCKS)
def cap(p,t,j):
    f=sm((cos(t)+.46)/1.4)
    p.z+=(145*f-23*cos(t*8)*max(0,cos(t))**18)*max(0,1-j/9)
    p.y-=44*(f**3)*max(0,1-j/10)
    return p
loft([(1810,0,51,68,47),(1822,0,54,111,74),(1850,0,40,137,105),(1896,0,24,167,150),(1939,0,5,179,169),(1985,0,-3,180,173),(2033,0,-9,163,159),(2070,0,-23,138,128),(2092,0,-29,84,88),(2096,0,-40,21,42)],HA,32,2,warp=cap,paint=lambda p,i,j:dye(HD,HA,sm((p.z-1840)/171)))
def curl(path,c,s=1,n=16,ref=X,steps=2,grooves=4,depth=.09):
    r=cat(mirrored(path,s),steps);u=V(ref)
    rows=[];shades=[]
    for j,v in enumerate(r):
        p=V(v[:3]);d=(V(r[min(len(r)-1,j+1)][:3])-V(r[max(0,j-1)][:3])).normalized()
        u=(u-d*d.dot(u)).normalized()
        a=max(.04,v[3]);b=max(.04,v[-1]);h=d.cross(u)
        row=[];shade=[]
        f=j/(len(r)-1)
        for i in range(n):
            t=i*tau/n
            # asymmetry and wandering part line prevent cylindrical highlights
            q=t+.21*sin(3*f+t)*sin(pi*f)+.16*sin(f*5.2+.61)
            g=(.5+.5*cos(grooves*q+sin(t*3+f*1.91)))**1.65
            factor=1-depth*g+.022*sin(q*3+4*f)
            w=p+(u*(a*cos(t))+h*(b*sin(t)))*factor
            row.append(w)
            shade.append(tint(dye(c,'B84C22',.5*sm((w.z-1933)/274)),1.02-.43*g+.1*sin(q*5)))
        rows.append(row);shades.append(shade)
    surface(rows,c,paint=lambda p,i,j:shades[j][i])
for s in (-1,1):
    curl([(152,-94,1956,17,34),(159,-104,1929,12,27),(158,-113,1898,9,18),(155,-115,1869,5,9),(150,-116,1856,.3,.3)],HD,s,12)
    for j in range(4):
        curl([(108,-139,1976+j*14,23,29),(148,-99,1952+j*20,30,39),(162,-39,1938+j*20,25,35),(159,32,1926+j*19,26,38),(140,97,1925+j*14,30,32),(120,155+j*3,1924+j*13,23,26),(117,183+j*4,1943+j*13,13,14),(110,190+j*4,1972+j*12,.3,.3)],'6E2716' if j%2 else HA,s,14,X)
    for j in range(3):
        curl([(129,46,1919-j*25,33,31),(138,107,1905-j*28,25,28),(121,143,1908-j*27,20,18),(98,168,1917-j*28,8,8),(88,177,1933-j*27,.5,.5)],'512018',s,12)
    for j in range(4):
        curl([(117-j*28,-13,2031+j*6,42,42),(120-j*31,74,2041+j*7,42,40),(116-j*29,128,2008+j*6,34,36),(101-j*27,157,1953+j*7,32,36),(75-j*23,161,1890+j*9,31,28),(64-j*18,150,1841+j*8,24,21),(61-j*19,131,1818+j*5,15,14),(65-j*18,102,1814+j*5,.4,.4)],'602419',s,12,X,2)
# Integrated crest carved with deep comb channels
group('05 | Breaker','head',LOCKS)
pom=[(0,119,1995,80,42),(-12,60,2024,127,62),(-16,-21,2044,158,72),(-16,-113,2037,171,81),(0,-195,2038,177,77),(25,-250,2073,165,79),(43,-271,2127,139,77),(46,-251,2178,105,58),(40,-202,2213,77,40),(24,-143,2215,49,21),(9,-109,2196,22,10),(-5,-100,2174,.4,.4)]
curl(pom,'682214',1,68,X,3,17,.064)
for s in (-1,1):
    curl([(12,-185,1962,16,13),(66,-181,1979,40,30),(125,-150,2008,46,42),(152,-88,2028,39,40),(153,-4,2027,38,41),(134,74,2020,38,34),(115,139,2010,24,22),(103,167,2019,11,10),(107,175,2041,.4,.4)],'722718',s,16,X,2,5)
    for j in range(2):
        curl([(17,-188,1978,13,14),(73+j*9,-203,1994+8*j,34,26),(121+j*14,-170,2018+j*6,38,34),(141+j*11,-106,2042+j*5,35,32),(131+j*11,-43,2068+j*5,34,31),(108+j*15,-6,2095+j*3,27,24),(89+j*19,-3,2114+j*2,17,13),(80+j*19,-24,2128+j*2,8,7),(78+j*16,-45,2125+j*2,.3,.3)],'79311C' if j==1 else HA,s,16,X,2,5)

