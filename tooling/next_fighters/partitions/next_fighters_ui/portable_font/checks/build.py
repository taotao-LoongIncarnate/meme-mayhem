"""Build deterministic static OFL subsets. Usage: build.py GAME SOURCE OUT [--check]"""
from pathlib import Path
import base64, hashlib, re, sys, unicodedata, io, json
import fontTools
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib.instancer import instantiateVariableFont

SHA = {"NotoSansSC.ttf":"a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da",
       "OFL.txt":"1c05c68c34f9708415aada51f17e1b0092d2cea709bf4a94cd38114f9e73d7d9",
       "METADATA.pb":"c6c4bdb785793b2de1da177caeeffcd0c90d7680bdab2de8f88ab45007bc59bc"}
STYLES = [(500,"Medium"),(750,"Bold"),(900,"Black")]
EXTRA = ("←↑→↓↖↗↙↘⇧↔↕○●□■△▽▲▼◀▶◆◇☆★✓×＋−＝／∞…•·⏎ⒶⒷⓍⓎ◎◉"
         "　，。！？、；：（）【】《》“”‘’「」『』〔〕％＆＃＠＊～｜－—–±…·÷×→⇒‹›°秒分钟"
         "全明星大乱斗誓约回响快递员技师训练人机双打游戏开始暂停退出失败缺少资源损坏未找到不可用载入错误"
         "简体中文左右上下前后攻击防御跳跃投掷组合连招强化轻重技按键键盘手柄摇杆十字肩键菜单选择确认为返回"
         "玩家零一二三四五六七八九十百千万亿数字计时回合胜负平局重新挑战同屏选项声音画质全屏窗口设置")
def digest(data):
    return hashlib.sha256(data).hexdigest()

def coverage(game):
    chars=set(EXTRA)|set(map(chr,range(32,127)))
    inputs={}
    for path in sorted(game.rglob("*")):
        rel=path.relative_to(game)
        if rel.parts[0]=="fonts" or any(k.startswith(".") for k in rel.parts): continue
        if path.suffix.lower() not in {".gd",".tscn",".tres",".godot",".gdshader",".json",".translation.csv",".csv"}: continue
        s=path.read_text(encoding="utf-8-sig")
        s+="".join(chr(int(x,16)) for x in re.findall(r'\\u([0-9a-fA-F]{4})',s))
        chunk=set(c for c in s if unicodedata.category(c)[0]!="C")
        chars.update(chunk)
        inputs[rel.as_posix()]=len(chunk)
    if "main.gd" not in inputs or "ui/hud.gd" not in inputs: raise ValueError("expected game source")
    return sorted(map(ord,chars)), inputs

def render(src,points,weight,style):
    font=TTFont(src,recalcTimestamp=False)
    opts=subset.Options()
    opts.name_IDs=[0,1,2,3,4,5,6,7,8,9,11,12,13,14,16,17]
    opts.name_languages=[0x409]
    opts.layout_features=["kern","ccmp","mark","mkmk"]
    opts.notdef_outline=True
    sub=subset.Subsetter(options=opts)
    sub.populate(unicodes=points)
    sub.subset(font)
    instantiateVariableFont(font,{"wght":weight},inplace=True,optimize=False)
    for k in ("STAT","DSIG"):
        if k in font: del font[k]
    family="Quay Arena SC"
    names={1:family+" "+style,2:"Regular",3:"QuayArenaSC-"+style+"-2.004.1",
           4:family+" "+style,6:"QuayArenaSC-"+style,16:family,17:style}
    table=font["name"]
    table.names=[n for n in table.names if n.nameID not in names and n.nameID<256]
    for idx,value in names.items(): table.setName(value,idx,3,1,0x409)
    font["OS/2"].usWeightClass=weight
    font.recalcTimestamp=False
    stream=io.BytesIO()
    font.save(stream)
    return stream.getvalue()

def main():
    game,src,out=map(Path,sys.argv[1:4])
    check="--check" in sys.argv[4:]
    assert fontTools.__version__=="4.59.2",fontTools.__version__
    for name,expected in SHA.items():
        if digest((src/name).read_bytes())!=expected: raise ValueError("upstream mismatch: "+name)
    out.mkdir(parents=True,exist_ok=True)
    points,inputs=coverage(game)
    font=TTFont(src/"NotoSansSC.ttf")
    missing=sorted(set(points)-set(font.getBestCmap()))
    if missing: raise ValueError("Unsupported: "+repr("".join(map(chr,missing))))
    print("files",len(inputs),"codepoints",len(points),"Han",sum(0x4e00<=n<=0x9fff for n in points))
    def emit(name,data):
        p=out/name
        if check:
            if not p.is_file() or p.read_bytes()!=data: raise ValueError("rebuild differs: "+name)
        else: p.write_bytes(data)
        print(name, len(data),digest(data))
    emit("OFL.txt",(src/"OFL.txt").read_bytes())
    emit("coverage.txt",("".join(map(chr,points))+"\n").encode("utf-8"))
    for weight,style in STYLES:
        data=render(src/"NotoSansSC.ttf",points,weight,style)
        f=TTFont(io.BytesIO(data))
        cmap=f.getBestCmap()
        assert set(points)==set(cmap) and "fvar" not in f
        assert f["OS/2"].usWeightClass==weight
        assert all(f["name"].getDebugName(i)==font["name"].getDebugName(i) for i in (0,13,14))
        assert all(f.getGlyphID(cmap[p]) and f["hmtx"][cmap[p]][0]>0 and
                   (chr(p).isspace() or f["glyf"][cmap[p]].numberOfContours!=0) for p in points)
        payload=base64.b64encode(data).decode("ascii")
        resource=('[gd_resource type="FontFile" format=3]\n\n[resource]\n'
                  'allow_system_fallback = false\n'
                  'data = PackedByteArray("'+payload+'")\n').encode("ascii")
        emit("QuayArenaSC-"+style+".tres",resource)
    print("PASS")
if __name__=="__main__": main()
