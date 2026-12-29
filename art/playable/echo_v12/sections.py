"""Hand contact measurements. Input is real triangulated GLB in wrist space, all mm."""
def hardware(prims,d,read,pivot,wrist,axis,plate):
 pieces={}
 for mat in prims:
  name=d['materials'][mat['material']]['name'].split('.')[1]
  if name not in ('Satin','Enamel','Alloy','Signal'): continue
  attr=mat['attributes']
  v=(read(attr['POSITION'])-wrist)@axis.T*1e3
  id,w=read(attr['JOINTS_0']),read(attr['WEIGHTS_0'])
  ok=(w*(id==pivot)).sum(axis=1)>.9999
  # The only rigid Satin pieces on the grip bone are the case, readout and nails.
  # Nails are separated using whole connected islands, never clipping a triangle.
  tri=read(mat['indices']).reshape(-1,3).astype(int)
  tri=tri[ok[tri].all(axis=1)]
  if not len(tri):continue
  parent=np.arange(len(v))
  def root(j):
   while parent[j]!=j:
    parent[j]=parent[parent[j]]
    j=parent[j]
   return j
  for i,j,k in tri:parent[root(i)]=root(j);parent[root(k)]=root(j)
  ids=np.array([root(i) for i in tri[:,0]])
  for key in np.unique(ids):
   polys=v[tri[ids==key]]
   bounds=np.ptp(polys.reshape(-1,3),axis=0)
   if name=='Satin' and bounds[0]<90:continue
   part='screen' if name=='Enamel' else 'shell' if bounds[0]>230 else 'decoration'
   pieces.setdefault(part,[]).append(polys)
 return {k:np.concatenate(v) for k,v in pieces.items()}
def projected_area(pts,tri,which,g,limit=.25):
 # Sutherland-Hodgman half-space clipping. Only the bearing face is considered.
 area=0.
 for t in tri[which[tri].all(axis=1)&(g[tri]<=limit).any(axis=1)]:
  ring=[]
  for i,j in zip(t,[t[1],t[2],t[0]]):
   a,b=g[i]-limit,g[j]-limit
   if a<=0:ring.append(pts[i,:2])
   if (a<=0)!=(b<=0):ring.append(pts[i,:2]+(pts[j,:2]-pts[i,:2])*a/(a-b))
  if len(ring)>2:
   x,y=np.array(ring).T
   area+=abs(np.dot(x,np.roll(y,1))-np.dot(np.roll(x,1),y))*.5
 return round(float(area),2)
def slices(kinds):
 def cut(v,h):
  lines=[]
  side=v[:,:,1]>h
  for t in v[side.any(axis=1)&~side.all(axis=1)]:
   a=[]
   for i,j in [(0,1),(1,2),(2,0)]:
    if (t[i,1]>h)!=(t[j,1]>h):
     p=t[i]+(t[j]-t[i])*(h-t[i,1])/(t[j,1]-t[i,1])
     a.extend(p[[0,2]].round(4).tolist())
   if len(a)==4:lines.append(a)
  return lines
 return {str(h):{k:cut(v,h) for k,v in kinds.items()} for h in [135,108,83,58,103]}
def hit_tree(polys):
 return BVHTree.FromPolygons(polys.reshape(-1,3).tolist(),np.arange(len(polys)*3).reshape(-1,3).tolist(),all_triangles=True)

