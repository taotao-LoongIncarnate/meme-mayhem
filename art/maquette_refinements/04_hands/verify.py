"""Reread native and independent GLB, match each triangle and audit each digit beyond its web."""
from pathlib import Path
import sys,os,json,hashlib,numpy as np,bpy as b
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sculpt import start,source,old,B,values,arrays,read,sha,test,BVHTree,T
from mathutils import Vector
def check_scene(native):
    sc=b.context.scene;dg=b.context.evaluated_depsgraph_get()
    assert not (b.data.actions or b.data.armatures or b.data.sounds or b.data.shape_keys or b.data.libraries)
    ids=[sc,*b.data.materials,*b.data.objects,*b.data.meshes,*b.data.lights,*b.data.cameras,*b.data.worlds,*b.data.node_groups]
    for part in ids+[i.node_tree for i in ids if getattr(i,'node_tree',None)]:
        a=part.animation_data
        assert not a or not (a.drivers or a.nla_tracks or a.action)
    assert not sc.sequence_editor or not sc.sequence_editor.strips_all
    if native:assert sc.camera and sc.cycles.device=='CPU' and sc.render.threads==2
    else:assert all(o.type=='MESH' for o in sc.objects)

    groups={};hands={};counts=set()
    for o in sc.objects:
        if o.type!='MESH' or o.name=='Seamless':continue
        ev=o.evaluated_get(dg);m=ev.data
        tmp=m.copy();assert not tmp.validate(clean_customdata=False);b.data.meshes.remove(tmp)
        v=values(m.vertices);t=values(m.loop_triangles,'vertices','i4');mat=values(m.loop_triangles,'material_index','i4',1)
        x,y,z=v.astype('f8')[t].transpose(1,0,2)
        areas=np.linalg.norm(np.cross(y-x,z-x),axis=1)
        assert np.isfinite(v).all() and np.all(areas>0),o.name
        bymat={m.materials[j].name:int((mat==j).sum()) for j in np.unique(mat)}
        counts.update(bymat)
        groups[o.name]={'triangles':len(t),'slots':bymat,'area':float(areas.sum()/2)}
        if o.name[:2] in ['15','17']:
            side='L' if o.name[:2]=='17' else 'R'
            if native:hands[side]=arrays(o)
            else:hands[side]=(v,t,np.array([int(m.materials[j].name=='Nails') for j in mat],dtype='i4'))
    assert len(groups)==33 and len(counts)==29 and len(hands)==2
    return groups,hands
def match(src,glb,L):
    p,n,t,mat,label=src;v,f,a=glb
    # Compare exact coordinates and winding. Only join duplicate vertices at identical coordinates.
    q,r=np.unique(v,axis=0,return_inverse=True);f=r.ravel()[f]
    uniq,order=np.unique(p,axis=0,return_inverse=True)
    assert np.array_equal(q,uniq) and len(uniq)==len(p)
    def code(faces,mat):
        rows=np.take_along_axis(faces,(faces.argmin(1,keepdims=True)+np.arange(3))%3,1)
        return ((rows[:,0].astype('i8')*len(q)+rows[:,1])*len(q)+rows[:,2])*2+mat
    x=code(order.ravel()[t],mat);y=code(f,a)
    assert np.array_equal(np.sort(x),np.sort(y))
    tag=np.empty(len(y),'i4');tag[np.argsort(y)]=label[np.argsort(x)]
    r=test(q,f,tag,L);assert r['disjoint_face_intersections']==0
    return r
def region(v,t,l):
    # Single connected disk, one boundary loop at anatomical root.
    ids,g=np.unique(t,return_inverse=True);ff=g.reshape(-1,3)
    edges=np.concatenate([ff[:,[j,(j+1)%3]] for j in range(3)])
    e,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    rim=e[count==1]
    assert count.max()==2 and len(ids)-len(e)+len(ff)==1 and len(rim)>0
    connected=[[] for _ in ids]
    for i,j in e:connected[i].append(j);connected[j].append(i)
    frontier=set(rim.ravel());rings=[np.array(list(frontier))];seen=frontier.copy()
    while frontier:
        frontier=set(j for i in frontier for j in connected[i]).difference(seen)
        if frontier:rings.append(np.array(list(frontier)))
        seen.update(frontier)
    assert len(seen)==len(ids)
    # Exclude a collar of six half-rows at the actual digital web.
    far=ids[np.concatenate(rings[7:])]
    distal=ids[np.concatenate(rings[-17:])]
    return far,distal,ids[np.unique(rim)],dict(triangles=len(t),root_edges=len(rim),rings=len(rings),vertices=len(ids),sampled_free_vertices=len(far))
def measure(data,L):
    p,n,t,mat,label=data
    result={};trees={};pads={};roots={}
    for i in range(6):
        ff=t[label==i];ids,g=np.unique(ff,return_inverse=True)
        trees[i]=BVHTree.FromPolygons(p[ids].tolist(),g.reshape(-1,3).tolist(),all_triangles=True,epsilon=0)
        if i:
            pads[i],tip,roots[i],result[i]=region(p,ff,i)
            result[i]['nail_triangles']=int((mat[label==i]==1).sum())
            assert result[i]['nail_triangles']>0
            result[i]['tip_to_palm_mm']=round(min(trees[0].find_nearest(pt)[3] for pt in p[tip])*1000,4)
    for i in pads:
        distances={}
        for j in range(6):
            if j==i:continue
            distances[j]=round(min(trees[j].find_nearest(pt)[3] for pt in p[pads[i]])*1000,4)
            assert distances[j]>.01
        result[i]['free_vertex_to_surface_mm']=distances
        links={}
        for j in pads:
            if j==i:continue
            both=np.intersect1d(t[label==i],t[label==j])
            assert not np.setdiff1d(both,np.intersect1d(roots[i],roots[j])).size
            links[j]=len(both)
        result[i]['shared_root_vertices']=links
    return result
def inspect():
    new,get=read(B/'Bolt.glb');oldg,prev=read(source/'Bolt.glb')
    assert new['materials']==oldg['materials'] and not any(new.get(k) for k in ['skins','animations','cameras','images'])
    assert len(new['buffers'])==1 and not new['buffers'][0].get('uri')
    for item in new['nodes']:
        i=item['mesh'];name=item['name']
        m=new['meshes'][i]
        if name[:2] in ['15','17']:continue
        j=next(n['mesh'] for n in oldg['nodes'] if n['name']==name)
        oldpr=oldg['meshes'][j]['primitives'];assert len(oldpr)==len(m['primitives'])
        for a,c in zip(oldpr,m['primitives']):
            assert a['material']==c['material'] and not c.get('targets')
            assert np.array_equal(prev(a['indices']),get(c['indices']))
            for k in a['attributes']:assert np.array_equal(prev(a['attributes'][k]),get(c['attributes'][k]))
    start(B/'Bolt.blend');nat,h=check_scene(True)
    recorded={}
    for key,a in h.items():
        p,n,t,mat,label=a
        record=test(p,t,label,key=='L')
        record['digits']=measure(a,key=='L')
        recorded[key]=record
        print('native',key,record['disjoint_face_intersections'],[val['tip_to_palm_mm'] for val in record['digits'].values()],flush=True)
    b.ops.wm.read_factory_settings(use_empty=True);b.ops.import_scene.gltf(filepath=str(B/'Bolt.glb'))
    imp,g=check_scene(False)
    assert nat.keys()==imp.keys()
    for label,d in nat.items():
        assert d['slots']==imp[label]['slots'] and np.isclose(d['area'],imp[label]['area'],atol=1e-7,rtol=1e-5),label
    second={k:match(h[k],g[k],k=='L') for k in h}
    for k in h:
        assert all(recorded[k][f]==val for f,val in second[k].items())
    data=dict(sha256={p.name:sha(p) for p in [B/'Bolt.blend',B/'Bolt.glb']},source={p.name:sha(p) for p in [source/'Bolt.blend',source/'Bolt.glb']},unchanged_non_arm_meshes=31,unchanged_materials=29,meshes=33,triangles=sum(z['triangles'] for z in nat.values()),native=recorded,import_glb=second,exact_hand_triangle_coordinates_winding_material=True,zero_area=0,external_dependencies=0,actions=0,rigs=0,tracks=0,drivers=0,sound=0)
    (B/'validation.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    print('passed',data['triangles'],flush=True)
if __name__=='__main__':
    inspect()
    from cuts import evidence,matched
    matched()
    start(B/'Bolt.blend')
    for side in ('L','R'):evidence(side)

