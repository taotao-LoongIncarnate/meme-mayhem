// Local DOM stand-in. No browser or graphics context.
const fs=require('fs'),path=require('path'),vm=require('vm')
const root=path.resolve(__dirname,'..')
const page=fs.readFileSync(0,'utf8').replace(/\r\n/g,'\n')
const code=page.split('<script>')[1].split('</script>')[0]
class E{
 constructor(){this.children=[];this.style={};this.attrs={}}
 append(...args){this.children.push(...args)}
 replaceChildren(){this.children=[]}
 setAttribute(k,v){this.attrs[k]=v}
}
let dom={}
for(const m of page.matchAll(/id="([^"]+)"/g))dom[m[1]]=new E
const document={getElementById:k=>dom[k],createElement:()=>new E}
vm.runInNewContext(code,{document},{timeout:1000})
const verify=p=>{if(!p||!fs.existsSync(path.join(root,p)))throw Error(p)}
if(dom.tabs.children.length!==3)throw Error('tab count')
for(const tab of dom.tabs.children){
 tab.onclick()
 const row=dom.trio.children.map(f=>f.children[1].children[0].src)
 if(new Set(row).size!==3||row[0]!==dom.before.src||row[1]!==dom.after.src||!row[2].includes('echo/'))throw Error('source mismatch')
 row.forEach(verify)
 for(const x of [0,50,100]){
  dom.slider.value=x;dom.slider.oninput()
  if(!dom.after.style.clipPath.endsWith(' '+x+'%)')||dom.line.style.left!==x+'%')throw Error('split')
 }
 dom.toggle.checked=false;dom.toggle.onchange();if(!dom.band.hidden)throw Error('sample marker')
 dom.toggle.checked=true;dom.toggle.onchange()
 if(dom.band.hidden||!dom.plot.innerHTML.includes('<path d="M'))throw Error('depth graph')
 console.log(tab.textContent,row.join(' '))
}
