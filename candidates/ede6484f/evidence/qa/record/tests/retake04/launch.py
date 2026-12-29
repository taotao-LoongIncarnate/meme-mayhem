"""No editor/import path. The default mode validates only an already sealed job."""
import argparse,contextlib,importlib.util,json,os,shutil,sys
from pathlib import Path
import cache,probes,run
from cache import HERE,QA,ENGINE,PIN,scan,verify,need,digest,fingerprint,exact_cache
from probes import E
PY=[sys.executable,"-B","-X","utf8"]

def tool(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    mode=cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--ready',type=Path,help='private copy of ready-ede6484f or parent')
    cli.add_argument('--parent-ready',type=Path,help='private copy of parent ready-517fed6b, for delta')
    mode.add_argument('--full',type=Path,help='raw full import directory only')
    mode.add_argument('--split',type=Path,help='legacy nine-stage directory only')
    cli.add_argument('--job',type=Path,help='sealed copy containing game and all receipts/logs')
    cli.add_argument('--source',type=Path,help='pure e550 V3 game, optional for full')
    cli.add_argument('--tree-sha',help='optional complete game map fingerprint, including .godot')
    cli.add_argument('--revision',type=Path,help='optional pure 141-file game, only fighter_motion.gd may differ')
    cli.add_argument('--revision-pin')
    cli.add_argument('--motion-sha')
    cli.add_argument('--done-sha',help='issued SHA256 of 09.done.json, if supplied')
    cli.add_argument('--repo',type=Path)
    cli.add_argument('--godot',type=Path)
    cli.add_argument('--out',type=Path)
    cli.add_argument('--suite',choices=['check','focus','external','boundary','ranges','pause','additional','all'],default='check')
    args=cli.parse_args()
    need(not sys.flags.optimize and not os.environ.get('PYTHONOPTIMIZE'),'optimization forbidden')
    need(args.ready and not any([args.full,args.split,args.revision,args.parent_ready,args.source,args.job,args.done_sha,args.motion_sha,args.revision_pin]),'only ede6484f')
    split=args.ready.resolve(strict=True)
    need(split.is_relative_to(QA.parent/'.runs/nextqa'),'private ready')
    parent=split
    job=split/'imported'
    src=split/'source/game'
    receipts=split
    original,sealed,stamps,previous=cache.verify_delta(split)
    import_log='import-evidence/import.engine.log'
    tree_sha=fingerprint(sealed)
    if args.tree_sha:need(tree_sha==args.tree_sha.lower(),'full tree pin mismatch')
    rev=args.revision.resolve(strict=True) if args.revision else None
    source=cache.revision(original,rev,args.revision_pin,args.motion_sha)
    files={**sealed,cache.MOTION:source[cache.MOTION]}
    pin=fingerprint(source)
    print("IMPORT",PIN,"files",len(original),"full",len(sealed),"tree",tree_sha,"QA",pin,flush=True)
    if args.suite=='check':return
    need(args.repo and args.out and args.godot,'need repo, out and godot')
    repo=args.repo.resolve(strict=True)
    out=args.out.resolve()
    engine=args.godot.resolve(strict=True)
    if engine.name.endswith('_console.exe'):engine=engine.with_name(engine.stem[:-8]+'.exe')
    need(digest(engine)==ENGINE,'requires approved 4.8 executable')
    need(out.is_relative_to(QA.parent) and not any(x and out.is_relative_to(x) for x in (job,src,repo,split,rev,parent,QA/'evidence',HERE,QA/'hero_frames')),'private fresh output only')
    queue=PY+[str((repo/'.runs/next_fighters/tools/run_serial.py').resolve(strict=True)),'--']
    book=repo/'tooling/movebook'
    base=repo/'candidates/f0d3fa29/game'
    old=run.manifest(base)
    need(fingerprint(old)==run.OLD,'legacy source drift')
    for key in ('combat/duel.gd','combat/brain.gd','input/local_controls.gd'):need(old[key]==source[key],key)
    run.checkbook(book)
    out.mkdir(parents=True,exist_ok=False)
    (out/'receipts.json').write_text(json.dumps(dict(import_source=PIN,source=pin,sealed=tree_sha,complete=fingerprint(files),hashes=stamps),indent=2),encoding='utf8')
    for name,mapping in [('sealed',sealed),('manifest',source)]:
        (out/(name+'.json')).write_bytes(json.dumps(mapping,sort_keys=True,separators=(',',':')).encode())
    stage=out/'stage'
    shutil.copytree(job/'game',stage)
    extra=exact_cache(stage,original,sealed)
    (out/'generated.json').write_text(json.dumps(extra,indent=2),encoding='utf8')
    shutil.copyfile(receipts/import_log,out/'import.log')
    (out/'engine').mkdir()
    exe=out/'engine'/engine.name
    shutil.copyfile(engine,exe)
    (exe.parent/'_sc_').touch()
    env=dict(os.environ,OMP_NUM_THREADS='1',PYTHONUTF8='1')
    for name in ('APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR','XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME'):
        loc=out/'user'/name
        loc.mkdir(parents=True)
        env[name]=str(loc)
    flags=queue+[exe,'--headless','--audio-driver','Dummy','--max-fps','60','--single-threaded-scene']
    run.env=env
    run.work=out
    run.py=PY
    probes.generate(out,stage)
    failures=[]
    def attempt(name,fn):
        try:
            fn()
            print("PASS",name,flush=True)
        except Exception as exc:
            failures.append([name,str(exc)])
            print('FAIL',name,str(exc),flush=True)
        (out/'failures.json').write_text(json.dumps(failures,ensure_ascii=False),encoding='utf8')
    def call(name,params,markers=()):
        path=out/(name+'.log')
        cmd=flags+['--log-file',path,*params]
        need(not any(str(a) in ['--import','--editor','--disable-vsync','--export-release'] for a in cmd),'wrong engine entry')
        run.execute(name,cmd)
        text=path.read_text(encoding='utf8')
        full=text+(out/(name+'.txt')).read_text(encoding='utf8',errors='replace')
        need(text and all(m in text for m in markers) and not any(x in full for x in ('ERROR:','WARNING:','FAIL ','FAIL|','SCRIPT ERROR')),name+' log')
        return text
    def play(name,script,markers=(),params=(),limit=1200):
        return call(name,['--path',stage,'--quit-after',str(limit),'--script',script,'--',*params],markers)
    def local(name,marker,gate=None):
        def fn():
            script=(out if name in ('clip','counter','hero') else E)/(name+'.gd')
            params=['guard,echo'] if name=='hero' else [out/(name+'.tsv')]
            text=play(name,script,[marker],params)
            if name=='face':need(text.count('FACE157 ')==8,'face checks')
            if gate:gate(out)
        attempt(name,fn)
    def focus():
        local('counter','REPLAY steps=2400 checks=508 failures=0',lambda dest:probes.counter_gate(dest,reference=not (rev or parent)))
        local('hero','BATCH_OK guard,echo',probes.hero_gate)
        local('vows','VOWS trials=8 frames=88 failures=0')
        local('clip','CLIP samples=22 capture_errors=0')
        local('steps','STEPS trials=8 samples=136 failures=0',probes.foot_gate)
        local('plume','PLUME trials=16 ')
        attempt('original-gate',lambda:run.execute('gate',PY+[E/'gate.py',out],['VIOLATIONS 0']))
    def replay_main():
        tool('rebound',QA/'rebound/prepare.py').probe(run,flags+['--path',stage],out,book,'final')
        run.execute('elbow',PY+[E/'elbow.py',out/'frames.jsonl',out/'elbow.tsv'])

    def geometry():
        attempt('guard',lambda:play('guard','res://tests/guard_impact.gd',['GUARD_IMPACT cases=12 checks=328 failures=0']))
        local('face','GUARD_IMPACT cases=12 checks=336 failures=0')
        attempt('trajectory',lambda:play('trajectory','res://tests/night_trajectory.gd',['TRAJECTORY 3276 mirrored samples 31 states contacts=26','CONTACTS pairs=53 checks=741 failures=0','REPLAY steps=2400 checks=508 failures=0','errors 0']))
        def upper():
            play('upper',QA/'upper.gd',['UPPER COMPLETE 8'],[out/'upper.tsv'])
            run.check_upper(out)
            probes.compare_vertices(out)
        attempt('upper',upper)
    def manual():
        params=[book/'data',out,book/'qa']
        def inputs():
            play('verify',book/'qa/verify.gd',['CONDITIONS 114','MOVEBOOK moves=59 runs=750 turns=375 key_errors=0 failures=0'],params,300)
            run.execute('data-check',PY+[book/'qa/check.py',out],['PASSED'])
            for n,h in run.GOLD.items():need(digest(out/n)==h,'manual digest '+n)
        attempt('750+114',inputs)
        cases=[
          ('independent',book/'qa/independent.gd',['Independent checks=85 lessons=11 errors=0','INDEPENDENT PASS']),
          ('training',stage/'training/verify.gd',['TRAINING checks=1440 failures=0']),
          ('controls',stage/'tests/local_controls.gd',['INPUT cases=260 failures=0']),
          ('throw',stage/'tests/throw_symmetry.gd',['THROW_SYMMETRY cases=664 failures=0']),
          ('cross',stage/'tests/cross_facing.gd',['CROSS pairs=1242 cases=1340 failures=0']),
          ('ninth',stage/'tests/ninth_lifetime.gd',['NINTH cases=360','failures=0']),
          ('chords',stage/'tests/charged_chords.gd',['CHORD cases=215 failures=0'])]
        for name,path,markers in cases:attempt(name,lambda:play(name,path,markers,params,300))
    def external():
        # Keep the retake02 interface migration and original exact() counters.
        dest=out/'paced'
        run.execute('pace',PY+[base.parent/'checks/pace_inputs.py','--qa',repo/'tooling/combat_qa','--out',dest])
        need(digest(dest/'timing.patch')=='d7fabbef541b4b03ecb0f46113d50c980947a75100eb96494c9bd3cb732870fc','timing drift')
        need(digest(dest/'verify.py')=='1f9a5196344a17dafd7d06e1971630f4a0874ad44d0c1a6411f1804d50e88e1a','QA drift')
        tool("legacy_adapter",E/'check_external.py').adapt(dest)
        sys.path.insert(0,str(dest))
        ext=tool("paced_tests",dest/'verify.py')
        need(set(ext.FILES)<=source.keys(),'missing modules')
        wd=out/'NightExternal-ede6484f'
        project=wd/'game'
        shutil.copytree(stage,project)
        need(scan(project)==files,'external cache copy')
        # Keep independent game preferences, including save/restart.
        runner=wd/exe.name
        shutil.copyfile(exe,runner)
        (wd/'_sc_').touch()
        def execute(engine,folder,name,params,verbose=False):
            need(engine==runner and folder==wd,'unexpected external executable')
            label='ext-'+name
            from_flags=flags[len(queue)]
            try:
                flags[len(queue)]=runner
                result=call(label,params)
            finally:flags[len(queue)]=from_flags
            print(result)
            return result
        ext.execute=execute
        with (out/'external.txt').open('x',encoding='utf8') as log,contextlib.redirect_stdout(log):
            ext.regression(project,wd,runner,False,True)
            need(ext.extra(project,wd,runner,source,True)==0,'external extra')
        text=(out/'external.txt').read_text(encoding='utf8')
        need("REGRESSION 385 PASS" in text and "EXTRA_DONE|cases=26 failures=0" in text,'external coverage')
        after=scan(project)
        need(files.items()<=after.items() and set(after)-set(files)=={'qa_base.gd','qa_night.gd','qa_menus.gd'},'external drift')
    active=sealed
    try:
        if args.suite in ['ranges','pause','additional']:
            need(parent and pin==cache.FINAL,"need frozen increment")
            if args.suite in ['ranges','additional']:
                attempt('ranges',lambda:play('ranges',HERE/'ranges.gd',['RANGE trials=104 paused=842 errors=0'],[out]))
            if args.suite in ['pause','additional']:
                checks=base.parent/'checks'
                paced=out/'pause-probes'
                run.execute('pace-inputs',PY+[checks/'pace_inputs.py','--out',paced])
                need(digest(paced/'timing.patch')==digest(base.parent/'samples-timing.patch'),'pause timing')
                for name in ['minimal','race','cross_page','held','probe','transitions','edges','lessons','boundaries','reconnect','mirror']:
                    def exercise():
                        folder=out/('sandbox-'+name)
                        folder.mkdir()
                        script=(checks/'qa' if name in ['minimal','race','cross_page','held'] else (checks/'focus' if name=='mirror' else paced))/(name+'.gd')
                        if script.parent!=paced:
                            shutil.copyfile(script,paced/script.name)
                            script=paced/script.name
                        marker=name.upper()+{'boundaries':' cases=50','held':' cases=21'}.get(name,'')+' failures=0'
                        if name=='mirror':marker='MIRROR credits=2 trace='
                        log=play('pause-'+name,script,[marker],[folder],120)
                        need('REGRESSION ' not in log and 'ABORT' not in log,'pause regression '+name)
                        if name=='lessons':need(log.count('EVIDENCE ')==24,'lesson evidence')
                    attempt('pause-'+name,exercise)
                attempt('navigation',lambda:play('navigation','res://tests/navigation.gd',['NAV cases=','failures=0']))
            need(not failures,'supplement: inspect failures.json')
            print('PASS',args.suite,pin)
            return
        if args.suite=='external':
            external()
            print('PASS 385+26',pin)
            return
        if args.suite=='boundary':
            play('boundary',HERE/'boundary.gd',['BOUNDARY samples=6 errors=0 above_400mm=0'])
            return
        if parent and args.suite=='all':
            attempt('boundary',lambda:play('boundary',HERE/'boundary.gd',['BOUNDARY samples=6 errors=0 above_400mm=0']))
        if args.suite=='all':
            attempt('190+rebound',replay_main)
        focus()
        if args.suite=='all':
            geometry()
            manual()
            attempt('385+26',external)
            if parent:
                attempt('opponent',lambda:run.execute('rival',PY+[HERE/'opponent.py',repo,out],['OPPONENT pass']))
                attempt('joint-review',lambda:run.execute('joint-review',PY+[HERE/'transitions.py',out]))
    finally:
        need(scan(job/'game')==sealed and (not src or scan(src)==original) and (not rev or scan(rev)==source),'post-run tree drift')
        need(all(digest(receipts/name)==sha for name,sha in stamps.items()),'receipt drift')
        run.checkbook(book)
        need(scan(stage)==active,'private stage drift')
    need(not failures,'inspect failures.json')
    print("PASS",args.suite,pin)
if __name__=='__main__':main()
