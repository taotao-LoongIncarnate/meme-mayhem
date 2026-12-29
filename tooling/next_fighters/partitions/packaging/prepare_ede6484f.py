"""Prepare an isolated Win64 export input using a signed imported tree, never run Godot.
With no arguments read only the two baseline input lists. --stage requires a frozen job.
"""
import argparse, hashlib, json, os, re, sys, datetime
from pathlib import Path
if os.name!='nt' or not __debug__:raise SystemExit('Requires native Windows Python, without -O')
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from preflight import project, prior, engine, tpl, pins
baseline=project.parents[2]/'.codex/worktrees/ead5'/project.name/'next_fighters/.runs/retake03/ready-517fed6b'
SOURCE='517fed6bc0b063c9fbc529c7c18cf3dc2562b7f2208d7c74378e415cbf059734'
LISTING='31f7d518d94e5b9da3e274b15e1e424c8af8441abbfae129b5238290cda2ff0f'
def require(ok,why):
    if not ok:raise ValueError(str(why))

def normal(path,limit):
    s=path.lstat()
    require(path.resolve()==path and path.is_file() and s.st_nlink==1 and
            not s.st_file_attributes&0x400 and 0<s.st_size<=limit,path)
    return s

def digest(raw):return hashlib.sha256(raw).hexdigest()
def compact(value):return json.dumps(value,sort_keys=True,separators=(',',':')).encode()
def load(path,expected):
    normal(path,1024*1024)
    raw=path.read_bytes()
    require(digest(raw)==expected,path)
    return raw

def tables(root,source,listing):
    raw=load(root/'source/manifest.json',source)
    files=json.loads(raw)
    require(isinstance(files,dict) and len(files)==141 and compact(files)==raw,'canonical 141 sources')
    lines=load(root/'imported/imported.sha256',listing).decode('utf8').splitlines()
    imported={}
    for line in lines:
        h,key=line.split('  ',1)
        require(re.fullmatch('[a-f0-9]{64}',h) and key not in imported and Path(key).as_posix()==key
                and not Path(key).is_absolute() and ':' not in key and '..' not in Path(key).parts,key)
        imported[key]=h
    require(len(imported)==len({k.casefold() for k in imported})==193 and files.items()<=imported.items(),
            'expected 141 source and 52 cached or extracted files')
    return files,imported

def check(root,source,listing,allowed):
    old,cache=tables(baseline,SOURCE,LISTING)
    if (root,source,listing)==(baseline,SOURCE,LISTING):files,all_files=old,cache
    else:files,all_files=tables(root,source,listing)
    require(old.keys()==files.keys() and cache.keys()==all_files.keys(),'unapproved layout changes')
    changed={k for k in cache if cache[k]!=all_files[k]}
    if changed:
        require(source=='ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124' and
                listing=='eb24f4fd2e20862e4f3059e606ec2279ac9a5a9fd0933748863c47de043744c7' and
                changed==set(allowed)==set(["stage/market.gd","visual/fighter_motion.gd","visual/fighter_surface.gdshader","visual/sparks.gd"]) and
                files['visual/fighter_motion.gd']=='61156fb15b6650b76781ce4dbb3d1a2b9c0b69e08d840388e89dd213f4dad57c','unapproved delta')
        require({"stage/market.gd":"a34e3ea58bc37c0f1f706805b17053f1375049bece94706e1976c5fb0f63fe3b","visual/fighter_motion.gd":"61156fb15b6650b76781ce4dbb3d1a2b9c0b69e08d840388e89dd213f4dad57c","visual/fighter_surface.gdshader":"3ff736bc820473b9a2e5afbb28b40f1efe5858b71e06b6356199a683bcfa55fc","visual/sparks.gd":"04032ca4ce1b7757a1bf5c97c330e0f4740a496d0cd58a920bbe4e1a598b195a","fighters/oath.glb":"406a4aac4623171d0478d0ac028c31b19e42d16f9731192f8b9e80d784a3a797","fighters/echo.glb":"30107a1dceec06b351b154f33a8961fd4ff4e7f05cef71f4268d426d72042b0d"}.items()<=files.items(),'asset or V4.1 delta')
        load(root/'handoff.sha256','ae0dda0c1f98dbd38b50ce0943c6b2ad9e22f6105c6e4b738728ce281eefdec5')
        seal=json.loads(load(root/'identity.json','e492b2eaa7636f8408fd14fb66f2853ea1e15f23ae552792d01698969b5f3ac9'))
        require(seal['source']==source and seal['motion']==files['visual/fighter_motion.gd'] and
                seal['imported_listing_sha256']==listing and seal['import_origin']==SOURCE and seal['parent_imported_listing_sha256']==LISTING and set(seal['changed_from_native'])==changed,'wrong identity')
    require(sum(k.endswith('.ctex') for k in cache)==13 and sum(k.endswith('.scn') for k in cache)==2
            and sum(k.endswith('.md5') for k in cache)==15 and '.godot/uid_cache.bin' in cache,
            'incomplete import cache')
    return all_files

def copy_pinned(src,dst,expected):
    st=normal(src,256*1024*1024)
    dst.parent.mkdir(parents=True,exist_ok=True)
    h=hashlib.sha256()
    count=0
    with src.open('rb') as fi,dst.open('xb') as out:
        while block:=fi.read(262144):
            h.update(block)
            count+=len(block)
            require(out.write(block)==len(block),'short copy')
    require(h.hexdigest()==expected and count==st.st_size,src)
    os.utime(dst,ns=(st.st_atime_ns,st.st_mtime_ns))

def emit(path,data):
    with path.open('xb') as out:require(out.write(data)==len(data),'short write')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',action='store_true')
    parser.add_argument('--seal',type=Path,help='final local handoff, issued by packaging after approval')
    args=parser.parse_args()
    require(not args.stage or args.seal,'final seal required')
    if args.seal:
        require(args.seal.resolve()==here/'win64-ede6484f.json','designated handoff only')
        normal(args.seal.resolve(),8192)
        spec=json.loads(args.seal.read_bytes())
        root=Path(spec['ready'])
        require(root==baseline.parents[1]/'retake04/ready-ede6484f' and root.resolve()==root,'ready path')
        source=spec['source']
        listing=spec['imported_listing_sha256']
        allowed=spec['changed_gd']
        require(spec['authorize_export'] is True and isinstance(allowed,list),'not authorized')
    else:root,source,listing,allowed=baseline,SOURCE,LISTING,[]
    items=check(root,source,listing,allowed)
    print('INPUT PLAN',source,listing,'141 /',len(items),'2 SCN 13 CTEX 15 MD5','changed',allowed,flush=True)
    if not args.stage:return
    require(source=='ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124','frozen version only')
    run=here/'runs'/('cached-'+source[:12]+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    require(run.resolve()==run,'indirect run path')
    run.mkdir(parents=True,exist_ok=False)
    print('NEW STAGE',run,flush=True)
    for name,h in items.items():copy_pinned(root/'imported/game'/name,run/'work'/name,h)
    for name,h in pins.items():copy_pinned(prior/name,run/'engine'/name,h)
    emit(run/'engine'/tpl/'version.txt',b'4.8.stable\n')
    emit(run/'engine/_sc_',b'')
    (run/'release').mkdir()
    env={key:str(run/key) for key in ('APPDATA','LOCALAPPDATA','USERPROFILE','HOME','TEMP','TMP','TMPDIR',
        'XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME')}
    for v in env.values():Path(v).mkdir()
    argv=[str(run/'engine'/engine),'--headless','--audio-driver','Dummy','--single-threaded-scene','--max-fps','60',
          '--path',str(run/'work'),'--log-file',str(run/'export.engine.log'),
          '--export-release','Win64',str(run/'release/Meme-Mayhem.exe')]
    request=compact(dict(argv=argv,cwd=str(run),environment=env,source=source,cache=listing,files=items,toolchain=pins))
    emit(run/'export.ready.json',request)
    print('PREPARED ONLY',run,'request',digest(request))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,TypeError,KeyError) as exc:raise SystemExit('STOP '+str(exc))
