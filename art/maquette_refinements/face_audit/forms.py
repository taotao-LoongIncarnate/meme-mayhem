"""04. Reconstruction paths in sculpt coordinates. No interpolation between poses."""
import math,numpy as np
def rot(axis,t):
    c,s=math.cos(t),math.sin(t)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])
U=np.array([.00238,-.00238,.00238])
def unpack(p):return p[:,[0,2,1]]/U
def pack(p):return (p*U)[:,[0,2,1]]
def spline(x,controls):
    a,*ys=np.asarray(controls,float).T
    n=np.clip(np.searchsorted(a,x)-1,0,len(a)-2)
    h=(a[n+1]-a[n]);t=np.clip((x-a[n])/h,0,1)
    for v in ys:
        slopes=np.gradient(v,a)
        yield v[n]+(v[n+1]-v[n])*t*t*(3-2*t)+h*t*(1-t)*((1-t)*slopes[n]-t*slopes[n+1])
def ease(t):
    t=t.clip(0,1)
    return t*t*(3-2*t)
def remap(q,arm):
    B=np.eye(3) if arm else rot('Y',-.745)
    c=np.zeros(3) if arm else np.array([-128,34,251])
    x,y,z=((q-c)@B).T
    # Cross section controls x, center_y, center_z, lateral radius, sagittal radius.
    if arm:
        # Shift deltoid insertion distally, leave cuff and axilla at the old perimeter.
        # Rotate the biceps / triceps division slightly into the running posture.
        stations=[
            (-88,-89,591,19.6,20.9),(-76,-87,594,21.3,23.5),(-64,-85,596,23.4,26),
            (-49,-82.8,599.8,25.2,28.2),(-36,-80.7,603.2,26.3,28.55),
            (-22,-78.3,607.7,27.4,28.35),(-7,-75,612.9,29.4,29.95),
            (7,-72.35,617.2,32.1,32.1),(20,-70.2,620.35,33.5,32.6),
            (34,-68,621.3,31.1,30.45),(48,-67,622.4,24.9,24.9)]
        blend=ease((x+83)/18)*ease((37-x)/24)
    else:
        # Distal plane of the patella, condyles and asymmetric heads of gastrocnemius.
        stations=[
            (-207,-6.1,23,15.4,15.5),(-177,-5.1,21.8,17.6,18.5),(-141,-3.6,19.9,22.1,22.6),
            (-121,-2.85,18.6,25,25.6),(-99,-2,17.2,28.95,27.7),(-81,-1.5,16.4,29.92,27.5),(-67,-1.5,15.6,29.31,26.9),
            (-47,-.9,12.6,26.35,25.6),(-32,-.8,9.1,23.7,23.6),
            (-21,-.45,6.1,23.5,23.8),(-10,-.25,4.5,24.95,25.75),
            (2,.24,5.35,26.4,27.65),(17,.8,9.1,30,30.6),
            (31,1.16,11.95,33.1,34.2),(47,1.2,13.7,36.4,36.7)]
        blend=ease((x+194)/37)*ease((39-x)/20)
    cy,cz,ry,rz=spline(x,stations)
    a=np.arctan2((z-cz)/rz,(y-cy)/ry)
    def volume(pos,width,theta,girth):
        return np.exp(-((x-pos)/width)**2+2*(np.cos(a-theta)-1)/girth**2)
    if arm:
        delta=2.1*volume(-9,29,2.79,.52)+1.8*volume(-44,25,-1.76,.63)
        delta+=1.85*volume(-33,27,1.74,.56)-1.62*volume(-38,30,-2.83,.31)
        delta-=1.21*volume(-16,12,-2.19,.56)
    else:
        delta=2.12*volume(-91,43,2.66,.71)+1.62*volume(-69,31,.49,.78)
        delta+=1.13*volume(-119,51,-1.36,.28)-1.02*volume(-99,39,-2.06,.43)
        delta+=1.74*volume(-5,12,-1.52,.52)+1.21*volume(-10,13,-2.69,.43)
        delta+=1.38*volume(-57,24,2.14,.55)-1.42*volume(-54,19,1.45,.25)
        delta-=1.06*volume(-12,10,1.43,.52)
    dst=np.column_stack((x,cy+(ry+delta)*np.cos(a),cz+(rz+delta)*np.sin(a)))
    return q+blend[:,None]*((dst@B.T+c)-q),blend

def revise(q,index):
    if index in (14,19):
        return remap(q,index==14)[0]
    x,y,z=q.T
    if index==20:
        # Draw the raised hip into the waistband, give the support side a higher
        # gluteal shelf; short leg openings, gusset seam and stripe edges are fixed.
        shift=np.array(q)
        def bulge(a,b,c,dx,dy,dz):return np.exp(-((x-a)/dx)**2-((y-b)/dy)**2-((z-c)/dz)**2)
        fix=ease((z-355)/30)*ease((439-z)/19)*ease((x+72)/26)*ease((61-x)/29)
        shift[:,0]+=fix*(-6.4*bulge(-58,27,404,40,50,37)-3.7*bulge(-43,-30,398,33,48,30)+2.8*bulge(-66,4,413,29,14,36))
        shift[:,1]+=fix*(2.6*bulge(-21,65,394,34,30,30)-2*bulge(9,-64,400,43,34,27))
        shift[:,2]+=fix*(2.4*bulge(-14,0,377,41,21,32))
        return shift
    if index==18:
        # Right knee. Protect thigh, raised toe and the inside of the bent knee.
        stations=[(176,125.6,-38,15.9,15.2),(205,138,-37.6,19.6,17.1),(233,153,-37,24.1,20.96),
            (259,166,-36.5,29.08,25.5),(277,174.2,-36.1,32.3,27.94),(292,181,-35.5,32.1,27.7),
            (308,189,-35.1,32,27.1),(324,200,-33.7,29.85,25.13),(337,207.8,-32.5,27.86,24.65),(346,210,-32,30.6,24.2)]
        weight=ease((z-184)/39)*ease((344-z)/17)
    elif index==16:
        # The biceps turns away from the shoulder. Isolate the raised forearm
        # out at X > 120. Leave the near armpit and underside of the vest intact.
        stations=[(531,98,87,24,21.56),(550,94,84.5,25.9,23.1),(570,85.8,79.6,26.4,24.88),
            (584,80,75.2,28.12,27.51),(600,73.5,70.66,31.24,30.7),(614,71,69.28,32.12,31.32),
            (628,70.24,68,29.46,29.02),(640,68.18,67,23,23.1)]
        weight=ease((z-542)/25)*ease((633-z)/20)*ease((121-x)/11)*ease((y-40)/18)
    else:raise ValueError(index)
    cx,cy,rx,ry=spline(z,stations)
    a=np.arctan2((y-cy)/ry,(x-cx)/rx)
    def pad(h,r,theta,w):
        return np.exp(-((z-h)/r)**2+2*(np.cos(a-theta)-1)/w**2)
    if index==18:
        relief=1.84*pad(289,29,-2.04,.64)+.98*pad(260,34,-2.66,.66)+1.76*pad(300,24,2.48,.73)
        relief+=.94*pad(257,67,-.64,.28)-1.16*pad(276,39,-1.15,.31)
    else:
        relief=2.03*pad(598,23,.56,.62)+1.22*pad(570,30,-.34,.41)-1.63*pad(574,28,.78,.32)
    rebuilt=np.column_stack((cx+(rx+relief)*np.cos(a),cy+(ry+relief)*np.sin(a),z))
    result=q+weight[:,None]*(rebuilt-q)
    if index==18:
        # Patellar plane and quadriceps taper clear of the outside calf.
        result[:,0]+=2.16*np.exp(-((x-240)/10)**2-((z-357)/13)**2-((y+32)/12)**2)
    return result
