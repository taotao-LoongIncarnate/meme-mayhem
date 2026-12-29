"""Local data only. Accept headless logs and actual batch packet records with the same input digests."""
import sys,hashlib,json,math
from pathlib import Path
here=Path(__file__).resolve().parent
cp,game,lab,out=map(lambda p:Path(p).resolve(),sys.argv[1:])
sys.path.insert(0,str(here.parent))
from run import digest,manifest,fingerprint,need
from import_guard import additions
pin="eab22801856c7a8cdaafb219cc49625ebf85996c5d700eefb9b6413a5215c2cc"
need(digest(cp/"batch/frames.gd")=="0a1894b89e3d120823cd967f1a375b499cb8f79e11f3cf699410eb52755392fc","batch changed")
need(digest(cp/"batch/capture.py")=="6d02d837b956182dbfa49fcde9c7026cc16f1c5a08d3f429f1d136b7a6182801","parser changed")
sys.path.insert(0,str(cp/'batch'))
from capture import records
m=manifest(game)
need(len(m)==141 and fingerprint(m)==pin and digest(game.parent/"manifest.json")==pin,"retake02 required")
imported=manifest(lab/'stage')
additions(lab/'stage',m,imported)
need(manifest(lab/'dry')=={**imported,'cpu_capture.gd':digest(here/"frames.gd")},"unexpected changes to isolated copy")
need(digest(here/"frames.gd")==digest(lab/"frames.gd"),"driver")
def parse(file,names):
    data=(lab/(file+".log")).read_bytes().replace(b'\r',b'')
    need(b'MODE headless dry=true' in data and b'WARNING:' not in data,"headless log")
    frames=records(data,names.split(','))
    inputs=[line[6:] for line in data.splitlines() if line.startswith(b"INPUT ")]
    for frame in frames:
        keys=b'\n'.join(r for r in inputs if int(r.split(b',')[1])<=frame['step'])
        need(hashlib.sha256(keys).hexdigest()==frame['combo_inputs'],"input digest")
    return frames,inputs,[json.loads(r[9:]) for r in data.splitlines() if r.startswith(b"GEOMETRY ")]
old,_,ref=parse("control_audit","guard")
normal,keys,geo=parse("frames_audit","guard,echo")
enhanced,_,alt=parse("enhanced_audit","guard,echo")
final,actual,_=parse("clean","guard,echo")
need(final==normal and actual==keys and normal[0]==enhanced[0],"protocol mismatch")
previous=cp/"trials/multi-20261227-205749-712567"
png=json.loads((previous/'frames.json').read_text())['frames'][1]
need(png['png_sha256']==digest(previous/'guard.png'),"reference guard")
need(all(old[0][k]==png[k] for k in ['step','clock','players','combo_inputs','events','sockets_px','fov','freeze']),"old control")
for row,(tick,clock,freeze,hps) in zip(final,[(157,93,4,[100,98]),(236,172,7,[89,98])]):
    need((row['step'],row['clock'],row['freeze'])==(tick,clock,freeze) and [p['hp'] for p in row['players']]==hps,"wrong contact")
    need(row["fov"]==36.0 and row['lane']=='versus' and row['mode']=='fight',"phase")
for shot in geo:
    for role,n in [('oath',88512),('echo',77567)]:
        x,y,u,v,count=shot['bounds'][role]['all']
        need(0<x<u<1280 and 0<y<v<720 and count==n,"skin cropped")
    need(shot['face_to_prop']>0,"prop overlap")
need(geo[0]['face_to_shield']>0 and geo[0]['spring_dx']>ref[0]['spring_dx'] and not geo[1]['labels'],"composition")
need(math.dist(geo[0]['guard_contact'],final[0]['sockets_px']['oath']['fist_socket.L'])<2.,"glint detached")
out.mkdir(exist_ok=True,parents=True)
def save(name,content):
    if not isinstance(content,bytes):content=(json.dumps(content,ensure_ascii=False,indent=2)+'\n').encode()
    dst=out/name
    if dst.exists():need(dst.read_bytes()==content,"no overwrite "+name)
    else:dst.write_bytes(content)
save('steps.json',final)
save('keys.csv',b'lane,step,p1_mask,p2_mask\n'+b'\n'.join(actual)+b'\n')
save('geometry.json',geo)
save('controls.json',{'old_guard':ref[0],'alternative_ex_rise':alt[1]})
save('fingerprints.json',{'source':pin,'files':len(m),'control_guard':digest(previous/'guard.png'),'scene_frames':digest(cp/'batch/frames.gd'),'scene_parser':digest(cp/'batch/capture.py'),'handoff':digest(here/'frames.gd'),'engine':digest(next((lab/'engine').glob('*.exe'))),'assets':{k:m[k] for k in ['fighters/oath.glb','fighters/echo.glb','visual/fighter_motion.gd','visual/sparks.gd','combat/duel.gd','main.gd']}})
save("dry.log",(lab/"clean.log").read_bytes())
options=[]
for stem,last in [("search","DONE SEARCH"),("reply","DONE REPLY")]:
    lines=(lab/(stem+".log")).read_text(encoding="utf8").splitlines()
    need(last in lines,"screening incomplete")
    options.extend(json.loads(line[8:]) for line in lines if line.startswith("METRICS "))
need(len(options)==22,"missing options")
save("screening.json",options)
print("VERIFIED retake02 | control guard + clean guard,echo | 14 input edges | projected meshes | 22 screening observations")
