"""Four planes in the exact GLB basis of the external anatomy review.
Recompute the shape using actual skin/weights. Keep the right wrist fixed.
"""
from check_mitt import *
from PIL import Image,ImageDraw,ImageFont
from types import SimpleNamespace
def load(v):
    env={'__file__':str(Path('read_hand.py').resolve())}
    sys.argv=['read_hand.py',v]
    exec(Path('read_hand.py').read_text('utf8').split('reportset={}')[0],env)
    return SimpleNamespace(**env)
def intersect(k,mode,grip):
    x=pose(k.x,k.weights,grip)
    a=((x@M.T+W*1000)[:,[0,2,1]]*[1,1,-1])
    ex,ey,ez=a.T
    s=(ex+ey)/np.sqrt(2)
    t=(ey-ex)/np.sqrt(2)
    pts=np.stack([s,t,ez] if mode=='thumb' else [t,s,ez],1)
    levels=[-33.5,-17.5,-7.5,4.5] if mode=='thumb' else [1486.5,1440.5,1393.5,1346.5]
    labels=np.full(len(k.t),'other',dtype='<U12')
    labels[k.ixs]=k.group
    labels[k.r!='00 Warm']='glove'
    for x0 in levels:
        tri=pts[k.t]
        ref=tri[:,:,0]-x0
        keep=(ref.min(1)<=0)&(ref.max(1)>0)
        i,j=np.where((ref[keep]>0)!=(np.roll(ref[keep],1,1)>0))
        a,b=tri[keep][i,j],tri[keep][i,j-1]
        xy=a[:,1:]+(b-a)[:,1:]*(x0-a[:,:1])/(b-a)[:,:1]
        yield x0,xy.reshape(-1,2,2),labels[keep]
def panel(a,b,mode,grip,stem):
    im=Image.new('RGB',(1510,825),'#fbfaf6')
    canvas=ImageDraw.Draw(im)
    h=ImageFont.truetype('arialbd.ttf',22)
    font=ImageFont.truetype('arial.ttf',16)
    canvas.text((22,15),f'GLB     /     wrist fixed     /     {mode.upper()}     /     {stem}     /     grid 20 mm',font=h,fill='#172841')
    for row,obj in enumerate([a,b]):
        for col,(cut,lines,labels) in enumerate(intersect(obj,mode,grip)):
            ox,oy=col*375+14,row*378+55
            canvas.text((ox+5,oy),f'OATH  1.{row+1}      {cut:+.1f} mm',font=font,fill='#182d48')
            low,high=(-215,56) if mode=='fist' else (1290,1561)
            top=220
            def pt(x,y):return (ox+15+(x-low)*1.17,oy+31+(top-y)*1.17)
            for x in range((low//20+1)*20,high,20):canvas.line([pt(x,-66),pt(x,220)],'#e4e6e5')
            for y in range(-60,221,20):canvas.line([pt(low,y),pt(high,y)],'#e4e6e5')
            for (p,q),label in zip(lines,labels):
                if not (low<p[0]<high and -66<p[1]<220):continue
                color=('#c73c33' if label=='thumb' else '#2c3f57' if label=='glove' else '#187a8b' if label in ('middle','little','x24','x-69') else '#d88918' if label=='other' else '#844bb5')
                canvas.line([pt(*p),pt(*q)],color,2)
    im.save(f'review/section-{mode}-{stem}.png')
if __name__=='__main__':
    a,b=load('v11'),load('v12')
    for name,u in [('rest',None),('relax',0.),('mid',.5),('grip',1.)]:
        for mode in ('thumb','fist'):panel(a,b,mode,u,name)
