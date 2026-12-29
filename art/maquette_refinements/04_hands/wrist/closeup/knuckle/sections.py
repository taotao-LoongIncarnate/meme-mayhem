"""Single right hand. Sections are independent of vertex normals or lighting."""
from compare import p,q,t,t2,lab,ma,dst,cam,np,json,Image,ImageDraw
def cross(P,T,ax,station,proj):
    d=P[:,ax]-station
    T=T[(d[T].min(1)<0)&(d[T].max(1)>=0)]
    x=T.ravel();y=np.roll(T,-1,1).ravel();m=(d[x]<0)!=(d[y]<0)
    x=x[m];y=y[m]
    return (P[x]+(P[y]-P[x])*(d[x]/(d[x]-d[y]))[:,None])[:,proj].reshape(-1,2,2)
def local(P):
    M=np.array([[-.961,0,-.276],[0,-1,0],[.276,0,-.961]])
    return (P-[-155,-111,453])@np.linalg.inv(M).T
def screen(P):
    R,C,h=cam('palm')
    return (P[:,[0,2,1]]*[1,1,-1]-C)@R*[408/h,-408/h,1]+203.5
cutx=[-16.35,-5.36,5.51,16.36]
record={'x':cutx,'camera_silhouette':[]}
canvas=Image.new('RGB',(1360,960),'#122333');draw=ImageDraw.Draw(canvas)
centers={};frame={}
for row,(P,T) in enumerate(((p,t),(q,t2))):
    xyz=local(P);px=screen(P)
    col=['#98adc6','#ffbe77'][row]
    for j,x in enumerate(cutx):
        mask=T[lab==j+1]
        seg=cross(xyz,mask,0,x,[2,1])
        # Draw projection with the dorsal surface facing upwards.
        if not row:
            points=seg.reshape(-1,2)
            u=points[np.argmax(points[:,0])]-points[np.argmin(points[:,0])];u/=np.linalg.norm(u)
            A=np.stack([u,[-u[1],u[0]]],axis=1)
            frame[j]=A,((points@A).max(0)+(points@A).min(0))/2
        A,cen=frame[j]
        for edge in seg:
            pts=(edge@A-cen)*[15,-15]+[434,119+j*240]
            assert pts[:,0].min()>55 and pts[:,0].max()<825 and pts[:,1].min()>j*240 and pts[:,1].max()<(j+1)*240
            draw.line(tuple(pts.round().astype(int).ravel().tolist()),fill=col,width=4 if not row else 2)
        if not row:draw.text((18,112+j*240),['II','III','IV','V'][j],fill='#e6edf5')
        # Sample joint and midshaft at constant rows in the 408px orthographic projection.
        yy=[164,148,160,180][j]
        for c,y in enumerate([yy-16,yy,yy+16]):
            s=cross(px,mask,1,y,[0,2])
            centre=s.reshape(-1,2).mean(0) if not row else centers[j,c]
            if not row:centers[j,c]=centre
            for edge in s:
                pts=(edge-centre)*[3.45,-12.96]+[913+c*169,119+j*240]
                draw.line(tuple(pts.round().astype(int).ravel().tolist()),fill=col,width=4 if not row else 2)
    table=[]
    for y in range(128,198):
        edges=[]
        for j in [4,3,2,1]:
            z=cross(px,T[lab==j],1,y,[0,2])
            if not len(z):break
            edges.append((float(z[:,:,0].min()),float(z[:,:,0].max())))
        if len(edges)==4:
            table.append([y]+[round(edges[j+1][0]-edges[j][1],3) for j in range(3)])
    record['camera_silhouette'].append(table)
canvas.save(dst/'sections.png')
for tab in record['camera_silhouette']:
    values=np.array(tab)
    print('128-197 ranges',values[:,1:].min(0),values[:,1:].max(0))
(dst/'sections.json').write_text(json.dumps(record,indent=1),'utf8')
