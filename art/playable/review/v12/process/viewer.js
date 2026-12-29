const $=id=>document.getElementById(id)
const defaults=['snow','oldbolt','bolt']
const options=Object.keys(assets)
const standard={palm:'右掌面',back:'右手背',angle:'右手斜看',web:'指根侧壁',mesh:'同位线框',face:'正脸',profile:'侧脸',eye:'眼睑',lip:'口角',front:'全身',side:'侧面',rear:'背面',chest:'肩胸',knee:'髋膝'}
const left={lead:'左前手 · 甲面',leadAngle:'斜视',leadSide:'侧视',leadBack:'反面',leadClose:'指甲局部'}
const prop={prop:'左手道具',propBack:'道具反面'}
const specials={lead:{lead:'palm',leadAngle:'oblique',leadSide:'ulnar',leadBack:'back',leadClose:'knuckles'}}
const modes=[
 ['14 V4B 与 V5','normal','back',['snow','14','ronaldo']],
 ['04 右后手','normal','palm',['snow','bolt','knuckle']],
 ['04 三版','normal','palm',['oldbolt','bolt','knuckle']],
 ['04 左前手','lead','lead',defaults],
 ['自选三栏','normal','palm',['rain','knuckle','ronaldo']],
 ['回响右手','normal','web',['ellie','oldecho','echo']],
 ['誓约右拳','normal','palm',['snow','oldoath','oath']],
 ['脸与眼眶','normal','eye',['rain','oldecho','echo']],
 ['肩与上衣','normal','chest',['snow','oldoath','oath']],
 ['全身正侧背','normal','front',['rain','oldecho','echo']],
 ['回响持板','prop','prop',['oath','oldecho','echo']],
 ['誓约弹簧拳','prop','prop',['echo','oldoath','oath']]
]
const help={
 palm:'掌根先分出拇指侧和小指侧的厚度。松拳和闭拳各有遮挡，不能按空隙大小打分。',
 back:'沿掌骨到指节，观察高度和长短变化。近侧手套和腕口会遮住手背。',
 angle:'从拇指侧看指腹、末节和指甲是否围绕同一个体积。斜视重叠要换掌背复查。',
 web:'检查掌缘向每根手指过渡的坡度。近侧指头会遮挡指蹼，握拳时这里显示拳峰。',
 mesh:'和指根侧壁同机位。工作室求值边与项目三角边口径不同，线条密集不能代替轮廓。',
 face:'从眉弓、下睑到颧面找体积支撑。发型可能超出画幅，请切全身观察。',
 profile:'比较鼻尖、唇峰、颏部和下颌的相对位置。保留卡通比例，不套用写实脸的绝对深度。',
 eye:'眼球、眼睑和镜框都会形成暗线，需多角度或截线确认凹陷。',
 lip:'看后牙是否回收，笑时脸颊是否跟着抬起。大张口、露齿和中性表情不能按开度比。',
 front:'按模型正向观察。04 为横向跑姿，工作室参考接近横展姿，不能由此判断动作重心。',
 side:'观察头颈、胸廓和随身装备的前后关系。跑姿下两腿可能投影重合。',
 rear:'注意肩胛外缘、背带、外套和随身装备之间是否有各自的轮廓。',
 chest:'辨认肩峰到袖口的受力转折。展示几何，不含颜色或织物贴图。',
 knee:'沿骨盆、膝盖到裤口观察折点。屈膝承重和站姿不能逐点比较。'
}
function button(root,name,click){
 const b=document.createElement('button');b.type='button';b.textContent=name;b.onclick=click;root.appendChild(b);return b
}
let mode='',tag='',ids=[],active=-1
const chosen=(b,on)=>{b.classList.toggle('active',on);b.setAttribute('aria-pressed',String(on))}
function show(){
 const isLeft=mode==='lead',isProp=mode==='prop',set=isLeft?left:isProp?prop:standard
 $('tabs').replaceChildren();$('row').replaceChildren()
 for(const [t,label] of Object.entries(set)){const b=button($('tabs'),label,()=>{tag=t;show()});chosen(b,t===tag)}
 for(const [i,b] of Array.from($('presets').children).entries())chosen(b,i===active)
 const seen=new Map()
 ids.forEach((id,i)=>{
  const info=assets[id],f=document.createElement('figure'),select=document.createElement('select')
  const allowed=isLeft?[id]:isProp?['echo','oldecho','oath','oldoath']:options
  for(const k of allowed)select.add(new Option(isLeft&&i===0?'Snow · 左手握拳':assets[k].name,k))
  select.value=id;select.disabled=isLeft;select.setAttribute('aria-label','第'+(i+1)+'栏模型')
  select.onchange=()=>{const j=ids.indexOf(select.value);if(j!==-1&&j!==i)ids[j]=id;ids[i]=select.value;active=-1;show()}
  const a=document.createElement('a'),im=document.createElement('img'),caption=document.createElement('figcaption')
  a.target='_blank'
  let text=info.pose
  if(isLeft){
   a.href=i===0?'../fist_reference/'+specials.lead[tag]+'.png':info.extra+tag+'.png'
   text=i===0?'原预设 · 视角独立 · 150 mm':(i===1?'旧件':'特写版')+' · 左前手松握 · '+(tag==='leadClose'?132:196)+' mm'
  }else if(isProp){
   a.href=info.extra+tag+'.png'
   text=id.includes('echo')?'左手持板 · 480 mm':'左手弹簧拳 · 736 mm'
  }else{
   a.href=info.paths[tag]
   text=(['palm','back','angle','web','mesh'].includes(tag)?text:(['14','oldbolt','bolt','ronaldo','knuckle'].includes(id)?'静态手办':id.includes('echo')||id.includes('oath')?'静态绑定位':'工作室原姿'))+'　'+info.sha.slice(0,8)
   if(id==='bolt' && info.same.includes(tag))text+=' · 与旧图相同'
   if(info.reuse?.[tag])text+=' · 沿用'+info.reuse[tag]
   if(info.author?.includes(tag))text+=' · 作者同机位'
   const key=info.hash[tag]
   if(seen.has(key)){
    const box=document.createElement('div')
    box.className='unchanged'
    box.dataset.match=String(seen.get(key))
    const p=document.createElement('p');p.textContent='与第 '+(seen.get(key)+1)+' 栏共用同一画面'
    const s=document.createElement('span');s.textContent='这个机位没有可见变化，图像只展示一次。'
    box.append(p,s)
    button(box,'切到右掌看变化',()=>{tag='palm';show()})
    caption.textContent=text;f.append(select,box,caption);$('row').appendChild(f);return
   }
   seen.set(key,i)
  }
  im.src=a.href;im.alt=select.selectedOptions[0].text+' · '+text;a.appendChild(im);caption.textContent=text;f.append(select,a,caption);$('row').appendChild(f)
 })
 $('guide').textContent=isLeft?'左栏是 Snow 原生左拳的相邻观察方向，独立取景和光照。中、右两栏同一镜头，均为人物自身左前手。':isProp?'道具按每个角色独立框选，镜头只在同一角色新旧版间相同。请选择同一人的两个版本复核。':'统一正交方向　/　'+({palm:'2.64 W',back:'2.64 W',angle:'2.64 W · 42°',web:'1.03 W',mesh:'1.03 W',face:'1.70 F',profile:'1.70 F',eye:'0.55 F',lip:'0.63 F',chest:'0.51 H',knee:'0.53 H'}[tag]||'1.30 H')+'　·　选中已在另一栏展示的角色时，两栏互换。'
 $('note').textContent=isLeft?'先看中、右两栏甲面之间的缝，再向下看截面。Snow 是收紧拳，04 留出掌心空间。切换到其他预设可自由换角色。':isProp?'局部只展示静置位置。回响最后的 27 点权重修正需由已求值姿态复核。':help[tag]
 if(isLeft)$('note').textContent+=' 右后手精修未改左手，沿用 774728c7。'
 if(mode==='normal'&&['palm','angle','back','mesh','web'].includes(tag)){
  if(ids.includes('ronaldo'))$('note').textContent+=' 14 号看右食指外侧和中指两边。V5 比 V4B 更舒展，指缝形状也受姿势影响。'
  if(ids.includes('knuckle'))$('note').textContent+=' 04 号只改右手四根长指中段，掌根与拇指未动。'
 }
}
modes.forEach(([label,m,t,keys],i)=>button($('presets'),label,()=>{mode=m;tag=t;ids=keys.slice();active=i;show()}))
$('presets').firstElementChild.click()
for(const link of document.querySelectorAll('[data-compare]')){
 link.onclick=()=>{
  const [view,...keys]=link.dataset.compare.split(' ')
  mode='normal';tag=view;ids=keys;active=-1;show()
 }
}
for(const [k,v] of Object.entries({palm:'掌侧',knuckles:'拳峰',back:'背侧',thumb:'拇指侧',ulnar:'小指侧',oblique:'斜前方'})){
 const btn=button($('snows'),v,()=>{for(const b of $('snows').children)chosen(b,b===btn);$('fview').href='../fist_reference/'+k+'.png';$('fview').firstElementChild.src=$('fview').href;$('fview').firstElementChild.alt='Snow · 左拳'+v})
 chosen(btn,k==='palm')
}
for(const [file,label,note] of [
 ['impact','受击与睁眼','第 65 步睁眼，第 487 步闭眼。先看第三行左两格，旧件下方露出眼白和虹膜，新件这一条已经闭合。'],
 ['closed','闭眼','从正面到斜下方。第三行侧面和第五行仰角是最清楚的反例，原来露白的缝在新版闭合。'],
 ['open','睁眼','与闭眼使用相同的五个角度。看最后两行，旧版上睑与眼白之间的宽肤色条变窄，虹膜依然可见。'],
 ['gaze','闭眼抬眼','上抬并转动眼球后，再检查左右眼睑的覆盖范围。']
]){
 const b=button($('eyetabs'),label,()=>{
   for(const x of $('eyetabs').children)chosen(x,x===b)
   $('eyetip').textContent=note
   const a=$('eyeview');a.href='../../oath_v12/lidfit/'+file+'.png'
   a.firstElementChild.src=a.href;a.firstElementChild.alt='誓约 1.2C 和 1.2D · '+label
 })
}
$('eyetabs').firstElementChild.click()
