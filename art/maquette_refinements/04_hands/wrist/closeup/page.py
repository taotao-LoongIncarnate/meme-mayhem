from pathlib import Path
import json,hashlib,re
from PIL import Image
D=Path(__file__).resolve().parent
def digest(f):
    with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
ref=json.loads((D/'closeup.json').read_text('utf8'))
rep=json.loads((D/'binary_check.json').read_text('utf8'))
for k in ('blend','glb'):
    assert digest(D/('Bolt.'+k))==ref[k]==rep['sha256'][k]
    assert digest(D.parent/('Bolt.'+k))==ref['input'][k]
for side in 'LR':
    d=json.loads((D/f'diff_{side}.json').read_text('utf8'))
    assert d['target_glb']==ref['glb'] and d['source_glb']==ref['input']['glb']
    assert d['protected_palm_vertices_changed']==0 and ref[side]['disjoint_face_intersections']==0
head="""<!doctype html><html lang="zh-Hans"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>04 · 博尔特 · 腕与甲缘</title>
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

body{background:#111a23}main{max-width:1480px}h2{margin:1em 0 .4em}figcaption{font-size:15px}
figure{margin:0 0 1.6em}small{color:#afc2d4}nav{padding-bottom:1.2em}
</style><main>"""
page=head+f"""<b>04　/　博尔特　　独立静态手办</b>
<h1>松握的手指与接腕</h1>
<p>上排为已认可的 2d342dd7，下排为 {ref['glb'][:8]}。仅调整左腕过渡和双手十枚甲缘，保留右手原掌垫、掌指根和手背。两排从独立 GLB 直接投影，使用相同相机与灯光。点击看原尺寸。</p>
<nav><a href="Bolt.blend">可编辑工程 · {ref['blend'][:8]}</a><a href="Bolt.glb">独立 GLB · {ref['glb'][:8]}</a><a href="#cuts">手指剖面</a><a href="README.md">复核说明</a><a href="../index.html">原版与失败对照</a></nav>
<h2>左手　/　松握</h2><figure><a href="compare_L.png"><img src="compare_L.png" alt="左手全貌、四指、拇指、腕侧"></a><figcaption>全手　·　四个长指的甲缘　·　拇指　·　腕部侧面</figcaption></figure>
<h2>右手　/　摆臂</h2><figure><a href="compare_R.png"><img src="compare_R.png" alt="右手全貌、四指、拇指、掌心"></a><figcaption>全手　·　四个长指的甲缘　·　拇指　·　原样保留的掌部及指根</figcaption></figure>
<h2 id="cuts">甲床中段的横切</h2>
<p>每排从左至右为食指、中指、无名指、小指、拇指。数字为同一切面上甲面宽度与该指末节宽度之比，原版在前，特写版在后。以原版甲面确定切平面。每指前后使用相同切面，指尖外轮廓大部分重合。</p>
<p><span style="--c:#7d91b0">原皮肤　</span><span style="--c:#ff9c49">原甲面　</span><span style="--c:#5ae4d5">新皮肤　</span><span style="--c:#ffe9a8">新甲面</span></p>
<figure><a href="cut_L.png"><img src="cut_L.png" alt="左手横切"></a><figcaption>左手 · <a href="diff_L.json">测量记录</a></figcaption></figure>
<figure><a href="cut_R.png"><img src="cut_R.png" alt="右手横切"></a><figcaption>右手 · <a href="diff_R.json">测量记录</a></figcaption></figure>
<h2>左腕外缘</h2>
<figure><a href="wrist_cut.png"><img src="wrist_cut.png" alt="腕轴纵切"></a><figcaption>从前臂到掌根，两条相隔 36° 的轴向切面。纵向为半径，显示比例放大两倍。蓝灰为原版，青色为本版。腕侧收束处仍有轻微折线。</figcaption></figure>
<p><a href="root_L.json">左手指根</a> · <a href="root_R.json">右手指根</a>　每指核对根环和向远端的八圈，右掌另比对整个掌部。坐标、顶点法线均不变。试样的斜向亮线未带入。原来较圆的掌指关节仍保留。</p>
<h2>文件核验</h2>
<p>双臂以外的 31 件 GLB 网格数据保持逐字节相同。双臂按原生面角核对 GLB 三角面有向边界，十指均只在各自的根环与其他区域相连。腕手区未检出无共享顶点的三角面相交。没有重新体素融合。</p>
<p>图像按文件中的顶点法线、底色与粗糙度计算三盏定向光，不含投影和间接光。独立数字展示，不含绑定、动画或声音。</p>
<nav><a href="closeup.json">构建记录</a><a href="binary_check.json">二进制读回</a><a href="manifest.json">摘要清单</a></nav></main></html>"""
(D/'index.html').write_text(page,'utf8')
for link in re.findall(r'(?:src="|href=")([^"]+)',page):
    if link.startswith('#'):assert 'id="'+link[1:]+'"' in page
    elif link!='manifest.json':assert (D/link).is_file()
for name in D.glob('*.png'):
    with Image.open(name) as im:
        assert not im.info
        im.verify()
files=list(D.glob('*'))+[D.parent.parent/'closeup.py',D.parent.parent/'fingers.py']
sha={(f.name if f.parent==D else '../../'+f.name):digest(f) for f in files if f.is_file() and f.name!='manifest.json'}
(D/'manifest.json').write_text(json.dumps(dict(sha256=sha),indent=2),'utf8')
print(len(sha),'files checked')
