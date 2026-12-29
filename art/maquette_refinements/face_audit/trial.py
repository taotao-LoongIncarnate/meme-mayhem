"""04 • Posterior chain study. Standalone GLB only. No animation or material edits."""
from inspect_faces import *
U=np.array([.00238,-.00238,.00238])
def unpack(p):return p[:,[0,2,1]]/U
def pack(p):return (p*U)[:,[0,2,1]]
def spline(x,controls):
    a,*ys=np.asarray(controls,float).T
    n=np.clip(np.searchsorted(a,x)-1,0,len(a)-2)
    h=(a[n+1]-a[n]);t=np.clip((x-a[n])/h,0,1)
    for v in ys:
        slopes=np.gradient(v,a)
        yield v[n]+(v[n+1]-v[n])*t*t*(3-2*t)+h*t*(1-t)*((1-t)*slopes[n]-t*slopes[n+1])
def ease(t):
    t=t.clip(0,1)
    return t*t*(3-2*t)
def remap(q,arm):
    B=np.eye(3) if arm else rot('Y',-.745)
    c=np.zeros(3) if arm else np.array([-128,34,251])
    x,y,z=((q-c)@B).T
    # Cross section controls x, center_y, center_z, lateral radius, sagittal radius.
    if arm:
        # Shift deltoid insertion distally, leave cuff and axilla at the old perimeter.
        # Rotate the biceps / triceps division slightly into the running posture.
        stations=[
            (-88,-89,591,19.6,20.9),(-76,-87,594,21.3,23.5),(-64,-85,596,23.4,26),
            (-49,-82.8,599.8,25.2,28.2),(-36,-80.7,603.2,26.3,28.55),
            (-22,-78.3,607.7,27.4,28.35),(-7,-75,612.9,29.4,29.95),
            (7,-72.35,617.2,32.1,32.1),(20,-70.2,620.35,33.5,32.6),
            (34,-68,621.3,31.1,30.45),(48,-67,622.4,24.9,24.9)]
        blend=ease((x+83)/18)*ease((37-x)/24)
    else:
        # Distal plane of the patella, condyles and asymmetric heads of gastrocnemius.
        stations=[
            (-99,-2,17.2,30,27.7),(-81,-1.5,16.4,31.1,27.5),(-67,-1.5,15.6,29.9,26.9),
            (-47,-.9,12.6,26.35,25.6),(-32,-.8,9.1,23.7,23.6),
            (-21,-.45,6.1,23.5,23.8),(-10,-.25,4.5,24.95,25.75),
            (2,.24,5.35,26.4,27.65),(17,.8,9.1,30,30.6),
            (31,1.16,11.95,33.1,34.2),(47,1.2,13.7,36.4,36.7)]
        blend=ease((x+89)/28)*ease((39-x)/20)
    cy,cz,ry,rz=spline(x,stations)
    a=np.arctan2((z-cz)/rz,(y-cy)/ry)
    def volume(pos,width,theta,girth):
        return np.exp(-((x-pos)/width)**2+2*(np.cos(a-theta)-1)/girth**2)
    if arm:
        delta=2.1*volume(-9,29,2.79,.52)+1.8*volume(-44,25,-1.76,.63)
        delta+=1.85*volume(-33,27,1.74,.56)-1.62*volume(-38,30,-2.83,.31)
        delta-=1.21*volume(-16,12,-2.19,.56)
    else:
        delta=1.74*volume(-5,12,-1.52,.52)+1.21*volume(-10,13,-2.69,.43)
        delta+=1.38*volume(-57,24,2.14,.55)-1.42*volume(-54,19,1.45,.25)
        delta-=1.06*volume(-12,10,1.43,.52)
    dst=np.column_stack((x,cy+(ry+delta)*np.cos(a),cz+(rz+delta)*np.sin(a)))
    return q+blend[:,None]*((dst@B.T+c)-q),blend
def trial():
    g,_=items['04'];d,base=load(g)
    out=A/'04'/'study';out.mkdir(exist_ok=True,parents=True)
    assert sha(g)==json.loads((A/'04'/'evidence.json').read_text('utf-8'))['sha256'][g.name]
    data=bytearray(g.read_bytes())
    def attr(i):
        a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
        dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        assert 'byteStride' not in v
        return np.ndarray((a['count'],3) if a['type']=='VEC3' else (a['count']//3,3),dt,data,base+v.get('byteOffset',0)+a.get('byteOffset',0))
    result=dict(original=sha(g),changed={},altered_attributes=['POSITION','NORMAL'],unit='mm')
    for j in [14,19]:
        mesh=d['meshes'][j]
        pr,=mesh['primitives']
        pts=attr(pr['attributes']['POSITION']); normals=attr(pr['attributes']['NORMAL']);tr=attr(pr['indices'])
        prev=pts.copy()
        q=unpack(prev)
        arm=j==14
        cand,b=remap(q,arm)
        pts[b>0]=pack(cand[b>0])
        assert np.array_equal(prev[b==0],pts[b==0])
        ac=d['accessors'][pr['attributes']['POSITION']]
        ac.update(min=pts.min(0).tolist(),max=pts.max(0).tolist())
        def cross(p):
            v,w,t=p[tr].transpose(1,0,2)
            return np.cross(w-v,t-v).astype(float)
        n0=cross(prev);n1=cross(pts)
        agree=(n1*n0).sum(1)
        assert np.all(agree>0),(mesh['name'],np.sum(agree<=0))
        vn=np.zeros_like(pts,dtype='f8')
        for col in tr.T:np.add.at(vn,col,n1)
        vn/=np.maximum(1.e-20,np.linalg.norm(vn,axis=1)[:,None])
        dlt=np.linalg.norm(prev-pts,axis=1)*1000
        change=b>0
        new=normals*(1-b[:,None])+vn*b[:,None]
        normals[change]=(new/np.linalg.norm(new,axis=1)[:,None])[change]
        assert np.isfinite(normals).all() and np.allclose(np.linalg.norm(normals,axis=1),1,atol=1e-5)
        result['changed'][mesh['name']]=dict(changed_vertices=int((dlt>0).sum()),max_mm=round(float(dlt.max()),4),p50_mm=round(float(np.median(dlt[change])),4),triangles_flipped_or_collapsed=0)
    target=out/'Bolt_Structure.glb'
    js=json.dumps(d,ensure_ascii=False,separators=(',',':')).encode('utf8')
    js+=b' '*(-len(js)%4)
    with target.open('wb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(data)-base,len(js),b'JSON'))
        f.write(js);f.write(memoryview(data)[base-8:])
    del data
    m0=read(g);m1=read(target)
    assert len(m0)==len(m1)==35
    for i,(m,t) in enumerate(zip(m0,m1)):
        assert np.array_equal(m[2],t[2])
        if i not in (14,19):assert np.array_equal(m[0],t[0]) and np.array_equal(m[1],t[1])
        else:assert topo(m)==topo(t)
    result['sha256']=sha(target)
    (out/'comparison.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),'utf8')
    print(result,flush=True)
    panels=[]
    for m in (m0,m1):
        ims=[]
        for ids,c,angle,span in [(range(8,15),(-26,-74,612),6,116),([14],(-26,-74,612),163,116),([19],(-154,34,237),0,164),([19],(-154,34,237),139,164)]:
            view,_=raster([m[i] for i in ids],rot('Y',math.radians(angle)),(416,324),pack(np.array([c]))[0],span*.00238)
            ims.append(view)
        panels.append(row(ims))
    im=Image.new('RGB',(1664,654),'#9b6d43')
    im.paste(panels[0]);im.paste(panels[1],(0,330));im.save(out/'before_after.png')
if __name__=='__main__':trial()
