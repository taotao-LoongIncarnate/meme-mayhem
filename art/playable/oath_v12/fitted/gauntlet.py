"""Continuous padded leather with a rolled finger stall and a separate sweeping thumb."""
group('16 | Hydraulic return',lambda p:rig.spring_weights(p*.001,P),METAL)
barrel([(-14,74,74),(12,78,78),(71,76,76),(124,67,67),(160,65,65),(218,59,59)],'801E24',24)
def spring(i):
    f=i/108;t=tau*(.45+3.0*f)
    a=118-50*sm((f-.49)/.41)
    return (*punch(a*sin(t),-a*cos(t),6+212*f),17.9)
coil=tube([spring(i) for i in range(109)],SIL,9,1,paint=lambda p,i,j:tint(SIL,.75+.23*sin(i*tau/9)))
for row in coil:
    point=sum((V(obj[0][ix]) for ix in row),V())/len(row)
    w=rig.spring_weights(point,P)
    for ix in row:obj[3][ix]=w
group('17 | Eight ounce impact','glove.L',LEATHER)
# Quilt profile from wrist band to the impact patch. The last crown is
# dimensioned to the socket plane. Local y<0 is the palm.
pad=[(95,-6,6,92,92,.96),(111,-8,9,129,118,.92),
     (135,-9,17,166,152,.74),(166,-10,20,194,174,.68),
     (204,-8,23,202,181,.72),(234,-5,23,210,184,.69),
     (264,-5,16,218,189,.67),(295,-3,11,212,184,.65),
     (325,1,9,188,167,.65),(344,4,8,154,137,.68),
     (355,10,9,90,90,.83),(359,12,10,46,44,.95),(360.7,11,9,12,11,1)]
def glove_point(row,t):
    z,x,y,r,d,k=row
    u,v=sp(sin(t),k),sp(cos(t),k)
    x+=u*r;y-=v*d
    # Index knuckle high. Little finger curled under. Vary scallop width
    # along the curled fist; no embossing across the actual contact patch.
    a=sm((z-130)/105)*(1-sm((z-335)/24))
    chin=sm((-x-74)/137)
    y+=a*(7*chin-9*sm((x-93)/119))
    z-=a*(20*chin+10*sm((x-139)/78))
    fingers=sum(exp(-((x-x0-(z-250)*.11)/w)**2) for x0,w in [(-99,14),(-15,15),(76,17)])
    curled=exp(-((z-268)/67)**2)*sm((-y-29)/96)
    y+=12*fingers*curled
    z-=(8*fingers+6*chin)*exp(-((z-307)/37)**2)*sm((342-z)/32)
    palm=sm((-y-14)/115)
    y+=palm*(22*exp(-((z-203+.13*x)/23)**2)+18*exp(-((x-62)/92)**2-((z-186)/58)**2))
    # Two dart folds press into each side where the stall turns into the heel.
    side=abs(u)**4
    for zz,slope,w,h in [(172,.18,15,8),(220,-.13,13,6)]:
        q=(z-zz-slope*y)/w
        x-=u*side*h*(exp(-q*q)-.43*exp(-((q-1.57)/1.4)**2))
    # Palm-side compression and ulnar dart at the turn of the fingers.
    pinch=exp(-((z-202-.20*y)/22)**2)*sm((-x-68)/82)
    x+=16*pinch
    y+=7*exp(-((x+119)/27)**2)*exp(-((z-199)/59)**2)*sm((-y-71)/51)
    # A curved turn under the thumb. Keep the outermost contact patch
    # and the lateral bound fixed. Bend the palm surface away from the
    # rim light that used to catch a broad strip of co-planar triangles.
    saddle=sm((-y-65)/62)*exp(-((x-53)/96)**2)
    y+=saddle*(10.8*exp(-((z-318)/23)**2)-4.2*exp(-((z-280)/21)**2))
    return V((x,y,z))
rows=cat(pad,3);N=56
local=[[glove_point(row,tau*i/N) for i in range(N)] for row in rows]
def glove_paint(p,i,j):
    x,y,z=local[j][i]
    dark=sm((-y-38)/100)*exp(-((z-205+.13*x)/26)**2)
    finger=sum(exp(-((x-x0-(z-250)*.11)/18)**2) for x0 in [-99,-15,76])
    c=dye('931721','D63133',sm((z-112)/131))
    return tint(dye(c,'791923',.6*dark),1-.27*finger*sm(-y/133)*exp(-((z-270)/49)**2))
surface([[punch(*p) for p in row] for row in local],RD,paint=glove_paint)
def local_tube(path,c,n=8,steps=2,k=1):
    return tube([(*punch(x,y,z),*r) for x,y,z,*r in path],c,n,steps,M@Y,k=k)
# Turned leather welt enclosing the palm. It follows the actual shell.
def welt(pts,r,color,closed=False):
    if closed:pts=pts+[pts[0]]
    line([punch(*v) for v in pts],r,color,6)
welt(local[5],3.9,RS,True)
welt(local[6],2.0,'EC5844',True)
# Perimeter running around the four knuckles, down each side to the cuff
belt=[]
for i in range(-17,18):
    j=24-abs(i)*.18-14*sm((abs(i)-9)/8)
    n=int(j);belt.append(local[n][i].lerp(local[n+1][i],j-n))
welt(belt,3.9,'8F1C25')
welt([v+V((0,0,3.6)) for v in belt],1.8,'EF5C47')
for i in (-17,17):
    welt([local[j][i] for j in range(5,8)],3.6,RS)
# Folded thumb. The root is buried, not perched on the surface.
thumb=[(43,-58,110,14,28),(86,-87,122,47,60),(120,-112,153,62,74),
       (125,-146,188,64,75),(110,-174,214,61,68),
       (73,-188,238,62,69),(25,-192,250,58,65),(-17,-183,248,51,55),
       (-39,-163,232,39,43),(-59,-121,214,8,9)]
th=local_tube(thumb,'D43132',18,3,.91)
for idx,colour,radius in [(5,'8C1722',3.6),(6,'F45142',1.8)]:
    line([V(obj[0][ring[idx]])*1000 for ring in th],radius,colour,6)

# Turned seam framing the raised knuckle cushion. Deboss the side,
# keeping the actual contact patch uninterrupted.
line_pad=[]
for i in range(-17,-40,-1):
    turn=sin((i+17)*pi/-22)**.7
    j=7+turn*(14+1.7*cos((i+28)*pi/11))
    n=int(j)
    line_pad.append(local[n][i].lerp(local[n+1][i],j-n))
welt(line_pad,4.6,'7A1822')
welt([v+V((0,0,4.1)) for v in line_pad],2.9,'E64740')
for i,(u,v) in enumerate(zip(line_pad,line_pad[1:])):
    if i%2:continue
    for t in (.07,.57):
        line([punch(*(u.lerp(v,f)+V((0,0,6.4)))) for f in (t,t+.26)],1.7,'FA8070',5)
# Slight pronation relative to the rail, bringing the folded thumb and
# heel into side view without altering the axial strike plane.
for i,v in enumerate(obj[0]):
    localpt=M.inverted()@(V(v)*1000-W)
    obj[0][i]=tuple((W+M@rot(0,0,-.45)@localpt)*.001)

