"""Compose two static plates from the checked viewport tiles. No 3D/raster work."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import os
root=Path(__file__).resolve().parents[1]
fonts=Path(os.environ.get("SystemRoot","C:/Windows"))/"Fonts"
ink='#f3f1e9';muted='#b4c6d2';aqua='#80dfce';amber='#ffc17c';bg='#101a24'
def src(key):
    return root/('recall' if key.startswith(('echo-16',)) else 'tiles')/(key+'.png')
def board(out,no,title,sub,columns,rows,foot):
    # All source cells use the full square. Labels only in the margins.
    im=Image.new('RGB',(1500,1258),bg);c=ImageDraw.Draw(im)
    def txt(x,y,label,size=21,color=ink,bold=False,limit=1440):
        font=ImageFont.truetype(str(fonts/('msyhbd.ttc' if bold else 'msyh.ttc')),size)
        assert c.textlength(label,font=font)<=limit,(label,limit)
        c.text((x,y),label,font=font,fill=color,anchor='lt')
    txt(36,29,title,39,ink,True,1150)
    txt(1224,40,'BODY   /   '+no+'   +   5414D48C',16,aqua,True,242)
    txt(38,88,sub,21,muted)
    for i,title in enumerate(columns):
        txt(40+365*i,137,title,21,aqua if i==0 else (amber if i>1 else ink),True,350)
    for j,(keys,note) in enumerate(rows):
        y=177+339*j
        for i,key in enumerate(keys):
            x=30+i*365
            c.rectangle((x,y,x+347,y+291),fill='#1f2a36')
            with Image.open(src(key)) as cell:
                assert cell.size==(408,408)
                im.paste(cell.convert('RGB').resize((292,292),Image.Resampling.LANCZOS),(x+28,y))
        txt(38,y+302,note,20,ink,False)
    c.line((36,1198,1464,1198),fill='#395166',width=2)
    txt(38,1216,foot,17,muted)
    with (root/out).open('xb') as f:im.save(f,format='PNG',compress_level=4)
    im.close()
board('oath.png','01','誓约  /  右膝弯下后，靴口还能看清吗？',
      '右侧观察  ·  同行锁定角度与静置颈高比例  ·  近投和格挡是两段独立输入  ·  406a4aac',
      ['职业参照  /  静态','誓约  /  静置','近投  /  动作帧 10','格挡  /  回放步 894'],
      [(['rain-front','oath-rest-front','oath-wall-front','oath-894-front'],'01   胸肩    Rain 的领口与肩峰分开。誓约抬左臂时腋下布面拉长，右肩仍保留宽厚轮廓。'),
       (['rain-back','oath-rest-back','oath-wall-back','oath-894-back'],'02   背肩    看肩带下沿到袖口。格挡时右肩后侧折痕加深，包体遮住肩胛，不能凭这张判断肩胛是否塌陷。'),
       (['ellie-boot','oath-rest-boot','oath-wall-boot','oath-894-boot'],'03   右胫    Ellie 的鞋舌、靴口与鞋带各自成层。右两列膝屈 69° 和 96°，末列裤管压到靴带上方，膝窝内弯最急。')],
      'Rain Rig (CC)  ·  Ellie / Sprite Fright  ·  © Blender Foundation  |  studio.blender.org  ·  CC BY 4.0    /    着装静态灰模，裁切排版    ·    项目侧为 CPU 蒙皮检视')
board('echo.png','02','回响  /  深蹲时，后袋和裤缝被拉向哪里？',
      '同角度比较肩背、后胯与腿部  ·  格挡和召回分属不同输入  ·  右掌贴近裤腿的投影另做三维测试  ·  30107a1d',
      ['职业参照  /  静态','回响  /  静置','格挡  /  回放步 594','召回  /  回放步 162'],
      [(['ellie-back','echo-rest-back','echo-594-back','echo-162-back'],'01   背肩    Ellie 用厚袖口和疏密不同的褶峰分层。回响格挡时右袖后缝内折，召回时下摆两边翘起。'),
       (['rain-hip','echo-rest-hip','echo-594-hip','echo-162-hip'],'02   后胯    Rain 的袋口和腰头走向接近。回响从静置转到屈膝姿势，右后袋下角被牵长，向腿内侧卷。'),
       (['rain-leg','echo-rest-leg','echo-594-leg','echo-162-leg'],'03   膝踝    召回时右膝屈曲约 120°，侧缝急弯，后腿裤管压近鞋面。双鞋最低点仍在参考平面，手腿选区未检出横穿。')],
      'Rain Rig (CC)  ·  Ellie / Sprite Fright  ·  © Blender Foundation  |  studio.blender.org  ·  CC BY 4.0    /    着装静态灰模，裁切排版    ·    项目侧为 CPU 蒙皮检视')
