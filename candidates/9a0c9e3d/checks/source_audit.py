"""Read-only checks for the release-safe source, not a binary inspection."""
import configparser
import fnmatch
import hashlib
import json
import re
from pathlib import Path
import sys

root = (Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'game').resolve()
def require(ok,msg):
    if not ok:
        raise SystemExit("FAIL "+str(msg))

files={p.relative_to(root).as_posix():p for p in root.rglob('*')
       if p.is_file() and '.godot' not in p.relative_to(root).parts}
def read(path):
    return files[path].read_text(encoding='utf-8-sig')
def fingerprint():
    m={n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in files.items()}
    return hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def audit():
    c=configparser.ConfigParser(interpolation=None)
    c.read_string(read('export_presets.cfg'))
    preset=c['preset.0']
    require(preset['name']=='"Win64"' and preset['export_filter']=='"all_resources"' and preset['include_filter']=='""','preset')
    masks=preset['exclude_filter'].strip('"').split(',')
    excluded={n for n in files if any(fnmatch.fnmatchcase(n,m) for m in masks)}
    tests={n for n in files if n.startswith('tests/') or n=='training/verify.gd'}
    require(tests==excluded and len(tests)==41,'test exclusion')
    require('override.cfg' not in files and 'project.binary' not in files,'unexpected override')
    require(not any('bench' in n.lower() for n in files),'retired path')
    settings=read('project.godot')
    for key in ('run/max_fps=60','window/vsync/vsync_mode=1','common/physics_ticks_per_second=60'):
        require([s for s in settings.splitlines() if s.startswith(key.split('=')[0])]==[key],key)
    args=set()
    for name in sorted(files):
        if files[name].suffix in ('.jpg','.png'): continue
        text=read(name)
        require(not re.search(r'benchmark|cdyej5ccetjv3|\bbench\b',text,re.I),name)
        if name in tests or files[name].suffix in ('.md','.godot'): continue
        require(not re.search(r'max_fps|vsync|physics_ticks_per_second|set_setting\s*\(|set_project_setting|--max-fps|disable-vsync',text,re.I),name)
        if 'get_cmdline' in text:
            args.add(name)
            for line in text.splitlines():
                if 'get_cmdline' in line or 'arg.' in line or 'if arg ' in line:
                    print('ARG',name,line.strip())
    require(args=={'main.gd','settings/panel.gd'},'argument readers')
    main=read('main.gd')
    require(re.findall(r'"(--[^"]+)"',main)==['--auto','--high','--shots=','--shots='],'main argument literals')
    require(re.findall(r'"(--[^"]+)"',read('settings/panel.gd'))==['--high'],'settings argument literals')
    todo=['project.godot']
    reached=set()
    while todo:
        name=todo.pop()
        if name in reached: continue
        require(name in files and name not in excluded,name)
        reached.add(name)
        if files[name].suffix not in ('.gd','.gdshader','.tscn','.tres','.godot'): continue
        src=read(name)
        for dep in re.findall(r'"res://([^"]+)"',src):
            if dep=='fighters/':
                require('ResourceLoader.exists(path)' in src,dep)
            else: todo.append(dep)
    require({'main.gd','settings/panel.gd','training/coach.gd','visual/sound.gd','combat/duel.gd','ui/hud.tscn','stage/arena.tscn'}<=reached,'incomplete runtime references')
    print('STATIC game files',len(files),'reachable',len(reached),'tests excluded',len(excluded),'excluded scripts',sum(n.endswith('.gd') for n in tests))
    print('RUNTIME scripts',sorted(n for n in files if n.endswith('.gd') and n not in excluded))
    print('GUARDS fps=60 physics=60 vsync=1, no project runtime switch')
    require(len(reached)==30 and len(files)==104,'unexpected RC inventory')
    options=c['preset.0.options']
    require(options['binary_format/architecture']=='"x86_64"' and options['binary_format/embed_pck']=='true','export preset')
    require(not any(p.suffix.lower() in ('.gdextension','.dll','.exe','.cs','.so','.dylib') for p in files.values()),'native component')
    scripts={n for n in files if n.endswith('.gd') and n not in excluded}
    require(len(scripts)==16 and len([n for n in excluded if n.endswith('.gd')])==19,'scripts')
    for n in sorted(scripts):
        s=read(n)
        require(not re.search(r'\b(HTTPClient|HTTPRequest|TCPServer|StreamPeerTCP|PacketPeerUDP|ENetMultiplayerPeer|WebSocketPeer|JavaScriptBridge|AudioEffectRecord|AudioStreamMicrophone|ResourceSaver)\b',s),n)
        require(set(re.findall(r'\bOS\.(\w+)',s))<={'get_cmdline_user_args'},n)
        require(set(re.findall(r'\bDisplayServer\.(\w+)',s))<={'window_get_size','get_name'},n)
        if 'FileAccess.' in s or 'DirAccess.' in s: require(n=='settings/preferences.gd',n)
        if '.save_png(' in s: require(n=='main.gd',n)
    prefs=read('settings/preferences.gd')
    require('const PATH := "user://night_market_options.json"' in prefs,'settings path')
    require('get_image().save_png(captures.path_join(label+".png"))' in main,'screenshot path')
    print('ACCESS direct API scan only: settings file and preview PNG. No project native extension, process launch, network or recording API found.')
    for n in sorted(files):
        status='exclude' if n in excluded else 'reachable' if n in reached else 'other'
        print('FILE',status,n)
    print('SNAPSHOT',fingerprint())
    print('PASS source only, no export')
if __name__=='__main__':
    audit()
