"""Map a handed-off motion to existing images by both seats' per-step hashes. Never relabel the original renders."""
import hashlib,json,sys,csv
from pathlib import Path
root=Path(__file__).resolve().parents[1]
lab=root.parents[3]/'.runs/next_fighters/motion/return_lab'
name,sha=sys.argv[1:3]
assert name.isalpha() and name.isascii() and len(sha)==64
cases={};base=None
for tag in ['sixth','first','eighth',name]:
    folder=lab/('review_'+tag)
    raw=(folder/'wall.json').read_bytes()
    obj=json.loads(raw)
    a=hashlib.sha256((folder/'fighter_motion.gd').read_bytes()).hexdigest()
    assert a==obj['motion']
    if tag==name:assert a==sha
    if base is None:base=obj
    for k in ['oath','echo']:assert base[k]==obj[k]
    assert set(obj['rows'])==set(map(str,range(184,227)))
    match=[]
    for seat in (0,1):
        ok=[i for i in range(184,227) if obj['rows'][str(i)][seat]==base['rows'][str(i)][seat]]
        print(tag,seat,len(ok))
        assert len(ok)==43
        match.append(len(ok))
    cases[tag]=dict(motion=a,wall_sha256=hashlib.sha256(raw).hexdigest(),matches_per_seat=match)
with (lab/'sixth_index.tsv').open(encoding='utf-8-sig') as f:
    actual={(int(r['step']),int(r['name'].split('_')[1])):r['sha256'] for r in csv.DictReader(f,delimiter='\t') if r['name'] in ('wall_0_0','wall_1_0') and 184<=int(r['step'])<=226}
assert len(actual)==86 and all(base['rows'][str(i)][s]==h for (i,s),h in actual.items())
result=dict(render_source='sixth',review_source='first',initial='eighth',target=name,lanes=['wall_0_0','wall_1_0'],range=[184,226],oath=base['oath'],echo=base['echo'],cases=cases,rows=base['rows'])
with (root/('match-'+sha[:8]+'.json')).open('x',encoding='utf-8') as f:json.dump(result,f,indent=1)
