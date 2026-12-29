"""Build-only adapter for next_fighters_qa/run.py::probe. No engine or game changes."""
from pathlib import Path
import hashlib,sys
HERE=Path(__file__).resolve().parent
QA=HERE.parent
PRIOR=QA/'retake03-2b866e6d'
E=QA/'evidence/retake03-2b866e6d'
def pinned(p,sha):
    b=p.read_bytes()
    if hashlib.sha256(b).hexdigest()!=sha:raise RuntimeError(str(p))
    return b.decode('utf8')
def once(doc,a,b):
    if doc.count(a)!=1:raise RuntimeError(a)
    return doc.replace(a,b)
def extend(s):
    inc=pinned(QA/'probe.gd.inc','aeab4ce06c917a26816b8858ee499541ffcc4cd85e40bf8881b70eb82489d8d4')
    if not s.endswith(inc):raise RuntimeError("unpinned replay body")
    rec=pinned(PRIOR/'freeze_record.gd','b65a47655e4746ed333d63c1b36e14e30657308b166600ce32e421cbcceee01e')
    cap=pinned(PRIOR/'capture.inc','468eeab87059445cd74148fabfa90e7e2603a15712f57bf8f7f0b076b907fc19')
    # Use the already verified capture code. Prefix methods so the existing snapshot remains intact.
    rec=rec[rec.index('static func mat'):rec.index('static func save')]
    cap=cap[cap.index('func sample_now()'):cap.index('	var output=')]
    cap=once(cap,'func sample_now():','func rb_full(scene,seat_oath):')
    cap=once(cap,'frame(scene,seat_oath,scene.elapsed,true)','frame(scene,seat_oath,tick_id,true)')
    cap=once(cap,'data.masks=last.duplicate()','data.masks=masks.duplicate()')
    cap=once(cap,'data.combo_inputs="\\n".join(history).sha256_text()','data.combo_inputs=JSON.stringify(rb_tape).sha256_text()')
    code=rec+cap+'	return data\n'
    for k in ['mat','snapshot','frame']:code=code.replace(k+'(','rb_'+k+'(')
    inserts=[
      ('\tstage_mode=args[3]', '\n\trb_open(args[1])'),
      ('\ttick_id=0','\n\trb_tape=[]'),
      ('\ttick_id+=1','\n\trb_tape.append(masks.duplicate())'),
      ('\t\tfor i in 2:capture(i,events,locked,true)','\n\t\trb_scan(locked)'),
      ('\tout.close()', '\n\trb_finish()')]
    body=s
    for a,b in inserts:body=once(body,a,a+b)
    original=body
    for a,b in reversed(inserts):original=once(original,a+b,a)
    if original!=s:raise RuntimeError('baseline drift')
    return body+'\n'+code+'\n'+(HERE/'rebound.inc').read_text('utf8')
def build(book):
    template=(book/'qa/verify.gd').read_text(encoding='utf8').split('\nfunc _init():')[0]
    template=once(template,'func setup_tick(x=0,y=0):','func setup_tick(x=0,y=0):\n\ttape.append([x,y])')
    template=once(template,'\tprepare(role,c.setup)','\tprepare(role,c.setup)\n\tstart_at=tape.size()')
    src=template+'\n'+(QA/'probe.gd.inc').read_text(encoding='utf8')
    if hashlib.sha256(src.encode()).hexdigest()!='3303bc9fd3302a0a0bcad65bf28b21162c3f45c135e885f6ad593851791bc454':
        raise RuntimeError('original probe digest mismatch')
    return extend(src)
def probe(run,flags,work,book,mode):
    # In the new private launcher only, call prepare.probe(run,flags,work,book,'final').
    run.need(mode=='final' and '--headless' in flags and 'Dummy' in flags and any(str(arg).endswith('run_serial.py') for arg in flags),'headless serial only')
    script=work/'probe.gd'
    with script.open('xb') as f:f.write(build(book).encode())
    run.execute('probe',flags+['--log-file',work/'probe.log','--script',script,'--',book/'data',work,book/'qa',mode])
    run.need('TRACE COMPLETE' in (work/'probe.log').read_text(encoding='utf8'),'incomplete trace')
    for stem in ['probe.log','import.log']:
        lines=(work/stem).read_text(encoding='utf8')
        run.need(not any(x in lines for x in ('ERROR:', 'WARNING:', 'SCRIPT ERROR')),stem)
    run.execute('analysis',run.py+[QA/'analyze.py',work,mode],['ANALYSIS COMPLETE'])
    run.execute('rebound-check',run.py+[HERE/'audit.py',work],['head 0 exact','world 1 exact'])
if __name__=='__main__':
    src=pinned(E/'probe.gd','3303bc9fd3302a0a0bcad65bf28b21162c3f45c135e885f6ad593851791bc454')
    result=extend(src)
    for a in ['func snapshot(', 'func rb_snapshot(', 'func rb_frame(', 'func rb_mat(', 'func rb_scan(', 'func rb_full(', 'visits==190 and runs==154','print("TRACE COMPLETE")']:
        if result.count(a)!=1:raise RuntimeError(a)
    if any(k in result for k in ['rb_rb_', 'rb_process_frame(', 'rb_get_camera', 'join(history)', 'func rb_full()']):raise RuntimeError('bad binding')
    print('BUILD ONLY',len(result),hashlib.sha256(result.encode()).hexdigest())
    if len(sys.argv)==2:
        dst=Path(sys.argv[1]).resolve()
        if not dst.is_relative_to(HERE) or dst.exists():raise RuntimeError('new private file only')
        dst.write_bytes(result.encode())
