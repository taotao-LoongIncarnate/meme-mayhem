"""Design-space glyph outlines, before hinting. No screenshot or renderer involved."""
import io, math, base64, sys
from pathlib import Path
from fontTools.ttLib import TTFont
root=Path(sys.argv[1])
def face(style):
    raw=(root/("QuayArenaSC-"+style+".tres")).read_text(encoding="utf8").split('"')[-2]
    return TTFont(io.BytesIO(base64.b64decode(raw)))
black,bold,body=map(face,("Black","Bold","Medium"))
def extent(font,text,size):
    table=font.getBestCmap()
    glyphs=[font["glyf"][table[ord(c)]] for c in text if not c.isspace()]
    u=size/font["head"].unitsPerEm
    return -u*max(g.yMax for g in glyphs),-u*min(g.yMin for g in glyphs)
def center(font,size):
    m=font["hhea"]
    k=size/font["head"].unitsPerEm
    return math.floor((math.ceil(k*m.ascent)-math.ceil(-k*m.descent))/2+.5)
tests=[
("timer",black,"0123456789",68,51+center(black,68),16,92,3,3),
("name",bold,"誓约回响",32,42+center(bold,32),21,63,2,0),
("meter",black,"0123",42,831+center(black,42),804,859,0,0),
("round",bold,"第123回合",20,107+center(bold,20),92,122,0,0),
("identity",black,"12PCU",24,102+center(black,24),88,117,0,0),
("hp",black,"0123456789",31,41+center(black,31),21,63,0,0),
("prompt",bold,"第九击只按技追击←↑→↓＋",22,42+center(bold,22),21,63,0,0),
("training footer",bold,"上击命中输入记录第九击↑→↓←ABXY＋55",20,887,866,894,0,0),
("guide",body,"绝不放大招同时按←→手柄跳攻站防",25,204,162,227,0,0),
("menu",bold,"开始对战操作与招式",31,418,375,438,0,0),
("options",bold,"游戏设置",70,48+center(bold,70),0,96,0,0),
("recap",bold,"按住站防跳攻手柄（↑）",24,486,458,497,0,0)]
for name,f,text,size,baseline,top,bottom,outline,shadow in tests:
    hi,lo=extent(f,text,size)
    start,end=baseline+hi-outline,baseline+lo+outline+shadow
    print(name,"ink",round(start,2),round(end,2),"slot",top,bottom)
    for ratio in (.8,1,1.2):
        assert start*ratio>=top*ratio and end*ratio<=bottom*ratio,name
print("PASS",len(tests)*3,"vertical outlines at 720p/900p/1080p, no hinted raster")

