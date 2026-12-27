# Direction-independent contact occlusion in the exported COLOR_0 stream.
# Intentionally short reach to keep moving joints uncluttered.
from mathutils.bvhtree import BVHTree
points=[];tris=[]
for ob in obs:
    me=ob.data;base=len(points)
    points.extend([v.co.copy() for v in me.vertices])
    me.calc_loop_triangles()
    tris.extend(tuple(i+base for i in t.vertices) for t in me.loop_triangles)
tree=BVHTree.FromPolygons(points,tris,all_triangles=True)
samples=13
rays=[]
for i in range(samples):
    a=i*2.39996;r=sqrt((i+.5)/samples)
    rays.append(V((r*cos(a),r*sin(a),sqrt(1-r*r))))
for ob in obs:
    me=ob.data
    colors=me.color_attributes['Paint'].data
    depth=.043 if int(ob.name[:2])<=5 else .064
    for i,v in enumerate(me.vertices):
        n=v.normal
        if n.length<.1:continue
        start=v.co+.0006*n
        alignment=Z.rotation_difference(n)
        ao=0.
        for ray in rays:
            p,normal,hit,dist=tree.ray_cast(start,alignment@ray,depth)
            if p is not None:ao+=(1-dist/depth)**1.3
        factor=max(.47,1-.88*ao/samples)
        r,g,b,a=colors[i].color
        colors[i].color=(r*factor,g*factor**1.19,b*factor**1.13,a)
del tree,points,tris

