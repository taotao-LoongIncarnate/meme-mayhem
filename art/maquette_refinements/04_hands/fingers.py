"""Hand-placed anatomical sections. All coordinates are in the source sculpt units (2.38 mm)."""
import numpy as np,math
pi=np.pi
def unit(a):return np.asarray(a)/np.linalg.norm(a)
def s(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)
def bell(a,r):return np.exp(-(a/r)**2)
class Form:
    def __init__(self,left):
        self.left=left
        self.v=[];self.f=[];self.mat=[];self.tag=[];self.guides={}
        self.C=np.array((156.,76.,615.) if left else (-155.,-111.,453.))
        self.M=np.array([[.9165,0,.40],[0,1,0],[-.4,0,.9165]]) if left else np.array([[-.961,0,-.276],[0,-1,0],[.276,0,-.961]])
    def point(self,p,local=True):
        i=len(self.v);self.v.append(self.C+self.M@p if local else np.array(p));return i
    def face(self,ids,tag=0,na=False):
        self.f.append(tuple(ids));self.tag.append(tag);self.mat.append(int(na))
    def bridge(self,a,b,tag=0,nail=False,skip=()):
        assert len(a)==len(b)
        for j in range(len(a)):
            if j in skip:continue
            k=(j+1)%len(a)
            self.face([a[j],a[k],b[k],b[j]],tag,nail and j in (10,11,12,13,14))
    def cap(self,a,p,tag):
        i=self.point(p)
        for j in range(len(a)):self.face((a[j-1],a[j],i),tag)
    def palm(self):
        L=self.left
        # Each row describes wrist/palm width, depth, lateral offset and hand pitch.
        rows=[(-31,13.8,13.25,4.15,4.15,0),(-29.5,13.3,12.8,4,3.8,.06),(-26,12.4,12,3.2,3.2,.20),(-22,12,11.4,2.8,2.6,.42),(-19,12.4,11.3,2.25,2.2,.58),(-16,13.5,11.75,1.75,1.7,.72),(-13,15.6,12.1,1.3,1.1,.86),(-9,17.3,12.24,.7,.4,.94),(-5,18.3,11.75,.5,0,1),(-1,18.95,11.2,.24,-.35,1),(3,19.45,10.2,.15,-.14,1),(6,19.85,9.35,0,0,1),(9,20,8.4,0,.28,1),(12,20.4,7.74,0,.55,1),(14,20.4,7.15,0,.68,1),(16,20.5,6.48,0,.86,1),(18,20.5,5.66,0,1,1)]
        rings=[];kn=np.array([-15.375,-5.125,5.125,15.375])
        # Radial side to ulnar side; the four distal arches are staggered.
        rise=np.array([1.15,2.4,.9,-2.25]) if L else np.array([-.35,1.80,.2,-3.25])
        yoff=np.array([-.5,.4,.2,-1.15]) if L else np.array([-.5,.32,.21,-.9])
        self.rise=rise;self.yoff=yoff;self.kn=kn
        for k,(z,rx,ry,dx,dy,bend) in enumerate(rows):
            ring=[]
            if not L:
                dx=-1.25*(1-bend);dy=-2*(1-bend)
                rx-=.95*(1-bend);ry-=1.0*(1-bend)
            for i in range(56):
                # Rounded rectangle becomes a shallow transverse arch near the MCPs.
                ang=(i-12)*pi/28.
                q=(i if i<=24 else 52-i if i>=28 else 24)
                u=np.clip((q-12)/12,-1,1)
                side=-1 if i<=24 else 1
                r=s((z+23)/29);a=s((z+8)/26)
                if 24<i<28 or i>52:
                    e=(i-24 if i<28 else 56-i)/4
                    X=(.936+.064*np.sin(pi*e))*u
                    Y=(2*e-1)*.59
                else:
                    X=u*(.948+.04*a)
                    Y=side*(1-(.406-.155*a)*abs(u)**3.4)
                x=rx*((1-r)*np.sin(ang)+r*X)+dx
                if i<=15:x+=3.95*bell(i-3,4.15)*bell(z+8,11.6)
                if i>=53:x+=.58*(i-52)*bell(z+10,9)
                y=ry*(-(1-r)*np.cos(ang)+r*Y)+dy
                # Thenar/hypothenar pads, central hollow, dorsal extensor rays.
                if i<=24:
                    y+=r*(2.25*bell(x,7.5)*bell(z-1,9)-2.65*bell(x+9.3+.34*z,6.75)*bell(z+7,11)-1.83*bell(x-11,6.4)*bell(z+4,13))
                    y+=.6*bell(z-7.7-.18*x,1.98)*bell(x,15)
                    y-=.85*bell(z-12-.11*x,3.8)*bell(x,19)
                elif 28<=i<=52:
                    for bone in kn:
                        y+=.49*bell(x-bone*(.64+.36*a),1.80)*bell(z-3,14)
                        y+=1.23*bell(x-bone,3.8)*bell(z-14,4.4)
                arch=a*np.interp(x,kn,rise)
                slot=abs((i if i<=24 else 52-i)%6-3)/3 if i<=24 or 28<=i<=52 else 1
                y+=a*np.interp(x,kn,yoff)
                y-=side*a**3*slot**2*1.27 if i<=24 or 28<=i<=52 else 0
                zz=z+arch+a**3*(.24*side-1.35*slot**2)
                p=self.C+self.M@[x,y,zz]
                if k<11:
                    p[2]=self.C[2]+(1 if L else -1)*zz*(1-bend)+bend*(p[2]-self.C[2])
                ring.append(self.point(p,False))
            if k:self.bridge(rings[-1],ring,skip=(54,55,0,1,2) if 5<k<=10 else ())
            rings.append(ring)
        self.base=rings[0]
        # Thumb saddle rises from an actual opening, continuous with the thenar mound.
        thumb=[rings[5][j%56] for j in range(54,59)]+[rings[j][3] for j in range(5,10)]+[rings[10][j%56] for j in range(59,54,-1)]+[rings[j][54] for j in range(10,5,-1)]
        self.thumb(thumb)
        top=rings[-1];seams=[[top[j%56] for j in (0,55,54,53,52)]]
        for k in [6,12,18]:
            front=top[k];back=top[52-k]
            seam=[front]
            for f in [.25,.5,.75]:
                p=(1-f)*self.v[front]+f*self.v[back]
                p[2]+=(-1 if L else 1)*1.45*np.sin(f*pi)
                seam.append(self.point(p,False))
            seams.append(seam+[back])
        seams.append(top[24:29])
        for i in range(4):
            j=i*6;a=top[j:j+6]+seams[i+1][:-1]+top[46-j:53-j][::-1][1:][::-1]+seams[i][1:][::-1]
            assert len(set(a))==20
            self.long(i,a)
    def bend(self,p,w,h,ax,rad,tag,old,nail=False,last=0):
        # Local side axis and dorsal axis, with a slightly flattened nail plate.
        ring=[]
        for j in range(20):
            t=(j-12.5)*pi/10
            X=-math.sin(t);Y=math.cos(t)
            X*=1+.083*Y*Y;Y*=1+.10*X*X
            r=rad
            if Y<0:
                Y*=1.04+.045*last
            if abs(t)<1.05 and last>0:
                Y+=last*.12*(1-Y)
            if nail and 10<=j<=15:
                Y+=.038+.024*math.cos(t*1.8)
            a=p+w*X*r[0]+h*Y*r[1]
            if 10<=j<=15:a+=ax*(abs(t)/(.25*pi))**2
            ring.append(self.point(a))
        self.bridge(old,ring,tag,nail)
        return ring
    def long(self,i,a):
        left=self.left
        # Root / MCP / PIP / DIP / tuft. Centreline is integrated from flexion angles.
        dist=np.array([0,2,4,6,9,12,14,15.5,17,18.5,20,22,24.5,26,27.5,29,30.5,32,33,33.6,34.3,36,38.5,39.8,40.5,41.1,41.75,42.4,42.85])
        aa=np.interp(dist,[0,4,8,11,14,17,20,23,26,29,32,35,38,41,43],
                  [5,22,42,53,62,88,115,133,140,150,170,186,192,198,200] if left else [0,-3,-3,-3,0,7,14,17,18,19,24,28,31,32,32])
        aa=aa+s(dist/15)*([0,5,8,12][i] if left else [-6,-2,5,11][i])
        angle=np.deg2rad(aa)
        scale=([.99,1.043,.992,.866] if left else [.891,1,.949,.798])[i]
        width=[1,1,.944,.85][i]
        yz=np.stack([-np.sin(angle),np.cos(angle)]).T
        yz=np.vstack(([0,0],np.cumsum(.5*(yz[1:]+yz[:-1])*np.diff(dist)[:,None]*scale,axis=0)))
        lateral=([.20,-.14,-.48,-.81] if left else [-1.45,-.2,1.12,2.4])[i]*(dist/43)
        # Slight oblique seating leaves each digital pad free of the neighbouring fingers.
        x=self.kn[i]+lateral+(-1.20*s((dist-12)/26) if left else -.25*bell(dist-22,14))
        y=yz[:,0]+self.yoff[i]+.85
        z=yz[:,1]+self.rise[i]+18
        guide=[]
        for j,t in enumerate(dist):
            if t==0:continue
            theta=angle[j];d=np.array([0.,-math.sin(theta),math.cos(theta)])
            w=np.array([1.,0.,0.]);h=np.cross(d,w)
            p=np.array([x[j],y[j],z[j]])
            groove=1-.044*bell(t-19,1.08)-.038*bell(t-31.8,.75)
            shape=np.interp(t,[2,4,6,11,14,16,18,20,24,26,28,30,32,33.6,36,38,39.8,40.5,41.1,41.75,42.4,42.85],[4.94,4.71,4.56,4.38,4.53,4.73,4.55,4.19,4.18,3.94,4.2,4.12,3.83,3.65,3.72,3.74,3.57,3.4,3.08,2.63,1.9,1.15])*width*groove
            depth=shape*(1+.10*bell(t-7,6)+.075*bell(t-24,4)-.09*bell(t-38,3))
            nail=34.3<=t<=39.8
            bow=1.11*bell(t-34.3,1.35)-.73*bell(t-39.8,1.13)
            a=self.bend(p,w,h,d*bow*scale,(shape,depth),i+1,a,nail,s((t-30)/4))
            guide.append(p)
        self.cap(a,p+.22*scale*d,i+1)
        self.guides[i+1]=guide
    def thumb(self,a):
        # CMC abduction, one MCP and one IP joint.
        a=a[10:]+a[:10];thumb_rings=[a]
        left=self.left
        knots=np.array([[-19.65,-5.8,-3,7.95,8.67],[-21.5,-7,-1.4,7.18,7.46],[-23.3,-8.35,1,6.25,6.8],[-24.8,-9.55,4,5.79,6.2],[-25.7,-10.6,7.2,5.55,5.74],[-26.35,-11.8,10,5.63,5.71],[-26.6,-13.1,12.7,5.3,5.49],[-26.8,-14.85,15,4.98,5.05],[-26.85,-16.8,17.6,5.12,5.2],[-26.8,-18.3,19.65,5.18,5.07],[-26.58,-19.7,21.65,4.88,4.52],[-26.38,-20.3,22.66,4.8,4.34],[-26.12,-20.98,23.65,4.84,4.27],[-25.72,-21.84,25.5,4.79,4.17],[-25.25,-22.6,27.57,4.54,3.86],[-24.88,-22.9,28.75,4.23,3.44],[-24.7,-23,29.38,3.92,3.24],[-24.38,-23.1,30.2,3.32,2.77],[-24.15,-23.2,30.83,2.51,2.13],[-23.9,-23.3,31.36,1.52,1.39]])
        if left:
            knots[:,2]-=2.2*s((knots[:,2]-2)/30)
            knots[:,1]-=1.75*s((knots[:,2]-5)/18)
        else:
            knots[:,0]-=.158*(knots[:,2]+4)
            knots[:,1]+=.32*(knots[:,2]+4)
            knots[:,2]=.94*knots[:,2]
        guide=[]
        for j,row in enumerate(knots):
            p=row[:3]
            d=unit(knots[min(len(knots)-1,j+1),:3]-(knots[j-1,:3] if j else np.array([-14,-2,-3])))
            # Transport the side vector from the saddle, rotating the nail out of the palm.
            ww=unit(np.array([-.37,1.,.10]) if j==0 else w)
            h=unit(np.cross(d,ww));w=unit(np.cross(h,d))
            u=s((j-2)/10)
            axis=unit(np.array([-1.,-.76 if left else .35,0.]))
            h=unit(h*(1-u)+unit(axis-d*(d@axis))*u)
            w=unit(np.cross(h,d))
            a=self.bend(p,w,h,d*(.85*bell(j-12,1.35)-.69*bell(j-15,1.03)),row[3:],5,a,12<=j<=15,s((j-9)/3))
            guide.append(p)
            thumb_rings.append(a)
        self.cap(a,p+.39*d,5)
        for j in range(20):
            start=self.v[thumb_rings[0][j]];last=self.v[thumb_rings[4][j]]
            q=np.array([-22,-9,-1.8])+np.array([6.5*math.cos((j-1.7)*pi/10),5.7*math.sin((j-.6)*pi/10),6.6*math.cos((j-2.5)*pi/10)])
            q[0]-=4.05*bell(j-3.5,2.1)
            q[2]-=2.7*bell(j-3,3.4)
            q[1]-=5.4*bell(j-1.7,2.75)
            q=self.C+self.M@q
            for t in range(1,4):
                f=t/4;self.v[thumb_rings[t][j]]=(1-f)**2*start+2*(1-f)*f*q+f*f*last
        # Redistribute the first three CMC rows over the broad thenar saddle.
        neighbours=[set() for _ in self.v]
        for face in self.f:
            for i,j in zip(face,(*face[1:],face[0])):
                neighbours[i].add(j);neighbours[j].add(i)
        support=set(sum(thumb_rings[:3],[]))
        support.update(j for i in thumb_rings[0] for j in neighbours[i])
        for nstep in range(4):
            updated={}
            for index in support:
                c=np.mean([self.v[j] for j in neighbours[index]],0)
                updated[index]=.40*self.v[index]+.60*c
            for index,p in updated.items():self.v[index]=p
        self.guides[5]=guide
        # Route the corner rows around the thumb web.
        for j in range(20):
            c=thumb_rings[1][j]
            self.v[c]=.58*self.v[c]+.21*(self.v[thumb_rings[1][j-1]]+self.v[thumb_rings[1][(j+1)%20]])

def subdiv(m):
    # One Catmull-Clark pass on the hand cage. Labels follow the authored patches.
    v=np.asarray(m.v);f=m.f
    faces=[(*q,q[-1]) if len(q)==3 else q for q in f]
    fc=np.array(faces);mid=v[fc].mean(1)
    tri=(fc[:,2]==fc[:,3])
    mid[tri]=v[fc[tri,:3]].mean(1)
    e0=fc.ravel();e1=np.roll(fc,-1,1).ravel()
    faceid=np.arange(len(fc)).repeat(4);ok=e0!=e1
    e0,e1,faceid=e0[ok],e1[ok],faceid[ok]
    keys=np.minimum(e0,e1)*len(v)+np.maximum(e0,e1)
    unique,inv,cnt=np.unique(keys,return_inverse=True,return_counts=True);inv=inv.ravel()
    assert np.max(cnt)==2
    ix=unique//len(v);iy=unique%len(v);em=(v[ix]+v[iy])*.5
    ep=em*.5;np.add.at(ep,inv,mid[faceid]/4);ep[cnt==1]=em[cnt==1]
    val=np.maximum(1,np.bincount(e0,minlength=len(v)))[:,None]
    tot=np.zeros_like(v);np.add.at(tot,e0,mid[faceid]+em[inv]*2)
    result=(tot/val+(val-3)*v)/val;result[m.base]=v[m.base]
    q=inv+len(v);before=np.roll(q,1)
    # Last edge of a face before its first vertex.
    start=np.flatnonzero(np.r_[True,faceid[1:]!=faceid[:-1]])
    before[start]=q[np.r_[start[1:]-1,len(q)-1]]
    ff=np.column_stack([e0,q,faceid+len(v)+len(ep),before])
    boundary=m.base
    rim=np.column_stack([boundary,q[start[:56]]]).ravel()
    verts=np.vstack([result,ep,mid])
    # Interior control points of the excised saddle are not part of the mesh.
    used=np.unique(ff);order=np.full(len(verts),-1);order[used]=np.arange(len(used))
    return verts[used],order[ff],np.array(m.tag)[faceid],np.array(m.mat)[faceid],order[rim]
