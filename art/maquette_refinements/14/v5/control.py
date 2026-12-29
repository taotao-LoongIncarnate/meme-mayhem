"""14 | Portrait in red. Original static sculpture. Blender 4.5.18 LTS -b -t 2."""
import os
if os.name=='nt':
    import ctypes as ct
    k32=ct.windll.kernel32
    this=ct.c_void_p(-1)
    current,system=ct.c_size_t(),ct.c_size_t()
    if k32.GetProcessAffinityMask(this,ct.byref(current),ct.byref(system)):
        allowed=[1<<i for i in range(64) if current.value & (1<<i)]
        mask=sum(allowed[-2:])
        if not k32.SetProcessAffinityMask(this,ct.c_size_t(mask)): raise RuntimeError('CPU limit failed')
        if not k32.SetPriorityClass(this,64): raise RuntimeError('Priority limit failed')
        print('Blender idle priority, affinity',hex(mask),flush=True)
import bpy as b, math, random, sys, os, json
assert os.getenv('NEXT_FIGHTERS_SERIAL_ACTIVE') and b.app.background and b.app.version == (4,5,18)
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector as V, Matrix, Quaternion as Q
from pathlib import Path
D=Path(__file__).resolve().parent
MODE=sys.argv[-1]
U=.00231
import bmesh,hashlib,struct
from mathutils.bvhtree import BVHTree
from math import exp
def frame(s):
    u=V((s*.515,.075,-.854)).normalized()
    h=u.cross(V((s*.855,0,.515))).normalized()*s
    v=h.cross(u)*s
    # Match V4's final weight transfer at the wrist, including its lateral roll.
    center=V((s*185+7.41,40-.048*s*185*ease(29/119),403+.038*s*185))
    M=Matrix.Rotation(-.038,3,'Y')@Matrix((u,v,h)).transposed()
    adjusted=(M.col[0]-V((0,s*.088,0))).normalized()
    dorsal=adjusted.cross(M.col[1]).normalized()*s
    return center,Matrix((adjusted,dorsal.cross(adjusted)*s,dorsal)).transposed()
def G(a):return exp(-a*a)
def clip(x):return min(1.,max(0.,x))
def ease(t):t=clip(t);return t*t*(3-2*t)
def ring(a,z):
    return [(x,0) for x in range(a)]+[(a,y) for y in range(z)]+[(x,z) for x in range(a,0,-1)]+[(0,y) for y in range(z,0,-1)]
def orient(me):
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free();me.update()
def create(label,points,faces):
    m=b.data.meshes.new(label);m.from_pydata(points,[],faces);m.update()
    assert not m.validate(verbose=True)
    orient(m)
    return m
def cage(s):
    P=[];F=[];beds=[]
    def pt(p):P.append(tuple(p));return len(P)-1
    def bridge(a,b,skip=()):
        assert len(a)==len(b)
        for i in range(len(a)):
            if i not in skip:
                j=(i+1)%len(a)
                F.append((a[i],a[j],b[j],b[i]))
    # Continuous palm grid. Rows define the carpus, basal thumb socket and metacarpal arch.
    rings=[];perimeter=ring(24,4)
    stations=[(-3,11.1,10.45),(0,11.45,10.43),(4,12.46,10.39),(8,13.69,10.71),
              (12,15.28,10.88),(16,16.74,10.73),(20,18.26,10.06),(24,19.49,9.32),
              (28,20.27,8.62),(31.2,20.77,8.41),(34.7,21.21,8.06),(38,21.74,7.38),
              (40.2,22.10,6.87),(42.4,22.39,6.08)]
    for j,(a,w,d) in enumerate(stations):
        row={}
        for i,k in perimeter:
            x=i/12-1; y=k/2-1; t=ease((a-22)/20.4);m=ease((a-1)/26)
            u=a+t*(2.87*x-3.42*x*x+.63+.61*y)
            v=(w*(1-.065*(1-y*y)*(-1))*x-.68*m*(1-x*x)+.5*(1-m))
            v-=x*(abs(x)**6)*(.092-.063*t)*w
            v-=G((a-15)/10)*1.53*max(0,x)**3
            arch=(2.85*x*x-1.03*x)*m+.62*m
            arch+=2.11*max(x,0)**3*G((a-17)/11)
            h=arch+y*d*(1-(.48-.23*t)*abs(x)**4-.13*abs(x)**12)
            # Broad thenar/hypothenar eminences, oblique head line, asymmetric distal pads.
            if k==4:
                h+=5.09*G((u-17)/11)*G((v-9-.15*(u-12))/6.75)
                h+=2.24*G((u-17)/12)*G((v+11)/6.12)
                h-=2.58*G((u-23)/8.3)*G((v+.4)/7)
                h-=1.18*G((u-30-.19*v)/2.12)*G((v+1)/13)
                h-=.76*G((u-34+.135*v)/1.76)*G((v+5)/10)
                h-=.59*G((v-2.2-.024*(u-16)**2)/1.59)*G((u-17)/9)
                h+=sum(1.16*G((u-38-.145*l)/4.51)*G((v-l)/4.1) for l in (-15.6,-5.9,5.47,16))
            if k==0:
                for l in (-15.6,-5.9,5.47,16):
                    h-=(.44*G((u-22)/13)*G((v-l*(.39+.61*u/38))/3.23)
                       +1.27*G((u-36-.11*l)/5.93)*G((v-l)/4.64))
            row[i,k]=pt((u,v,h))
        rings.append(row)
        if j:
            bridge([rings[-2][p] for p in perimeter],[row[p] for p in perimeter],range(24,28) if 2<j<=8 else ())
    # Each crotch is a shared sidewall. No intersecting finger shells or palm caps.
    last=rings[-1]
    for i in (6,12,18):
        for k in (1,2,3):
            p=V(P[last[i,0]]).lerp(V(P[last[i,4]]),k/4)
            p.x-=1.2*sin(k*pi/4)
            last[i,k]=pt(p)
    for j in (3,4,5,6,7):
        for k in (1,2,3):del rings[j][24,k] # open socket, unused points culled below
    # Cross-section control points wrap the flattened nail side and the fuller finger pad.
    edge=ring(6,4)
    def profile(i,j):
        x=i/3-1;y=j/2-1
        if j in (0,4):
            return .834*x,y*(1-(.26 if j==0 else .39)*abs(x)**2.61)
        return x*(1.03-.153*y*y),y*.797
    def ray(root,rows,thumb=False):
        loop=root;cs=[V(q[:3]) for q in rows]
        for n,(u,v,h,r,d) in enumerate(rows):
            c=cs[n]
            tangent=(cs[min(n+1,len(cs)-1)]-cs[max(n-1,0)]).normalized()
            base=V((1,0,0)) if thumb else V((0,1,0))
            width=(base-tangent*base.dot(tangent)).normalized()
            top=tangent.cross(width).normalized()*(-1 if thumb else 1)
            tilt=(.13+.51*ease(n/5)) if thumb else 0
            if thumb:
                width,top=width*cos(tilt)+top*sin(tilt),top*cos(tilt)-width*sin(tilt)
            blend=ease((n+.15)/2.95)
            width=base.lerp(width,blend).normalized()
            top=V((0,0,1)).lerp(top,blend).normalized()
            if n==len(rows)-4:beds.append((c,tangent,width,top,r,d,thumb))
            new=[]
            for i,j in edge:
                x,y=profile(i,j)
                # Knuckle projection is dorsal, flexion creases are only volar.
                yy=y*d
                if not thumb and j==4:
                    if n in (3,7):yy-=.69*(1-x*x)
                    if n in (5,9):yy+=.38*(1-x*x)
                if j==0 and n in ((3,7) if not thumb else (3,)):yy-=.54*(1-x*x)
                if j==0 and len(rows)-5<=n<=len(rows)-3:yy+=.32*(1-x*x)
                new.append(pt(c+width*(x*r)+top*yy))
            bridge(loop,new);loop=new
        # Quad fingertip grid.
        grid=dict(zip(edge,loop))
        for i in range(1,6):
            for j in range(1,4):
                p=V(P[grid[i,0]]).lerp(V(P[grid[i,4]]),j/4)
                grid[i,j]=pt(p+tangent*(.42*(1-((i-3)/3)**2)*sin(j*pi/4)))
        for i in range(6):
            for j in range(4):F.append(tuple(grid[k] for k in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))))
    # Index to little finger: staggered finger rays in the wrist frame. Broad proximal phalanges.
    rays=[
      [(46,17.9,2.48),(49.6,19.7,2.28),(55.5,22.68,2.37),(58.7,24.22,2.86),(60.45,24.96,3.55),(63.7,26.13,4.82),(66.76,27.06,6.18),(68.42,27.47,7.02),(69.7,27.76,7.91),(71.26,28.13,9.19),(72.79,28.5,10.5),(74.3,28.78,11.89),(75.24,28.95,12.89),(75.67,29.02,13.37)],
      [(47.2,5.78,1.12),(51.3,6.02,.88),(57.45,6.53,.62),(61.1,6.96,1.16),(63.34,7.23,1.98),(67.9,7.67,3.4),(71.63,8.07,4.33),(73.5,8.25,5),(75.27,8.43,5.86),(77.25,8.6,6.94),(79.22,8.76,8.13),(81.24,8.9,9.31),(82.42,8.97,10.16),(82.99,9,10.62)],
      [(45.56,-6.24,1.36),(49.25,-6.94,1.65),(55.31,-7.91,2.13),(58.64,-8.39,2.96),(60.63,-8.62,3.97),(64.49,-9.14,6.21),(67.29,-9.63,7.91),(69.1,-9.98,9.06),(70.45,-10.22,10.25),(71.69,-10.49,11.87),(73.21,-10.8,13.87),(74.6,-11.08,15.81),(75.27,-11.25,16.95),(75.61,-11.33,17.46)],
      [(41.83,-17.4,3.5),(44.9,-18.8,3.9),(49.17,-21.49,4.62),(51.84,-23.25,5.39),(53.43,-24.2,6.46),(55.95,-25.9,8.61),(58.08,-27.4,10.37),(59.46,-28.41,11.58),(60.35,-29.19,12.89),(61.22,-30,14.43),(62.08,-30.88,16.1),(62.77,-31.72,17.87),(63.07,-32.04,18.93),(63.21,-32.17,19.42)]]
    for i,points in enumerate(rays):
        idx=18-6*i
        rows=[]
        for n,(u,v,h) in enumerate(points):
            r=[5.41,5.66,5.2,4.54][i]*[1.004,.946,.906,.922,.906,.84,.805,.813,.79,.777,.759,.696,.495,.277][n]
            d=[5.58,5.78,5.39,4.62][i]*[1.015,.939,.898,.911,.905,.852,.792,.791,.765,.746,.726,.643,.466,.236][n]
            weight=ease((n-1)/11)
            rows.append((u,v+s*weight*[1.12,-.9,-1.18,1.02][i],h+s*weight*[1.36,-1.15,1.73,-1.87][i],r,d))
        ray([last[idx+x,k] for x,k in edge],rows)
    ray([rings[2+i][24,j] for i,j in edge],[
         (18.84,21.3,4.88,9.48,8.46),(21.25,23.8,6.41,8.09,7.18),(23.41,26.22,7.41,6.49,6.18),
         (25.46,30.56,8.45,5.86,5.68),(26.13,33.08,9.36,5.62,5.24),(26.33,35.42,10.56,5.42,5.12),
         (26.38,37.68,12.18,5.14,4.89),(26.27,39.74,13.78,4.62,4.16),(26.06,41.16,15,3.16,2.96),(25.97,41.83,15.67,1.67,1.58)],True)
    keep=sorted({i for f in F for i in f});rename={j:i for i,j in enumerate(keep)}
    return [P[i] for i in keep],[tuple(rename[j] for j in f) for f in F],beds

def polish(me):
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.update()
def checks(me):
    bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table()
    assert all(e.is_contiguous and e.is_manifold for e in bm.edges)
    assert bm.calc_volume(signed=True)>0
    tree=BVHTree.FromBMesh(bm)
    bad=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(bm.faces[i].verts).intersection(bm.faces[j].verts)]
    for i,j in bad[:3]:print('CHECK overlap',i,j,bm.faces[i].calc_center_median(),bm.faces[j].calc_center_median())
    print('CHECK nonadjacent intersections',len(bad),flush=True)
    bm.free();return len(bad)

# Only the two authored hand control cages, one at a time. No scene, imported files, or rendering.
assert MODE=='cage'
work=D/'proof'
work.mkdir(exist_ok=True)
b.ops.wm.read_factory_settings(use_empty=True)
stats=[]
for s in (-1,1):
    points,faces,beds=cage(s)
    me=create('Surface',points,faces)
    o=b.data.objects.new('Test',me);b.context.scene.collection.objects.link(o)
    sub=o.modifiers.new('Form','SUBSURF');sub.levels=2;sub.render_levels=2
    b.context.view_layer.update()
    surf=b.data.meshes.new_from_object(o.evaluated_get(b.context.evaluated_depsgraph_get()))
    bm=bmesh.new();bm.from_mesh(surf);bm.faces.ensure_lookup_table()
    tree=BVHTree.FromBMesh(bm)
    collisions=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(bm.faces[i].verts).intersection(bm.faces[j].verts)]
    hits=[list(bm.faces[i].calc_center_median()) for i,j in collisions[:10]]
    nbad=sum(1 for e in bm.edges if not e.is_boundary and not e.is_contiguous)
    info=dict(side=s,cage_quads=len(faces),quads=len(bm.faces),wrist_boundary=sum(e.is_boundary for e in bm.edges),
        noncontiguous=nbad,collision_pairs=len(collisions),where=hits)
    print('CHECK',info,flush=True)
    stats.append(info)
    bm.free();b.data.objects.remove(o,do_unlink=True);b.data.meshes.remove(me);b.data.meshes.remove(surf)
(work/'cage.json').write_text(json.dumps(stats,indent=2))
assert not any(s['collision_pairs'] or s['noncontiguous'] for s in stats)

