"""Two local planes on the left loose fist. Standard library, direct skin/nail buffers only."""
import json,hashlib,math,struct
from pathlib import Path
from array import array
out=Path(__file__).resolve().parent.parent
def norm(x):return [a/math.hypot(*x) for a in x]
def cross(a,b):return [a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3)]
def counts(lines):
    edges={}
    for kind,ia,ip,face,p,q in lines:
        p=tuple(round(x,5) for x in p);q=tuple(round(x,5) for x in q)
        if p!=q:
            edges.setdefault(p,set()).add(q);edges.setdefault(q,set()).add(p)
    errors=sum(len(v)!=2 for v in edges.values())
    bounds=[]
    while edges:
        wave=[next(iter(edges))];xs=[];ys=[]
        while wave:
            u=wave.pop()
            if u not in edges:continue
            wave.extend(edges.pop(u));xs.append(u[0]);ys.append(u[1])
        bounds.append([min(xs),max(xs),min(ys),max(ys)])
    return dict(unpaired=errors,all_components=sorted(bounds),above_minus10=sum(b[-1]>-10 for b in bounds))
def scan(path,sha,selection,origin,A,B):
    A=norm(A);B=norm(B);D=norm(cross(B,A));basis=[A,B,D]
    planes={5.5:[],16.5:[]}
    with Path(path).open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==sha
        f.seek(12);j=struct.unpack('<I',f.read(4))[0];f.seek(20);g=json.loads(f.read(j))
        def get(i,fmt,component,cap):
            a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
            assert a['componentType']==component and a['count']<=cap and not v.get('byteStride') and not a.get('sparse')
            f.seek(j+28+a.get('byteOffset',0)+v.get('byteOffset',0))
            return f.read(a['count']*struct.calcsize(fmt))
        for mesh,primitive in selection:
            node=next(o for o in g['nodes'] if o.get('mesh')==mesh)
            assert node['name'].startswith(('17 ','18 ')) and not any(k in node for k in ['matrix','scale','translation','rotation'])
            p=g['meshes'][mesh]['primitives'][primitive];kind=g['materials'][p['material']]['name']
            buf=get(p['attributes']['POSITION'],'<fff',5126,83000)
            axis=array('d')
            for x,y,z in struct.iter_unpack('<fff',buf):
                axis.append(A[0]*(x*1000-origin[0])+A[1]*(y*1000-origin[1])+A[2]*(z*1000-origin[2]))
            def local(i):
                pt=struct.unpack_from('<fff',buf,12*i)
                return tuple(sum((1000*x-y)*w for x,y,w in zip(pt,origin,ax)) for ax in basis)
            idx=p['indices'];dt=g['accessors'][idx]['componentType'];typ={5125:'I',5123:'H'}[dt]
            for face,(i,k,l) in enumerate(struct.iter_unpack('<'+typ*3,get(idx,'<'+typ,dt,495000))):
                low=min(axis[i],axis[k],axis[l]);high=max(axis[i],axis[k],axis[l])
                if low>16.5 or high<5.5:continue
                for level,lines in planes.items():
                    if not low<=level<high:continue
                    pts=[]
                    for s,t in [(i,k),(k,l),(l,i)]:
                        if (axis[s]>level)==(axis[t]>level):continue
                        a=local(s);b=local(t);u=(level-a[0])/(b[0]-a[0])
                        pts.append([round(a[h]+u*(b[h]-a[h]),8) for h in (1,2)])
                    if len(pts)==2:lines.append((kind,mesh,primitive,face,*pts))
    return dict(path=path,sha256=sha,side='left / leading',scale='GLB × 1000',origin=origin,axes=basis,
        cuts={str(t):dict(components=counts(lines),segments=lines) for t,lines in planes.items()})
if __name__=='__main__':
    a=scan('art/maquette_refinements/face_audit/04/ready/Bolt.glb','3a026064f8b492985c38f777cae15f3d67bb2e17e903b71079e21e220eb57f26',[(16,0),(17,0)],[335.8,1530.8,-123.0],[23.45,11.2,0],[11.2,-23.45,-.74])
    b=scan('art/maquette_refinements/04_hands/wrist/closeup/Bolt.glb','774728c79efd580ef540414d3af11424b56173b36d1a344f009b1245a0f0e577',[(15,0),(15,1)],[352.13,1517.54,-123.52],[46.19,54.35,0],[54.35,-46.19,-13.78])
    for m in (a,b):
        for h,cut in m['cuts'].items():print(m['sha256'][:8],h,cut['components'])
    (out/'tips.json').write_text(json.dumps(dict(old=a,current=b),separators=(',',':')),encoding='utf8')
