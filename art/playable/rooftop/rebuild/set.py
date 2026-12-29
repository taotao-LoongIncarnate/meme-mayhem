"""Original rooftop set. No image assets or character modifications."""
collection('06 | Exchange rooftop · ducts and repair garden')
r2=random.Random(7305)
def oval(name,c,size,mat,angle=0,spin=0):
    n=16;v=[];f=[]
    o=M.Rotation(spin,3,'Z')@M.Rotation(angle,3,'Y')
    for j in range(1,10):
        t=pi*j/10
        for i in range(n):
            a=i*tau/n
            v.append(o@V((size[0]*cos(a)*sin(t),size[1]*sin(a)*sin(t),size[2]*cos(t))))
    for i in range(n):
        k=(i+1)%n
        for j in range(8):f.append((j*n+i,(j+1)*n+i,(j+1)*n+k,j*n+k))
        f.extend([(144,i,k),(145,128+k,128+i)])
    v.extend([o@V((0,0,size[2]*s)) for s in (1,-1)])
    ob=mesh(name,v,f,mat,c)
    for p in ob.data.polygons:p.use_smooth=True
    return ob
# Canopy with warm linear task lamps, copper service pipes and condenser.
box((2.7,2.59,2.69),(2.83,.97,.18),iron,.018)
box((2.74,2.44,2.585),(2.72,.75,.05),alum,.01)
box((2.91,2.4,2.218),(2.27,.42,.79),paint,.017)
for j in range(4):
    box((2.264,2.151,1.864+j*.038),(.82,.041,.019),iron,.004)
for x in (1.897,2.624):
    box((x,2.114,1.924),(.019,.029,.171),alum,.004)
box((2.47,2.14,2.327),(1.04,.13,.07),neon,.009)
box((1.666,2.21,2.272),(.543,.411,.539),concrete,.021,'Compressor')
box((1.666,1.998,2.272),(.458,.033,.415),iron,.008)
for i in range(16):
    box((1.666,1.979,2.089+i*.024),(.431,.028,.009),alum,.002)
for i in range(3):
    box((1.494+i*.164,1.963,2.274),(.009,.017,.403),paint,.002)
for i in range(2):
    x=1.479+i*.12;line([(x,2.19,2.173),(x,2.19,1.918),(x+.14,2.23,1.81),(2.76,2.21,1.81)],.019,brass)
for i in range(9):
    x=2.041+.089*i
    box((x,2.158,2.069),(.045,.099,.188),pick([brass,paint,rubber]),.004)
for i in range(2):
    line([(1.83+1.67*j/40,2.069,2.49-.17*i-(.19-.04*i)*sin(j*pi/40)) for j in range(41)],.016,rubber)
for x,y,z,w in [(1.526,3.01,.247,.55),(.781,3.49,.164,.443),(-2.26,3.061,.146,.423)]:
    box((x,y,z),(w,.396,z*2),paint,.014)
    for u in [-.4,.4]:
        box((x+w*u,y,z),(.026,.399,z*2+.008),alum,.002)
    box((x,y-.2,z),(.16,.005,.065),brass,.002)
    for i in range(5):
        line([(x-.064+.028*i,y-.205,z-.029),(x-.044+.028*i,y-.205,z+.029)],.006,rubber)
ivy=[material('Ivy',col,.465) for col in ((.032,.117,.052),(.126,.275,.072),(.255,.329,.088),(.193,.224,.034))]
for col in range(9):
    x=1.57+col*.098
    h=r2.uniform(.3,.86)
    pts=[V((x+.054*sin(j*.69+col),1.814-.024*cos(j+col),2.81-h*j/14)) for j in range(15)]
    line(pts,.006,ivy[0],'Ivy')
    for j in range(3,15):
        p=pts[j];sign=(-1 if j%2 else 1)
        d=V((sign*r2.uniform(.028,.074),r2.uniform(-.041,.01),-r2.uniform(.052,.118)))
        a=V((d.z,0,-d.x)).normalized()*r2.uniform(.022,.042)
        q=p+d*.47+V((0,-.019,0))
        mesh('Folded leaf',[p,p+d*.14+a*.72,p+d*.51+a,p+d,p+d*.56-a,p+d*.19-a*.75,q],[(6,i,(i+1)%6) for i in range(6)],r2.choice(ivy))
        if j%2:line([p,q,p+d],.0016,ivy[2])
# Atmospheric depth with a raised transit service bridge across the far skyline.
bridge=material('Hazed rail steel',(.515,.294,.342),lum=1.02)
track=material('Hazed rail lights',(1,.48,.211),lum=2.1)
for z in (1.564,1.52):
    distant(line([back(x,z+.056*x,16) for x in [-.42,1.09]],.024,bridge))
for i in range(13):
    x=-.42+.125*i
    distant(line([back(x,1.52+.056*x,16),back(x+.09,1.564+.056*x,16)],.012,bridge))
    if i%3==0:distant(line([back(x,1.548+.056*x,16),back(x+.041,1.548+.056*x,16)],.011,track))
for x in (-.34,.16,.79):
    distant(line([back(x,.71,16),back(x,1.52+.056*x,16)],.051,bridge))
# Return line and small rooftop pigeon at the left margin.
collection('07 | Perch')
for r,y in [(.035,.815),(.02,1.005)]:
    path=[(-3.35,y,1.183)]+[(-2.434+.099*sin(t*pi/32),y,1.084+.099*cos(t*pi/32)) for t in range(17)]+[(-2.335,y,.04)]
    line(path,r,iron,'Return pipe')
    for z in [.19,.79,.99]:line([(-2.335,y,z),(-2.335,y,z+.029)],r*1.21,alum)
for z in [.52,.88]:line([(-3.35,.815,z),(-2.335,.815,z)],.014,alum)
slate=material('Pigeon · mantle',(.095,.102,.162),.55)
wing=material('Pigeon · wing',(.33,.308,.382),.55)
breast=material('Pigeon · breast',(.55,.501,.498),.64)
plume=material('Pigeon · throat',(.054,.235,.208),.32,.35)
px=V((-2.441,.808,1.222))
for sign in (-1,1):
    q=px+V((sign*.031,-.011,0))
    line([q+V((.003,0,.092)),q+V((-.006,.007,.025)),q,q+V((.032,-.021,-.012))],.006,brass)
    line([q,q+V((.011,-.029,-.02))],.005,brass)
oval('Tail',px+V((-.115,.015,.073)),(.134,.039,.024),slate,-.32)
oval('Body',px+V((.0,0,.111)),(.109,.067,.071),breast,-.61)
oval('Neck',px+V((.051,.0,.173)),(.058,.056,.081),plume,.285)
oval('Head',px+V((.078,-.004,.235)),(.058,.057,.059),slate)
oval('Bill',px+V((.142,-.017,.228)),(.043,.018,.012),brass,.19)
oval('Eye ring',px+V((.098,-.056,.242)),(.014,.009,.014),brass)
oval('Eye',px+V((.102,-.061,.242)),(.009,.009,.009),rubber)
oval('Catchlight',px+V((.106,-.07,.245)),(.0026,.0026,.0026),paper)
for sign in [-1,1]:
    oval('Wing',px+V((-.037,sign*.045,.118)),(.102,.032,.054),wing,-.51)
    for j in range(3):
        oval('Feather',px+V((-.085-j*.014,sign*.066,.081+j*.013)),(.05,.009,.008),slate,-.64)
