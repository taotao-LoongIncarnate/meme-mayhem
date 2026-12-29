"""CPU only. Static 39-part input adapter for the local fighter-sculpt-review skill.
All components keep the original coordinates, indexing and materials. No animation.
"""
import sys, os, json, struct, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
P=ROOT.parents[3]
V3=ROOT.parent/'v3'
D=ROOT/'studies'/'final' if '--stage' in sys.argv else ROOT
sys.dont_write_bytecode=True
scripts=P/'tooling/skills/fighter-sculpt-review/scripts'
assert os.getenv('NEXT_FIGHTERS_SERIAL_ACTIVE')
sys.path.insert(0,str(scripts))
from review import Asset,sha,raster,sheet,geom,np,Image,ImageDraw,ImageFont,unit,shade
art=P/'art/concepts/克里斯蒂亚诺·罗纳尔多_Siuuu_三维卡通人物设定手板_主姿势与三视图.png'
assert sha(art)=='7dfd5b809bfc0886c2801173b671a260951d05f7c75814e1925ed6848c200896'
assert sha(V3/'Ronaldo.glb')=='3fffc1b615c99c7dd15304761176dec042ef94f2dcf44d9d5f9bedb61ff08263'
class Joined:
    def __init__(self,path):self.path=path
    def read_bytes(self):
        orig=self.path.read_bytes()
        n=struct.unpack_from('<I',orig,12)[0]
        g=json.loads(orig[20:20+n])
        assert len(g['meshes'])==len(g['nodes'])==39
        assert not g.get('animations') and not g.get('skins')
        assert all(set(nd)=={'name','mesh'} for nd in g['nodes'])
        assert sorted(nd['mesh'] for nd in g['nodes'])==list(range(39))
        parts=[];self.names=[]
        for mesh in g['meshes']:
            parts.extend(mesh['primitives'])
            self.names.extend([mesh['name']]*len(mesh['primitives']))
        g['meshes']=[dict(primitives=parts)]
        g['nodes']=[dict(mesh=0)]
        g['scenes']=[dict(nodes=[0])]
        block=json.dumps(g).encode()
        block+=b' '*(-len(block)%4)
        binary=orig[20+n:]
        return struct.pack('<4s4I',b'glTF',2,20+len(block)+len(binary),len(block),0x4e4f534a)+block+binary

def load(folder):
    wrap=Joined(folder/'Ronaldo.glb')
    m=Asset(wrap)
    m.parts_names=wrap.names
    return m
def compare(mode):
    assert mode in ('core','limbs')
    ms=[load(d) for d in ((V3 if mode=='core' else ROOT/'first'),D)]
    assert ms[0].parts_names==ms[1].parts_names
    def sel(m,labels):
        return np.flatnonzero(np.isin(m.mat,[i for i,s in enumerate(m.parts_names) if s.startswith(labels)]))
    report={'skill_sha256':sha(scripts/'review.py'),'v3_sha256':sha(V3/'Ronaldo.glb'),'v4_sha256':sha(D/'Ronaldo.glb'),'art_sha256':sha(art)}
    def sample(a):
        return [a.x,a.n,None]
    def alignment():
        c,s=np.cos,np.sin
        a,b,d=.29,-.347,-.034
        r=np.array([[c(a),-s(a),0],[s(a),c(a),0],[0,0,1]])@np.array([[1,0,0],[0,c(b),-s(b)],[0,s(b),c(b)]])@np.array([[c(d),0,s(d)],[0,1,0],[-s(d),0,c(d)]])
        conv=np.array([[1,0,0],[0,0,1],[0,-1,0]])
        return conv@r@conv.T
    def levels(m,raw):
        # Linear interpolation on the same front depth image. All feature coordinates
        # are in the design grid at 2.31 mm/unit, relative to the tragus.
        dep,idx,_,_=raster(raw,m.t,sel(m,'01.1'),np.zeros(3),.32,0,640)
        def at(x,z):
            i=int(round(319.5+4.62*x));j=int(round(319.5-4.62*z))
            return float(np.median(dep[j-1:j+2,i-1:i+2])*1000)
        result=[]
        for side in [-1,1]:
            for axis in (20,22,24):
                a,b,c=[at(side*axis,z) for z in (-7,-21,-34)]
                result.append(dict(side=side,x=axis,depth_mm=[round(v,2) for v in (a,b,c)],chord_gap_mm=round((13*a+14*c)/27-b,2)))
        return result
    def same():
        by={}
        for i,(part,sl) in enumerate(zip(ms[0].parts_names,ms[0].parts)):
            if part.startswith(('07.','01.6','01.7','01.2','05.')):
                x=ms[0].x[sl];y=ms[1].x[ms[1].parts[i]]
                assert np.array_equal(x,y),part
                by[part]=by.get(part,0)+len(x)
        return by
    report['unchanged_vertex_counts']=same()
    # Sideburn taper is constructed directly on the changing temporal surface.
    report['hair_bounds_shift_mm']={}
    for mtag in ['02.1','02.2','02.3']:
        boxes=[]
        for m in ms:
            points=m.x[np.unique(m.t[sel(m,mtag)])]
            boxes.append(np.array([points.min(0),points.max(0)]))
        report['hair_bounds_shift_mm'][mtag]=((boxes[1]-boxes[0])*1000).round(5).tolist()
    report['world_bounds_mm']=[(np.array([m.x.min(0),m.x.max(0)])*1000).round(4).tolist() for m in ms]
    assert np.array_equal(np.array(report['world_bounds_mm'][0])[:,1],np.array(report['world_bounds_mm'][1])[:,1])
    allfaces=[np.arange(len(m.t)) for m in ms]
    frames=[sample(m) for m in ms]
    if mode=='limbs':
        record={'earlier':sha(ROOT/'first'/'Ronaldo.glb'),'later':sha(D/'Ronaldo.glb'),'height':report['world_bounds_mm']}
        for i,(part,sl) in enumerate(zip(ms[0].parts_names,ms[0].parts)):
            if part.startswith(('01.','02.','05.','07.')):
                assert np.array_equal(ms[0].x[sl],ms[1].x[ms[1].parts[i]]),part
        def panel(name,labels,origin,span,angles,n):
            faces=[sel(m,labels) for m in ms]
            record[name]=sheet(ms,frames,faces,np.array(origin),span,angles,n,D/(name+'.png'),'detail')
        panel('Hands',('04.2  Right','04.3  Right'),(-.459,.858,-.083),.253,[-44,0,57,180],280)
        panel('Calves',('06.1  Right','06.2  Right','07.1  Right','07.2  Right','07.3  Right'),(-.32,.382,.01),.829,[0,50,90,180],315)
        panel('Sleeves',('03.','04.1','04.2','01.9'),(0,1.426,0),.729,[0,45,180],290)
        def widths(m):
            # Exact intersections of right sock with horizontal sections, in GLB metres.
            q=m.x[m.t[sel(m,'06.2  Right')]]
            a,b=q.reshape(-1,3),np.roll(q,-1,1).reshape(-1,3)
            result={}
            for mm in (140,165,181,210,260,315,350,385,412,440,470):
                h=mm/1000
                mask=(a[:,1]<h)!=(b[:,1]<h)
                i,j=a[mask],b[mask]
                section=i+(j-i)*((h-i[:,1])/(j[:,1]-i[:,1]))[:,None]
                result[str(mm)]=(np.ptp(section[:,[0,2]],axis=0)*1000).round(2).tolist()
            return result
        record['right_sock_XZ_mm']=[widths(m) for m in ms]
        (D/'limbs.json').write_text(json.dumps(record,indent=2,allow_nan=False),encoding='utf8')
        print('CHECK limbs',record['right_sock_XZ_mm'])
        return
    report['whole']=sheet(ms,frames,allfaces,np.array([0,.92,0]),2.02,[0,40,90,180],374,D/'Body.png','body')
    print('CHECK full silhouettes', flush=True)
    report['shoulders']=sheet(ms,frames,allfaces,np.array([0,1.437,0]),.78,[-20,45,110],285,D/'Shoulders.png','detail')
    # Static model is untouched. Rotate camera coordinates by the measured head basis.
    rot=alignment()
    front=[((m.x-np.array([0.,733.5,9.1])*.00231)@rot,m.n@rot,None) for m in ms]
    heads=[sel(m,'01.1') for m in ms]
    report['cheek']= [levels(m,f[0]) for m,f in zip(ms,front)]
    for m in ms:
        m.visible[:]=False
        m.visible[sel(m,('01.1','01.2','01.3','01.4','01.5','01.6','01.7','01.8','02.'))]=True
    report['head']=sheet(ms,front,heads,np.array([0,.013,.003]),.328,[0,40,90],318,D/'Head.png','head')
    def compact():
        # Two rows of complete grey head views, then the model's primary surface without
        # teeth, brows, lips, lids or hair. Exactly the same light and scale in A and B.
        size=320
        tile=Image.new('RGB',(size*4,4*size+45),(22,28,36))
        title=ImageDraw.Draw(tile);font=ImageFont.load_default(size=17)
        for col,angle in enumerate([-36,0,40,90]):
            title.text((size*col+10,12),f'{angle} deg',font=font,fill='#e1d3bf')
            for row,(m,(x,n,_)) in enumerate(zip(ms,front)):
                for k,ix in enumerate([np.flatnonzero(m.visible),heads[row]]):
                    buf=raster(x,m.t,ix,np.array([0,.013,.003]),.328,angle,size)
                    tile.paste(shade(m,x,n,buf,'clay'),(size*col,45+size*(row+2*k)))
        for i,s in enumerate(['V3','V4','V3 skin','V4 skin']):
            title.text((8,50+size*i),s,fill='#efcf83',font=font)
        tile.save(D/'HeadClay.png')
    compact()
    print('CHECK cheek',report['cheek'])
    (D/'diagnosis.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf8')
if __name__=='__main__':
    import gc
    for mode in ['core','limbs']:
        compare(mode)
        gc.collect()
