"""OATH 1.2 anatomical fist study. Millimetres in a right-handed wrist frame.
+x radial, +y dorsum, +z from wrist to long knuckle. No external mesh data.
Continuous wrist, metacarpals, interdigital webs and nail beds.
"""
from math import sin,cos,pi,radians,exp
import numpy as np
def unit(d):return d/np.linalg.norm(d)
def power(x,k):return np.sign(x)*abs(x)**k
def lerp(a,b,t):return a+(b-a)*t
def smooth(t):
    v=max(0,min(1,t))
    return v*v*(3-2*v)
def thumb_constraint(w):
    # The opposed thumb tracks the closing fingers. No extra rig or driver.
    return max(0,-w)*.89*smooth((-w-.28)/.30)
def sculpt():
    verts=[];faces=[];inks=[];weights=[];zones=[];mat=[];tags=[]
    def point(p,hue,w=0,tag='palm'):
        verts.append(np.asarray(p,dtype=float))
        inks.append(hue);weights.append(w);tags.append(tag)
        return len(verts)-1
    def face(indices,zone,skin=False):
        faces.append(list(indices));zones.append(zone);mat.append(int(skin))
    def stitch(a,b,zone,skin=False,skip=()):
        for i in range(len(a)):
            if i not in skip:
                j=(i+1)%len(a)
                face([a[i],a[j],b[j],b[i]],zone,skin)
    # A saddle per web. Four 16-edge openings share five vertices per web.
    bounds=[104,51,-2,-52,-96]
    # heights across the ridge of the knuckles
    stages=[-4,1,2,-8,-25]
    root={};base=[]
    for d in range(4):
        r=[]
        for i in range(16):
            if i in (14,15,0,1,2):
                b=d;j=(i+2)%16-2;t=b
            elif 6<=i<=10:b=d+1;j=8-i;t=b
            else:b=None;t=d+(((i-2) if i<6 else (14-i))*.25)
            if b!=None and (b,j) in root:
                r.append(root[b,j]);continue
            u=t-d
            x=lerp(bounds[d],bounds[d+1],u)
            level=lerp(stages[d],stages[d+1],u)
            mid=23-11*((x-10)/100)**2-8*smooth((-x-56)/35)
            if b is None:
                palm=i>10
                h=sin(pi*u)
                y=mid+(-1 if palm else 1)*(29+5*h)
                z=(107 if palm else 92)+level
                if not palm:y+=7.6*h**2-1.4-6*smooth((-x-45)/48)
            else:
                outer=b in [0,4]
                y=mid+14.5*j
                z=99-3.7*j+level+(9 if not outer else 0)*(1-.25*j*j)
                if outer:x+=(-1 if b==0 else 1)*(9 if abs(j)==2 else 2 if abs(j)==1 else 0)
            idx=point((x,y,z),'2C2230',.08,'bridge')
            r.append(idx)
            if b!=None:root[b,j]=idx
        base.append(r)
    boundary=base[0][:7]+sum([a[3:7] for a in base[1:]],[])+base[3][7:15]+sum([a[11:15] for a in base[-2::-1]],[])+[base[0][15]]
    assert len(set(boundary))==len(boundary)==40
    # Palm unwrap. Upper edge follows knuckle ridge. Dorsal carpal and palm
    # heel planes separate; sharpen the hypothenar bank as it rolls inward.
    loops=[]
    for j,(z,rx,ry,offset,ridge) in enumerate([(-28,70,72,0,0),(1,84,80,0,0),(18,88,75,1,.07),(41,94,64,3,.16),(56,97,56,4,.31),(65,98,52,5,.45),(75,101,48,8,.68)]):
        ring=[]
        for i,end in enumerate(boundary):
            if 1<j<5 and 35<i<39:ring.append(-1);continue
            t=pi*i/20
            p=np.array([rx*power(cos(t),.8),ry*power(sin(t),.8)+offset,z])
            v=verts[end]
            p[:2]=lerp(p[:2],v[:2],ridge)
            p[2]+=ridge*(v[2]-96)
            p[1]+=(1 if i<20 else -1)*sin(j*pi/7)*(
                (3+2*cos((i-4)*pi/2))*sin(t)**2 if i<20 else
                5*exp(-((p[0]+60)/34)**2)-9*exp(-((p[0]+12)/35)**2))
            # The dorsal leather spans the metacarpal fan. Keep four low
            # crests turning out of the carpus into the heads. On the palm
            # side the oblique crease separates thenar and hypothenar pads.
            dx,dy,dz=p
            if 0<i<20:
                f=smooth((dz-10)/79)
                waves=sum(exp(-((dx-c*(.6+.4*f))/15)**2) for c in (77,24,-28,-74))
                p[1]+=f*(11*waves-4)*sin(t)**.65-9*smooth((-dx-38)/56)*f
                p[2]+=3.2*(waves-.5)*f
            if i>20:
                thenar=exp(-((dx-57+.22*(dz-35))/37)**2-((dz-30)/35)**2)
                heel=exp(-((dx+59)/34)**2-((dz-31)/33)**2)
                pad=exp(-((dx-18+.43*dz)/24)**2-((dz-47)/37)**2)
                p[1]+=8*pad-12*thenar-7*heel
                if 35<=i<=39 and j in (4,5,6):
                    # Deep thumb web along radial index.
                    p[0]+=7*exp(-((i-37)/1.58)**2)
                    p[1]-=7.6*exp(-((i-37)/1.5)**2)
            ring.append(point(p,'251F2A' if i>20 else '342731'))
        if j:stitch(loops[-1],ring,'palm',skip=range(35,39) if 2<=j<=5 else ())
        loops.append(ring)
    stitch(loops[-1],boundary,'palm')
    face(loops[0][::-1],'wrist')
    # knuckle crease, PIP and DIP are modelled by separate sections.
    # (y, z, turn, radial halfwidth, dorsal thickness, pad thickness, colour)
    section=[
        (25,118,16,24,39,26,'392B30'),
        (21,135,38,24.4,37,23,'423036'),
        (14,145,58,24.4,30,22,'352631'),
        (6,150,70,23.3,26.4,21,'2B1F29'),
        (-2,152,81,23.6,26,21,'804D39'),
        (-6,153,84,23.5,25.7,20.6,'995E40'),
        (-6.8,153,84,21.5,23.4,19,'3A2428'),
        (-7.2,153,84,20.6,21.9,18,'B2684A'),
        (-12,153.6,86,20.9,22,18.6,'DE9066'),
        (-25,154,90,21.2,21,19,'E69E73'),
        (-40,153,99,21.5,21.4,18.8,'E4986E'),
        (-49,150,115,21.8,21.1,16.4,'DA875F'),
        (-55,146,133,21.6,20.7,14.4,'E49269'),
        (-58.4,142,142,21.4,19.8,14.4,'D37E59'),
        (-61.8,137,154,20.5,19.8,15.5,'E19265'),
        (-65,128,168,19.8,18.6,17.6,'E39A6F'),
        (-66,116,179,19.5,17.4,16.8,'E89E77'),
        (-65,106,193,19.5,17.2,15.9,'DD8F68'),
        (-63,100,207,19.3,17.3,14,'D68560'),
        (-59,94,222,18.8,17.1,13,'E0936A'),
        (-54,90,240,18,16,12.4,'E59A71'),
        (-48,87,251,17.6,15.4,13.7,'E59B71'),
        (-41,85,257,16.8,14.5,14,'E39A71'),
        (-34,84,264,15.6,13.4,13,'E28D67'),
        (-29,84,268,12.5,10.6,11,'DE8B66'),
        (-26,84,270,7.5,6.6,6,'D78462')]
    # Different rays converge just beyond the centre of the palm. Ulnar
    # fingers are both flexed and adducted; the middle MCP leads the arc.
    for d,(title,x,dz,sy,sx,sz,shift,reach) in enumerate([
        ('index',77,2,.98,1,.99,-3,1),
        ('middle',24.5,10,1.025,1.042,1.06,-1,0),
        ('ring',-27,0,1,.967,.98,4,-5),
        ('little',-75,-15,.81,.839,.82,9,-10)]):
        prev=base[d]
        for j,(y,z,phi,r,hd,hp,colour) in enumerate(section):
            t=smooth((j-2)/17)
            cy=(y-25)*sy+25+reach-2*t-[9,3,1,10][d]*smooth((j-19)/6)
            cz=(z-115)*sz+115+dz+t*[1,-2,3,7][d]
            cx=x+shift*t+[-6.1,-2.0,.83,7.45][d]*smooth((j-3)/8)+[0,-.6,2.4,4.4][d]*smooth((j-16)/9)
            cy-=[2.8,0,1.2,4.5][d]*smooth((j-3)/8)*(1-.9*smooth((j-17)/7))
            cz-=[0,0,.8,2.6][d]*smooth((j-4)/10)
            cz+=[3.1,0,0,0][d]*smooth((j-20)/4)
            # Turn and accent PIP silhouettes and roll the little finger in.
            a=radians(phi)
            row=[]
            for i in range(16):
                ang=2*pi*i/16;u=power(cos(ang),.82);v=power(sin(ang),.84)
                side=1 if v>0 else -1
                fw=r*sx*u
                ramp=smooth((j-6)/4)
                fw*=1+.053*ramp-.084*exp(-((j-9)/1.9)**2)-.06*exp(-((j-16)/1.6)**2)
                depth=(hd if side>0 else hp)*v*(.55*sx+.45*sy)
                if j in (10,11,12,13,14):
                    # Compression flattens the proximal side of each PIP.
                    depth+=max(0,v)**2*(1.4-.14*d)*exp(-((j-11.7)/1.65)**2)
                if j==13 or j==18:
                    depth-=(1.2-.07*d)*max(0,v)**3
                    if i in (3,4,5):colour='C97653'
                    else:colour=section[j][6]
                depth+=max(0,v)**3*(3.6*exp(-((j-1)/1.35)**2)+1.8*exp(-((j-12)/1.45)**2))
                # concave palmar folds are squeezed against the curled pad
                nail=20<=j<=23 and 3<=i<=5
                if nail:depth+=.36
                dy=depth*cos(a);dh=depth*sin(a)
                roll=[-.08,.01,.08,.17][d]*smooth(j/9)
                twist=fw*roll
                y1=cy+dy+twist
                z1=cz+dh+fw*[.012,-.02,.055,.12][d]
                if 0<=j<=8:
                    run=([-2,-4,1,4][d]+3*u+1.9*v)*smooth(j/4)
                    y1+=run
                    z1-=.18*run
                if j<8:
                    # Curl the ulnar border across the palm. Make the
                    # weight-bearing index/middle knuckles more prominent.
                    y1-=[0,0,3,5.5][d]*smooth((5-j)/4)*max(0,v)
                    z1+=([4.5,4.8,1,-3.4][d]-4.1*u*u)*max(0,v)*exp(-((j-1.55)/1.45)**2)
                    # Taper the leather stalls out of the hand plane.
                    # Preserve local side walls, reducing negative space at the web.
                    fw*=1+[.012,.019,.021,.044][d]*smooth((j-1)/3)
                    # Long metacarpals drive the striking edge, IV and V
                    # turn inward and below the ridge.
                    z1+=([5.1,4.2,-2.2,-5.8][d]+4.8*max(0,v)**3)*exp(-((j-2.5)/2.5)**2)
                    y1+=max(0,v)**2*(4.4-1.1*d)*exp(-((j-.7)/2.2)**2)
                y1-=max(0,v)**2*exp(-((j-11)/1.7)**2)*[1.9,2.4,1.1,.6][d]
                if j==0:
                    p=lerp(verts[base[d][i]],np.array([cx+fw,y1,z1]),.76)
                else:p=(cx+fw,y1,z1)
                hue=colour if not nail else ('EBAB8A' if j<23 else 'EDB899')
                row.append(point(p,hue,min(.97,.19+.105*j),title))
            stitch(prev,row,title,j>=8)
            prev=row
        face(prev,title,True)
    # Round 3 web exits with a short, shallow saddle in the palm plane.
    # Leave the sidewall loops beyond each MCP entirely independent.
    for b in (1,2,3):
        for j in (-1,0,1):
            idx=root[b,j]
            delta=3.2*(1-.52*j*j)
            verts[idx][2]+=delta
            for d,k in [(b-1,8-j),(b,j%16)]:
                idx2=320+d*416+k
                verts[idx2][0]+=(-1 if d==b else 1)*1.45
    # Thumb saddle continuous with thenar mass through an opening in palm.
    socket=([loops[1][i] for i in (37,38,39)]+[loops[j][39] for j in (2,3,4,5)]
        +[loops[5][i] for i in (38,37,36,35)]+[loops[j][35] for j in (4,3,2,1)]+[loops[1][36]])
    assert len(socket)==16
    # x,y,z, azimuth (0 heading along -y), elevation, across, dorsum, pulp
    thumb=[
        (93,-54,40,-26,25,31,36,35,'392934'),
        (113,-71,55,-14,29,30,35,29,'432F34'),
        (119,-87,70,5,32,28,34,26,'3C2931'),
        (111,-101,85,23,34,30,33,25,'2E202C'),
        (105,-111,94,34,32,31,32.3,25,'724737'),
        (102,-114,96,36,31,31,32,25,'774A3B'),
        (101.65,-114.5,96.4,36,31,28,28,22,'392129'),
        (100.5,-115.5,97.45,36,31,27,27,21,'B16D4B'),
        (95,-119,102,45,28,27,26.4,21,'DF9168'),
        (81,-123,109,64,20,27,26,20,'E79C70'),
        (65,-125,114,76,11,27.4,25,21,'E4976C'),
        (53,-125,116,80,4,27.7,24,22,'DA8961'),
        (49,-125.6,116,85,1,27.3,23,21.6,'D8835F'),
        (45,-126,116,90,-3,27,24,22,'E4986D'),
        (37,-126,115,91,-7,26.1,23.5,22.5,'E59970'),
        (33,-126,114,92,-9,25.8,23,23,'DE8D64'),
        (31,-126,113.8,93,-10,25.6,22.95,23.1,'D38160'),
        (27,-125.8,113,94,-11,25.4,22.8,23.3,'E5956A'),
        (16,-125,111,96,-11,24,21.4,23.1,'E99971'),
        (10,-124,110,98,-11,22.4,19.5,22.4,'E49972'),
        (8,-123.6,109.4,99,-11,21.7,18.7,21.8,'E4936C'),
        (5,-123,109,100,-11,20,16.8,20,'E49672'),
        (1,-122,108,102,-11,16.1,13,16.6,'E39672'),
        (-2,-121,107,104,-10,9.2,7,10,'DC8C67')]
    prev=socket
    for j,(x,y,z,theta,beta,r,back,pad,colour) in enumerate(thumb):
        a,b=radians(theta),radians(beta)
        f=np.array([-sin(a)*cos(b),-cos(a)*cos(b),sin(b)])
        h=np.array([cos(a),-sin(a),0.])
        u=np.cross(h,f)
        turn=.24*smooth((j-7)/7)
        h,u=h*cos(turn)-u*sin(turn),u*cos(turn)+h*sin(turn)
        ring=[]
        for i in range(16):
            ang=i*pi/8
            if j>=13 and 1<=i<=7:
                ang=pi/2+(i-4)*[.29,.255,.26,.255,.252,.25,.247,.25,.266,.30,.34][j-13]
            s=power(sin(ang),.82);t=power(cos(ang),.91)
            nail=16<=j<=20 and 2<=i<=6
            along=0
            depth=(back if s>0 else pad)*s
            if s>0:
                # Short almond nail. The nail plate shares every edge with
                # the eponychium. Advance the edges to round the base.
                edge=min(1,abs(i-4)/2)
                if j>=13:along+=s*edge**2*(3.1*exp(-((j-16)/1.8)**2)-2*exp(-((j-20)/1.3)**2))
                if j==12:along+=t*1.6
                if j in (15,21):depth-=.44*s
                if nail:depth+=.37*s
            p=np.array([x,y,z])+u*r*t+h*depth+f*along
            p[1]+=(13+2.3*exp(-((j-9)/3)**2))*smooth((j+1)/5)
            p[0]+=1.8*exp(-((j-2)/1.7)**2)
            p[1]+=(1.02+2.53*exp(-((p[0]-78)/25)**2))*smooth((j-6)/3)
            if j<2:p=lerp(verts[socket[i]],p,[.58,.91][j])
            if j==0:
                p+=np.array([5.,-4.,.9])*exp(-((i-8)/1.68)**2)
            hue=colour
            if nail:
                hue=['E49E80','EBA687','ECAF8E','EEB799','F1BFA1'][j-16]
            ring.append(point(p,hue,-(.055+.53*smooth(j/4)+.31*smooth((j-8)/8)),'thumb'))
        stitch(prev,ring,'thumb',j>=8);prev=ring
    face(prev,'thumb',True)
    assert min(min(k) for k in faces)>=0
    return np.array(verts),faces,inks,np.array(weights),zones,mat,tags

