"""2D engineering section through two fixed mesh regions. No scene evaluation."""
from pathlib import Path
import hashlib,json,struct,math
base=Path('.runs/next_fighters/pro_reference/einar')
out=Path(__file__).resolve().parent.parent
def head():
    doc=json.loads((base/'meshes.json').read_bytes())
    obj=doc['GEO-einar_head'];M=obj['mat']
    with (base/'einar.raw').open('rb') as f:
        def load(layer,fmt):
            p,size,_,count=obj['layers'][layer]
            assert size<160000 and count*struct.calcsize(fmt)==size
            f.seek(p);return struct.iter_unpack(fmt,f.read(size))
        pts=[]
        for x,y,z in load('0','<fff4x'):
            X,Y,Z=(x*M[j]+y*M[j+4]+z*M[j+8]+M[j+12] for j in range(3))
            pts.append((X,Z,-Y))
        ids=[i for i, in load('26','<i4x')]
        return pts,[ids[l:l+n] for l,n in load('25','<ii4x')]
def oath():
    manifest=json.loads((out.parent/'pro_reference/manifest.json').read_bytes())
    with Path('art/playable/oath/oath.glb').open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==manifest['oath']['source_sha256']
        f.seek(12);j=struct.unpack('<I',f.read(4))[0];f.seek(20);g=json.loads(f.read(j))
        p=next(x for x in g['meshes'][0]['primitives'] if g['materials'][x['material']]['name']=='00 Warm')
        def read(i,fmt,count):
            a=g['accessors'][i];b=g['bufferViews'][a['bufferView']]
            assert count==a['count'] and 'byteStride' not in b
            f.seek(j+28+b.get('byteOffset',0)+a.get('byteOffset',0))
            return struct.iter_unpack(fmt,f.read(count*struct.calcsize(fmt)))
        points=[];polys=[]
        for name,nv,ni in [('00 Warm',13701,55578),('06 Stubble',693,2982)]:
            p=next(x for x in g['meshes'][0]['primitives'] if g['materials'][x['material']]['name']==name)
            ids=[i+len(points) for i, in read(p['indices'],'<H',ni)]
            polys.extend(ids[i:i+3] for i in range(0,len(ids),3))
            points.extend(read(p['attributes']['POSITION'],'<fff',nv))
        return points,polys
def section(pair,F,level):
    points,polys=pair
    X=-.105*F;lines=[]
    for face in polys:
        if not any(abs(points[k][1]-level)<.79*F and points[k][2]>.18*F for k in face):continue
        cut=[]
        for j in range(len(face)):
            a,b=points[face[j-1]],points[face[j]]
            if (a[0]<X)==(b[0]<X):continue
            s=(X-a[0])/(b[0]-a[0])
            cut.append([(a[2]+(b[2]-a[2])*s)/F,(a[1]+(b[1]-a[1])*s-level)/F])
        if len(cut)==2:lines.append(cut)
    return dict(F=F,x=X,eye=level,segments=lines)
both={'Einar':section(head(),.155,1.675),'Oath':section(oath(),.354,1.915)}
def profile(lines,y):
    return sorted(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]) for a,b in lines if (a[1]<y)!=(b[1]<y))
for k,row in both.items():
    lines=row['segments']
    print(k,len(lines),[(y,[round(v,3) for v in profile(lines,y)]) for y in [-.20,-.30,-.40,-.45,-.50,-.55,-.60,-.65,-.7]])
    row['depth_anchor']=max(profile(lines,-.2))
(out/'chin.json').write_text(json.dumps(both,indent=1),encoding='utf8')
