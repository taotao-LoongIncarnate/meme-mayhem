"""Same 1600 x 900 physical cameras; reconstruct both actor orientations and both eyes."""
from pathlib import Path
exec(Path('eye.py').read_text('utf8'))
framefile=Path('../fitted/micro/inputs/v11-trace.json')
assert screen.sha(framefile)=='b88815bf92d617d1899b9b1a872963403019f370d045ede4af512c2f08370d4e'
cases=[65,126,487,894]
filedata=json.loads(framefile.read_bytes())
samples=4
size2=36*samples
def pose(sk):
    def solve(field):
        raw=screen.parse_matrices(sk[field],'trace')
        parents={screen.name(b):screen.name(v) if v else None for b,v in sk['parents'].items()}
        cache={}
        def bone(j):
            if j not in cache:
                par=parents[j]
                cache[j]=(bone(par) if par else np.eye(4))@raw[j]
            return cache[j]
        return {j:bone(j) for j in raw}
    r=solve('rest');a=solve('local')
    return {j:a[j]@np.linalg.inv(r[j]) for j in a}
def read():
    with source.open('rb') as f:
        f.seek(12);length=struct.unpack('<I',f.read(4))[0]
        f.seek(20);g=json.loads(f.read(length))
        def field(i):
            a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
            f.seek(28+length+a.get('byteOffset',0)+v.get('byteOffset',0))
            typ={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']]
            width={'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
            data=np.fromfile(f,typ,a['count']*width).reshape(-1,width)
            return data/np.iinfo(typ).max if a.get('normalized') else data
        for prim,pr in enumerate(g['meshes'][0]['primitives']):
            data={k:field(a) for k,a in pr['attributes'].items() if k!='TEXCOORD_0'}
            tri=field(pr['indices']).reshape(-1,3)
            tags=np.array([salient.get(tuple(pt),'other')for pt in data['POSITION'].astype(float)[tri[:,0]]*1000]) if prim in (0,1,3) else np.full(len(tri),'other')
            yield data,tri,tags

def image_at(step,mirror):
    row=next(r for r in filedata if r['mirror']==mirror and r['step']==step)
    sk=next(a for a in row['actors'] if a['id']=='oath')['skeletons'][0]
    mat=pose(sk)
    bones=np.array([mat[nm]for nm in names])
    cam=np.linalg.inv(screen.affine(row['camera_world']))@screen.affine(sk['skeleton_world'])
    x0,y0=np.rint(sk['projected'][eye])
    focal=450/np.tan(np.deg2rad(row['fov']*.5))
    depth=np.full((size2,size2),-np.inf)
    color=np.zeros((size2,size2,3),np.uint8)
    tags=np.full((size2,size2),'other',dtype='<U6')
    pivot=rest[names.index(eye),:3,3]
    headcam=np.linalg.inv(cam@mat['head'])[:3,3]
    ray=screen.unit(headcam-pivot)
    for data,tri,groups in objects:
        weights=data['WEIGHTS_0'];ind=data['JOINTS_0']
        M=np.sum([weights[:,k,None,None]*bones[ind[:,k],:3,:]for k in range(4)],axis=0)
        p=np.einsum('ijk,ik->ij',M[:,:,:3],data['POSITION'])+M[:,:,3]
        p=p@cam[:3,:3].T+cam[:3,3]
        xy=p[:,:2]*focal/(-p[:,2:])+[800-x0,y0-450]
        ids=np.flatnonzero(((xy[tri].min(1)<18)&(xy[tri].max(1)>-18)).all(1))
        if not len(ids):continue
        proj=np.column_stack([xy,-1/p[:,2]])
        buf=screen.raster(proj,tri,ids,np.zeros(3),36,0,size2)
        hit=(buf[0]>depth)&(buf[1]>=0)
        depth[hit]=buf[0][hit];tags[hit]=groups[buf[1][hit]]
        nn=np.einsum('ijk,ik->ij',M[:,:,:3],data['NORMAL'])@cam[:3,:3].T
        m=SimpleNamespace(t=tri,c=data['COLOR_0'][:,:3])
        color[hit]=np.asarray(screen.shade(m,proj,screen.unit(nn),buf,'color'))[hit]
    paint=np.zeros_like(color)+45
    for tag,tint in {'white':[238,233,222],'iris':[11,169,190],'upper':[200,109,67],'lower':[148,75,55],'brow':[98,80,70]}.items():paint[tags==tag]=tint
    blink=math.dist(sk['local'][lid][3],sk['rest'][lid][3])/.032
    record={'step':step,'blink':round(blink,4),'roi_center':[x0,y0],'az':round(math.degrees(math.atan2(ray[0],ray[2])),2),'el':round(math.degrees(math.asin(ray[1])),2),'projected_px2':{tag:float(np.sum(tags==tag)/samples**2)for tag in ['upper','white','iris']}}

    record.update(mirror=mirror,side=side,source=screen.sha(source))
    return record,Image.fromarray(color),Image.fromarray(paint)
results=[];cards={}
for side in ['.R','.L']:
    for source in [prior,current]:
        setup(source,side)
        salient={tuple(x[k]):tag for tag in ['upper','lower','white','iris','brow'] for k in np.unique(t[labels==tag])}
        objects=list(read())
        for mirror in [False,True]:
            for step in cases:
                info,col,mask=image_at(step,mirror)
                results.append(info)
                cards[side,source,mirror,step]=(info,col,mask)
                if step==487 or (info['blink']>=.999 and info['projected_px2']['white']):print(side,source,mirror,step,info['projected_px2'],flush=True)
        del objects
Path('camera.json').write_text(json.dumps({'capture':screen.sha(framefile),'samples_per_axis':samples,'samples':results},indent=2),'utf8')
for page,subset in [('impact',[65,487]),('other',[126,894])]:
    board=Image.new('RGB',(936,1112),'#111822')
    pen=ImageDraw.Draw(board)
    f=ImageFont.truetype('arialbd.ttf',17)
    for i,step in enumerate(subset):
        for m,mirror in enumerate([False,True]):
            y=10+(i*2+m)*275
            for j,side in enumerate(['.R','.L']):
                for k,src in enumerate([prior,current]):
                    a=10+(j*2+k)*231
                    record,col,mask=cards[side,src,mirror,step]
                    pen.text((a+5,y),str(step)+(' M' if mirror else ' F')+'  '+side+'   '+('AFTER' if k else 'BEFORE'),font=f,fill='#ffa66c' if k else '#9eb1c8')
                    board.paste(col.resize((222,222),Image.Resampling.NEAREST).crop((0,32,222,160)),(a,y+23))
                    board.paste(mask.resize((222,222),Image.Resampling.NEAREST).crop((0,50,222,140)),(a,y+151))
                    q=record['projected_px2']
                    pen.text((a+5,y+244),f"W {q['white']:.2f}    I {q['iris']:.2f}",font=f,fill='white')
    board.save(page+'.png')
