"""No runtime. Direct 594 / 1099 / 1100 from c467f9ad and 91b0634c."""
from plates import *
import gc
shots=[594,1099,1100]
font=ImageFont.truetype('arialbd.ttf',18)
sm=ImageFont.truetype('arial.ttf',16)
pics={j:Image.new('RGB',(1000,880),'#0c1624')for j in shots}
over=Image.new('RGB',(2*494,570),'#0c1624')
proof={'trace':screen.sha(trace),'models':{}}
centers=json.loads(Path('../review/stud-camera.json').read_bytes())['events']
for col,path in enumerate(paths[1:]):
    m=screen.Asset(path)
    label=screen.sha(path)[:8]
    proof['models'][label]={}
    for step in shots:
        pic=pics[step]
        pen=ImageDraw.Draw(pic)
        ox=col*500
        pen.text((ox+24,15),f'{step}     /     {label}     /     game camera',font=font,fill='#f8c671' if col else '#deebf9')
        view,err=actual(m,step,True)
        pic.paste(view,(ox+32,48))
        row=rows[step]
        x,n,_=m.apply(poses[str(step)])
        arm=row['actors'][0]['skeletons'][0]
        t=np.linalg.inv(affine(row['camera_world']))@affine(arm['skeleton_world'])
        eye=x@t[:3,:3].T+t[:3,3]
        f=450./np.tan(np.deg2rad(row['fov']*.5))
        old=centers[str(step)+('-ulnar' if step==594 else '-radial')]
        center=(np.array(old['pixel_lo'])+old['pixel_hi'])*.5
        xy=np.hstack([eye[:,:2]*f/-eye[:,2:],-1/eye[:,2:]])
        xy[:,:2]-=(center-[800,450])*[1,-1]
        keep=((xy[m.t,:2].min(1)<20)&(xy[m.t,:2].max(1)>-20)).all(1)
        proof['models'][label][step]={'max_error_px':err,'center_px':center.tolist()}
        if step!=594:
            img=card(m,xy,n@t[:3,:3].T,keep,336,32)
            title='Same camera    /    32 px region'
        else:
            R=poses[str(step)]['hand.R'][:3,:3]@axes
            theta=85*2.3999632297;y=(85+.5)/128.-1;w=np.sqrt(1-y*y)
            d=R@np.array([w*np.cos(theta),y,w*np.sin(theta)])
            right=unit(np.cross(R[:,0],d))
            frame=np.array([right,np.cross(d,right),d]).T
            origin=(poses[str(step)]['hand.R']@np.r_[C@W,1])[:3]
            xyz=(x-origin)@frame*1000-(np.array([-31,-94,-27])@R.T@frame)
            keep=((xyz[m.t,:2].min(1)<68)&(xyz[m.t,:2].max(1)>-68)).all(1)
            img=card(m,xyz,n@frame,keep,336,127)
            title='Ulnar close-up   /   direction 85'
        pen.text((ox+37,497),title,font=sm,fill='#a9bed5')
        pic.paste(img,(ox+80,527))
    # Show the new resting attachment with a shared orthographic view.
    front=unit(np.array([-1,.61,.26]))
    right=unit(np.cross([1,0,0],front))
    frame=axes@np.array([right,np.cross(front,right),front]).T
    xyz=(m.x-C@W)@frame*1000-(np.array([0,0,37])@axes.T@frame)
    keep=(np.linalg.norm(m.x-C@W,axis=1)<.42)[m.t].all(1)
    over.paste(card(m,xyz,m.n@frame,keep,494,393),(col*494,60))
    ImageDraw.Draw(over).text((col*494+18,15),f'Clasp    /    {label}    /    bind',font=font,fill='#ffc36e')
    del m
    gc.collect()
for k,im in pics.items():im.save('review/pose-'+str(k)+'.png')
over.save('review/mount.png')
Path('review/cameras.json').write_text(json.dumps(proof,indent=2),'utf8')
