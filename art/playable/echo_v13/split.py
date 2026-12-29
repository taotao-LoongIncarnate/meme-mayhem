import json,struct,math
m=json.load(open('candidates/2b866e6d/evidence/qa/hero-bones/trajectory.tsv.236.0.json'))['echo']
raw=open('../echo_v12/bearing/echo.glb','rb').read()
n=struct.unpack_from('<I',raw,12)[0]
d=json.loads(raw[20:20+n])
pr=d['meshes'][0]['primitives'][5]
names=[d['nodes'][i]['name'] for i in d['skins'][0]['joints']]
def get(attr,fmt,i):
 a=d['accessors'][pr['attributes'][attr]];start=28+n+d['bufferViews'][a['bufferView']].get('byteOffset',0)+a.get('byteOffset',0)
 return struct.unpack_from(fmt,raw,start+i*struct.calcsize(fmt))
def dot(x,y):return sum(i*j for i,j in zip(x,y))
def diff(x,y):return [i-j for i,j in zip(x,y)]
def pt(i):
 pos=get('POSITION','3f',i)+(1.,);q=get('JOINTS_0','4B',i);w=get('WEIGHTS_0','4f',i)
 return [1000*sum(h*dot(m['m'][m['names'].index(names[j])][k:k+4],pos) for j,h in zip(q,w)) for k in (0,4,8)]
for i in (9070,9227):
 for attr,fmt in [('POSITION','3f'),('NORMAL','3f'),('TEXCOORD_0','2f'),('JOINTS_0','4B'),('WEIGHTS_0','4f')]:
  print(i,attr,get(attr,fmt,i)==get(attr,fmt,i+1))
for f,g in [([9011,9070,9013],[9071,9125,9073]),([9173,9227,9229],[9226,9279,9228])]:
 for a,b in [(f,g),(g,f)]:
  p,q,r=map(pt,a);u=diff(q,p);v=diff(r,p)
  N=[u[i-2]*v[i-1]-v[i-2]*u[i-1] for i in range(3)]
  print(a,b,[round(dot(N,diff(pt(k),p))/math.hypot(*N),5) for k in b])
