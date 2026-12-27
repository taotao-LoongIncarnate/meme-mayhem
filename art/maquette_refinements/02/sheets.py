"""Lay out the existing stills. The supplied board is used only in the review sheet."""
from pathlib import Path
from PIL import Image
import sys,shutil
D=Path(__file__).resolve().parent
run=D/'.runs'
src=Path(sys.argv[1])
review=D/'studies'
review.mkdir(exist_ok=True)
def read(path):
    with Image.open(path) as im:return im.convert('RGB')
def layout(frames,across=True):
    frames=list(frames)
    dim=0 if across else 1
    size=list(frames[0].size)
    assert all(f.size[1-dim]==size[1-dim] for f in frames)
    size[dim]=sum(f.size[dim] for f in frames)
    result=Image.new('RGB',size)
    at=[0,0]
    for f in frames:
        result.paste(f,tuple(at))
        at[dim]+=f.size[dim]
    return result
def sheet(name,n,across=True):
    return layout([read(run/(name+str(i)+'.png')) for i in range(n)],across)
current=sheet('newViews',4)
current.save(D/'YuTao_Views.png')
layout([read(src/'YuTao_Views.png'),current],False).save(review/'YuTao_Compare.png')
portrait=sheet('newPortrait',3)
portrait.save(D/'YuTao_Portrait.png')
layout([sheet('oldPortrait',3),portrait],False).save(review/'YuTao_Faces.png')
sheet('newHands',2,False).save(D/'YuTao_Hands.png')
if '--panels-only' in sys.argv:sys.exit(0)
for k in ['Studio','Detail']:
    shutil.copyfile(run/('new'+k+'0.png'),D/('YuTao_'+k+'.png'))
board=read(src.parent.parent/'concepts/俞涛_九转大肠_三维卡通人物设定手板_主姿势与三视图.png')
assert board.size==(1838,856)
# Same scalar in both axes. Reserve extra width for extended arms in profile.
main=read(D/'YuTao_Studio.png')
tiles=[]
for f,w in [(main,531),(current.crop((0,0,558,1000)),432),
            (current.crop((1116,0,1674,1000)),465),(current.crop((1674,0,2232,1000)),410)]:
    tile=f.resize((round(f.width*856/f.height),856),Image.Resampling.LANCZOS)
    x=(tile.width-w)//2
    tiles.append(tile.crop((x,0,x+w,856)))
layout([board,Image.new('RGB',(1838,12),'#513935'),layout(tiles)],False).save(review/'YuTao_Reference.png')
