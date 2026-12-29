from inspect_faces import *
import html,shutil
notes=(A/'findings.txt').read_text('utf8').strip().splitlines()
assert len(notes)==18
parts=[];links=[];metrics={}
def pic(f,alt):
    return f'<a href="{f}"><img loading="lazy" src="{f}" alt="{alt}"></a>'
for line in notes:
    k,name,priority,whole,face=line.split('|')
    g,p=items[k];root=A/k;ev=json.loads((root/'evidence.json').read_text('utf8'))
    assert ev['source']==g.relative_to(P).as_posix() and ev['hash_in_original_report']
    assert name==cfg[k]['姓名']
    # Diagnostic only. Fixed columns avoid most of the mouth. Rendered Y increases downward.
    depth=np.load(T/(k+'-face.npy'))*1000
    spans={}
    for x in [80,85,90,181,186,191]:
        scores=[]
        for y in range(150,181):
            a,b,c=depth[[y-18,y,y+18],x]
            if np.isfinite([a,b,c]).all():scores.append((float(.5*(a+c)-b),y))
        if scores:
            val,y=max(scores)
            spans[x]={'y':y,'mm':round(val,3)}
    metrics[k]=dict(chord_length_mm=round(36*ev['face_span_mm']/272,2),maximum_chord_setback=spans)
    src=ev['source']
    links.append(f'<a href="#n{k}">{k} {name}</a>')
    parts.append(f'''<article id="n{k}"><header><span>{k}</span><h2>{name}</h2><b>{priority}</b></header>
    <div class="label">全身几何  /  正面　－39°　侧面　背面</div>{pic(k+'/body.png','全身四向素模')}
    <p>{whole}</p><details><summary>展开原有棚拍与多视图</summary>{pic(k+'/source.png','原成品')}</details>
    <div class="label">头部  /  正面　斜面　侧面　主体面片正面　主体面片反向斜面</div>{pic(k+'/head.png','头部五列')}
    <p>{face}</p>
    <footer><a href="{k}/evidence.json">取证记录</a> · <a href="../../../{src}">{src}</a> · <a href="../../../{p.relative_to(P).as_posix()}">原近景</a> · <a href="#top">回到目录 ↑</a></footer></article>''')
(A/'sections.json').write_text(json.dumps(metrics,indent=2),'utf8')
shutil.copyfile(T/'overview.png',A/'portraits.png')
page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>静态手办｜基础造型审查</title><style>
body{font:16px/1.65 "Microsoft YaHei",sans-serif;background:#edf0f2;color:#182731;margin:0}
main{max-width:1360px;margin:auto;padding:3vw}h1{font-size:clamp(30px,4vw,54px);margin:4px 0;letter-spacing:-1px}
nav{display:flex;gap:6px;flex-wrap:wrap}nav a{padding:6px 12px;background:#fff;border-radius:6px}
a{color:#0a5c73;text-decoration:none}a:hover{text-decoration:underline}
article{background:#fff;margin:25px 0;border-radius:10px;overflow:hidden}
header{display:flex;gap:14px;align-items:center;flex-wrap:wrap;padding:12px 20px;background:#132c39;color:white}
span{font:600 25px monospace;color:#f7c495}header b{margin-left:auto;color:#fbd6a7}h2{margin:0;font-size:22px}
article p,footer,details{margin:12px 22px}summary{cursor:pointer;color:#006178}
.label{color:#455966;padding:10px 20px;font-size:14px;letter-spacing:1px}
img{display:block;width:100%;height:auto}details img{max-width:1080px;margin:12px auto}footer{font-size:13px;overflow-wrap:anywhere}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px;margin:22px 0}
aside{background:#fffbf3;border-top:3px solid #d0955f;padding:16px}aside b{font-size:19px}
</style><main id="top"><b>工作室审查记录　 /　18 件独立静态雕塑</b><h1>从全身轮廓看到局部结构</h1>
<p>下方各编号展示审查时的原件，02 采用精修版，14 采用第三轮。返修候选单列在此处。点击灰模查看原尺寸，展开各条可核对原棚拍。</p>
<div class="cards">
<aside><b>04　重新分配运动体块</b><p>后摆肩臂、前摆上臂、屈伸两膝与小腿、短裤臀胯。观察后摆肩峰下缘和小腿外侧椭圆分界。</p>
<a href="04/revised/shoulder_hip.png">肩臂及臀胯</a> · <a href="04/revised/knees_calves.png">膝与小腿</a> · <a href="04/ready/Studio_pair.png">棚拍</a><br>
<a href="04/final/expression.png">眼口修复前后</a> · <a href="04/ready/seam.png">指缝修复前后</a> · <a href="04/ready/grip.png">握拳三面</a><br>
<a href="04/ready/Bolt.blend">Blender</a> · <a href="04/ready/Bolt.glb">GLB</a> · <a href="04/ready/validation.json">复验</a></aside>
<aside><b>61　修正内外方向</b><p>舌体 3,164 个三角面朝内。翻转绕序和法线，保留原坐标与独立沟线。双面材质下成片变化很小。</p>
<a href="61/study/before_after.png">法线对照</a> · <a href="61/revised/Studio_pair.png">棚拍</a><br><a href="61/revised/Einstein.blend">Blender</a> · <a href="61/revised/Einstein.glb">GLB</a> · <a href="61/revised/validation.json">复验</a></aside>
<aside><b>14　颧下凹面交原作者</b><p>鼻翼外侧到下颌角前方的低谷仍可见。复核时保留口腔、鼻唇沟及主动表情的区别。</p><a href="#n14">查看几何</a> · <a href="sections.json">面部截线</a></aside></div>
<nav>"""+"".join(links)+"""</nav><p><a href="portraits.png">18 件棚拍近景索引</a> · <a href="README.md">复现及局限</a></p>
<p>灰模直接投影 GLB 三角面，所有材质视作不透明，细线可能出现采样锯齿。头部图临时去除颈部与手持物，末两列只显示主体脸网格。深色代表法线背光，不能仅据颜色判定凹陷或开洞。</p>"""+"".join(parts)+"</main></html>"
(A/'index.html').write_text(page,'utf8')
