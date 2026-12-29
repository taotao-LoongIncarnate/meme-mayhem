const el=k=>document.getElementById(k)
const tabs=Object.keys(views)
const imgs=['control','surface','echo']
function split(){
 const at=el('slider').value+'%'
 el('after').style.clipPath='inset(0 0 0 '+at+')'
 el('line').style.left=at
}
function select(k){
 const t=views[k]
 el('trio').replaceChildren()
 tabs.forEach((v,i)=>el('tabs').children[i].setAttribute('aria-pressed',String(k===v)))
 imgs.forEach((role,j)=>{
  const f=document.createElement('figure'),a=document.createElement('a'),img=document.createElement('img'),caption=document.createElement('figcaption'),title=document.createElement('b'),sub=document.createElement('span')
  const name=['Snow · 控制网格','Snow · '+t.source+' '+t.level+' 级','回响 · 1.2 掌垫'][j]
  a.href=t[role];a.target='_blank';img.src=t[role];img.alt=name+'，'+t.label
  title.textContent=name;sub.textContent=t.labels[j];caption.append(title,sub)
  a.append(img);f.append(caption,a);el('trio').append(f)
 })
 el('before').src=t.control;el('after').src=t.surface;el('guide').textContent=t.guide
 el('plot').innerHTML=t.chart;el('read').textContent=t.read;el('axis').textContent=t.axis
 el('detailTitle').textContent=t.title;el('slider').value=t.split;split()
 ;['left','top','width','height'].forEach((k,i)=>el('band').style[k]=t.band[i]+'%')
}
for(const k of tabs){
 const b=document.createElement('button');b.type='button';b.textContent=views[k].label;b.onclick=()=>select(k);el('tabs').append(b)
}
el('slider').oninput=split
el('toggle').onchange=()=>{el('band').hidden=!el('toggle').checked}
select('eye')
