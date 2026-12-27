"""Cut additional loops through high strain sections before sculpting the canvas."""
def fold_garment(me,name):
    bm=bmesh.new()
    bm.from_mesh(me)
    region=garment_zones[name]
    top=name.startswith('08')
    # Only sleeve/head of the trousers, not trims or the belt.
    def accept(e):
        a,b=e.verts
        if a.index not in region or b.index not in region:return False
        mid=(a.co+b.co)*500
        x,y,z=mid
        if top:return y<-43 and z>1104 and (abs(x)>66 or z<1280) and z<1587
        return 387<z<994 and y<-24
    selection=[e for e in bm.edges if accept(e)]
    bmesh.ops.subdivide_edges(bm,edges=selection,cuts=2,use_grid_fill=True)
    bm.normal_update();bm.verts.index_update()
    paint=bm.verts.layers.color.get('Paint')
    deform=bm.verts.layers.deform.active
    # Path x0, z0 -> x1, z1, bow, half width, height.
    torso=[
        (281,1450,363,1290,-13,22,10),(319,1467,375,1345,5,14,9),
        (351,1436,407,1340,-9,13,7),(419,1538,444,1395,-21,20,6),
        (55,1235,316,1339,-26,21,10),(106,1183,287,1287,-15,15,9),
        (30,1159,204,1135,-14,16,9),(150,1180,255,1130,-8,14,9),
        (82,1395,108,1178,-28,19,6)]
    leg=[
        (19,811,185,955,-23,20,9),(39,861,177,892,-9,13,6),
        (65,796,205,673,-14,20,13),(50,764,182,702,2,16,7),
        (104,741,300,575,-31,19,9),(105,638,261,569,-13,16,8),
        (137,572,307,522,-12,14,7),(95,458,273,514,9,16,11),
        (98,427,294,466,8,14,7),(141,398,328,435,-8,16,10)]
    def raise_fold(x,z,a,b,c,d,bow,width,height):
        dx=c-a;dz=d-b
        L=sqrt(dx*dx+dz*dz)
        t=((x-a)*dx+(z-b)*dz)/(L*L)
        if t<=0 or t>=1:return 0,0
        curve=sin(pi*t)
        r=(((z-b)*dx-(x-a)*dz)/L-bow*curve)/width
        if abs(r)>3:return 0,0
        bulge=exp(-r*r)
        trough=exp(-((r+.99)/.66)**2)
        return (bulge-.83*trough)*curve*height,curve*(.165*bulge-.32*trough)
    for v in bm.verts:
        if v.index not in region and v.index<len(me.vertices):continue
        x,y,z=v.co*1000
        t=sm((-y-32)/108)
        if t<=0:continue
        amount=shade=0
        for spec in (torso if top else leg):
            h,f=raise_fold(abs(x),z+(0 if x>0 else 6),*spec)
            amount+=h;shade+=f
        if amount or shade:
            v.co+=v.normal*(amount*t*.001)
            if paint:
                c=v[paint]
                f=max(.65,1+t*shade*.58)
                v[paint]=(min(1,c[0]*f),min(1,c[1]*f),min(1,c[2]*f),1)
    # Support partial edge cuts with a true interior vertex so that no boundary
    # polygon can tessellate into a zero-area sliver along its subdivided edge.
    fans=set()
    for tri in bm.calc_loop_triangles():
        p,q,r=[loop.vert.co for loop in tri]
        if (q-p).cross(r-p).length<1.e-8 and len(tri[0].face.verts)>3:
            fans.add(tri[0].face)
    if fans:bmesh.ops.poke(bm,faces=list(fans),center_mode='MEAN')
    for v in bm.verts:
        weights=v[deform]
        raw=rig.normalized(dict(weights.items()))
        weights.clear()
        for k,val in raw.items():weights[k]=val
    bm.normal_update();bm.to_mesh(me);bm.free();me.update()

