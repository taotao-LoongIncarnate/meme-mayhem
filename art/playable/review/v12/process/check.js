// Static DOM route test only. No browser, graphics, network or external scripts.
const fs=require('fs'),path=require('path'),vm=require('vm')
const root=path.resolve(__dirname,'..')
const read=p=>fs.readFileSync(path.join(root,p),'utf8')
const js=read('process/viewer.js').replace(/\r\n/g,'\n')
const layout=read('index.html').replace(/\r\n/g,'\n')
const assets=JSON.parse(layout.split('const assets=')[1].split(';\n')[0])
class El{
 constructor(){this.children=[];this.dataset={};this.classList={toggle(){}}}
 add(o){this.children.push(o)}
 get firstElementChild(){return this.children[0]}
 get selectedOptions(){return this.children.filter(o=>o.value===this.value)}
 append(...children){this.children.push(...children)}
 appendChild(o){this.children.push(o)}
 replaceChildren(){this.children=[]}
 click(){this.onclick()}
 setAttribute(){}
}
class Option{
 constructor(text,value){this.text=text;this.value=value}
}
const dom={}
for(const id of ['row','guide','note','presets','tabs','snows','fview','eyetabs','eyetip','eyeview'])dom[id]=new El()
dom.eyeview.append(new El())
dom.fview.append(new El())
const links=Array.from(layout.matchAll(/data-compare="([^"]+)"/g),m=>({dataset:{compare:m[1]}}))
const document={getElementById:id=>dom[id],createElement:()=>new El(),querySelectorAll:()=>links}
const ctx={document,Option,assets}
const active=layout.slice(layout.indexOf('const assets=')).split(';</script>')[0].split('</script>')[0].split(';\n').slice(1).join(';\n')
if(active!==js)throw Error('viewer source changed')
vm.runInNewContext(active,ctx,{timeout:1000})
const verify=src=>{if(!src||!fs.existsSync(path.join(root,src)))throw Error('missing '+src)}
let routes=0,collapsed=0
function test(){
 const ids=new Set(),srcs=new Set(),used=new Set()
 for(const [i,f] of dom.row.children.entries()){
   const [s,a]=f.children
   ids.add(s.value)
   if(a.className==='unchanged'){
    const j=Number(a.dataset.match),other=dom.row.children[j].children[0].value
    const tag=vm.runInContext('tag',ctx)
    if(j>=i||!used.has(assets[s.value].hash[tag])||assets[other].hash[tag]!==assets[s.value].hash[tag])throw Error('hidden difference')
    collapsed++;continue
   }
   if(srcs.has(a.href))throw Error('duplicate image')
   srcs.add(a.href);verify(a.href)
   const data=assets[s.value],view=Object.keys(data.paths).find(k=>data.paths[k]===a.href)
   if(view){
     if(used.has(data.hash[view]))throw Error('duplicate hash')
     used.add(data.hash[view])
   }
   if(a.firstElementChild.src!==a.href)throw Error('image mismatch')
 }
 if(ids.size!==3||!srcs.size)throw Error('column duplication')
 routes++
}
for(const p of dom.presets.children){
 p.click()
 for(const b of dom.tabs.children.slice()){
  b.click();test()
  for(let i=0;i<3;i++){
   const sel=dom.row.children[i].children[0]
   if(!sel.disabled)for(const item of sel.children){
      const current=dom.row.children[i].children[0];current.value=item.value;current.onchange();test()
   }
  }
 }
}
for(const a of links){a.onclick();test()}
for(const b of dom.snows.children){b.click();verify(dom.fview.firstElementChild.src)}
if(!collapsed)throw Error('no shared image checks')
for(const b of dom.eyetabs.children){b.click();verify(dom.eyeview.firstElementChild.src)}
if(dom.eyetabs.children.length!==4)throw Error('eye comparison missing')
console.log('Validated states',routes,'plus Snow presets',dom.snows.children.length,'shared cells',collapsed)
