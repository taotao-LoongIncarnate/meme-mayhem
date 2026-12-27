from pathlib import Path
import sys,os,subprocess as sp,tempfile,time,json,shutil
src=Path(__file__).resolve().parent
def run(w):
    py=sys.executable
    q=w/'run_serial.py'
    # Temporary queue for synthetic Python jobs only. No production ticket or worker.
    shutil.copyfile(src/q.name,w/'impl.py')
    q.write_text("""import impl as m,os,sys
m.LIMITS['other']=m.LIMITS['headless']
if os.environ.get('TEST_ORPHAN'):
    def simulated_exit(self,*a,**kw):
        os._exit(0)
    m.subprocess.Popen.wait=simulated_exit
try:sys.exit(m.main())
except FileNotFoundError:sys.exit(127)
""",encoding='utf8')
    dirs=[w/'甲 A',w/'乙 B',w/'丙 C']
    for d in dirs:d.mkdir()
    def cmd(*args):return [py,'-B',q,'--',*args]
    def child(i,sec,code=0,timeout=20):
        d=dirs[i]
        s="import sys,os,time;from pathlib import Path;d=Path.cwd();assert str(d)==os.environ['APPDATA']==sys.argv[1];print('out',flush=True);print('err',file=sys.stderr);(d/'start').write_text(str(time.monotonic()));time.sleep(float(sys.argv[2]));(d/'end').write_text(str(time.monotonic()));sys.exit(int(sys.argv[3]))"
        return sp.Popen(cmd(py,'-B','-c',s,d,str(sec),str(code)),cwd=d,stdout=sp.PIPE,stderr=sp.PIPE,env={**os.environ,'APPDATA':str(d),'NEXT_FIGHTERS_WAIT_SEC':str(timeout)})
    def wait_file(p):
        for _ in range(200):
            if p.exists() and p.stat().st_size:return
            time.sleep(.05)
        raise TimeoutError(p)
    def join(p,c):
        o,e=p.communicate(timeout=25)
        assert p.returncode==c and o.strip()==b'out' and b'err' in e and b'direct_peak_commit' in e,(p.returncode,o,e)
    a=child(0,1.8,17)
    wait_file(dirs[0]/'start')
    twin=child(0,1.8,17)
    assert twin.wait(timeout=4)==125 and b'duplicate' in twin.stderr.read()
    b=child(1,.25)
    for _ in range(200):
        if len(list((w/'.serial').glob('*.v2')))>=2:break
        time.sleep(.01)
    d=child(2,.05)
    for p,code in [(a,17),(b,0),(d,0)]:join(p,code)
    def times():return [float((d/k).read_text()) for d in dirs for k in ['start','end']]
    assert times()==sorted(times())
    print('PASS FIFO 3 cwd APPDATA argv stdout stderr exits 17/0/0')
    for p in dirs:
        for k in ['start','end']:(p/k).unlink()
    os.environ['TEST_ORPHAN']='1'
    a=child(0,2.6)
    del os.environ['TEST_ORPHAN']
    wait_file(dirs[0]/'start')
    assert a.wait(timeout=4)==0
    b=child(1,.05,timeout=1)
    assert b.wait(timeout=6)==125 and not (dirs[1]/'start').exists()
    d=child(2,.05)
    join(d,0)
    assert float((dirs[2]/'start').read_text())>=float((dirs[0]/'end').read_text())
    print('PASS early launcher exit, child held lock, timeout, next release')
    for args,expected in [(cmd('no-such-program-serial-test-450214.exe'),127),(cmd(*cmd(py,'-V')),125)]:
        assert sp.run(args,cwd=w,timeout=25,capture_output=True).returncode==expected
    assert not list((w/'.serial').iterdir())
    print('PASS bad command + nested rejection + automatic cleanup')
if __name__=='__main__':
    if not __debug__:raise SystemExit('run without -O')
    with tempfile.TemporaryDirectory(dir=src) as temp:run(Path(temp))
