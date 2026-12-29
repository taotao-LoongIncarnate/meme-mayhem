"""Read-only checks of the full or nine-stage retake03 V3 import. Never launches an engine."""
import hashlib,json,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
QA=HERE.parent
sys.path.insert(0,str(QA))
from run import digest,fingerprint,need
from import_guard import additions
PIN="517fed6bc0b063c9fbc529c7c18cf3dc2562b7f2208d7c74378e415cbf059734"
APPROVED="e900c40b103ccf7714c5c88b40b949f7839776f9c21bb729dcc5409538d96a37"
ENGINE="8c7728414c31641c0ce9411dc0e00f2f06915890d7fbf94e63b6592379ee491c"
BASE="0809e9503d251c1bb2c097104a8904ca16e85f25faf0223cd19c9aa64fed7277"
SCRIPT="b63266fa5c874e4e3added46f5e4485fabcd1ce1529350b8553f2772be637bf8"
FULL_SCRIPT="083b5857bc0d702b82e5b396cf927bc38122d79965ab31b678f628e092c74910"
READY="8af15914c435eee0fa3c4e5051aabea33858c661c05475f4d301e27afc503fdc"
LISTING="31f7d518d94e5b9da3e274b15e1e424c8af8441abbfae129b5238290cda2ff0f"
FINAL="2b866e6d70978f9de056d43542d11a6387bd41737a9a58924aa28e77096f9ab9"
FINAL_LIST="8d5265b434bcf3a605dafdfada3014f55881087d9885f9acac873ee774d4fb10"
FINAL_MOTION="5414d48c195f79f7c9a03d9d85c72d817430bb0a97d35a7216adabb33df13c01"
FINAL_ID="8d051111c84e02378fff91bc2df8524c8faec0866d0e86a5b1e4014c493de523"
OLD3="3e9384446756a6a6e65ddd243619e883f957123f6ffc4413e9aa16d57637289b"
OLD3_LIST="1dab5b09b4c669b32c6c52d05172703da008ce83a39c22c519ef5105c50ab08d"
OLD3_MOTION="3c773bfe27d4967f343e644211b079331ab0db7a733850e8c47fc16cab10977e"
MOTION="visual/fighter_motion.gd"
STABLE={
"fighters/oath.glb":"406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797",
"fighters/echo.glb":"30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d",
"visual/fighter_motion.gd":"e5504d6692904756589d7f1236eba8c139b08fded95af0c3454e97327f0ea6b7",
"visual/fighter_surface.gdshader":"ae2b23afda403f7d218b881077a43e05d71b2011fab2c7d5b5fb9753709ac454"}
ASSETS=('ui/portraits.png','stage/lettering.png','stage/wayfinding.png','stage/kitchens.png','stage/river.png','stage/pavement.jpg','fighters/echo.glb','fighters/oath.glb')
EXTRAS={'echo':['Twill'],'oath':['00_Warm','06_Stubble','05_Chestnut','01_Twill','03_Brushed','02_Hide']}
def scan(root):
    need(root.is_dir() and root.resolve()==root and not root.is_symlink() and not getattr(root,'is_junction',lambda:False)(),"missing or linked "+str(root))
    files={}
    for p in root.rglob("*"):
        need(not p.is_symlink() and not getattr(p,'is_junction',lambda:False)() and p.resolve()==p,"linked file "+str(p))
        if p.is_file():
            need(p.stat().st_nlink==1,"hard link "+str(p))
            files[p.relative_to(root).as_posix()]=digest(p)
    return files

def exact_cache(root,src,files):
    current=scan(root)
    need(current==files,"sealed tree mismatch (including .godot)")
    return inspect_cache(root,src,current)

def inspect_cache(root,src,files):
    current={k:v for k,v in files.items() if not k.startswith('.godot/')}
    extras=additions(root,src,current)
    png={f"fighters/{role}_{name}.png" for role,ns in EXTRAS.items() for name in ns}
    need(set(extras)==png|{n+'.import' for n in png},"expected 7 embedded PNGs and 7 import sidecars")
    objects=set()
    for key in sorted(set(ASSETS)|png):
        config=(root/(key+'.import')).read_text(encoding='utf8')
        need('source_file="res://'+key+'"' in config and 'valid=false' not in config,key)
        targets=re.findall(r'^path(?:\.[\w]+)?="res://([^"]+)"',config,re.M)
        need(len(targets)==1,"cache entry "+key)
        name=targets[0]
        need(name.startswith(".godot/imported/") and name in files and name.endswith(".scn" if key.endswith(".glb") else ".ctex"),key)
        dest=root/name
        side=dest.with_suffix(".md5")
        md5=side.read_text(encoding="ascii")
        for tag,path in [('source',root/key),('dest',dest)]:
            need(path.stat().st_size>0 and tag+'_md5="'+hashlib.md5(path.read_bytes()).hexdigest()+'"' in md5,"Godot remap "+key)
        objects.update([name,side.relative_to(root).as_posix()])
    need(len(objects)==30 and {k for k in files if k.startswith('.godot/imported/')}==objects,"15 cache pairs")
    need((root/'.godot/uid_cache.bin').stat().st_size>0,"uid cache missing")
    return extras

def source_pin(source):
    need(len(source)==141 and fingerprint(source)==PIN and STABLE.items()<=source.items(),"wrong pure source or V2")

def check_settings(root):
    cfg=(root/'project.godot').read_text(encoding="utf8").splitlines()
    for setting in ("run/max_fps=60","window/vsync/vsync_mode=1","common/physics_ticks_per_second=60"):need(setting in cfg,setting)

def revision(base,folder,new_pin,new_motion):
    if not folder:
        need(not new_pin and not new_motion,'revision directory missing')
        return base
    need(new_pin and new_motion and new_pin!=PIN,'new project and motion pins required')
    files=scan(folder)
    need(fingerprint(files)==new_pin and files.get(MOTION)==new_motion,'revision handoff hash')
    need(files=={**base,MOTION:new_motion} and new_motion!=base[MOTION],'not a motion-only revision')
    text=(folder/MOTION).read_text(encoding='utf8')
    need(text.startswith('extends RefCounted') and not re.search(r'(?m)^\s*(?:class_name|@tool)\b',text),'class cache requires fresh import')
    return files

def evidence(job):
    keys=['import.ready.json','import.started','import.exit','import.complete','import.engine.log','import.queue.log']
    stamps={}
    for k in keys:
        path=job/k
        need(path.is_file() and path.resolve()==path and path.stat().st_nlink==1,'missing or linked '+k)
        stamps[k]=digest(path)
    need(stamps['import.ready.json']==READY,'wrong launch contract')
    need((job/'import.started').stat().st_size==0 and (job/'import.exit').read_bytes()==b'0' and
         (job/'import.complete').read_bytes()==PIN.encode('ascii'),'not complete')
    ready=json.loads((job/'import.ready.json').read_bytes())
    need((ready['pin'],ready['count'],ready['approval'])==(PIN,141,APPROVED),'approval or job drift')
    log=(job/'import.engine.log').read_text(encoding='utf8',errors='replace')
    queue=(job/'import.queue.log').read_text(encoding='utf8',errors='replace')
    need(queue.strip() and 'Godot Engine v4.8.stable' in log and not re.search(r'ERROR:|WARNING:|FAIL |SCRIPT ERROR|CrashHandlerException',log+queue),'inspect import logs')
    return stamps

def listing(table):
    return ''.join(f'{table[k]}  {k}\n' for k in sorted(table)).encode()

def verify_ready(folder):
    stamps={'import-evidence/'+k:v for k,v in evidence(folder/'import-evidence').items()}
    for k in ['identity.json','source/manifest.json','source/game.sha256','imported/manifest.json','imported/game.sha256','imported/imported.sha256']:
        stamps[k]=digest(folder/k)
    need(stamps['source/manifest.json']==stamps['imported/manifest.json']==PIN,'source manifests')
    need(stamps['imported/imported.sha256']==LISTING,'sealed imported listing')
    identity=json.loads((folder/'identity.json').read_bytes())
    expected=dict(source=PIN,files=141,imported_files=193,imported_listing_sha256=LISTING,
                  motion=STABLE[MOTION],oath=STABLE['fighters/oath.glb'],echo=STABLE['fighters/echo.glb'],
                  shader=STABLE['visual/fighter_surface.gdshader'])
    need(identity==expected,'identity mismatch')
    src=scan(folder/'source/game')
    source_pin(src)
    need(listing(src)==(folder/'source/game.sha256').read_bytes()==(folder/'imported/game.sha256').read_bytes(),'source list')
    stage=folder/'imported/game'
    files=scan(stage)
    need(len(files)==193 and listing(files)==(folder/'imported/imported.sha256').read_bytes(),'imported bytes differ')
    check_settings(stage)
    inspect_cache(stage,src,files)
    print('READY source=141 imported=193 embedded=7 pairs=15 listing='+LISTING)
    return src,files,stamps

PREV=FINAL
PREV_LIST=FINAL_LIST
PREV_MOTION=FINAL_MOTION
FINAL='ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124'
FINAL_LIST='eb24f4fd2e20862e4f3059e606ec2279ac9a5a9fd0933748863c47de043744c7'
FINAL_ID='e492b2eaa7636f8408fd14fb66f2853ea1e15f23ae552792d01698969b5f3ac9'
FINAL_MOTION='61156fb15b6650b76781ce4dbb3d1a2b9c0b69e08d840388e89dd213f4dad57c'
HAND='ae0dda0c1f98dbd38b50ce0943c6b2ad9e22f6105c6e4b738728ce281eefdec5'
CHANGED={MOTION:FINAL_MOTION,'stage/market.gd':'a34e3ea58bc37c0f1f706805b17053f1375049bece94706e1976c5fb0f63fe3b','visual/fighter_surface.gdshader':'3ff736bc820473b9a2e5afbb28b40f1efe5858b71e06b6356199a683bcfa55fc','visual/sparks.gd':'04032ca4ce1b7757a1bf5c97c330e0f4740a496d0cd58a920bbe4e1a598b195a'}
PRIOR=QA/'evidence/retake03-2b866e6d'
def prior(name):
    need(digest(PRIOR/'evidence.sha256')=='15e982af477c0acc5c7c0b2f8695f730c0ee8de77de13f20e4f201fe61937246','2b seal')
    proof={s[66:]:s[:64] for s in (PRIOR/'evidence.sha256').read_text('utf8').splitlines()}
    need(digest(PRIOR/name)==proof[name],name)
    return PRIOR/name
def verify_delta(folder,parent=None):
    need(digest(folder/'handoff.sha256')==HAND,'receipt')
    stamps={s[66:]:s[:64] for s in (folder/'handoff.sha256').read_text('utf8').splitlines()}
    need(len(stamps)==40 and all(digest(folder/n)==h for n,h in stamps.items()),'40 receipts')
    stamps['handoff.sha256']=HAND
    evidence(folder/'import-evidence')
    need(stamps['source/manifest.json']==stamps['imported/manifest.json']==FINAL and stamps['identity.json']==FINAL_ID and stamps['imported/imported.sha256']==FINAL_LIST,'pins')
    identity=json.loads((folder/'identity.json').read_bytes())
    need(identity['import_origin']==PIN and not identity['editor_reimport'] and identity['changed_paths']==[MOTION],'lineage')
    src=scan(folder/'source/game')
    files=scan(folder/'imported/game')
    need(len(src)==141 and fingerprint(src)==FINAL and CHANGED.items()<=src.items(),'source')
    need(len(files)==193 and listing(files)==(folder/'imported/imported.sha256').read_bytes() and src.items()<=files.items(),'cache')
    for k in ['source','imported']:need(listing(src)==(folder/k/'game.sha256').read_bytes(),'source list')
    gen={k:v for k,v in files.items() if k not in src}
    need(len(gen)==52 and listing(gen)==(folder/'unchanged-generated.sha256').read_bytes(),'derived')
    for pin,compare,keys in [(PIN,LISTING,CHANGED),(PREV,PREV_LIST,CHANGED),(identity['comparison_source'],identity['comparison_imported_listing_sha256'],[MOTION])]:
        base=folder/('parent-'+pin[:8])
        old=json.loads((base/'manifest.json').read_bytes())
        need(fingerprint(old)==pin and digest(base/'imported.sha256')==compare and listing({**old,**gen})==(base/'imported.sha256').read_bytes(),'base')
        need(set(old)==set(src) and {k for k in old if old[k]!=src[k]}==set(keys),'change set')
        if pin==PIN:source_pin(old)
    need(digest(prior('manifest.json'))==PREV,'2b baseline')
    for name in ['boundary.gd','probes.py','ranges.gd','review_ranges.py']:
        need(digest(HERE/name)==digest(prior('tools/'+name)),'prior test '+name)
    check_settings(folder/'imported/game')
    inspect_cache(folder/'imported/game',src,files)
    print('RETAKE04 source=141 imported=193 derived=52 pairs=15 receipts=40 pins OK')
    return src,files,stamps,None

def verify_full(full,job,src=None):
    need(digest(full/'full_import.py')==FULL_SCRIPT,'full import producer changed')
    stamps=evidence(job)
    for k in ['manifest.json','game.sha256']:stamps[k]=digest(job/k)
    need(stamps['manifest.json']==PIN,'wrong source contract')
    source=json.loads((job/'manifest.json').read_bytes())
    source_pin(source)
    need((job/'game.sha256').read_bytes()==''.join(f'{source[k]}  {k}\n' for k in sorted(source)).encode(),'source list')
    if src:need(scan(src)==source,'additional pure source differs')
    root=job/'game'
    check_settings(root)
    files=scan(root)
    need(not any(k.startswith('.godot/') and Path(k).suffix.lower() in ('.gd','.gdc','.gdextension','.dll','.exe','.pck') for k in files),'executable in cache')
    inspect_cache(root,source,files)
    return source,files,stamps

def verify(split,job,src,done_sha=None):
    for key,expected in [("approved.json",APPROVED),("base_layout.json",BASE),("split_import.py",SCRIPT)]:
        need(digest(split/key)==expected,"split contract changed "+key)
    approval=json.loads((split/'approved.json').read_bytes())
    need(approval["motion"]==STABLE["visual/fighter_motion.gd"] and approval["trials"]["v3"]==PIN,"unapproved")
    source=scan(src)
    source_pin(source)
    layout=json.loads((split/"base_layout.json").read_bytes())
    layout["visual/fighter_motion.gd"]=STABLE["visual/fighter_motion.gd"]
    need(source==layout,"approved layout differs")
    check_settings(src)
    last={}
    stamps={}
    subset={"project.godot","fonts/game_theme.tres","fonts/QuayArenaSC-Medium.tres"}
    for i in range(1,10):
        if i==9:subset=set(source)
        else:subset.update([ASSETS[i-1],ASSETS[i-1]+".import"])
        path=job/f"{i:02}.done.json"
        raw=path.read_bytes()
        stamps[path.name]=hashlib.sha256(raw).hexdigest()
        rec=json.loads(raw)
        need(rec['step']==i and rec['pin']==PIN,"wrong receipt "+path.name)
        files=rec['files']
        generated=set()
        for role,names in EXTRAS.items():
            if "fighters/"+role+".glb" in subset:
                generated.update(f"fighters/{role}_{n}.png{suffix}" for n in names for suffix in ("",".import"))
        need({k for k in files if not k.startswith(".godot/")}==subset|generated,"partial source set "+path.name)
        need(all(files.get(k)==source[k] for k in subset),"partial source drift "+path.name)
        pairs=min(i,8)+len(generated)//2
        need(sum(k.startswith('.godot/imported/') for k in files)==pairs*2 and '.godot/uid_cache.bin' in files,'partial cache '+path.name)
        for k,h in last.items():
            if not k.startswith(".godot/") or k.startswith(".godot/imported/"):
                need(files.get(k)==h,"cache chain "+k)
        for suffix in ('engine','queue'):
            log=(job/f"{i:02}.{suffix}.log").read_text(encoding="utf8",errors="replace")
            need(not re.search(r'ERROR:|WARNING:|FAIL |SCRIPT ERROR',log),f"inspect step {i} {suffix}")
            if suffix=="engine":
                need("Godot Engine v4.8.stable" in log,"engine version")
                if i==9:need(not re.search(r'reimport\s+\|\s+(?:[\w .-]+\.(?:glb|png|jpg))\s*$',log,re.M),"unplanned reimport")
        last=files
    if done_sha:need(stamps["09.done.json"]==done_sha.lower(),"wrong receipt digest")
    exact_cache(job/"game",source,files)
    return source,files,stamps
