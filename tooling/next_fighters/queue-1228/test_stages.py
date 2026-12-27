"""Offline admission checks. No author code or DCC launch; real Windows file locks only in temp."""
import contextlib,os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_serial as q
import prepare_trial as prep

def run(base):
    def check(args):
        return q.identify_stage(args)
    def deny(args):
        assert not check(args)
        with patch.object(sys,'argv',['q','--require-review','--',*args]),patch.object(q,'launch') as launch:
            assert q.main()==125 and not launch.called
    def expect_error(fn):
        try:fn()
        except ValueError:return
        raise AssertionError('should refuse')
    assert q.profile(['qemu-system-x86_64.exe','-m','6G'])[2:]==(8192,7936)
    assert q.profile(['python','unknown.py'])[2:]==(4096,3584)
    assert q.profile(['blender.exe','-b','-P','sculpt.py'])[2:]==(3584,3072)
    q.save_max(q.history(['blender.exe','-b','-P','art/playable/oath_v12/audit.py']),1613)
    assert q.profile(['blender.exe','-b','-P','art/playable/oath_v12/audit.py'])[2:]==(3297,3041)
    assert q.stage_gate(('oathpbrv12','example'))[2:]==(2620,2364)
    print('PASS unchanged opaque, QEMU, legacy audit and distinct closeup baseline')
    expect_error(lambda:prep.prepare('echohand','../oops'))
    for family,argv,file,before,after,huge in [
        ('bolthand',[str(q.MAIN_PY),'-E','-s','-B','-X','utf8','study_hand.py','L'],
         'fingers.py',b'rise=np.array([1.15,2.4,.9',b'rise=np.array([1.28,2.7,.8',b'rise=np.array([1.28,3.1,.8'),
        ('echohand',[str(q.MAIN_PY),'-E','-s','-B','-X','utf8','hand_stage.py'],
         'palm.py',b'if left:p.z-=2.1',b'if left:p.z-=2.4',b'if left:p.z-=2.8'),
        ('echoasset',[str(q.BL4518),*q.ECHO_ASSET_ARGS],
         'palm.py',b'if left:p.z-=2.1',b'if left:p.z-=1.9',b'if left:p.z-=12'),
        ('oathhand',[str(q.BL4518),'-b','-t','3','--factory-startup','--offline-mode','--disable-autoexec',
                     '--python-exit-code','1','-P','hand_revision.py'],
         'mitt_form.py',b'bounds=[104,51,-2',b'bounds=[105,49,-1',b'bounds=[108,51,-2')
    ]:
        dst=prep.prepare(family,'test1')
        expect_error(lambda:prep.prepare(family,'test1'))
        with contextlib.chdir(dst):
            key=check(argv)
            assert key and key[0]==family,(family,key)
            src=Path(file)
            data=src.read_bytes()
            assert before in data
            deny(argv+['--more'])
            src.write_bytes(data.replace(before,huge));deny(argv)
            src.write_bytes(data+b'\npass\n');deny(argv)
            src.write_bytes(data.replace(before,after))
            key2=check(argv)
            assert key2 and key2!=key
            expect_error(lambda:q.stage_or_default(argv,key))
            saved=q.stage_paths(key)
            q.save_max(saved[0],1000);q.save_max(saved[0],120)
            q.save_max(saved[1],1050)
            assert q.stage_gate(key)[2:]==(2593,2337) and q.stage_gate(key2)[2:]==(2530,2274)
            with patch.dict(os.environ,{'NEXT_FIGHTERS_PEAK_MIB':'2048'}):
                assert q.stage_gate(key2)[2:]==(3840,3584)
            with patch.object(sys,'argv',['q','--require-review','--',*argv]),patch.object(q,'memory',return_value=(6000,6000)):
                with patch.object(q,'launch',return_value=17) as launch:
                    assert q.main()==17 and launch.call_args.kwargs.get('stage')==key2
                assert not list(q.ROOT.iterdir())
                with patch.object(q,'launch') as launch,patch.object(q.time,'sleep',side_effect=lambda _:src.write_bytes(data)):
                    expect_error(q.main)
                    assert not launch.called and not list(q.ROOT.iterdir())
            Path('math.py').touch();deny(argv)
            print('PASS',family,'fresh only, bounds, fingerprints, flags, peaks, lock recheck, cleanup')
    wrist=base/'wrist'
    wrist.mkdir()
    import json
    report={}
    for key,n in [('L',154404),('R',214370)]:
        report[key]=dict(arm_triangles=n,euler=2,inward_after=0,min_after=.8,
                         disjoint_face_intersections=0,zero_area=0,unpaired_edges=0)
    for ext in ('blend','glb'):
        p=wrist/('Bolt.'+ext)
        p.write_bytes(b'dummy fixture only')
        report[ext]=q.stage_digest(p)
    def update():
        (wrist/'wrist.json').write_text(json.dumps(report))
    update()
    with patch.object(q,'WRIST',wrist),contextlib.chdir(q.BOLT_DIR):
        args=[str(q.BL4518),'-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1','-P']
        def cmd(name):return args+[name+'.py','--',name]
        deny(cmd('finish'))
        deny(cmd('readback'))
        q.wrist_receipt().write_text(q.wrist_hashes(),encoding='ascii')
        for step in ('readback','photos','slices'):
            k=check(cmd(step))
            assert k and k[0]=='bolt'+step,step
            deny(cmd(step)+['--more'])
        (wrist/'validation.json').touch()
        deny(cmd('readback'))
        report['L']['disjoint_face_intersections']=1
        update();deny(cmd('slices'))
        expect_error(q.wrist_hashes)
        report['L']['disjoint_face_intersections']=0
        update()
        (wrist/'Bolt.glb').write_bytes(b'modified')
        deny(cmd('photos'))
    print('PASS signed stage syntax, missing receipt, rejected finish, changed output and failed geometry')
    print('PASS no Blender or model scripts started')

if __name__=='__main__':
    if not __debug__:raise SystemExit('run without -O')
    with tempfile.TemporaryDirectory(dir=q.TOOLS) as tmp:
        base=Path(tmp)
        with patch.object(q,'ROOT',base/'.serial'),patch.object(q,'TRIAL_ROOT',base/'trials'),patch.dict(
             os.environ,{'NEXT_FIGHTERS_WAIT_SEC':'5','NEXT_FIGHTERS_PEAK_MIB':'0'}):
            run(base)
