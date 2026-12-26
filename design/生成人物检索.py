"""按本项目人物卡的 Markdown 结构生成独立的离线查阅页。"""
from pathlib import Path
from html import escape
import re

here = Path(__file__).parent
raw = (here/'人物索引.md').read_text(encoding='utf-8-sig')
parts = re.split(r'<a id="fighter-(\d+)"></a>', raw)
aliases = {'03':'卡比拉梅', '04':'闪电 博尔特', '05':'撒盐哥', '07':'罗杰叔叔', '09':'巨石强森',
           '11':'大鲨鱼', '14':'C罗 CR7', '15':'球王', '17':'穆大叔', '18':'土耳其大叔',
           '26':'憨豆', '39':'阿汤哥', '41':'鸟叔', '42':'古坂和仁', '46':'霉霉',
           '48':'嘎嘎小姐', '51':'MJ', '53':'猫王', '55':'Hyungwon 蔡亨源 蔡亨元 拿放哥 拿放老师', '58':'牛姐',
           '67':'哈罗德', '68':'眨眼白人', '69':'数学老师', '70':'Roll Safe', '78':'甲亢哥',
           '81':'乔帮主', '87':'雷总', '94':'周董', '99':'拳王', '01':'Wang Jingze', '02':'Yu Tao',
           '08':'Burak Özdemir', '57':'Khaled Mohamed Khaled'}

def fmt(s):
    s = re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',escape(s))
    return re.sub(r'\[([^\]]+)\]\((https://[^)]+)\)',r'<a href="\2" rel="noreferrer" target="_blank">\1 ↗</a>',s)

def content(src):
    for p in src.strip().split('\n\n'):
        if not p.strip(): continue
        if not p.startswith('|'):
            yield '<p>'+fmt(p)+'</p>'
            continue
        yield '<table>'
        for i,row in enumerate(p.splitlines()):
            if i==1: continue
            tag='th' if i==0 else 'td'
            yield '<tr>'+''.join(f'<{tag}>{fmt(c.strip())}</{tag}>' for c in row.strip('|').split('|'))+'</tr>'
        yield '</table>'

cards=[]
buttons=[]
for num,body in zip(parts[1::2], parts[2::2]):
    body=body.split('\n## ')[0].strip()
    title,desc=body.split('\n',1)
    name,meme=title.removeprefix('### '+num+' ').split('｜',1)
    name,_,foreign=name.partition('（')
    foreign=foreign.rstrip('）')
    buttons.append(f'<a href="#fighter-{num}" data-n="{num}"><small>{num}</small><span>{escape(name)}<em>{escape(meme)}</em></span></a>')
    cards.append(f'<article id="fighter-{num}" data-alias="{escape(aliases.get(num,""))}"><div class="no">№ {num}　/　第 {(int(num)-1)//20+1} 批　·　文字提案</div>'
                 f'<h2>{escape(name)}</h2><div class="foreign">{escape(foreign)}</div><h3>{escape(meme)}</h3>'+''.join(content(desc))+'</article>')

page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>全明星大乱斗 · 人物检索</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f3ed;color:#202424;font:16px/1.7 system-ui,"Microsoft YaHei",sans-serif}
a{color:#006860;text-decoration-thickness:1px;text-underline-offset:4px;overflow-wrap:anywhere}
header{background:#192525;color:white;border-top:5px solid #dafe64}header>div,main{max-width:1220px;margin:auto;padding:18px 28px}
header>div,footer{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}
h1{font-size:21px;margin:0}h1 span{color:#dafe64;font-weight:500;margin-left:14px}header a{color:white;font-size:14px;margin-right:15px}
main{display:grid;grid-template-columns:minmax(275px,30%) minmax(0,1fr);gap:clamp(25px,5vw,80px);padding-top:32px}
input,select,button{border:1px solid #b5b9b5;font:inherit;color:inherit;padding:8px 12px;background:white;border-radius:5px}
input{width:100%}button,select{cursor:pointer;font-size:14px}button:disabled{opacity:.45;cursor:default}
.opts{display:flex;align-items:center;justify-content:space-between;padding:12px 0;gap:5px;font-size:14px}
nav{max-height:calc(100vh - 244px);min-height:240px;overflow:auto}nav a{display:flex;gap:14px;text-decoration:none;padding:10px 12px;font-weight:650;border-top:1px solid #cdd0c9;color:inherit}
nav a[aria-current]{background:#dafe64;border-color:#dafe64}nav a:hover,button:hover:not(:disabled){background:#e5f4ba}
small,.no{font:700 14px/2 monospace;color:#17645d}em{display:block;font:400 13px/1.6 system-ui,"Microsoft YaHei",sans-serif;color:#57605b}
article{padding:5px 0 12px}h2{font-size:clamp(27px,3vw,46px);margin:5px 0;line-height:1.3;letter-spacing:-.02em}h3{font-size:23px;margin:22px 0 5px}
.foreign{color:#57605b}p{line-height:1.9}p:first-of-type{margin-top:0;border-bottom:1px solid #bbbfb8;padding-bottom:18px}b{color:#006860}
table{width:100%;font-size:14px;border-collapse:collapse}td,th{text-align:left;padding:7px 8px;border-bottom:1px solid #ccc}th{background:#e1e6df}
footer{border-top:1px solid #bbbfb8;padding-top:12px;font-size:13px;color:#546460}footer span{flex:1;text-align:center}
[hidden]{display:none!important}:focus-visible{outline:3px solid #197a92;outline-offset:-2px}
@media(max-width:740px){main{display:block;padding:14px}header>div{padding:12px 14px;gap:4px}nav{min-height:0;max-height:150px;margin-bottom:20px;border-bottom:1px solid #bbb}nav a{padding:6px}h1{font-size:18px}td,th{padding:4px}footer{gap:5px}header a{font-size:13px}}
</style>
<header><div><h1>全明星大乱斗<span>人物检索</span></h1><div><a href="人物索引.md">文字原稿</a><a href="首批核验.md">核验记录</a><a href="角色交接看板.md">交接看板</a></div></div></header>
<main><aside><input id="search" type="search" aria-label="搜索人物、梗或招式" placeholder="搜人名、梗、招式或编号">
<div class="opts"><select aria-label="筛选批次" id="batch"><option value="0">全部批次</option>OPTIONS</select><span aria-live="polite" id="count"></span><button id="reset">重置</button></div>
<nav aria-label="人物目录">BUTTONS</nav></aside>
<section aria-label="玩法详情"><div id="empty" hidden>没有匹配的人物，请换个词或重置筛选。</div>CARDS
<footer><button id="prev">← 上一位</button><span>原型名仅供检索 · 授权待洽</span><button id="next">下一位 →</button></footer></section></main>
<script>
const $=s=>document.getElementById(s), links=[...document.querySelectorAll('nav a')], cards=[...document.querySelectorAll('article')];
const norm=s=>s.normalize('NFD').toLowerCase().replace(/[\\u0300-\\u036f·.\\s-]/g,'');
const keys=cards.map((c,i)=>norm(links[i].dataset.n+c.innerText+c.dataset.alias));
let current=0,shown=[];
function show(i){
  current=i;
  cards.forEach((c,j)=>{c.hidden=j!==i;links[j].removeAttribute('aria-current')});
  if(i>=0){links[i].setAttribute('aria-current','true');const el=links[i],box=el.parentElement;
    const offset=el.getBoundingClientRect().top-box.getBoundingClientRect().top;
    if(offset<0||offset+el.offsetHeight>box.clientHeight)box.scrollTop+=offset-box.clientHeight/3;}
  $('empty').hidden=i>=0;
  $('prev').disabled=shown.indexOf(i)<=0;$('next').disabled=i<0||shown.indexOf(i)>=shown.length-1;
}
function filter(prefer=current){
  const terms=$('search').value.trim().split(/\\s+/).map(norm),batch=Number($('batch').value);
  shown=links.map((_,i)=>i).filter(i=>(!batch||Math.floor(i/20)+1===batch)&&terms.every(t=>keys[i].includes(t)));
  links.forEach((a,i)=>a.hidden=!shown.includes(i));$('count').textContent=shown.length+' / '+cards.length;
  show(shown.includes(prefer)?prefer:(shown[0]??-1));
  if(current>=0&&location.hash!==links[current].hash)history.replaceState(null,'',links[current].hash);
}
function jump(i){if(i===undefined)return;show(i);history.replaceState(null,'',links[i].hash)}
links.forEach((a,i)=>a.onclick=e=>{e.preventDefault();jump(i)});
$('prev').onclick=()=>jump(shown[shown.indexOf(current)-1]);$('next').onclick=()=>jump(shown[shown.indexOf(current)+1]);
$('search').oninput=$('batch').onchange=()=>filter();
$('reset').onclick=()=>{$('search').value='';$('batch').value='0';filter(0);jump(0)};
filter(links.findIndex(a=>a.hash===location.hash));
</script></html>"""
options=''.join(f'<option value="{i+1}">第 {i+1} 批</option>' for i in range((len(cards)+19)//20))
(here/'人物检索.html').write_text(page.replace('OPTIONS',options).replace('BUTTONS',''.join(buttons)).replace('CARDS',''.join(cards)), encoding='utf-8')
