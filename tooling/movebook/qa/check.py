# Python 3 standard library only.
import csv,json,hashlib,sys
from pathlib import Path
from collections import Counter,defaultdict
R=Path(__file__).resolve().parent
P=Path(sys.argv[1])
def get(n):
 return json.loads(((R.parent/"data"/n) if n in ("moves.json","controls.json") else R/n).read_text(encoding="utf-8"))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
book=get("moves.json")
schema=get("schema.json")
cases=get("cases.json")
assert set(schema["required"])<=book.keys()
assert book["controls"]==get("controls.json")
spec=schema["properties"]["moves"]["items"]
moves={m["id"]:m for m in book["moves"]}
assert len(moves)==len(book["moves"])==59 and set(moves)==set(cases)
assert all(moves[m["id"]]==m for m in get("sample.json")["moves"])
keys={"forward","back","down","up","light","heavy","skill","guard"}
for id,m in moves.items():
 assert all(m[k] for k in spec["required"]),id
 assert m["fighter"] in ("shared","oath","echo") and id.startswith(m["fighter"]+'.')
 assert m["group"] in book["groups"]
 assert len(m["steps"])==len(m["hints"])==len(cases[id]["at"])
 assert all(isinstance(m[k],str) and m[k].strip() for k in ("title","cost","use","punish","note"))
 for step in m["steps"]:
  assert step and len(step)==len(set(step)) and set(step)<=keys,id
  assert not {"forward","back"}<=set(step) and not {"up","down"}<=set(step)
for list_name,field_names in (("glossary",("term","text")),("mistakes",("problem","fix"))):
 assert all(all(entry[k] for k in field_names) for entry in book[list_name])
def read(name):
 with (P/name).open(encoding="utf-8",newline="") as file:return list(csv.DictReader(file,delimiter="\t"))
rows=read("inputs.tsv")
extra=read("conditions.tsv")
assert len(rows)==750 and len(extra)==114 and all(x["pass"]=="1" for x in rows+extra)
assert len(set((x['case'],x['role'],x['seat']) for x in extra))==114
pairs=defaultdict(list)
for r in rows:pairs[(r['id'],r['role'])].append(r)
for id,m in moves.items():
 for role in (("oath","echo") if m["fighter"]=="shared" else [m["fighter"]]):
  test=pairs[(id,role)]
  assert len(test)==10 and {(r['seat'],r['facing'],r['device']) for r in test}=={(seat,direction,dev) for seat in ['1','2'] for direction in ['1','-1'] for dev in (['key','pad'] if seat=='1' else ['key','pad','numpad'])}
  for key in ['lostA','lostB','combo','before','after','stock','timer','ex']:
   assert len({r[key] for r in test})==1,(id,role,key)
print("moves",len(moves),Counter(m["fighter"] for m in moves.values()))
print("groups",Counter(m["group"] for m in moves.values()))
print("input runs",len(rows),"profiles",len(pairs),"conditions",len(extra))
print("devices",Counter(r["device"] for r in rows),"facing",Counter(r["facing"] for r in rows))
print("moves.json SHA256",digest(R.parent/"data"/"moves.json"))
print("controls.json SHA256",digest(R.parent/"data"/"controls.json"))
print("PASSED")
