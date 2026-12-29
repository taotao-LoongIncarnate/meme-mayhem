"""Godot 4.8. Run only on fresh source copies, through the shared queue."""
import argparse, csv, hashlib, json, math, os, shutil, subprocess, sys
from pathlib import Path
from import_guard import additions

HERE = Path(__file__).resolve().parent
OLD = 'f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30'
LOCK = {
    'qa/run.py':'0fb6a166add59cb24d5b600c9a60c8882239cdbb71dbdd291952dc8d5d96c17d',
    'qa/verify.gd':'bddc822ee6e51dabf38aaa0de63b4b07f142ed9f8e4101b3e5b338777a3d04cd',
    'qa/independent.gd':'9be88d4e5886b4feb6dd3d3ebf076cd0eb574bfd56e339cc985634928fec1314',
    'qa/cases.json':'233990636641a3abfa594c5db77e3d0b3956de8e0733e49c0df15fdb48f4b4aa',
    'qa/check.py':'ccb4b65ee4f3d63b4c075d81fc95e2ef73fcdddf3c2c47f86b3af0ff4e351f46',
    'data/controls.json':'475535c31975d44c021de6ff575055bfa50eb8c1eb31f8e0cf5b2e377f3f0e91',
    'data/moves.json':'b74a01f9af15d8e32cc2820875b8e38d1b69705a3cd82c22ee39dd44eacae3da'}
GOLD = {'inputs.tsv':'6126a24de2405aa14b41e24f20dfb1761b5140dcb9082c1147cb49f8f1aa5b80',
        'conditions.tsv':'1ae44214f9a28601c9b1eb89200a5559734e60204eca2d593881d56354ca893d'}

def digest(p):
    with p.open('rb') as f:
        h = hashlib.sha256()
        for part in iter(lambda:f.read(1024*1024), b''):
            h.update(part)
        return h.hexdigest()

def manifest(p):
    return {f.relative_to(p).as_posix():digest(f) for f in p.rglob('*')
            if '.godot' not in f.relative_to(p).parts and f.is_file()}

def fingerprint(m):
    return hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def need(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def replace(code, a, b):
    need(code.count(a)==1,'review changed upstream code: '+a)
    return code.replace(a,b)

def execute(name, cmd, markers=()):
    path=work/(name+'.txt')
    with path.open('wb') as log:
        print('START',name,flush=True)
        rc=subprocess.run(list(map(str,cmd)),cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT).returncode
    out=path.read_text(encoding='utf8',errors='replace')
    print(out[-750:], flush=True)
    need(not rc and all(m in out for m in markers),f'{name} exit {rc}, see {path}')

def checkbook(root):
    for rel,sha in LOCK.items():
        need(digest(root/rel)==sha, 'changed movebook '+rel)

def book_regression(pin):
    folder=work/'book'
    for name in ('data','qa'):
        shutil.copytree(book/name,folder/name)
    checkbook(folder)
    path=folder/'qa/run.py'
    code=path.read_text(encoding='utf8')
    code=replace(code,OLD,pin)
    code=replace(code,'len(files) != 104',f'len(files) != {len(original)}')
    code=replace(code,'subprocess.run(cmd, cwd=work',f'subprocess.run({queue!r} + cmd, cwd=work')
    code=replace(code,'timeout=360','timeout=4200')
    if args.mode=='final':
        # Only allow extracted GLB bytes and Godot metadata on the *imported copy*.
        shutil.copyfile(HERE/'import_guard.py',folder/'qa/import_guard.py')
        code=replace(code,'    fp = hashlib.sha256',"""    seed = root.parent / 'import-seed.json'
    if root.name == 'game' and root.parent.name == 'manual' and seed.is_file():
        from import_guard import additions
        frozen = json.loads(seed.read_text(encoding='utf8'))
        generated = additions(root, frozen, files)
        proof = root.parent / 'generated.json'
        if proof.exists() and json.loads(proof.read_text(encoding='utf8')) != generated:
            raise RuntimeError('post-import drift')
        proof.write_text(json.dumps(generated,indent=2),encoding='utf8')
        files = frozen
    fp = hashlib.sha256""")
        code=replace(code,'    run("import", ["--import"])',
                     """    shutil.copyfile(src.parent / 'manifest.json', work / 'import-seed.json')
    run("import", ["--import"])""")
    path.write_bytes(code.encode())
    execute('manual',py+[path,'--game',game,'--godot',engine,'--out',work/'manual'],
            ['PASS MOVEBOOK '+pin[:8],'Independent checks=85 lessons=11 errors=0'])
    for rel,sha in GOLD.items():
        need(digest(work/'manual'/rel)==sha,'replay differs '+rel)

def external():
    dest=work/'paced'
    execute('pace',py+[baseline.parent/'checks/pace_inputs.py','--qa',repo/'tooling/combat_qa','--out',dest])
    need(digest(dest/'timing.patch')=='d7fabbef541b4b03ecb0f46113d50c980947a75100eb96494c9bd3cb732870fc','unexpected QA timing changes')
    path=dest/'verify.py'
    need(digest(path)=='1f9a5196344a17dafd7d06e1971630f4a0874ad44d0c1a6411f1804d50e88e1a','QA verifier changed')
    code=path.read_text(encoding='utf8')
    code=replace(code,'cmd = [str(exe), *FLAGS',f'cmd = {queue!r} + [str(exe), *FLAGS')
    code=replace(code,"[str(engine), '--headless', '--version']",f"{queue!r} + [str(engine), *FLAGS, '--version']")
    code=replace(code,'timeout=20,','timeout=4200,')
    code=replace(code,'else 180,','else 4200,')
    # The Windows queue can swallow stdout of GUI-subsystem executables.
    # Keep the exact assertions; read the engine's own log unconditionally.
    code=replace(code,'run.stdout)',"(folder / (name + '.log')).read_text(encoding='utf8'))")
    code=replace(code,'from night.candidate import ENGINE, FILES, manifest',
                 'from night.candidate import FILES, manifest\nENGINE = Path('+repr(str(engine))+')')
    path.write_bytes(code.encode())
    execute('external',py+[path,game,'--verbose'],['REGRESSION 385 PASS','EXTRA_DONE|cases=26 failures=0','SOURCE_UNCHANGED'])

def visual():
    lab=work/'stage'
    shutil.copytree(game,lab,ignore=shutil.ignore_patterns('.godot'))
    bin_dir=work/'engine'
    bin_dir.mkdir()
    shutil.copyfile(engine,bin_dir/engine.name)
    (bin_dir/'_sc_').touch()
    flags=queue+[bin_dir/engine.name,'--headless','--audio-driver','Dummy','--max-fps','60',
                 '--single-threaded-scene','--path',lab]
    execute('import',flags+['--log-file',work/'import.log','--import'])
    missing=manifest(lab)
    for name,sha in original.items():
        need(missing.get(name)==sha,'import modified '+name)
    if args.mode in ('preview','final'):
        created=additions(lab,original,missing)
        (work/'generated.json').write_text(json.dumps(created,indent=2),encoding='utf8')
    else:
        need(missing==original, 'unexpected import sidecars, freeze complete project')
    probe(flags,work,book,args.mode)
    if args.mode!='baseline':
        execute('upper',flags+['--log-file',work/'upper.log','--script',HERE/'upper.gd','--',work/'upper.tsv'])
        check_upper(work)
    need(manifest(lab)==missing,'post-import drift')

def check_upper(work):
    log=(work/'upper.log').read_text(encoding='utf8')
    need('UPPER COMPLETE 8' in log and not any(v in log for v in ('ERROR:', 'WARNING:', 'SCRIPT ERROR')),'upper.log')
    with (work/'upper.tsv').open(encoding='utf8') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    table={(int(r['face']),int(r['steps']),r['scope']):r for r in rows}
    need(len(rows)==len(table)==16,'upper coverage')
    for steps in (26,27,28,35):
        for scope in ('all','hand_trunk'):
            a,b=(table[face,steps,scope] for face in (1,-1))
            for col in ('world_x_gap_m','screen_x_gap_px','min_same_band_gap_px'):
                need(all(math.isfinite(float(r[col])) for r in (a,b)),'nonfinite '+col)
            need(abs(float(a['world_x_gap_m'])-float(b['world_x_gap_m']))<=.0001,'upper skin mirror')

def probe(flags,work,book,mode):
    template=(book/'qa/verify.gd').read_text(encoding='utf8').split('\nfunc _init():')[0]
    template=replace(template,'func setup_tick(x=0,y=0):','func setup_tick(x=0,y=0):\n\ttape.append([x,y])')
    template=replace(template,'\tprepare(role,c.setup)','\tprepare(role,c.setup)\n\tstart_at=tape.size()')
    script=work/'probe.gd'
    script.write_bytes((template+'\n'+(HERE/'probe.gd.inc').read_text(encoding='utf8')).encode())
    execute('probe',flags+['--log-file',work/'probe.log','--script',script,'--',book/'data',work,book/'qa',mode])
    need('TRACE COMPLETE' in (work/'probe.log').read_text(encoding='utf8'),'incomplete trace')
    for stem in ['probe.log','import.log']:
        lines=(work/stem).read_text(encoding='utf8')
        need(not any(x in lines for x in ('ERROR:', 'WARNING:', 'SCRIPT ERROR')),stem)
    execute('analysis',py+[HERE/'analyze.py',work,mode],['ANALYSIS COMPLETE'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('repo','godot','out'):
        parser.add_argument('--'+arg,required=True,type=Path)
    parser.add_argument('--mode',choices=['baseline','preview','final'],required=True)
    parser.add_argument('--suite',choices=['all','regression','visual','external'],default='all')
    parser.add_argument('--game',type=Path)
    parser.add_argument('--sha')
    args=parser.parse_args()
    repo=args.repo.resolve(strict=True)
    tools=repo/'.runs/next_fighters/tools'
    baseline=repo/'candidates/f0d3fa29/game'
    book=repo/'tooling/movebook'
    engine=args.godot.resolve(strict=True)
    if engine.name.endswith('_console.exe'):
        engine=engine.with_name(engine.stem[:-8]+'.exe')
    py=[sys.executable,'-B','-X','utf8']
    queue=py+[str((tools/'run_serial.py').resolve(strict=True)),'--']
    checkbook(book)
    old=manifest(baseline)
    need(fingerprint(old)==OLD,'baseline drift')
    if args.mode=='baseline':
        need(not args.game and not args.sha,'baseline takes no game override')
        src=baseline
    else:
        need(args.game is not None,'--game required')
        src=args.game.resolve(strict=True)
    original=manifest(src)
    pin=fingerprint(original)
    print('SNAPSHOT',args.mode,len(original),pin,flush=True)
    if args.mode in ('preview','final'):
        need(pin==args.sha and pin!=OLD,'new SHA-256 pin required')
        for role in ('oath','echo'):
            name='fighters/'+role+'.glb'
            need(name in original and original[name]!=digest(tools.parent/'rig/checks'/Path(name).name),'missing or fixture '+name)
    if args.mode=='preview':
        need(args.suite=='visual','preview only supports --suite visual')
    config=(src/'project.godot').read_text(encoding='utf8').splitlines()
    for rule in ('run/max_fps=60','window/vsync/vsync_mode=1','common/physics_ticks_per_second=60'):
        need(rule in config,'missing project safeguard '+rule)
    for file in ('combat/duel.gd','combat/brain.gd','input/local_controls.gd'):
        need(original.get(file)==old[file], 'gameplay drift '+file)
    work=args.out.resolve()
    need(not any(work.is_relative_to(p) for p in [src,repo,book]),'use private output')
    work.mkdir(parents=True,exist_ok=False)
    game=work/'game'
    shutil.copytree(src,game,ignore=shutil.ignore_patterns('.godot'))
    need(manifest(game)==original,'source changed while copying')
    (work/'manifest.json').write_text(json.dumps(original,sort_keys=True,indent=2),encoding='utf8')
    env=dict(os.environ,TEMP=str(work),TMP=str(work),TMPDIR=str(work),OMP_NUM_THREADS='1',PYTHONUTF8='1')
    try:
        if args.suite in ('all','regression'):
            book_regression(pin)
        if args.suite!='visual':
            external()
        if args.suite in ('all','visual'):
            visual()
    finally:
        need(manifest(src)==manifest(game)==original,'source drift after run')
        checkbook(book)
    print('DONE', args.mode,args.suite,pin)
