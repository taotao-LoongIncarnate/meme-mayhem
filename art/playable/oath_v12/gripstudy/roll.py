"""Isolated roll control. No actor pose, asset, viewing axis, or output game changes."""
from angles import *
from curve import revise
im=Image.new('RGB',(1000,583),'#101823')
pen=ImageDraw.Draw(im)
f=ImageFont.truetype('arialbd.ttf',16)
small=ImageFont.truetype('arial.ttf',15)
pen.text((10,8),'COVER  /  Original 61.5 mm lens and origin      |      Local roll control only, no arm IK',font=f,fill='#c8d7e6')
diag=[]
for i,q in enumerate([original,apply(revise(X)-X)]):
    n=normals(q)
    for j,degrees in enumerate([0,60,146,190]):
        u=rot(2,np.deg2rad(degrees)).T
        x,N,span=cover(q@u,n@u)
        top=38+i*270;left=10+248*j
        im.paste(card(x,N,157,236,np.zeros(3)),(left,top+24))
        pen.text((left+4,top),('D' if i==0 else 'STUDY')+'   '+('AS SHOT' if j==0 else 'ROLL +'+str(degrees)),font=f,fill='#f4be7c' if j==0 else '#8bb7cf')
        a=x[J[1984+8*16:1984+9*16],:2].mean(0)
        b=x[J[-16:],:2].mean(0)
        diag.append(dict(model='study' if i else 'D',rotation_degrees=degrees,thumb_cut_to_tip=(b-a).tolist(),radial_up_dorsal_forward=(u@axiscover.T@cambasis).tolist()))
im.save('roll.png')
Path('roll.json').write_text(json.dumps(diag,indent=2),'utf8')
