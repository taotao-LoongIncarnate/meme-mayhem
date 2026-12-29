"""Read only Echo's skin. Tiny coordinate-index audit, no engine, loading or rendering of scenes."""
import json, struct, hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
source=Path('art/playable/echo/echo.glb')
with source.open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()==json.loads((here.parent/'images/echo-body.json').read_bytes())['source_sha256']
    f.seek(12);j=struct.unpack('<I',f.read(4))[0];f.seek(20);g=json.loads(f.read(j))
    p=next(x for x in g['meshes'][0]['primitives'] if g['materials'][x['material']]['name']=='echo.Skin')
    def read(i,code,fmt,n):
        a=g['accessors'][i];b=g['bufferViews'][a['bufferView']]
        assert a['componentType']==code and a['count']==n and 'byteStride' not in b and not a.get('sparse')
        f.seek(28+j+b.get('byteOffset',0)+a.get('byteOffset',0))
        return list(struct.iter_unpack(fmt,f.read(a['count']*struct.calcsize(fmt))))
    vertices=read(p['attributes']['POSITION'],5126,'<fff',13121)
    ids=[i for i, in read(p['indices'],5123,'<H',75978)]
# Union by identical vertex positions after rounding to 1 micrometre to accommodate split UVs.
def parts(unit):
    key=[tuple(round(c*unit) for c in v) for v in vertices]
    parent={a:a for a in key}
    def root(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]];a=parent[a]
        return a
    for i in range(0,len(ids),3):
        a,b,c=[root(key[t]) for t in ids[i:i+3]]
        parent[b]=a;parent[c]=a
    group={}
    for i,v in enumerate(vertices):group.setdefault(root(key[i]),[]).append(v)
    records=[]
    for vs in group.values():
        lo=[min(a) for a in zip(*vs)];hi=[max(a) for a in zip(*vs)]
        if lo[0]<-.73 and lo[1]<1.06 and hi[1]>.80:
            records.append(dict(points=len(vs),min_mm=[round(q*1000,2) for q in lo],max_mm=[round(q*1000,2) for q in hi]))
    # Strict edge through triangle interior only. Ignore coplanar, endpoint and edge contact.
    def minus(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
    def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
    def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    import math
    axis=(-.071,-.059,.016)
    axis=tuple(q/math.sqrt(dot(axis,axis)) for q in axis)
    wrist=(-.724,.989,.024)
    def hits(a,b,t):
        v,w,z=t
        e1=minus(w,v);e2=minus(z,v);d=minus(b,a);h=cross(d,e2);det=dot(e1,h)
        if abs(det)<1e-13:return False
        s=minus(a,v);u=dot(s,h)/det;q=cross(s,e1);r=dot(d,q)/det;l=dot(e2,q)/det
        if min(l,1-l,u,r,1-u-r)<=1e-5:return False
        pt=tuple(a[i]+l*d[i] for i in range(3))
        return pt
    def inside(pt):
        votes=[]
        for direction in [(.372,.419,.74),(-.36,-.41,.56),(.14,-.29,-.4)]:
            end=tuple(a+b for a,b in zip(pt,direction))
            votes.append(sum(bool(hits(pt,end,tri)) for _,_,tri in faces[bodies[0]])%2)
        return 'inside' if sum(votes)==3 else 'outside' if not sum(votes) else 'unknown'
    def pair(A,B):
        count=0;points=[]
        for lo,hi,p in A:
            for ll,hh,q in B:
                if hi[0]<ll[0] or hh[0]<lo[0] or hi[1]<ll[1] or hh[1]<lo[1] or hi[2]<ll[2] or hh[2]<lo[2]:continue
                pts=[pt for k in range(3) for pt in (hits(p[k],p[k-1],q),hits(q[k],q[k-1],p)) if pt]
                if pts:
                    count+=1;points.extend(pts)
        lengths=[1000*dot(minus(pt,wrist),axis) for pt in points]
        evidence={}
        if points and A is not faces[bodies[0]]:
            for pt in set(tuple(round(c,8) for c in pt) for pt in points):
                state=inside(pt) if closed else 'unknown'
                evidence[state]=evidence.get(state,0)+1
        return [count,round(min(lengths),2),round(max(lengths),2),evidence] if count else [0]
    bodies=sorted([a for a in group if min(v[0] for v in group[a])<-.73 and len(group[a])>=150 and min(v[1] for v in group[a])<1.06 and max(v[1] for v in group[a])>.80],key=lambda a:(-len(group[a]),min(v[1] for v in group[a])))
    faces={a:[] for a in bodies}
    for i in range(0,len(ids),3):
        a=root(key[ids[i]])
        if a in faces:
            tri=[vertices[t] for t in ids[i:i+3]]
            faces[a].append((tuple(map(min,zip(*tri))),tuple(map(max,zip(*tri))),tri))
    from collections import Counter
    edges=Counter(tuple(sorted((keypoint,keypoint2))) for _,_,tri in faces[bodies[0]] for k in range(3) for keypoint,keypoint2 in [(tuple(round(c*unit) for c in tri[k]),tuple(round(c*unit) for c in tri[k-1]))])
    closed=all(value==2 for value in edges.values())
    return dict(palm_edge_multiplicity_two=closed,components=sorted(records,key=lambda o:-o['points']),min_y_mm=[round(min(v[1] for v in group[a])*1000,2) for a in bodies],strict_crossing_triangle_pairs={f'{i}-{j}':pair(faces[a],faces[b]) for i,a in enumerate(bodies) for j,b in enumerate(bodies) if i<j})
if __name__=='__main__':
    report={str(unit):parts(unit) for unit in [1000000,100000]}
    for r in report.values():print(r['min_y_mm'],r['strict_crossing_triangle_pairs'])
    (here.parent/'echo-sections.json').write_text(json.dumps(report,indent=1),encoding='utf8')
