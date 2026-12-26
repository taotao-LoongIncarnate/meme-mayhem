// Offline behavioral exercise of the actual inline script. No browser or display.
'use strict';
const fs=require('node:fs'), vm=require('node:vm'), path=require('node:path');
const assert=require('node:assert/strict');
const read=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const html=fs.readFileSync(process.argv[2],'utf8');
const data=JSON.parse(fs.readFileSync(path.join(process.argv[3],'moves.json'),'utf8').replace(/^\uFEFF/,''));
const embedded=html.match(/<script type="application\/json" id="data">([\s\S]+?)<\/script>/)[1];
assert.deepEqual(JSON.parse(embedded),data);
const code=html.match(/<script>([\s\S]+?)<\/script>/)[1];
assert.equal(code.trim(),read('app.js').replaceAll('\r\n','\n').trim());
let focused;
const radios=[];
class Element {
  constructor(){this.children=[];this.events={};this.dataset={};this.value='';this.hidden=false;this.attrs={};this.textContent='';this.innerHTML='';}
  set checked(v){if(v) for(const r of radios)if (r.name===this.name)r._checked=false;this._checked=v;}
  get checked(){return !!this._checked;}
  setAttribute(k,v){this.attrs[k]=v;}
  append(child){this.children.push(child);}
  addEventListener(k,fn){this.events[k]=fn;}
  fire(k,args={}){this.events[k]({target:this,...args});}
  focus(){focused=this;}
  select(){this.selected=true;}
  scrollIntoView(){}
  getBoundingClientRect(){return {top:1};}
}
const elements={};
for (const [,id] of html.matchAll(/ id="([^"]+)"/g)){
  assert.ok(!elements[id],'unique '+id);
  elements[id]=new Element();
}
for(const [,name,value,selected] of html.matchAll(/<input type="radio" name="(\w+)" value="(\w+)"( checked)?>/g)){
  const r=new Element();r.name=name;r.value=value;r.checked=!!selected;radios.push(r);
}
assert.equal(radios.length,8);
const document=new Element(),window=new Element();
document.documentElement=new Element();
document.querySelectorAll=q=>{assert.equal(q,'.selectors input');return radios;};
document.getElementById=id=>{assert.ok(elements[id],id);return elements[id];};
document.createElement=tag=>{assert.equal(tag,'button');return new Element();};
elements.data.textContent=embedded;
vm.runInNewContext(code,{document,window},{timeout:3000});
const el=elements;
window.fire('pageshow');
const choose=(name,value)=>{let r=radios.find(e=>e.name===name&&e.value===value);r.checked=true;r.fire('change');};
const group=name=>el.groups.children.find(b=>b.textContent===name).fire('click');
const search=q=>{el.search.value=q;el.search.fire('input');};
const ids=()=>Array.from(el.cards.innerHTML.matchAll(/data-move="([^"]+)"/g),a=>a[1]);
const expect=id=>assert.ok(ids().includes(id),'missing '+id+' for '+el.search.value);
assert.equal(ids().length,33);
assert.equal(el.groups.children.length,7);
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const keys={
 p1:['A','D','W','S','J','K','L','I'],
 p2:['←','→','↑','↓','1','2','3','5'],
 pad:['←','→','↑','↓','A','X','Y','B']
};
let views=0,cards=0,steps=0,caps=0,filters=0,boundaries=0,singleKeys=0;
for(const fighter of ['oath','echo'])for(const seat of ['p1','p2'])for(const device of ['keyboard','gamepad'])for(const face of ['left','right']){
  const view={fighter,seat,device,face};
  for(const [k,v] of Object.entries(view)) choose(k,v);
  group('全部');
  const mvs=data.moves.filter(m=>m.fighter===fighter||m.fighter==='shared');
  assert.equal(mvs.length,fighter==='oath'?33:42);
  assert.deepEqual(ids(),mvs.map(m=>m.id));
  const set=keys[device==='gamepad'?'pad':seat];
  const lookup=Object.fromEntries(['left','right','up','down','light','heavy','skill','guard'].map((name,i)=>[name,set[i]]));
  lookup.forward=lookup[face];lookup.back=lookup[face==='left'?'right':'left'];
  assert.equal(el.first.textContent,lookup.light);assert.equal(el.next.textContent,lookup.heavy);
  assert.equal(document.documentElement.dataset.fighter,fighter);
  assert.equal(radios.filter(r=>r.checked).length,4);
  for (const r of radios) assert.equal(r.checked,view[r.name]===r.value);
  assert.ok(el.mapping.innerHTML.includes('>'+lookup.forward+'</kbd>前'));
  assert.ok(el.mapping.innerHTML.includes('>'+lookup.back+'</kbd>后'));
  for(const shortcut of data.controls.shortcuts) assert.ok(el.shortcuts.innerHTML.includes(esc(shortcut[device])));
  const blocks=Array.from(el.cards.innerHTML.matchAll(/<article [^>]+>([\s\S]+?)<\/article>/g),x=>x[1]);
  assert.equal(blocks.length,mvs.length);
  mvs.forEach((m,j)=>{
    const txt=blocks[j];
    for(const part of [m.title,m.cost,m.use,m.punish,m.note,...m.hints])assert.ok(txt.includes(esc(part)),m.id);
    const chunks=Array.from(txt.matchAll(/<li [^>]*>(.*?)<\/li>/gs),match=>match[1]);
    assert.equal(chunks.length,m.steps.length);
    chunks.forEach((chunk,index)=>{
      const actual=Array.from(chunk.matchAll(/<kbd [^>]*>([^<]*)<\/kbd>/g),x=>x[1]);
      const target=m.steps[index].map(token=>lookup[token]);
      assert.deepEqual(actual,target,m.id+' '+JSON.stringify(view));
      assert.equal((chunk.match(/aria-label="[^"]+"/g)||[]).length,2*target.length-1);
      assert.equal((chunk.match(/>＋<\/b>/g)||[]).length,target.length-1);
      assert.ok(chunk.includes(esc(m.hints[index])));
      if(chunks.length>1)assert.ok(chunk.includes('class="num">'+(index+1)+'</span>'));
      steps++;caps+=target.length;
    });
    cards++;
  });
  for (const g of ['全部',...data.groups]){
    group(g);
    assert.deepEqual(ids(),mvs.filter(m=>g==='全部'||m.group===g).map(m=>m.id));
    assert.ok(el.groups.children.find(b=>b.textContent===g).attrs['aria-pressed']==='true');
    assert.equal(el.groups.children.filter(b=>b.attrs['aria-pressed']==='true').length,1);
    if(g==='连段')assert.ok(!el.comboTip.hidden);
    filters++;
  }
  group('全部');
  // Exercises full chords and ordered chains, including both arrow directions.
  for(const m of mvs){
    const seq=m.steps.map(chord=>chord.map(t=>lookup[t]).join('+')).join(' ');
    search(seq); expect(m.id);
    const parts=seq.split(' ');
    const valid=mvs.filter(move=>move.steps.some((_,i)=>parts.every((q,j)=>
      move.steps[i+j]?.map(t=>lookup[t]).join('+')===q)));
    assert.deepEqual(ids(),valid.map(item=>item.id),seq);
    if (/[+ ]/.test(seq)) boundaries++;
  }
  // A key used only as part of a chord must never count as a standalone press.
  for (const k of set){
    const expected=mvs.filter(m=>m.steps.some(c=>c.length===1 && lookup[c[0]]===k));
    search(k.toLowerCase());
    assert.deepEqual(ids(),expected.map(m=>m.id),JSON.stringify(view)+' '+k);
    singleKeys++;
  }
  search('');views++;
}
for (const [list,name] of [['glossary','term'],['glossary','text'],['mistakes','problem'],['mistakes','fix']]){
  for (const item of data[list]) assert.ok(el[list].innerHTML.includes(esc(item[name])));
}
choose('seat','p1');choose('face','right');choose('fighter','oath');choose('device','keyboard');
for(const [q,id] of [['d + K','shared.throw'],['Ｄ＋Ｋ','shared.throw'],['前＋重','shared.tech'],['s+i','shared.lowguard'],['s+k','shared.sweep'],['J J K','oath.combo-palm'],['j k','shared.light-heavy'],['D+L+I','oath.ex-rush'],['三格气','oath.super'],['近投','shared.throw'],['站防','shared.guard'],['贴身 拆投','shared.throw'],['上','shared.jump'],['命中','shared.light-heavy']]){
  search(q);expect(id);
}
for(const [q,id] of [['命中确认','shared.light-heavy'],['打中','shared.light-heavy'],['连招','oath.combo-palm'],['必杀','oath.super'],['低防','shared.lowguard']]){
  search(q);expect(id);
}
search('J+K');assert.ok(!ids().includes('shared.light-heavy'));
search('D+K');choose('face','left');assert.ok(!ids().includes('shared.throw'));
search('A+K');expect('shared.throw');
choose('seat','p2');search('←+2');expect('shared.throw');
search('↓+5');expect('shared.lowguard');
choose('device','gamepad');search('←+X');expect('shared.throw');
search('↓+B');expect('shared.lowguard');
search('A X');expect('shared.light-heavy');
search('延迟第九击');assert.equal(el.alternate.hidden,false);
el.alternate.fire('click');expect('echo.ninth');
search('↓+Y');expect('echo.steam');
search('B');expect('shared.guard');
group('连段');search('滑盘');assert.equal(ids().length,0);assert.ok(!el.empty.hidden);
el.reset.fire('click');assert.equal(ids().length,42);assert.equal(focused,el.search);
search('<svg onload=alert(1)>');assert.ok(!el.empty.hidden);assert.equal(el.cards.innerHTML,'');
el.clear.fire('click');assert.equal(ids().length,42);
let prevented=0;
document.fire('keydown',{key:'/',preventDefault(){prevented++;}});assert.ok(el.search.selected);
search('上挑');document.fire('keydown',{key:'Escape',target:el.search,preventDefault(){prevented++;}});
assert.equal(prevented,2);assert.equal(ids().length,42);
for(const modifier of ['altKey','metaKey','ctrlKey','isComposing']){
  document.fire('keydown',{key:'/',[modifier]:true,preventDefault(){prevented++;}});
}
document.fire('keydown',{key:'/',target:el.search,preventDefault(){prevented++;}});
assert.equal(prevented,2);
assert.ok(el.clear.hidden && el.empty.hidden);
assert.ok(el.count.textContent.includes('42'));
choose('seat','p1');choose('device','keyboard');choose('face','right');group('全部');
for(const [fighter,short,full,id] of [
  ['echo','K K','K K+L','echo.combo-super'],
  ['echo','J K S','J K S+L','echo.combo-steam'],
  ['oath','J K D','J K D+L+I','oath.combo-rush'],
  ['oath','K+L K','K+L K+L','oath.super'],
  ['oath','D+L','D+L+I','oath.ex-rush'],
  ['oath','前＋技','前＋技＋防','oath.ex-rush']
]){
  choose('fighter',fighter);
  search(short);assert.ok(!ids().includes(id),short);
  search(full);expect(id);
}
assert.deepEqual([views,cards,boundaries,singleKeys,filters],[16,600,464,128,112]);
for (const q of ['D',' d ','Ｄ','jkd','J K d','Ｄ ＋ Ｌ','j  k   D ＋ L']){
  search(q);assert.ok(!ids().includes('oath.ex-rush') && !ids().includes('oath.combo-rush'),q);
}
search('D');expect('shared.walk');expect('oath.vow-forward');
for (const q of ['j K d+l+i',' Ｊ　ｋ　Ｄ ＋ ｌ ＋ Ｉ ','  j  k    D  +  L＋i ','轻重接强化','轻重 突进','收招换成','从第一拳防起']){
  search(q);expect('oath.combo-rush');
}
search('jk');expect('shared.light-heavy');
search('j k d+l+i');choose('face','left');assert.deepEqual(ids(),[]);
search('J K A＋L＋I');expect('oath.combo-rush');
choose('seat','p2');assert.deepEqual(ids(),[]);
search('１　２ ← ＋ ３ ＋ ５');expect('oath.combo-rush');
choose('device','gamepad');assert.deepEqual(ids(),[]);
search('a x ← + y ＋ b');expect('oath.combo-rush');
choose('seat','p1');expect('oath.combo-rush');
choose('face','right');assert.deepEqual(ids(),[]);
search('A X →');assert.ok(!ids().includes('oath.combo-rush'));
search('A X →＋Y＋B');expect('oath.combo-rush');
choose('fighter','echo');search('a x ↓＋y');expect('echo.combo-steam');
search('从下方喷出');expect('echo.steam');
search('餐盘 贴地');expect('echo.slide');
console.log('PASS strict search boundaries',boundaries,'queries, plus 6 short/full query pairs.');
console.log('PASS',singleKeys,'single-key queries, compact input, full-width characters, plus signs, spaces, case, Chinese fuzzy text and live switching.');
console.log('PASS 600 full input queries, keycap descriptions, category states, IME and modifier guards.');
console.log('PASS simulated DOM, inline JS. Views',views,'displayed move instances',cards,'steps',steps,'keycaps',caps,'category views',filters);
console.log('PASS mapping, stable order, use/cost/response, notes, per-step hints, input shortcuts, glossary, mistakes, empty/reset, search, / and Esc');
