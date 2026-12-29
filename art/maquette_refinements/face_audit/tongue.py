"""Single 1,584-vertex component. Keep every position byte; reverse winding and normal, not the separate groove."""
from inspect_faces import *
from shutil import copyfile
g,_=items['61']
dest=A/'61'/'study';dest.mkdir(exist_ok=True)
assert sha(g)==json.loads((A/'61'/'evidence.json').read_text('utf8'))['sha256'][g.name]
d,base=load(g)
p,=[p for p in d['meshes'][8]['primitives'] if d['materials'][p['material']]['name']=='Tongue']
assert 'TANGENT' not in p['attributes']
def readone(g,i):
    a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
    dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']])
    assert 'byteStride' not in v
    offset=base+v.get('byteOffset',0)+a.get('byteOffset',0)
    count=a['count']*(3 if a['type']=='VEC3' else 1)
    with g.open('rb') as f:
        f.seek(offset)
        return offset,np.frombuffer(f.read(count*dt.itemsize),dt).reshape(-1,3)
def params(g):
    return [readone(g,i) for i in (p['attributes']['POSITION'],p['attributes']['NORMAL'],p['indices'])]
def stats(arr):
    pts,n,tri=[a[1] for a in arr]
    v=pts.astype(float);x,y,z=(v-v.mean(0))[tri].transpose(1,0,2)
    e=np.concatenate([tri[:,[i,(i+1)%3]] for i in range(3)]).astype('i8')
    assert np.array_equal(np.sort(e[:,0]*len(v)+e[:,1]),np.sort(e[:,1]*len(v)+e[:,0]))
    result=topo((v,n,tri,'Tongue'))
    assert not result['boundary_edges'] and not result['overused_edges'] and not result['zero_area']
    result.update(signed_mm3=round(float((x*np.cross(y,z)).sum()/6*1e9),3),
            centroid_normal_dot_mm=round(float(((v-v.mean(0))*n).sum(1).mean()*1000),3))
    return result
old=params(g);first=stats(old)
assert first['signed_mm3']<0
new=dest/'Einstein_Winding.glb'
copyfile(g,new)
with new.open('r+b') as f:
    f.seek(old[1][0]);f.write((-old[1][1]).tobytes())
    f.seek(old[2][0]);f.write(old[2][1][:,[0,2,1]].tobytes())
fixed=params(new);last=stats(fixed)
assert first['signed_mm3']==-last['signed_mm3'] and first['centroid_normal_dot_mm']==-last['centroid_normal_dot_mm']
assert np.array_equal(old[0][1],fixed[0][1]) and np.array_equal(-old[1][1],fixed[1][1])
assert np.array_equal(old[2][1][:,[0,2,1]],fixed[2][1])
assert load(new)[0]==d and not d.get('animations') and not d.get('skins')
# Streaming comparison of every other byte.
with g.open('rb') as f,new.open('rb') as h:
    for start,end in sorted([(o,o+v.nbytes) for o,v in old[1:]])+[(g.stat().st_size,0)]:
        while f.tell()<start:
            size=min(start-f.tell(),65536)
            assert f.read(size)==h.read(size)
        if end:f.seek(end);h.seek(end)
R,_=upright(g)
ctr,span=bounds([(old[0][1],)])
ims=[]
for part in [old,fixed]:
    ms=[(*[v for o,v in part],'Tongue')]
    ims.append(row([raster(ms,R@rot('Y',math.radians(angle)),(256,256),ctr,span.max()*1.45,True)[0] for angle in [0,-40,90]]))
out=Image.new('RGB',(768,516),'#e1b595');out.paste(ims[0]);out.paste(ims[1],(0,260))
out.save(dest/'before_after.png')
result=dict(before=first,after=last,original=sha(g),sha256=sha(new),all_other_bytes_equal=True,material_double_sided=d['materials'][p['material']]['doubleSided'])
(dest/'comparison.json').write_text(json.dumps(result,indent=2),'utf8')
print(result)
