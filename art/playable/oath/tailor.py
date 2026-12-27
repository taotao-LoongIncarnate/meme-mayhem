def trunk(p):
    x,y,z=p
    d=abs(x)
    u=sm((z-1010)/185);v=sm((z-1200)/220)
    k=sm((d-130)/200)*sm((z-1320)/200)
    return {'pelvis':1-u,'spine':u*(1-v),'chest':u*v*(1-k),'clavicle'+side(x):u*v*k}
def neck(p):
    h=sm((p.z-1650)/138)
    return {'chest':1-sm((p.z-1530)/145),'neck':sm((p.z-1530)/145)*(1-h),'head':h}
group('06 | Sternum and neck',neck,SKIN)
loft([(1325,0,0,128,158),(1388,0,0,196,198),(1454,0,0,234,216),(1500,0,0,261,212),(1555,0,0,242,187),(1600,0,0,210,162),(1666,0,-14,161,135),(1734,0,-27,140,124),(1810,0,-28,126,115)],SK,36,2,k=.81,warp=lambda p,t,j:p+V((0,cos(t)**6*(10*exp(-(p.x/32)**2)-11*exp(-((abs(p.x)-62-((p.z-1520)*.29))/32)**2)),0)),paint=lambda p,i,j:dye(SK,'BD623E',.6*sm((p.z-1615)/92)))

group('07 | Jersey',trunk,CLOTH)
def jersey(x,t):
    z=lerp(1293,1442+abs(x)*.53,t)
    return V((x*(.02+.98*t**1.26),-227+18*(x/147)**2*t+max(0,1420-z)*.17,z))
surface([[jersey(x,t) for x in range(-96,97,8)] for t in [0,.3,.66,.9,.96,1]],'F3DEC4',False,False,paint=lambda p,i,j:'FFEED6' if j>=4 else 'F3DEC4')
for s in [-1,1]:
    tube(mirrored([(0,-227,1442,3,5),(47,-225,1467,3,5),(90,-219,1489,3,5)],s),'FFF1D8')
# Side opening shared with sleeve, each armscye has 24 vertices
group('08 | Coverall - yoke and sleeves',trunk,CLOTH)
body=[
(1017,221,165,0),(1062,240,179,0),(1097,256,188,3),(1110,258,186,6),(1128,269,199,8),(1151,279,203,13),(1174,268,196,10),(1200,266,197,9),(1231,279,201,11),(1266,292,209,6),
(1312,309,215,6),(1354,326,222,6),(1405,349,234,4),(1466,365,239,3),(1530,369,220,2),(1592,354,189,2),(1642,322,145,1),(1654,267,124,1),(1651,213,113,1),(1636,141,91,1)]
def coat(i,j):
    z,w,d,wr=body[j]
    a=tau*i/32
    f=cos(a);s=sin(a)
    gap=sm((z-1300)/360)*159
    x=w*sp(s,.87)
    if f>0:
        x+=copysign(gap*(1-abs(s))**2.1,s)
    r=wr*(sin(5*a+.81*j)+.6*sin(7*a+1.9*j))
    x+=s*r
    y=-(d+r)*sp(f,.87)
    if f>.4:
        y+=sm((z-1310)/224)*max(0,1-abs(s)*1.4)*gap*.09
    z+=44*sm((z-1500)/142)*sm((abs(x)-182)/117)
    z+=wr*(.76*sin(a*2.9+j*.78)+.36*sin(6*a-j*.6))*abs(s)**.5
    return V((x,y,z))
garment_zones={}
yoke=set()
trouser=set()
grid={}
for j,row in enumerate(body):
    for i in range(-16,17):
        if 10<j<16 and 5<abs(i)<11:continue
        p=coat(i,j)
        v=vert(p,tint(CO,1+.051*sin(i*6+j*4)+(.17 if j==4 else -.24 if j in [3,6] else 0))) if i<16 else grid[-16,j]
        grid[i,j]=v
        if i==0:
            grid[0,j,'r']=v if row[0]<=1300 else vert((-p.x,p.y,p.z),CO)
yoke.update(grid.values())
for j in range(1,len(body)):
    for i in range(-16,16):
        if 10<j<=16 and (5<=i<11 or -11<=i<-5):continue
        def idx(k,h):return grid[0,h,'r'] if k==0 and i<0 else grid[k,h]
        face([idx(i,j-1),idx(i+1,j-1),idx(i+1,j),idx(i,j)])
for s in [-1,1]:
    suf=side(s);u='upper_arm'+suf
    sh=A['shoulder'+suf];el=A['elbow'+suf];wrist=A['wrist'+suf]
    axis=(el-sh).normalized()
    high=(Z-axis*axis.z).normalized()
    front=axis.cross(high)*s
    M=frame(high,-front,axis)
    # front middle, up to crown then around rear to underarm
    indices=[(5,13),(5,14),(5,15)]+[(i,16) for i in range(5,11)]+[(11,j) for j in range(16,10,-1)]+[(i,10) for i in range(11,5,-1)]+[(5,j) for j in range(10,13)]
    rim=[grid[i*s,j] for i,j in indices]
    seams=[rim]
    for q,(dist,h,d,fold) in enumerate([(29,180,186,2),(73,187,186,5),(113,184,177,7),(143,177,171,8),(167,162,161,5),(195,157,153,2),(210,151,143,1)]):
        nxt=[]
        for i in range(24):
            a=i*tau/24
            wr=fold*(sin(a*6+.96*q)+.61*sin(a*9-1.3*q))
            p=sh+axis*(dist+fold*1.2*cos(a*3))+(h+wr)*sin(a)*high+(d+wr)*cos(a)*front
            if q<2:
                origin=V(obj[0][grid[indices[i][0]*s,indices[i][1]]])*1000
                p=origin.lerp(p,.4 if q==0 else .81)
            p.z+=[48,42,37,22,8,1,0][q]*max(0,sin(a))**1.1
            p+=front*(cos(a)*[5,9,12,9,3,0,0][q])
            t=sm((dist+78)/235) + [.06,.054,.034,.01,0,0,0][q]*max(0,sin(a))**1.2
            nxt.append(vert(p,tint(CO,1+.024*wr-.2*sm(-sin(a))),mix('clavicle'+suf,u,t)))
        join(rim,nxt,True,s>0);rim=nxt;seams.append(nxt);yoke.update(nxt)
    # Ease the transition of clavicle into sleeve, while keeping a full deltoid.
    for iteration in range(3):
        before=[[V(obj[0][ix]) for ix in row] for row in seams]
        for row in range(1,5):
            for i,ix in enumerate(seams[row]):
                a=tau*i/24
                mean=.5*(before[row-1][i]+before[row+1][i])
                lateral=.5*(before[row][i-1]+before[row][(i+1)%24])
                v=before[row][i].lerp(mean,.38).lerp(lateral,.19)
                v.z+=.004*max(0,sin(a))**1.5
                obj[0][ix]=tuple(v)
    bind(u)
    loft([(153,0,0,149,146),(157,0,0,168,168),(166,0,0,180,176),(186,0,0,182,177),(226,0,0,177,173),(236,0,0,168,166),(238,0,0,147,142),(235,0,0,134,133)],CO2,28,o=sh,M=M,warp=lambda p,t,j:p+Z*(sin(2*t+.4)*5),paint=lambda p,i,j:tint(CO2,[.45,.63,1,1.05,1.04,.94,.69,.51][j]))
    for dist in [171,223]:
        line([sh+M@V((sin(a)*179,-cos(a)*175,dist+5*sin(a*2+.4))) for a in [tau*i/28 for i in range(29)]],1.4,ST,5)
    for i in range(28):
        # Double needle chain on the turned sleeve; tiny intervals remain at rest.
        a=tau*i/28
        line([sh+M@V((sin(b)*181,-cos(b)*178,179+5*sin(2*b+.4))) for b in (a,a+.143)],1.55,'FFD28C',4)
    # Anatomical arm. Cross-sections rotate with the elbow bisector
    group('09 | Deltoid - brachialis '+suf,lambda p:rig.chain_weights(p*.001,B,[u,'forearm'+suf,'hand'+suf],.085),SKIN)
    vec=(wrist-el).normalized()
    r=[]
    for dist,h,d,biceps,shift in cat([(122,123,123,6,0),(186,141,145,11,0),(235,144,139,14,6),(284,145,131,14,8),(330,132,120,12,4),(366,116,109,8,0),(388,109,103,3,-3),(407,106,101,0,-3),(428,111,107,0,0),(464,122,119,1,2),(502,128,122,3,8),(546,124,115,3,13),(591,112,103,1,10),(655,93,91,1,5),(710,81,82,0,1),(763,76,76,0,0),(781,69,65,0,0),(794,64,61,0,0)],2):
        v=axis.lerp(vec,sm((dist-337)/143)).normalized()
        up=(Z-v*v.z).normalized();fr=v.cross(up)*s
        origin=sh+axis*dist if dist<406 else el+vec*(dist-406)
        row=[]
        for i in range(22):
            a=tau*i/22
            power=1+.034*sin(3*a+.004*dist)+.029*cos(4*a-.007*dist)
            row.append(origin+up*(shift+h*sin(a)*power)+fr*((d+biceps*cos(2*a))*cos(a)*power+5))
        r.append(row)
    surface(r,SK,paint=lambda p,i,j:tint(dye(SK,'D07B55',.43*exp(-((j-14)/4)**2)),1-.34*sm((7-j)/4)))
    group('08 | Coverall - yoke and sleeves',trunk,CLOTH)
    # zipper tape follows the opening
    edge=[coat(0,i) for i in range(1,17)]
    edge=[V((s*p.x,p.y-4,p.z)) for p in edge]
    path=[p+X*s*5 for p in edge]
    line(path,6,FOLD,7)
    mat(METAL)
    line(path,3.2,SIL,6)
    for j,(p,q) in enumerate(zip(path,path[1:])):
        if j<2:continue
        count=max(1,round((q-p).length/12))
        for i in range(count):
            mid=p.lerp(q,(i+.5)/count)-Y*2
            line([mid-X*4,mid+X*4],2.5,'F4DFBD',4)
    mat(CLOTH)
    # tailored open collar: two fabric layers with curved peaked point
    collar=[[(119,-206,1523),(172,-231,1573),(215,-219,1552),(253,-194,1517)],
            [(141,-172,1581),(182,-202,1620),(223,-194,1594),(250,-178,1549)],
            [(146,-126,1655),(182,-139,1667),(219,-138,1633),(250,-130,1596)],
            [(149,-59,1681),(187,-71,1689),(221,-70,1656),(249,-68,1635)],
            [(155,26,1688),(193,20,1690),(218,25,1665),(247,34,1632)],
            [(135,109,1682),(164,121,1682),(199,118,1651),(222,121,1618)],
            [(85,147,1666),(97,176,1672),(133,194,1632),(147,210,1574)],
            [(0,164,1662),(0,191,1667),(0,208,1620),(0,229,1560)]]
    inner=[cat(mirrored(row,s),3) for row in collar]
    surf=[[V(x) for x in cat(list(r),2)] for r in zip(*inner)]
    top=surface(surf,CO2,False,False,s>0)
    bot=surface([[p+V((-s*4,2,-10)) for p in row] for row in surf],FOLD,False,False,s<0)
    for a,b in [(top[0],bot[0]),(top[-1],bot[-1]),([r[0] for r in top],[r[0] for r in bot]),([r[-1] for r in top],[r[-1] for r in bot])]:join(a,b,False)
    line([r[0] for r in surf]+surf[-1][1:],3,'FF9933',6)
    detail([r[1]+V((s*2,-3,2)) for r in surf],1.6,'FFE2A0')
    # creases under tension
    
group('10 | Pull tab','spine',METAL)
box((0,-217,1314),(30,13,36),SIL,5)
for s in [-1,1]:line([(s*6,-225,1311),(s*10,-231,1269)],4,SIL)
line([(-10,-231,1269),(10,-231,1269)],5,SIL)

# trousers: continuous bifurcation. 24-point rings flatten into a shared inseam
group('11 | Overalls - saddle and legs','pelvis',CLOTH)
def leg(p):
    x,y,z=p;suf=side(x)
    blend=sm((abs(x)-6)/146)*sm((1080-z)/198)
    if z<449:return mix('foot'+suf,'shin'+suf,.28+.72*sm((z-239)/210)-.22*sm((-y+28)/115)*sm((461-z)/74))
    if z<756:return rig.chain_weights(p*.001,B,['thigh'+suf,'shin'+suf],.088)
    return mix('pelvis','thigh'+suf,blend)
bind(leg)
shared={}
for s in [-1,1]:
    rings=[]
    # z, center x, y, outer width, depth, loose fold strength, bias, lift
    prof=[(216,231,-4,80,81,3,1,2),(257,230,-5,89,89,3,1,4),(277,228,-5,98,97,4,1,6),(303,227,-7,130,120,8,2,11),(327,224,-10,145,140,10,2,17),(345,223,-7,137,133,6,2,20),(360,220,-12,128,126,6,3,18),(370,221,-11,135,135,7,3,18),(395,222,-15,137,139,9,4,7),(417,217,-21,136,137,8,4,-9),(441,214,-27,129,129,8,4,-14),(465,211,-29,124,122,7,5,-16),(486,208,-33,122,125,5,6,-17),(512,205,-36,132,132,4,6,-8),(540,201,-37,134,139,6,7,0),(575,199,-34,127,136,8,7,12),(606,194,-28,128,137,8,8,20),(650,186,-22,134,143,7,8,23),(702,174,-14,143,154,6,9,18),(751,162,-8,151,171,7,10,8),(798,151,-4,151,185,6,11,0),(839,145,0,147,192,6,12,0),(879,139,2,148,196,5,12,0),(933,134,2,144,191,4,13,0),(978,129,1,133,186,3,13,0),(1026,122,0,127,179,3,14,0),(1065,119,0,118,169,2,14,0)]
    for j,(z,cx,cy,a,b,wr,phase,lift) in enumerate(prof):
        ring=[]
        for i in range(24):
            t=tau*i/24
            crease=sin(5*t+.74*phase)+.51*sin(t*8+phase*1.4)
            add=wr*crease
            x=cx+sp(sin(t),.91)*(a+add)
            y=cy-sp(cos(t),.91)*(b+add)
            h=z+lift*(sin(t)*s+.41*cos(t))+wr*.73*sin(3*t+.54*phase)
            if j>=19:
                f=sm((z-751)/172)
                phi=(i+3 if i<18 else i-21)*pi/18
                # front centre i21, rear i15. innermost six segments form crotch
                if 15<=i<=21:
                    x=lerp(x,max(0,(798-z)*.22),sm((z-751)/47))
                    y=lerp(y,(18-i)*b/3,f)
                    h=lerp(h,z-(3-abs(18-i))*7*(1-f),sm((z-751)/47))
                else:
                    x=lerp(x,(cx+a+add)*sp(sin(phi),.87),f)
                    y=lerp(y,cy-(b+add)*sp(cos(phi),.87),f)
            c=tint(CO,(1+.012*add)*(.72 if j in [1,5,6,11,15] else 1.08 if j in [4,8,13] else 1))
            if j>=20 and 15<=i<=21:
                if (j,i) not in shared:shared[j,i]=vert((0,y,h),c,'pelvis')
                idx=shared[j,i]
            else:idx=vert((s*x,y,h),c)
            ring.append(idx)
        if j:
            for i in range(24):
                if j>20 and 15<=i<21:continue
                a1=(i+1)%24
                face([rings[-1][i],rings[-1][a1],ring[a1],ring[i]],flip=s<0)
        else:face(ring,flip=s>0)
        rings.append(ring);trouser.update(ring)
    # Subdue fold spikes where the cuff and compression folds cross.
    originals=[[V(obj[0][ix]) for ix in r] for r in rings]
    for j in range(2,17):
        for i,ix in enumerate(rings[j]):
            v=originals[j][i]
            mean=(originals[j+1][i]+originals[j-1][i])*.5
            amount=.55 if j in (4,5,8,9,10,11,12) else .35
            v=v.lerp(mean,amount)
            obj[0][ix]=tuple(v)
            obj[3][ix]=leg(v*1000)
    # Smooth bend weights across the rings; the front knee bunches toward the
    # patellar plane while the thigh and calf keep separate gradients.
    for iteration in range(3):
        before=[[V(obj[0][ix]) for ix in row] for row in rings]
        oldw=[[rig.normalized(obj[3][ix]) for ix in row] for row in rings]
        for j in range(3,17):
            for i,ix in enumerate(rings[j]):
                a=tau*i/24
                mean=.5*(before[j-1][i]+before[j+1][i])
                lateral=.5*(before[j][i-1]+before[j][(i+1)%24])
                side_fold=max(0,sin(a))**2
                v=before[j][i].lerp(mean,.11+.38*side_fold).lerp(lateral,.17)
                obj[0][ix]=tuple(v)
                w={}
                for r,k,t in [(j,i,.52),(j-1,i,.17),(j+1,i,.17),(j,i-1,.07),(j,(i+1)%24,.07)]:
                    for b,wt in oldw[r][k].items():w[b]=w.get(b,0)+t*wt
                obj[3][ix]=w
    # piping on long outer seam
    path=[V(obj[0][r[6]])*1000+X*s*1 for r in rings[1:]]
    def sew_weights(p):
        ix=min((r[6] for r in rings[1:]),key=lambda ix:(V(obj[0][ix])*1000-p).length)
        return obj[3][ix]
    bind(sew_weights)
    line(path,3.4,FOLD,6)
    line([p-Y*3 for p in path],1.45,ST,5)
    bind(leg)
    
    # bellows thigh pockets
    suf=side(s)
    group('12 | Bellows '+suf,'thigh'+suf,CLOTH)
    m=rot(.035,-s*.12,s*.91)
    center=V((s*258,-99,806))
    box(center,(163,41,200),FOLD,15,m)
    box(center+m@V((0,-18,-1)),(159,41,193),CO,14,m)
    box(center+m@V((0,-37,76)),(174,31,67),CO2,9,m)
    for x in [-66,66]:
        line([center+m@V((x,-39,z)) for z in [-84,43]],1.7,ST)
        line([center+m@V((x,-53,z)) for z in [54,98]],1.7,ST)
    line([center+m@V((x,-53,55)) for x in [-67,67]],1.5,ST)
    for i in range(8):
        x=-57+i*15
        line([center+m@V((u,-53,63)) for u in (x,x+9)],1.35,'FFBB74',4)
    for x in [-68,68]:
        for i in range(7):
            z=-75+i*18
            line([center+m@V((x,-39,t)) for t in (z,z+11)],1.3,'FFBD7B',4)
    mat(METAL)
    for x in [-56,56]:oval(center+m@V((x,-53,74)),(5,2.5,5),TAN,m,8,4)
    mat(CLOTH)
    if s<0:
        p=V((-121,-150,648));m=rot(.07,.31,.39)
        for z in [-22,22]:
            box(p+m@V((0,0,z)),(101,12,42),'CFB7A2',5,m)
    group('11 | Overalls - saddle and legs',leg,CLOTH)
group('13 | Belt','belt_socket',LEATHER)
loft([(1007,0,0,248,188),(1013,0,0,265,200),(1024,0,0,266,201),(1078,0,0,262,201),(1093,0,0,264,198),(1095,0,0,243,179)],LE,40,k=.86,paint=lambda p,i,j:ED if j in [1,4] else LE)
for z in [1021,1083]:
    line([(265*sp(sin(t),.86),-201*sp(cos(t),.86),z) for t in [i*tau/40 for i in range(41)]],1.3,ED,5)
def buckle(p,m,w,h):
    mat(METAL)
    for s in [-1,1]:
        box(V(p)+m@V((s*w/2,0,0)),(12,16,h+10),SIL,4,m)
        box(V(p)+m@V((0,0,s*h/2)),(w+8,16,12),SIL,4,m)
    line([V(p)+m@V((x,-6,0)) for x in [0,w*.54]],4,SIL)
    mat(LEATHER)
buckle((0,-216,1051),I,95,81)
for s in [-1,1]:
    mat(CLOTH)
    box((s*118,-189,1051),(28,34,110),CO2,6,rot(0,0,s*.30))
    box((s*256,-61,1051),(29,34,108),CO,5,rot(0,0,s*1.32))
    box((s*101,191,1051),(28,29,107),CO,6,rot(0,0,-s*.31))
# boots with continuous heel to toe silhouette
for s in [-1,1]:
    suf=side(s)
    def bootweights(p):
        if p.z>138:return mix('foot'+suf,'shin'+suf,(.36*sm((p.z-115)/150))*sm((p.y+217)/128))
        return mix('foot'+suf,'toe'+suf,sm((-p.y-153)/120))
    group('14 | Steel toe '+suf,bootweights,LEATHER)
    o=V((s*238,0,0));m=rot(z=s*.104)
    def shoe(x,y,z):return o+m@V((x,y,z))
    def shape(p,t,j):
        p.x*=1+.09*cos(t)
        return p
    loft([(26,0,-95,122,213),(32,0,-95,131,223),(48,0,-95,134,226),(58,0,-95,133,226),(64,0,-95,131,225),(70,0,-95,122,219)],SOLE,32,o=o,M=m,k=.66,warp=shape,paint=lambda p,i,j:ED if j in [4,5] else SOLE)
    for y0,y1,hw in [(-310,-273,90),(-259,-214,122),(-200,-156,131),(-142,-104,132),(-90,-55,124),(-4,33,121),(46,83,113),(95,123,86)]:
        for x in [-1,1]:box(shoe(x*hw*.5,(y0+y1)*.5,18),(hw-7,y1-y0,36),'2D2425',3,m@rot(z=x*.067))
    loft([(64,0,-95,120,214,.66),(69,0,-95,123,214,.66),(98,0,-94,122,209,.69),(125,0,-88,116,198,.75),(147,0,-78,109,176,.79),(158,0,-55,105,155,.84),(173,0,-29,101,127,.89),(201,0,-10,98,111,.88),(241,0,-4,103,109,.87),(269,0,-4,108,111,.86),(280,0,-4,101,105,.88)],LE,28,o=o,M=m,warp=shape,paint=lambda p,i,j:dye(BK,LE,.27+.43*sm((p.z-70)/81)))
    loft([(243,0,-2,104,110),(249,0,-2,120,123),(275,0,-2,123,125),(289,0,-2,119,124),(294,0,-2,104,112)],BK,24,o=o,M=m,k=.85)
    for j in [0,7]:
        line([shoe(129*sin(t),-189+j-19*cos(t),71+87*cos(t)) for t in [pi*(i/18-.5) for i in range(19)]],3 if j==0 else 1.6,ED if j==0 else TAN)
    for a in [-1,1]:
        line([shoe(x*a,y,z) for x,y,z in [(104,-187,70),(96,-135,115),(87,-93,147),(84,-72,200),(91,-85,262)]],3,ED)
        line([shoe(x*a,y,z) for x,y,z in [(110,50,67),(109,28,99),(102,5,127),(100,6,176),(102,15,257)]],2.6,ED)
    for z in [57,67]:
        line([shoe(133*sp(sin(t),.66)*(1+.09*cos(t)),-95-225*sp(cos(t),.66),z) for t in [tau*i/32 for i in range(33)]],2.1,ED if z==67 else TAN,5)
    levels=[(-203,154,59),(-165,170,58),(-128,185,58),(-111,207,61),(-110,235,62),(-115,263,65)]
    for i,(y,z,dx) in enumerate(levels):
        for a in [-1,1]:
            mat(METAL)
            oval(shoe(a*dx,y,z),(9,6,9),GD,m,8,4)
            oval(shoe(a*dx,y-4,z+2),(5,4,5),SOLE,m,8,4)
            mat(CLOTH)
            if i:
                y0,z0,w0=levels[i-1]
                line([shoe(a*dx,y-5,z+3),shoe(0,(y0+y)*.5-23,(z0+z)*.5+7+3*a),shoe(-a*w0,y0-5,z0+3)],4.3,GD,7)
    line([shoe(-58,-118,265),shoe(0,-128,270),shoe(58,-118,265)],4.2,GD)
    for a in [-1,1]:tube([(*shoe(x*a,y,z),4) for x,y,z in [(0,-129,270),(11,-140,262),(26,-145,235),(42,-144,226)]],GD,6)

garment_zones['08 | Coverall - yoke and sleeves']=yoke
garment_zones['11 | Overalls - saddle and legs']=trouser

