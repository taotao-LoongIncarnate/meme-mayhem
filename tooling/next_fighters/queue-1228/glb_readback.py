"""Read one small GLB header/JSON. No scene writes, image decode or external URIs."""
import sys,struct,json
from pathlib import Path
def main():
    if len(sys.argv)!=2:raise SystemExit("usage: glb_readback.py file.glb")
    p=Path(sys.argv[1]).resolve(strict=True)
    if not p.is_file() or p.suffix.lower()!='.glb' or p.stat().st_size>64*1024**2:
        raise SystemExit("requires one local GLB up to 64 MiB")
    with p.open('rb') as fp:
        magic,ver,total,n,kind=struct.unpack('<4sIII4s',fp.read(20))
        if (magic,ver,total,kind)!=(b'glTF',2,p.stat().st_size,b'JSON') or n>2*1024**2 or n+20>total:
            raise SystemExit("bad GLB v2 or JSON over 2 MiB")
        g=json.loads(fp.read(n))
    a=g.get('accessors',[])
    ps=[s for mesh in g.get('meshes',[]) for s in mesh['primitives']]
    count=lambda pr:a[pr['attributes']['POSITION']]['count']
    print(json.dumps({'name':p.name,'bytes':total,'primitives':len(ps),
        'positions':sum(count(pr) for pr in ps),
        'triangles':sum((a[pr['indices']]['count'] if 'indices' in pr else count(pr))//3 for pr in ps if pr.get('mode',4)==4),
        'joint_counts':[len(s['joints']) for s in g.get('skins',[])],'images':len(g.get('images',[]))},ensure_ascii=False))
if __name__=='__main__':main()
