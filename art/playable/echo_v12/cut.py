"""V1.1 tailored ease and compression. Coordinates are garment space, in mm."""
def tuck(d,h,r):
 # Fell side has a steeper valley/ridge than the long side of the spread.
 x=d/r
 return h*(.76*g(x-.95)-.91*g((x+.24)/.81)+.31*g((x+1.55)/1.33))

def angle_dist(v):
 return atan2(sin(v),cos(v))

def sculpt_leg(rows,low,s):
 shade=[]
 def crease(p,a,upper=False):
  x,y,z=p
  x*=s
  fore=smooth((-y-37)/111)
  rear=smooth((y-29)/94)
  out=sin(a)
  # Crossgrain pulls behind the fly, then forks where the pocket takes the load.
  d=0.
  if z>735:
   mask=g((x-87)/102)*smooth((x+1)/38)
   d+=fore*mask*(tuck(z-871-.55*x,16,21)+tuck(z-837-.23*x,11,16))
   d+=rear*g((x-96)/105)*tuck(z-844+.35*x,10,16)
  if not upper:
   # Ease under the thigh gusset. Avoid the pocket and the crotch weld.
   x1=x-145
   u=angle_dist(a)
   outer=smooth((out+.13)/.96)
   side=g((u-.82)/1.18)
   front=g((u+.16)/1.3)
   inside=g((u+1.7)/1.15)
   back=g(angle_dist(a-pi)/1.36)
   d+=front*tuck(z-665-.48*x1-6*s,16,24)*g((z-653)/115)
   d+=inside*tuck(z-702-.53*y,13,21)
   # Diagonals radiate away from each side of the articulated knee.
   d+=tuck(z-574+.45*x1+.11*x1*x1/65,18,18)*front
   d+=tuck(z-527+.53*y,16,21)*outer
   d+=tuck(z-475+.41*x1-9*s,11,16)*front
   d+=tuck(z-491-.32*y,13,18)*inside
   d+=tuck(z-453-.32*x1,11,17)*back
   d+=tuck(z-432-.31*y+4*s,20,21)*outer
   d+=tuck(z-398-.54*x1,18,18)*front
   d+=tuck(z-359+.30*x1,13,18)*inside
   # The calf cannot fall past the ribbing. Two diagonals and short darts die at the cuff.
   d+=tuck(z-325+.33*x1+9*cos(a*2),15,17)*front
   d+=tuck(z-307+.47*y,17,15)*outer
   d+=tuck(z-287-.38*x1,14,16)*back
   d+=tuck(z-268-.21*x1-7*cos(3*a),14,13)*(.44+.56*front)
   d+=g((z-260)/53)*(9*sin(a*7+.019*z)+3*sin(a*11-z*.024))
   d*=smooth((z-221)/19)*smooth((828-z)/55)
   # Pressed crease travels along the front panel. Side seams stay relatively flat.
   d+=g((z-650)/112)*g((u+.23+.24*sin(z/112))/.19)*6
   d-=g((z-447)/77)*g((u-1.9)/.36)*8
   d-=g((z-351)/62)*6
   d+=g((z-270)/29)*6
  if upper:
   p.y-=d*cos(a);p.x+=d*sin(a)*s
  else:
   # Isolate the kneecap support from the creases which compress above and below it.
   cap=g((z-483)/99)
   d*=1-.68*cap*(front+back)
   d*=1-.53*g((z-516)/97)*outer
   d*=1-.33*g((z-377)/77)*outer
   d+=16*cap*g((u+.04)/.76)-13*cap*g(angle_dist(a-pi)/.87)
   d*=1-.16*g((z-309)/67)
   p+=V((s*sin(a)*d,-cos(a)*d,0))
   if p.x*s<3 and z<813:p.x=3*s
   # The back leg folds diagonally across the inside of the calf. Keep fabric
   # clear of this path, then relax the adjustment into cuff and upper seat.
   h=p.z-484
   inward=abs(p.x)-159+.088*h
   yr=-p.y-46
   ramp=smooth((p.z-218)/58)*smooth((792-p.z)/53)
   p.x+=s*17*exp(-((h+5)/224)**4)*smooth((-inward-28)/74)*ramp
   p.y-=30*exp(-((h+9)/252)**4)*smooth((-yr-18)/79)*ramp
   # The EX stance crosses 124 degrees of knee flexion. Reclaim ease specifically
   # along the two facing folds of the right posteromedial panel.
   if s<0:
    darts=(g((h+193)/53)+g((h-192)/65))*smooth((-inward+8)/60)*smooth((-yr-26)/67)*ramp
    p.y-=16*darts
    p.x-=4*darts
  shade.append(max(.44,min(1.21,1+d*.022)))
 # Crest rows subdivide the fly and the saddle without detaching either leg.
 for rr in rows:
  for j,p in enumerate(rr):crease(p,j*pi/24,True)
 for k,rr in enumerate(low):
  for j,p in enumerate(rr):
   if k==0:
    if j<=24:crease(p,j*pi/24,True)
    else:shade.append(1)
   else:crease(p,(j-4)*tau/32)
 return shade

def sculpt_body(rows,s):
 shade=[]
 for i,rr in enumerate(rows):
  for j,p in enumerate(rr):
   x=abs(p.x);y=p.y;z=p.z
   a=atan2(x,7-y)
   d=0
   mask=smooth((z-1008)/35)*smooth((1450-z)/45)*smooth(j/2)*smooth((24-j)/2)
   if mask:
    front=g((a-.68)/.53)
    side=g((a-1.59)/.70)
    back=g((a-2.28)/.87)
    d+=tuck(z-1224-.7*(x-130),14,22)*front
    d+=tuck(z-1326-.47*(x-130),11,24)*front
    d+=tuck(z-1172+.4*y,17,20)*side
    d+=tuck(z-1080-.36*y,12,19)*side
    d+=tuck(z-1077-.24*x,13,27)*back
    d+=g((z-1055)/49)*(10*sin(12*a+s)+5*sin(7*a+1.2))
    d*=mask
   p+=V((s*sin(a)*d,-cos(a)*d,0))
   shade.append(max(.52,min(1.15,1+d*.021)))
 return shade

def sleeve_folds(sleeve,s):
 # Diagonals across the upper arm and the sleeve below the elbow.
 out=[sleeve[0]];distance=[0]
 for i in range(1,len(sleeve)):
  if i in range(3,17):
   a,b,c,d=sleeve[i-2:i+2]
   out.append([.5625*(v+w)-.0625*(u+x) for u,v,w,x in zip(a,b,c,d)])
   distance.append(i-.5)
  out.append(sleeve[i]);distance.append(i)
 shade=[]
 for k,row in zip(distance,out):
  center=sum(row,V((0,0,0)))/36
  for j,p in enumerate(row):
   a=angle_dist(-pi/6-j*tau/36)
   lateral=sin(a)
   front=g((a-.2)/1.48)
   back=g(angle_dist(a-pi)/1.38)
   up=g((a-1.5)/1.03)
   d=0
   if 2<k<=17:
    d+=tuck(k-4.8+1.9*lateral,9,.98)*front
    # The underarm seam feeds a fan toward the biceps.
    under=g((a+1.39)/.94)
    d+=under*(tuck(k-3.25-1.6*cos(a),18,.78)+tuck(k-5.3+1.12*cos(a),11,.88))
    d+=tuck(k-7.82-1.53*lateral,21,.79)*front
    d+=tuck(k-8.6+1.55*cos(a),17,.82)*up
    d+=tuck(k-10.26+1.32*lateral,19,.79)*front
    d+=tuck(k-13.8-1.55*lateral,12,.9)*front
    d+=tuck(k-11.9+1.84*cos(a),15,.83)*back
    d+=tuck(k-6.95-1.42*lateral,9,.88)*back
    d+=tuck(k-15.6+.49*cos(a*3),11,.62)
    d+=g((k-16.1)/1.56)*(8*sin(a*7+.43*k+s)+4*sin(a*11-.31*k))
    d*=smooth((k-2)/1.6)*smooth((17.4-k)/1.1)
   p+=(p-center).normalized()*d
   shade.append(max(.45,min(1.2,1+d*.022)))
 return out,distance,shade



