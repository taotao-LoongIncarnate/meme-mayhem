from pathlib import Path
import json,hashlib,re
from PIL import Image
D=Path(__file__).resolve().parent
def digest(f):
    with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
ref=json.loads((D/'knuckle.json').read_text('utf8'))
rep=json.loads((D/'binary_check.json').read_text('utf8'))
for k in ('blend','glb'):
    assert digest(D/('Bolt.'+k))==ref[k]==rep['sha256'][k]
    assert digest(D.parent/('Bolt.'+k))==ref['input'][k]

g=json.loads((D/'checks.json').read_text('utf8'))
assert g['target_glb']==ref['glb'] and rep['unchanged_other_meshes']==32
assert ref['R']['disjoint_face_intersections']==0
S=json.loads((D/'sections.json').read_text('utf8'))
def gap(tab):
    return [min(row[i] for row in tab) for i in (1,2,3)]
widths=[[k,*(' · '.join(str(y) for y in row[i]) for row in [g['independent'],g['clay0']['65'],g['clay1']['65']])] for i,k in enumerate(['食指','中指','无名指','小指','中指远端'])]
rows=''.join('<tr>'+''.join('<td>'+w+'</td>' for w in r)+'</tr>' for r in widths)
head="""<!doctype html><html lang="zh-Hans"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>04 · 博尔特 · 右手指节</title>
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
table{border-collapse:collapse;text-align:center;width:min(100%,850px);margin:1em 0}th,td{padding:8px 4px;border-bottom:1px solid #456070}td:last-child{color:#ffbe77}th{color:#a9c6cf}</style><main>"""

with Image.open(D/'clay.png') as im:
    for j,label in enumerate(('palm','angle','back')):
        for r,prefix in enumerate(('old-','')):
            im.crop((j*408,r*408,(j+1)*408,(r+1)*408)).save(D/(prefix+label+'.png'))
page=head+f"""<b>04　/　独立静态手办 · 右手指节</b><h1>保留骨点，收轻指节外鼓</h1>
<p>上排为 774728c7，下排为 {ref['glb'][:8]}。只动右手四根长指的中段，沿用原来的弯曲方向和指节位置。拇指、掌根、指根和指甲不改。左手和其余全身网格逐字节保留。</p>
<nav><a href="Bolt.blend">编辑工程 · {ref['blend'][:8]}</a><a href="Bolt.glb">独立 GLB · {ref['glb'][:8]}</a><a href="README.md">复查说明</a><a href="../index.html">腕与甲缘版</a></nav>
<figure><a href="clay.png"><img src="clay.png" alt="原位灰模掌面、斜视和手背"></a><figcaption>408 像素原机位　/　掌面、斜视、手背。两排均直接读相应 GLB，固定光照和取样。</figcaption></figure>
<nav><a href="palm.png">掌面单图</a><a href="angle.png">斜视单图</a><a href="back.png">手背单图</a></nav><h2>掌侧外轮廓</h2><p>按独立审查给出的固定屏幕行取宽，单位为像素。每格从左到右依次为靠指尖一侧、关节峰、靠掌一侧。保留原图读数与本次复算，便于检查相机和阈值偏差。</p>
<table><tr><th>位置</th><th>独立审查图</th><th>上版复算</th><th>本版</th></tr>{rows}</table>
<figure><a href="sections.png"><img src="sections.png" alt="四指纵切与关节前后三处截面"></a><figcaption><span style="--c:#98adc6">上版　</span><span style="--c:#ffbe77">本版　</span>四行从食指到小指。左图从指根向指尖读，上方为手背。右图为与表格对应的三处横断面。纵横图各自标尺，详见说明。</figcaption></figure>
<h2>原色与斜侧近景</h2>
<figure><a href="material.png"><img src="material.png" alt="前后手部材质比较"></a><figcaption>前三格与灰模同机位，最后一格放大斜侧指腹。材质读取原文件，使用简化光照。</figcaption></figure>
<p>原腕部与双手甲缘保留。右手四根长指背侧仍可见屈曲起伏。与左前手相同，指缝只在指根处连入掌部。实网截面、屏幕宽度与材质近景需一起看。</p>
<nav><a href="knuckle.json">构建记录</a><a href="binary_check.json">独立读回</a><a href="checks.json">宽度与分区</a><a href="sections.json">屏幕间距</a><a href="manifest.json">摘要</a></nav></main></html>"""
(D/'index.html').write_text(page,'utf8')
for link in re.findall(r'(?:src="|href=")([^"]+)',page):
    if link.startswith('#'):assert 'id="'+link[1:]+'"' in page
    elif link!='manifest.json':assert (D/link).is_file()
for name in D.glob('*.png'):
    with Image.open(name) as im:
        assert not im.info
        im.verify()
files=list(D.glob('*'))+[*[D.parents[2]/f for f in ('knuckle.py','fingers.py','knuckle_study.py','knuckle_study_b.py')]]
sha={(f.name if f.parent==D else '../../../'+f.name):digest(f) for f in files if f.is_file() and f.name!='manifest.json'}
(D/'manifest.json').write_text(json.dumps(dict(sha256=sha),indent=2),'utf8')
print(len(sha),'files checked')
