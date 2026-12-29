"""Create a separate entry beside run_serial.py to use its original .serial lock, policy and history."""
from pathlib import Path
import hashlib
here=Path(__file__).resolve().parent
tools=here.parent.parent/'tools'
data=(tools/'run_serial.py').read_bytes()
if hashlib.sha256(data).hexdigest()!='a8ae50a1907ce404a5ecc6df8fa384ba847e13ad7a0235745732d41f15da5488':
    raise SystemExit('Queue changed. Review the admission diff first.')
s=data.decode('utf-8-sig')
anchor="        elif exe==MAIN_PY and cwd==W4_BUNDLE.parent and tokens==['-I','-B','-X','utf8',W4_BUNDLE.name]:"
if s.count(anchor)!=1 or s.count('def win5_identify(args,plan):')!=1:raise SystemExit('queue layout')
pins="""W5_BUNDLE=TOOLS.parent/'packaging/handoff-ede6484f/bundle_ede6484f.py'
W5_PINS={MAIN_PY:STAGE_FILES['echohand'][MAIN_PY],
    W5_BUNDLE:'fa41fd413b37edfb2d8201dfbd0841db40270709fe43c709ee50ae760fa0fec4',
    W5_JOB/'export.ready.json':W5_REQUEST,
    W5_JOB/'export.engine.log':'e8e0438deb55343601dd46f59a1b2cca24b6a2ad3303af76ec352a9cff5c8783',
    W5_JOB/'export.queue.log':'64d328d219f7890d3895a16bfa2b6877b8f70fdfae783d6c5107125ffc90f88a'}
"""
branch="""        elif exe==MAIN_PY and cwd==W5_BUNDLE.parent and tokens==['-I','-B','-X','utf8',W5_BUNDLE.name]:
            if any(os.path.lexists(p) for p in [PROJECT/'dist/Meme-Mayhem-Heroes-ede6484f',cwd/'bundle',cwd/'delivery.json']):return None
            export=W5_JOB/'release/Meme-Mayhem.exe'
            if gds_plain(export,max_size=180000000).st_size!=123010760:return None
            for path,pin in W5_PINS.items():
                if stage_digest(path)!=pin:return None
            return 'win3bundle',signature(list(W5_PINS.values()))
"""
s=s.replace('def win5_identify(args,plan):',pins+'def win5_identify(args,plan):').replace(anchor,branch+anchor)
target=tools/'run_serial_ede6484f.py'
compile(s,str(target),'exec')
with target.open('xb') as out:out.write(s.encode('utf8'))
print('QUEUE',target,hashlib.sha256(s.encode('utf8')).hexdigest())
