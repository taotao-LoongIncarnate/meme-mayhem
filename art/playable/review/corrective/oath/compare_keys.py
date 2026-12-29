"""Lightweight depth-buffer checks on actual leg geometry. No Blender or renderer."""
from holdout import *
def pair(k,seat=0):
    s=get(k,seat)
    return s,[('D',*deform(s.m),None),('ANGLE',*posed(s,d),None)]
def plate(k):
    s,r=pair(k);co=factors(flex(s))
    compare('D-vs-keys-'+str(k),s,r,vs=('game','side','rear','knee'),size=307,mode='clay')
def held():
    size=230;gap=9
    board=Image.new('RGB',((size+gap)*4+gap,(size+gap+23)*4+gap),'#121a23')
    pen=ImageDraw.Draw(board);font=ImageFont.truetype('arialbd.ttf',14)
    for j,k in enumerate((590,592,593,1098)):
        s,r=pair(k)
        for i,(mode,view) in enumerate(((0,'game'),(1,'game'),(0,'rear'),(1,'rear'))):
            name,x,n,_=r[mode]
            ox=gap+i*(size+gap);oy=gap+j*(size+gap+23)
            pen.text((ox+2,oy),str(k)+'   '+name+' / '+view.upper()+'   '+str(round(flex(s),1))+'°',font=font,fill=('#a8bacc' if mode==0 else '#efa75a'))
            board.paste(draw(s,x,n,view,size=size,mode='color'),(ox,oy+23))
    board.save('held.png')
def columns():
    # Ortho rear view along the actual rapid change. Same root-relative camera and scale.
    size=215;gap=8
    board=Image.new('RGB',((size+gap)*5+gap,(size+gap+23)*2+gap),'#121a23')
    pen=ImageDraw.Draw(board);font=ImageFont.truetype('arialbd.ttf',15)
    for i,k in enumerate(range(590,595)):
        s,r=pair(k)
        for j,(name,x,n,_) in enumerate(r):
            ox=gap+i*(size+gap);oy=gap+j*(size+gap+23)
            tag=f'{k}  D  /  {flex(s):.1f}°' if j==0 else f'{k}  ANGLE   {factors(flex(s))[1]*100:.1f}% deep'
            pen.text((ox+2,oy),tag,font=font,fill=('#a8bacc' if j==0 else '#efa75a'))
            board.paste(draw(s,x,n,'rear',size=size,mode='clay'),(ox,oy+23))
    board.save('rapid.png')
if __name__=='__main__':
    for cmd in sys.argv[1:]:
        if cmd=='held':held()
        elif cmd=='rapid':columns()
        else:plate(int(cmd))

