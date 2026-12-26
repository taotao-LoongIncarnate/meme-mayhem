'use strict';
const book = JSON.parse(document.getElementById('data').textContent);
const get = id => document.getElementById(id);
const names = {forward:'前', back:'后', up:'上', down:'下', light:'轻击', heavy:'重击', skill:'技能', guard:'防御'};
const directions = new Set(['forward','back','up','down']);
const radios = Array.from(document.querySelectorAll('.selectors input'));
const filters = ['全部', ...book.groups];
const query = get('search');
let group = '全部';
const escapeText = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
function readView() {
  return Object.fromEntries(radios.filter(el=>el.checked).map(el=>[el.name,el.value]));
}
function keymap(view) {
  const c = book.controls;
  const keys = view.device==='gamepad' ? c.gamepad : c.keyboard[view.seat];
  const facing = c.facing[view.face];
  return {...keys,forward:keys[facing.forward],back:keys[facing.back]};
}
function card(m,keys) {
  const single = m.steps.length===1;
  const stepList = m.steps.map((chord,i)=>{
    const caps = chord.map(token=>{
      const key = keys[token];
      const action = names[token];
      return '<kbd class="'+(directions.has(token)?'direction':'action')+'" title="'+action+'" aria-label="'+action+' '+key+'">'+key+'</kbd>';
    }).join('<b aria-label="同时按">＋</b>');
    const hint = m.hints?.[i] || chord.map(token=>names[token]).join('＋');
    const number = single ? '' : '<span class="num">'+(i+1)+'</span>';
    return '<li class="chord-'+chord.length+'"><span class="combo">'+caps+'</span><span class="hint">'+number+escapeText(hint)+'</span></li>';
  }).join('');
  const badge = book.fighters[m.fighter]+'　/　'+m.group;
  const tone = {oath:'gold',echo:'blue',shared:'common'}[m.fighter];
  const note = m.note ? '<p class="note">'+escapeText(m.note)+'</p>' : '';
  return '<article class="card '+tone+'" data-move="'+m.id+'"><div class="cardbody">'+
    '<div class="cardhead"><span>'+escapeText(badge)+'</span><span class="cost '+(m.cost==='不耗气'?'free':'')+'"><i class="bolt" aria-hidden="true"></i>'+escapeText(m.cost)+'</span></div>'+
    '<h2>'+escapeText(m.title)+'</h2><p class="use">'+escapeText(m.use)+'</p>'+
    '<ol class="steps" aria-label="出招步骤">'+stepList+'</ol>'+note+'</div>'+
    '<div class="answer"><b>反制</b><p>'+escapeText(m.punish)+'</p></div></article>';
}
function norm(s) {
  return s.normalize('NFKC').toLowerCase().replace(/\s*\+\s*/g,'+').trim();
}
function matches(m,keys,raw) {
  const aliases = m.id==='shared.light-heavy' ? '命中确认' : '';
  const text = norm([book.fighters[m.fighter],m.group,m.title,m.cost,m.use,m.punish,m.note,...(m.hints || []),aliases].join(' ')).replaceAll('打中','命中');
  const keyseq = m.steps.map(c=>c.map(t=>keys[t]).join('+')).join(' ');
  const sequence = fn=>m.steps.map(c=>c.map(fn).join('+')).join(' ');
  const choices = [keyseq,sequence(t=>names[t]),sequence(t=>names[t][0])].map(norm);
  const q = norm(raw).replaceAll('打中','命中').replaceAll('连招','连段').replaceAll('必杀','大招')
    .replaceAll('低防','蹲防').replaceAll('跳跃','跳').replaceAll('第9击','第九击');
  if (!q) return true;
  const isKey = t=>/^[adwsjkli1235xyb←→↑↓]$/.test(t);
  // JK and J K both mean two steps. A plus keeps a chord indivisible.
  const words = q.split(/\s+/).flatMap(w=>[...w].every(isKey)?[...w]:[w]);
  if (words.every(w=>w.split('+').every(isKey))) {
    return (' '+choices[0]+' ').includes(' '+words.join(' ')+' ');
  }
  return words.every(w=>{
    if (w.includes('+')) return choices.some(s=>s.split(' ').includes(w));
    if (isKey(w)) return choices[0].split(' ').includes(w);
    return text.includes(w) || choices.some(s=>s.replace(/[+ ]/g,'').includes(w));
  });
}
function subset(fighter,category,keys,q) {
  return book.moves.filter(m=>(m.fighter==='shared'||m.fighter===fighter) &&
    (category==='全部'||m.group===category) && matches(m,keys,q));
}
function legend(view,keys) {
  const pad = view.device==='gamepad';
  document.documentElement.dataset.fighter=view.fighter;
  get('first').textContent=keys.light;
  get('next').textContent=keys.heavy;
  get('mapping').innerHTML=Object.keys(names).map(t=>
    '<span class="mapkey '+(directions.has(t)?'dir':'')+'"><kbd>'+keys[t]+'</kbd>'+names[t]+'</span>').join('');
  get('deviceTip').textContent=pad?'十字键或左摇杆移动。A 下、X 左、Y 上、B 右。':
    (view.seat==='p2'?'数字可用主键盘或小键盘。':'方向松开后，单按 L 出技能。');
  get('practice').textContent=pad?
    '主菜单按 Y 看演示，左右切换，按 A 接管。按下左摇杆换到命中确认课，试试轻击接重击。':
    '主菜单按 F3 看演示，左右切换，按 Enter 接管。按 F5 换到命中确认课，试试轻击接重击。';
  if (view.seat==='p2') get('practice').textContent+=' 自由练习由 1P 操作。试 2P 按键请切到本地双人。';
  get('shortcuts').innerHTML=(book.controls.shortcuts||[]).map(s=>'<dt>'+escapeText(s.action)+'</dt><dd>'+escapeText(s[view.device])+'</dd>').join('');
}
function update() {
  const view = readView();
  const keys = keymap(view);
  const q = query.value;
  const found = subset(view.fighter,group,keys,q);
  legend(view,keys);
  for (const b of get('groups').children) b.setAttribute('aria-pressed',String(b.textContent===group));
  get('cards').innerHTML=found.map(m=>card(m,keys)).join('');
  get('count').textContent=book.fighters[view.fighter]+' 和通用动作　·　'+found.length+' 条';
  get('comboTip').hidden=found.length===0 || !found.every(m=>m.group==='连段');
  get('empty').hidden=found.length>0;
  get('slash').hidden=!!q;
  get('clear').hidden=!q;
  const other = view.fighter==='oath'?'echo':'oath';
  const alt = get('alternate');
  const more = q.trim() ? subset(other,'全部',keys,q).filter(m=>m.fighter===other) : [];
  alt.hidden=!more.length;
  alt.textContent='切到'+book.fighters[other]+' · 另有 '+more.length+' 条';
}
function refocus(){
  query.focus({preventScroll:true});
  get('results').scrollIntoView({block:'start'});
}
function clearQuery(all) {
  if (all) group='全部';
  query.value='';
  update();
  refocus();
}
function accordion(items,key,value) {
  return items.map(item=>'<details><summary>'+escapeText(item[key])+'</summary><p>'+escapeText(item[value])+'</p></details>').join('');
}
get('mistakes').innerHTML=accordion(book.mistakes,'problem','fix');
get('glossary').innerHTML=accordion(book.glossary,'term','text');
get('notes').innerHTML=book.controls.notes.map(t=>'<li>'+escapeText(t)+'</li>').join('');
for (const name of filters){
  const b=document.createElement('button');
  b.type='button';
  b.textContent=name;
  b.addEventListener('click',()=>{
    group=name;
    update();
    if (get('results').getBoundingClientRect().top<0) get('results').scrollIntoView({block:'start'});
  });
  get('groups').append(b);
}
for (const input of radios) input.addEventListener('change',update);
get('alternate').addEventListener('click',()=>{
  const other=readView().fighter==='oath'?'echo':'oath';
  radios.find(i=>i.name==='fighter' && i.value===other).checked=true;
  group='全部';
  update();
  refocus();
});
get('clear').addEventListener('click',()=>clearQuery(false));
get('reset').addEventListener('click',()=>clearQuery(true));
query.addEventListener('input',()=>{
  const pinned=get('results').getBoundingClientRect().top<0;
  update();
  if (pinned) get('results').scrollIntoView({block:'start'});
});
document.addEventListener('keydown',e=>{
  if (e.isComposing||e.ctrlKey||e.metaKey||e.altKey) return;
  if (e.key==='/' && e.target!==query) {
    e.preventDefault();
    refocus();
    query.select();
  } else if(e.key==='Escape' && e.target===query && query.value){
    e.preventDefault();
    clearQuery(false);
  }
});
window.addEventListener('pageshow',update);
update();
