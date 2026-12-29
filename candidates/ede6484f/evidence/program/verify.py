"""Read-only evidence check, no engine, no network. Python 3.10+."""
import argparse,csv,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def need(test,label):
    if not test:raise ValueError(str(label))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return p.read_text('utf-8-sig')
def tab(p):return list(csv.DictReader(read(p).splitlines(),delimiter='\t'))
def listing(path):
    lines=read(path).splitlines()
    items={line[66:]:line[:64] for line in lines}
    need(len(items)==len(lines) and all(re.fullmatch('[0-9a-f]{64}  .+',s) for s in lines),path)
    for key in items:
        need(not Path(key).is_absolute() and '..' not in Path(key).parts and ':' not in key,key)
    return items
def verify():
    opts=argparse.ArgumentParser()
    opts.add_argument('--game',type=Path,help='Optional plain 141-file project')
    args=opts.parse_args()
    for name,h in listing(ROOT/'SHA256SUMS').items():need(sha(ROOT/name)==h,name)
    redacted=[]
    for row in tab(ROOT/'originals.tsv'):
        path=row['archive_path']
        need(sha(ROOT/path)==row['archive_sha256'],path)
        if row['original_sha256']!=row['archive_sha256']:redacted.append(path)
    need(redacted==['results/options.log'],'redactions')
    i=ROOT/'identity'
    need(sha(i/'identity.json')=='e492b2eaa7636f8408fd14fb66f2853ea1e15f23ae552792d01698969b5f3ac9','identity')
    identity=json.loads(read(i/'identity.json'))
    need(sha(i/'manifest.json')==identity['source']=='ede6484fc3301610a9daf5b3d89e01bf9a31ba2faded44d8c11f1cdb40443124','source')
    need(sha(i/'imported.sha256')==identity['imported_listing_sha256']=='eb24f4fd2e20862e4f3059e606ec2279ac9a5a9fd0933748863c47de043744c7','imported')
    src=json.loads(read(i/'manifest.json'))
    cache=listing(i/'imported.sha256')
    need(len(src)==141 and len(cache)==193 and all(cache[k]==v for k,v in src.items()),'141/193')
    need(sha(ROOT/'runners/Verify-Game.ps1')==src['tests/Verify-Game.ps1'],'test runner')
    for k,p in [('motion','visual/fighter_motion.gd'),('shader','visual/fighter_surface.gdshader'),('market','stage/market.gd'),('sparks','visual/sparks.gd'),('echo','fighters/echo.glb'),('oath','fighters/oath.glb')]:
        need(identity[k]==src[p],p)
    if args.game:
        need({f.relative_to(args.game).as_posix() for f in args.game.rglob('*') if f.is_file()}==set(src),'game paths')
        for name,h in src.items():need(sha(args.game/name)==h,name)
        print('SOURCE FILES 141 OK')
    r=ROOT/'results'
    def log(name):
        data=read(r/(name+'.log'))
        need(not re.search(r'WARNING:|ERROR:|FAIL |CrashHandlerException|SCRIPT ERROR',data),name)
        return data
    patterns=re.findall(r'^Invoke-DuelCheck "([^"]+)" "([^"]+)"',read(ROOT/'runners/Verify-Game.ps1'),re.M)
    need(len(patterns)==23 and len(re.findall('exit=0 direct_peak_ws=',log('driver')))==23,'main checks')
    patterns+=[('verify','FINISH pairs=2 checks=4254 failures=0'),('knockdown','KNOCKDOWN frames=12 positions=973494 failures=0'),('upper','UPPER COMPLETE 8'),('verify_font','RESULT glyphs=1899 layout=1083 tests=16931 failures=0')]
    need('VISUAL OK' in log('probes'),'4 probes')
    for name,pattern in patterns:need(re.search(pattern,log(name)),name)
    summary=tab(r/'passed.tsv')
    need([x['test'] for x in summary]==[x[0] for x in patterns] and all(log(x['test']).strip().splitlines()[-1]==x['last_line'] for x in summary),'summaries')
    for col in ('oath','echo','motion'):need(identity[col] in log('parry_entry'),col)
    for col in ('oath','echo'):need(identity[col] in log('verify'),col)
    for marker in ['TRAJECTORY 3276 mirrored samples 31 states','CONTACTS pairs=53 checks=741 failures=0','REPLAY steps=2400 checks=508 failures=0']:need(marker in log('trajectory'),marker)
    need('BODY calls=216 errors=0' in log('verify'),'body')
    guards=[l for l in log('guard_impact').splitlines() if l.startswith('GUARD157 ')]
    ref=ROOT/'reference-2b866e6d'
    need(len(guards)==8 and guards==[l for l in read(ref/'guard_impact.log').splitlines() if l.startswith('GUARD157 ')] and min(float(re.search(r'margin=([\d.]+)',s)[1]) for s in guards)>50,'guard layout')
    need('GUARD_IMPACT cases=12 checks=328 failures=0' in log('guard_impact'),'guard cases')
    for a,b in [('camera_full','camera_half'),('camera_extended','camera_extended_half')]:
        need(re.search('TRACE ([a-f0-9]+)',log(a))[1]==re.search('TRACE ([a-f0-9]+)',log(b))[1],a)
    upper=[row for row in tab(r/'upper.tsv') if row['scope']=='hand_trunk']
    need(len(upper)==8 and {(int(x['seat']),int(x['steps'])) for x in upper}=={(a,b) for a in (1,2) for b in (26,27,28,35)},'upper samples')
    for x in upper:
        if x['steps']=='26':need(x['hit']=='false' and float(x['min_same_band_gap_px'])>0,'26')
        else:need(x['hit']=='true' and float(x['palm_fx_dx_px'])>=0,'upper hit')
    def timeline(folder):return [row[:8] for row in csv.reader(read(folder/'replay.csv').splitlines())]
    need(len(timeline(r))==107 and timeline(r)==timeline(ref),'106 points')
    for job in ('entry','boundary','strike_sweep','local_set'):need('[serial] exit=0 ' in log(job+'-queue'),job)
    need('PARRY_ENTRY seats=2 frames=22 failures=0' in log('parry_entry'),'parry')
    need(re.findall('^ENTRY .+',log('parry_entry'),re.M)==re.findall('^ENTRY .+',read(ref/'parry_entry.log'),re.M),'parry positions')
    need('BOUNDARY samples=6 errors=0 above_400mm=0' in log('boundary'),'boundary')
    samples=re.findall(r'^BOUNDARY seat=(\d+) n=(\d+) .*? mm=([\d.]+)',log('boundary'),re.M)
    exp={'150':244.78,'30':323.07,'31':314.28}
    need(len(samples)==6 and {(a,b) for a,b,_ in samples}=={(a,b) for a in '12' for b in exp} and all(float(v)<=400 and abs(float(v)-exp[b])<.01 for a,b,v in samples),'elbows')
    sweep=log('strike_sweep')
    need('STRIKE runs=362 pairs=4984 mirrored_mm=0.0 held=1934 drift_mm=0.0 cancels=260 errors=0' in sweep,'sweep')
    peaks=re.findall(r'^LANE .*?peak_mm=([\d.]+)',sweep,re.M)
    need(len(peaks)==362 and max(map(float,peaks))<=400,'362 peak')
    need('MATCH COMPLETE [2, 0]' in log('match'),'auto')
    for line in ('ROUND 1 score [1, 0] hp 95/0','ROUND 2 score [2, 0] hp 95/0','LOCAL rematch=[0, 0] hp=100/100 moves=light/upper','LOCAL_SET ticks=1231 hits=16 errors=0'):
        need(line in log('local_set'),line)
    a=ROOT/'author'
    extra=json.loads(read(a/'author-boundaries.json'))
    need(extra['source_files']['fighter_motion.gd']==identity['motion'],'motion owner')
    for k in ('additional.tsv','distance.tsv'):need(sha(a/k)==extra['source_files'][k],k)
    bad=[x for x in tab(a/'additional.tsv') if float(x['mm'])>400]
    contacts=[x for x in tab(a/'distance.tsv') if int(x['inside'])>0]
    peak=max(float(x['mm']) for x in bad)
    need(len(bad)==40 and round(peak,2)==485.98,'known over-limit evidence')
    need(len(contacts)==4 and {(x['seat'],round(float(x['gap']),3),x['step'],x['inside']) for x in contacts}=={(s,g,t,n) for s in '01' for g,t,n in [(1.615,'176','2343'),(1.625,'175','211')]},'known contact evidence')
    print('EVIDENCE OK | 23+4, 3 supplements, local set and rematch PASS')
    print('EXTENDED FAIL | %d samples >400 mm, peak %.2f mm, 2 mirrored penetration cases' % (len(bad),peak))
if __name__=='__main__':verify()
