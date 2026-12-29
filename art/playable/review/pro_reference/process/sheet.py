"""Caption existing PNG tiles, no geometry calculation."""
import sys,json
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
out=Path(__file__).resolve().parents[1]
cache=Path('.runs/next_fighters/skill-forward-art/pro-reference')
roles=['rain','snow','ellie','04','14','echo','oath']
titles=['Rain','Snow','Ellie','04  /  Bolt','14  /  v4','Echo  /  1.0','Oath  /  1.0']
sub=['工作室 · 原姿','工作室 · 原姿','工作室 · 原姿','旧版 · 并指','静态 · 展指','可动 · 张掌','可动 · 半指拳套']

groups={
'hand':('右手','按掌宽对齐 · 原有姿势',['back','palm','angle','web','mesh'],['掌背','掌心','斜视','指根','同位线框']),
'body':('全身','按可见高度对齐 · 不改原姿',['front','side','rear','chest','knee'],['正面','侧面','背面','肩胸','髋膝']),
'face':('面部','按脸宽近似对齐 · 见取景表',['face','profile','eye','lip'],['正面','侧面','眼睑','口角'])}
def sheet(key,preview):
    name,caption,images,labels=groups[key]
    base=cache/'preview' if preview else out/'images'
    s=160 if preview else 336
    h=34 if preview else 161
    foot=0 if preview else 114
    shift=0 if preview else 162
    step=s+4
    paper=Image.new('RGB',(shift+step*len(roles)+4,h+len(images)*step+foot),'#0e1926')
    d=ImageDraw.Draw(paper)
    def text(x,y,t,size,color='#eaf0f4',bold=False):
        f=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
        d.text((x,y),t,font=f,fill=color,anchor='lm')
    if not preview:
        text(26,44,'形体对读   /   '+name,35,bold=True)
        text(472,47,caption,25,'#9ee5d5')
        text(paper.width-437,47,'STUDIO    ×    LOCAL      /      03 + 04',20,'#aabbc7',True)
    for i,k in enumerate(roles):
        x=shift+step*i+4
        text(x+6,16 if preview else 97,titles[i],16 if preview else 27,'#99e1d6' if i<3 else '#fbc582',True)
        if not preview:
            info=sub[i] if key=='hand' else ['Blender Studio']*3+['静态 · 旧版','静态 · 自然手','可动 · 基准姿','可动 · 基准姿']
            if type(info)==list:info=info[i]
            if key=='hand':
                w=json.loads((base/(k+'-hand.json')).read_bytes())['width']
                info+='    W ≈ %d mm'%round(1000*w)
            text(x+6,134,info,19,'#b8c9d5')
        for r,tag in enumerate(images):
            y=h+step*r
            if not i and not preview:
                text(24,y+s//2-21,labels[r],24,bold=True)
                spans={'hand':['2.64 W','2.64 W','2.64 W','1.03 W','1.03 W'],'body':['1.30 H']*3+['0.51 H','0.53 H'],'face':['1.70 F','1.70 F','0.55 F','0.63 F']}
                text(24,y+s//2+21,spans[key][r],19,'#99e1d6')
            with Image.open(base/(k+'-'+tag+'.png')) as im:paper.paste(im.resize((s,s),Image.Resampling.LANCZOS),(x,y))
    if not preview:
        text(24,paper.height-86,{'hand':'W 是近似掌宽。握拳只比较体积。线框左三列为求值边，右四列为导出三角边。暗部、重叠或密线均不能单独证明穿插。','body':'H 含可见头发、头饰和鞋底。完整着装，保留遮罩。身材、姿态与造型风格不同，轮廓仅用于定向复核。','face':'F 为近似面宽。保留表情、眼镜框及五官遮挡，省略折射及材质。侧面与正面共用中心，不用暗区判定凹陷。'}[key],21,'#dbe7f0')
        text(24,paper.height-51,'Rain Rig (CC) Blender Foundation  |  studio.blender.org       •       Snow Rig (CC) Blender Foundation  |  studio.blender.org       •       Ellie — Sprite Fright, Blender Studio, © Blender Foundation',18,'#a1b6c4')
        text(24,paper.height-23,'CC BY 4.0     creativecommons.org/licenses/by/4.0/       •       studio.blender.org/characters/{rain/v4, snow/v5, ellie/v1}/      •      Orthographic clay studies, framing and overlays adapted for local review.',17,'#a1b6c4')
    paper.save((cache if preview else out)/(key+'.png'))
if __name__=='__main__':
    for group in sys.argv[1:]:sheet(group.replace('draft',''),group.startswith('draft'))
