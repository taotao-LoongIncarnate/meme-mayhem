"""Publish only evidence present locally. No modeling or rendering."""
import hashlib, json, re
from pathlib import Path
B=Path(__file__).resolve().parent
D=B/'wrist'
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
stats=json.loads((D/'wrist.json').read_text('utf8'))
assert stats['glb'].startswith('2d342dd7') and stats['blend'].startswith('333cd148')
for ext in ['glb','blend']:assert digest(D/('Bolt.'+ext))==stats[ext]
page="""<!doctype html><html lang="zh-Hans"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>04 · 博尔特双手重塑</title>
<style>
body{margin:0;background:#111a23;color:#f4f0eb;font:16px/1.75 "Segoe UI","Microsoft YaHei",sans-serif}
main{max-width:1260px;margin:auto;padding:3vw}h1{margin:6px 0;font-size:clamp(31px,5vw,60px);line-height:1.25}
h2{font-size:28px;margin:2em 0 0}b{color:#f6c581}
p{max-width:950px}a{color:#79d2e6;text-underline-offset:4px}
nav{display:flex;flex-wrap:wrap;gap:1em;padding:1em 0 2em}
img{display:block;width:100%;height:auto}figure{margin:1.5em 0}
figcaption{background:#22303c;padding:10px 16px}
details{padding:10px;background:#24323e}summary{cursor:pointer}
legend{display:flex;flex-wrap:wrap;gap:1.4em}span:before{content:"";display:inline-block;width:12px;height:12px;background:var(--c);margin-right:6px}
</style><main>
<b>04　/　独立静态手办　　几何复审</b><h1>博尔特的松握与摆手</h1>
<p>上一版误把指间空隙当作破洞。靠近指甲的截面上，前三指之间存在实体皮肤桥，闭边和零自交都没有发现这个问题。新版从腕部重建双手。点击图片查看原尺寸。</p>

<nav><a href="Bolt.blend">编辑工程 · 333cd148</a><a href="Bolt.glb">独立 GLB · 2d342dd7</a><a href="#local">局部试样</a><a href="README.md">重建说明</a><a href="wrist.json">腕手检查</a><a href="manifest.json">SHA-256</a></nav>
<h2>直接查看 GLB 的手部材质</h2>
<p>上排为旧版，下排为新候选。近景读取两件 GLB 的顶点法线、底色和粗糙度。轻量光照仅用于检查表面，未计算物体投影或间接光。</p>
<figure><a href="material_L.png"><img src="material_L.png"></a><figcaption>左手松握，14°、90°、−46°。小指向掌弓内收。拇指与食指在斜角投影中部分重叠。</figcaption></figure>
<figure><a href="material_R.png"><img src="material_R.png"></a><figcaption>右手摆臂，10°、90°、156°。原指甲贴球和黑色刻线已移除。</figcaption></figure>
<p>独立评审补充了按新指甲位置重新定轴的
<a href="../../../../tooling/next_fighters/anatomy_review/lead_B_2d342dd7.png">松握横切</a>、
<a href="../../../../tooling/next_fighters/anatomy_review/lead_long_B_2d342dd7.png">松握纵切</a>和
<a href="../../../../tooling/next_fighters/anatomy_review/trail_B_2d342dd7.png">摆手横切</a>。
<a href="../../../../tooling/next_fighters/anatomy_review/bolt_second_2d342dd7.json">查看独立报告</a>。</p>
<p>旧版的 <a href="../../../../tooling/next_fighters/anatomy_review/04_web_3a026064.png">指间截面</a> 显示前手的实体连片。新版按新指向对齐，前手连续 19 个切面有五个分开的轮廓，后手有 37 个。拇指离开切面后剩四个长指轮廓。指根处保留掌指蹼。不同方向的切面不能按像素比较。</p>
<p>第一件接腕样本的左腕曾有 13 个三角面朝内。两侧按腕轴调整截面后，朝内计数均为 0。左、右腕手分别检查 39,371 和 38,915 个三角面，未检出不共顶点的相交面。左腕侧光下仍有亮带。<a href="../../../../tooling/next_fighters/anatomy_review/wrist_L_B_2d342dd7.png">左腕</a> · <a href="../../../../tooling/next_fighters/anatomy_review/wrist_R_B_2d342dd7.png">右腕</a></p>"""
def figure(name,caption):
    global page
    if (D/name).is_file():page+=f'<figure><a href="{name}"><img loading="lazy" src="{name}" alt="{caption}"></a><figcaption>{caption}</figcaption></figure>'
if (D/'studies/notes.html').is_file():
    page+=(D/'studies/notes.html').read_text('utf8').split('<!--fragment-->')[1]
if (D/'clay_L.png').exists():
    page+='<h2>整手形体与截面</h2>'
    for s,h in [('L','左手'),('R','右手')]:
        for k,c in [('clay','灰模'),('digit','指段分区'),('cross','横切'),('long','纵切')]:
            figure(k+'_'+s+'.png',h+c)
    for k in ['web','lead','trail']:figure('same_'+k+'.png','固定空间切面，上旧下新。')
if (D/'Studio.png').exists():
    page+='<h2>全身与原生光照</h2>'
    figure('Studio.png','固定姿势 · CPU 棚拍')
    for k in ('palm','dorsal'):
        for kind,label in [('rejected','退回件'),('candidate','认可版')]:figure(k+'_'+kind+'.png',label)
pending='工程与 GLB 已核对文件摘要。腕手几何在生成时检查，GLB 已另行切片。完整 Blender 独立读回结果尚未收录。'
if (D/'validation.json').is_file():
    v=json.loads((D/'validation.json').read_text('utf8'))
    for file,val in v['sha256'].items():assert digest(D/file)==val
    pending='<a href="validation.json">两种文件独立读回结果</a>'
page+='<h2>验证范围</h2><p><a href="binary_check.json">源文件和 GLB 二进制读回</a> · 双臂共 184,391 个原生顶点，GLB 共 368,774 个双臂三角面。两侧逐一比对顶点坐标、面有向边界与材质分组。每指仅根环 40 点与其他区域共用，甲面各有 160 个三角面。GLB 的动画和蒙皮计数为零。二进制核对没有执行场景驱动。</p><p>'+pending+' 这些检查不覆盖所有共顶点折叠或实物承重。仅供独立静态雕塑展示。</p></main></html>'
md="""# 04 博尔特双手 · 单姿势数字雕塑
正式送审候选在本目录 `wrist/`。从 [图版](index.html) 看实网对照，下载 [可编辑源](Bolt.blend) 和 [独立 GLB](Bolt.glb)。除手部与紧邻的手腕连接区外，保留原姿势、衣装、表情及全身比例。

## 旧版失误与复核

上一件的手部用全掌体素融合。指腹靠近时，融合把本应相对的两条侧壁粘成一整块。我把融合区内的狭小通道误认作破洞，又去填通道，加重了错误。旧版的“无开边”和“无互穿”都不能证明手指相互独立。退回件 `../../face_audit/04/ready/` 保持原样，仅作失败对照。本次从 `../../face_audit/04/final/` 提取已修肩臂体块和眼口的原生数据，切除腕部以远的旧手及其全部指甲球和描线。

- 后手原本远端已分开，原缺陷在球状手掌、截平的指根、独立突出的鱼际和忽然收窄的手腕。前手原本存在指间实体桥，返修保留跑姿中的松握弧度，不做握物拳。手指屈曲后正面仍有视觉遮挡，需要与斜角和纵切一起看。

## 新构造

左右掌各从腕部闭合环扩展，掌侧有大小鱼际和中央弓形低谷，手背沿掌骨走向进入四个不同高度的指根。每个长指各有一条 40 边根环，只有掌指交界处共享正常的蹼边。拇指从掌桡侧的独立开口发出。五指掌侧指腹与背侧骨节的宽厚和弯曲轴独立设计，末节朝外收尖。甲床通过末节表层网格起伏与独立 Nails 材质共同表现，甲面共边，不额外贴球或留悬空缝。GLB 因材质边界会拆分索引，读回时只按完全一致的三维坐标验证连续性。Blender 腕臂网格的面属性 `digit` 为 −1 旧臂、0 腕掌、1 食指、2 中指、3 无名指、4 小指、5 拇指。

上一级目录里的第一件拼接样本也保留作过程证据。它的左腕虽然不破面，但窄长的连接三角面局部反折。最终候选将近腕部一小段映射到沿前臂方向变化的椭圆截面，重新分布周向和轴向步长，避免近共边折返。按指节轻重、末节垫厚、掌弓和小指内收对第一版控制截面继续修订。见 [腕部结果](wrist.json)。

## 材质与独立复核

[GLB 松握近景](material_L.png)和[摆手近景](material_R.png)为简化计算的直接视图。脚本 `material.py L`、`material.py R` 使用单线程数值库，每次只映射一个文件并分块读取腕手范围。Sienna 皮肤和 Nails 甲面读取 GLB 内的底色、金属度与粗糙度，三盏定向光估算 GGX 高光，不含投影、环境反射或原生程序材质。上排为退回版，下排为送审候选。近看甲缘偏方，左腕侧有淡横纹。灰模没有显示浅色指甲的颜色差。

独立审查组另按新指甲位置对准剖面。见[报告与文件摘要](../../../../tooling/next_fighters/anatomy_review/bolt_second_2d342dd7.json)。横切能看出指端之间的负空间，不能单独证明每个部位的解剖都自然。

## 证据与局限

请以图版末端列出的当前读回状态为准。生成时对腕手区域检查不共顶点的三角面相交，对接腕段检查朝向。未穷尽测试共顶点折叠、全身碰撞和实体打印强度。独立静态展示，无骨架、动画、声音或游戏接入。

## 复现

同项目相对目录保留所有原件，使用干净副本，避免重写已验收的过程证据。脚本在上一级 `04_hands/`。PowerShell 7、Blender 4.5.18 后台 CPU 两线程、Python 与 NumPy，图版组装使用 Pillow。按 `old`、`L`、`R`、`native`、`pack`、`carve`、`readback`、`slices`、`photos`、`publish` 顺序逐项调用 [run.ps1](../run.ps1)，例如 `./run.ps1 -Blender $env:BLENDER_BIN -Step L`。共享队列按路径和摘要核验。工程重新保存后字节可能不同，已建立相应输入摘要检查的阶段需重新核对。不要对已启动的作业重投。上级 `study/` 中的局部试模仅用于早期姿势判断，腕口故意留开。上级 `Bolt.*` 为初次拼接对照，不作交付推荐。脚本 `finish.py` 是未执行的仅腕部方案，实际使用了 `carve.py`。

设计以同项目《尤塞恩·博尔特·回头一笑》手板为准。参考本地静态图版中的 Rain、Snow、Ellie 的掌根与蹼部，以及罗丹屈手和石膏手部局部的掌弓。未导入参考几何、外部动作或材质，也未复刻实物缺损。原参考署名和出处见项目资料说明。
 
## 局部试样与二进制复核

保留 2d342dd7。试样没有写回模型。甲缘收窄和腕侧轮廓改善，但右掌斜向高光仍显硬。试样只在原网格上改变顶点坐标，拓扑、指甲材质分区和姿势保持不变。用上级 polish.py L、polish.py R 分别计算。profile04.py 对照 study/arm_L.npz 和 arm_R.npz 的编号从 GLB 提取对应手臂。指甲剖面在各自第 21 排控制环中心取法向切面，限定末节中心 5.4 个造型单位内，以免把屈指的近节计入末节。左腕纵切以沿轴距离和径向坐标表示。单位沿用设计稿，每个造型单位 2.38 毫米。

[binary_check.json](binary_check.json) 来自上级 binary_check.py。脚本只针对已交付的两个摘要，直接读压缩工程的双臂顶点、面角、材质和 digit 属性。将 GLB 每个材质的升序顶点表还原到原生编号，逐项检查坐标、方向、材质区域和面分割。每个四边面拆出的两条对角边须方向相反。只检查双臂和部分静态数据块，不执行工程，不等同于在 Blender 内重新评估。使用 Python 单线程数值库运行上述脚本，最后用 review.py 更新当前图版与清单。"""
(D/'index.html').write_text(page,'utf8')
(D/'README.md').write_text(md,'utf8')
links=re.findall(r'(?:src="|href="|\]\()([^")]+)',page+md)
files=set([D/'index.html',D/'README.md',*B.glob('*.py'),B/'run.ps1'])
for l in links:
    if l.startswith('#'):
        assert 'id="'+l[1:]+'"' in page
        continue
    if l=='manifest.json':continue
    f=D/l
    assert f.is_file(),f
    if '..' not in Path(l).parts:files.add(f)
files.update((D/'studies').glob('*.json'))
files.add(D/'studies/notes.html')
files.update((B/'study').glob('arm_*.npz'))
out={p.relative_to(B).as_posix():digest(p) for p in sorted(files)}
(D/'manifest.json').write_text(json.dumps(dict(root='04_hands',sha256=out),indent=2),'utf8')
print(len(links),'local links checked',len(out),'hashes')