"""Actual GLB projection at mirrored head-local cameras with matching lights."""
from pathlib import Path
exec(Path('eye.py').read_text('utf8'))
assert current.is_file()
angles=[(0,0),(45,0),(90,0),(22,-23),(58,-32)]
views=[(a,b,d,0,0)for d in (0,1)for a,b in angles]+[(45,0,0,.24,.25),(22,-23,0,.24,.25),(27,0,1,.24,.25),(22,-23,1,.24,.25),(58,-32,1,.24,.25)]+[(45,0,.5,0,0),(22,-23,.5,0,0),(58,-32,.5,0,0),(22,-23,1,.24,-.25),(58,-32,1,.24,-.25)]
records={};cards={}
for side in ('.R','.L'):
    for src in (prior,current):
        setup(src,side)
        tag=screen.sha(src)[:8]+' '+side
        records[tag]=[]
        for i,(a,b,d,l,p) in enumerate(views):
            k,rgb,mask=shot(sign*a,b,d,l,p*sign)
            records[tag].append(k)
            cards[(i,tag)]=rgb,mask
        print(tag,'closed white / iris',[(z['visible_white'],z['iris'])for z in records[tag]if z['blink']==1],flush=True)
Path('angles.json').write_text(json.dumps(records,indent=2),'utf8')
f=ImageFont.truetype('arialbd.ttf',17)
for group in range(4):
    board=Image.new('RGB',(1100,1020),'#14202e')
    draw=ImageDraw.Draw(board)
    for col,tag in enumerate(records):
        xpos=10+col*272
        draw.text((xpos+10,12),('BEFORE   ' if col%2==0 else 'AFTER     ')+tag,font=f,fill=('#9eb1c8' if col%2==0 else '#ffa66c'))
        for row in range(5):
            idx=group*5+row
            y=45+row*195
            z=records[tag][idx];a=z['az'];b=z['el']
            label=f"{a:+} / {b:+}     "+{1:"shut",0:"open",.5:"half"}[z['blink']]+('   up' if z['tilt'] else '')+('  inward' if views[idx][-1]<0 else '')
            draw.text((xpos+6,y),label,font=f,fill='#eff6ff')
            board.paste(cards[idx,tag][0],(xpos,y+27))
    board.save(['open','closed','gaze','partial'][group]+'.png')
board=Image.new('RGB',(1100,824),'#14202e')
draw=ImageDraw.Draw(board)
for col,tag in enumerate(records):
    xpos=10+col*272
    draw.text((xpos+10,12),('BEFORE   ' if col%2==0 else 'AFTER     ')+tag,font=f,fill=('#9eb1c8' if col%2==0 else '#ffa66c'))
    for row,idx in enumerate([3,4,8,9]):
        y=45+row*195
        z=records[tag][idx]
        draw.text((xpos+6,y),f"{z['az']:+} / {z['el']:+}     W {z['visible_white']}   I {z['iris']}",font=f,fill='white')
        board.paste(cards[idx,tag][1],(xpos,y+27))
board.save('masks.png')
