"""Build a static, local HTML reading room. Do not modify reference files."""
from pathlib import Path
import hashlib,json
from html.parser import HTMLParser
from xml.etree import ElementTree
out=Path(__file__).resolve().parent.parent
private=Path('.runs/next_fighters/pro_reference/einar')
old=out.parent/'pro_reference'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def href(path,text):return f'<a href="{path}">{text}</a>'
def grid(*entries):
    items=[]
    for ref,label in entries:
        file=ref+'.png'
        src=('images/' if ref.startswith('einar-') else '../pro_reference/images/')+file
        items.append(f'<figure><a href="{src}" target="_blank"><img src="{src}" alt="{label}" loading="lazy"></a><figcaption>{label}</figcaption></figure>')
    return f'<div class="grid c{len(items)}">' + ''.join(items)+'</div>'
def section(i,title,body):
    return f'<section id="s{i}"><h2><small>0{i}</small>{title}</h2>'+body+'</section>'
def card(title,body):return '<article><h3>'+title+'</h3>'+body+'</article>'
style="""
*{box-sizing:border-box}body{margin:0;background:#f1f2ed;color:#162b39;font:16px/1.85 'Microsoft YaHei UI','Microsoft YaHei',sans-serif}header,footer,.photo{background:#12202e;color:#ecf2f5}
.wrap{width:min(1440px,93%);margin:auto}header .wrap{padding:44px 0 28px}.brand{font:700 14px Consolas,monospace;color:#92dfcc;letter-spacing:.15em}h1{margin:22px 0 8px;font-size:clamp(34px,4vw,60px);line-height:1.26;letter-spacing:-.035em}
h2{font-size:clamp(23px,2.3vw,34px);line-height:1.5;margin:0 0 12px}h2 small{font:600 19px Consolas;color:#157764;margin-right:16px}section{margin:42px 0}h3{margin:0 0 8px;font-size:19px}
p{max-width:1100px;margin:8px 0 16px}header p,footer p{color:#c8d4db}a{color:#096c61;text-underline-offset:4px}header a,footer a{color:#9bdfd1}nav{display:flex;flex-wrap:wrap;gap:6px;margin:21px 0 0}nav a{background:#203548;padding:7px 15px;text-decoration:none;border:1px solid #3b576b;border-radius:7px}nav a:hover{background:#9fe9d9;color:#172539}
.grid,.notes{display:grid;gap:8px;margin:18px 0;grid-template-columns:repeat(4,1fr)}.c2,.notes{grid-template-columns:repeat(2,1fr)}.c3{grid-template-columns:repeat(3,1fr)}figure{margin:0;border-radius:10px;overflow:hidden;background:#1f2a36;color:#e8eff2;min-width:0}figcaption{padding:10px 14px;color:#cee0e5;background:#263947;font-size:14px;line-height:1.55}img{width:100%;height:auto;display:block}.grid img{aspect-ratio:1;object-fit:contain}article{background:white;border:1px solid #d7dfdc;padding:20px 24px;border-radius:10px}article p:last-child{margin-bottom:0}strong{color:#086b5a}.quiet{font-size:14px;color:#526672}details{background:white;padding:15px 20px;border-radius:10px}summary{cursor:pointer;font-weight:bold}.chart{background:#132131;overflow:auto;border-radius:12px;margin:17px 0}.chart img{max-width:1190px;min-width:740px;margin:auto}.hero{display:grid;grid-template-columns:1fr 1fr;gap:30px;align-items:center;margin:27px 0 0}.hero img{border-radius:12px}.hero p{font-size:17px}li{margin:10px 0}.hero strong{color:#ffc483}
footer .wrap{padding:30px 0;font-size:14px}code{overflow-wrap:anywhere}.callout{border-left:4px solid #e3a354;padding:11px 17px;background:#fff7e9}.photo{padding:12px;border-radius:12px}.photo img{max-width:1100px;margin:auto}
@media(max-width:800px){.grid{grid-template-columns:repeat(2,1fr)}.hero,.notes{grid-template-columns:1fr}.hero img{max-width:520px}figcaption{font-size:12px;padding:8px}section{margin:28px 0}.wrap{width:94%}}
"""
is_final=(out/'comparison.png').exists()
oldmeta=json.loads((old/'manifest.json').read_bytes())
source='https://studio.blender.org/characters/einar/v1/'
study='https://studio.blender.org/blog/layered-sculpting-for-einar/'
title='Einar　/　从眼眶到机械肩'
opening='<div class="hero"><div><h1>'+title+'</h1><p>从《Charge》写实角色 Einar 的原始网格，回看 Echo 和 Oath 1.0 的形体。这里未使用 Echo V12。04 与 14 v4 只作为独立静态手办参照。单击图片查看原尺寸。</p>'
opening+='<p><strong>先读结构</strong>　眼睑能否包住眼球，手套怎样衔接五指，机械臂怎样固定到肩胸。电影里的毛孔、皱纹与织物位移放在最后讨论。</p></div>'
opening+=('<a href="comparison.png"><img alt="打开完整同尺度对照总图" src="comparison.png"></a>' if is_final else '<a href="section.svg"><img src="section.svg" alt="原始网格截面"></a>')+'</div>'
nav=[('s1','颊面截线'),('s2','眼颌'),('s3','右手'),('s4','肩袖'),('s5','全身'),('s6','分层制作'),('s7','复核')]
if not is_final:nav=[nav[0],*nav[-2:]]
page='<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'</title><style>'+style+'</style><header><div class="wrap"><div class="brand">CHARGE　 /　 STUDIO STUDY　　 01　 +　 04</div>'+opening+'<nav>'+''.join(href('#'+k,t) for k,t in nav)+href('../pro_reference/index.html','原七件图版')+'</nav></div></header><main class="wrap">'
page+=section(1,'“脸坑”要能在截线上找到对应位置',"""
<p>沿两人自身右眼外侧取同向竖切面。青色为 Einar 原始头部网格，橙色为 Echo 1.0 的皮肤材质面。向右表示前凸。各自用近似脸宽 F 归一，并把眼线下 0.15 F 的前表面点对齐。</p>
<div class="chart"><a href="section.svg"><img src="section.svg" alt="两条等比例的眼眶颊面截线及其叠图"></a></div>
<div class="notes"><article><h3>观察到的形体差异</h3><p>从眼线下 0.08 F 到 0.20 F，Einar 这条颊面截线继续向前约 0.015 F，Echo 向后收约 0.043 F。两者在下睑到上颊之间分配体积的方式不同。Echo 在这段存在相对靠上的颊峰，不能单凭比写实脸收得快就判为缺陷。</p></article>
<article><h3>实际返修条件</h3><p>在疑点两侧平移截面，同时看斜下方轮廓和未平滑的面。只有局部突然内折、左右不按表情对应，且排除法线与分件接缝时，才调整眼下支撑或颧部顶点。保住笑时上提的脸颊和有意设计的眼裂。</p></article></div>
<details><summary>为什么眼线附近会有断口和重线？</summary><p>切面固定在 X = −0.25 F。Einar 的 F 取 155 mm，参考眼线 1.675 m，只切 GEO-einar_head，眼球是独立网格。Echo 的 F 取 302 mm，参考眼线 1.677 m，只切 echo.Skin，可能包含分件或内表面。每个原多边形只有两个切点时才连线，未经补线和平滑。开口、重线和单条截线均不足以证明穿模。毫米为文件单位换算。</p><a href="section.json">切线坐标</a> · <a href="process/section.py">截面算法</a></details>""")
if is_final:
    page+=(out/'process'/'observations.html').read_text('utf8')
else:
    page+='<p class="callout">第一阶段为同角度眼眶试样和原始网格截线。Einar 只读头部与眼球，不含眉毛、眼睫、位移。其他视图等待受控串行计算。</p>'+grid(('eye_sample','Einar · 224 px 眼眶试样'),('echo-eye','Echo 1.0 · 眼睑'),('14-eye','14 v4 · 眼睑')).replace('../pro_reference/images/eye_sample.png','eye_sample.png')
page+=section(6,'电影制作有分层，实时人物要分清先后',"""
<p><a href="https://studio.blender.org/blog/layered-sculpting-for-einar/">Julien Kaspar 的制作记录</a>描述了团队怎样独立调整大形与细节，把需要的修正传回基础形态和位移贴图。早期尝试遇到过投射误差、层间回传和拓扑变更的成本。下表的实时做法是本项目建议。</p>
<div class="notes"><article><h3>电影角色的底层工作</h3><p>先把眼眶、颧部、下颌和指根的连续表面做稳，再锁定承载细节的拓扑。若中途改边线，多层雕刻都可能需要重新投射和清理。</p><p>原包保留 7 张面部 EXR 与 6 张衣物 EXR。数量只说明资源分层，不能直接推断表情数、最终效果或工作量。</p></article>
<article><h3>带回可玩角色的部分</h3><p><strong>先改轮廓与接触。</strong> 用角色原有脸宽、夸张下巴、指长和袖量重新组织形体，优先保证目标镜头下关节、握持和眼神仍能读出。</p><p><strong>再按需要修局部。</strong> 极端姿势有压瘪时先查权重与支撑环，再评估少量纠正形态。细皱纹可交给低成本材质，避免把 Einar 的年龄纹理和整套电影位移预算搬到实时角色。</p></article></div>""")
page+=section(7,'资料边界与可复核证据',"""
<p>只读官方 Einar v1 文件内的原始坐标、面与对象矩阵，未执行嵌入脚本，也未开启驱动、毛发模拟、材质渲染或任何动画。保留完整衣装，未导入游戏。坐标中的手为人物自身左右。比较以投影关系和形体连接为主，不推出动态质量。</p>
<p>读取的是基础数据。头部 4,596 顶点、4,522 个四边面，右手指 1,388 个四边面，手套 755 个四边面。结构边会随关节转向，面数本身无法回答外观和变形是否合格。</p>
<p><a href="process/README.md">复做步骤与内存记录</a> · <a href="../../../../.runs/next_fighters/pro_reference/einar/README.md">本机原件与依赖</a> · <a href="process/dna.py">结构读取</a> · <a href="process/chart.py">截线图版</a></p>""")
page+='</main><footer><div class="wrap"><b>Einar Rig (CC-BY) Blender Foundation | studio.blender.org</b><p>'+href(source,'Einar v1 · Blender Studio')+'　·　'+href('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0')+'　·　'+href(study,'Layered Sculpting for Einar · Julien Kaspar')+'</p><p>原项目 Charge，发布人 Demeter Dzadik。派生改动包括静态读数、单位归一、截线、灰模投影和图版排布。未改写或分发原始工程。仅供本地造型审查。</p></div></footer></html>'
class Validate(HTMLParser):
    def handle_starttag(self,tag,pairs):
        for key,s in pairs:
            if key in ('src','href') and not s.startswith(('https://','#')):
                s=s.split('#',1)[0]
                assert (out/s).is_file(),s
                if s.startswith('../pro_reference/images/'):
                    k,v=Path(s).stem.split('-',1)
                    assert sha(out/s)==oldmeta[k]['views'][v]['sha256']
ElementTree.parse(out/'section.svg')
Validate().feed(page)
(out/'index.html').write_text(page,encoding='utf8')
print('Complete' if is_final else 'First section',len(page))
