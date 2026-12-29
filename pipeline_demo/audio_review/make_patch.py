"""Produce a main.gd diff only. The two entry points remain unmodified."""
from pathlib import Path
from difflib import unified_diff
import hashlib, json
root = Path(__file__).resolve().parent
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
patches=[]
snapshots={}
for folder in ['game','recheck/game']:
    game=root/folder
    manifest={p.relative_to(game).as_posix():sha(p) for p in sorted(game.rglob('*')) if p.is_file() and '.godot' not in p.parts}
    snapshots[folder]=manifest
    src=(game/'main.gd').read_text(encoding='utf-8')
    delta=src
    for a,b in [
        ('func _reset(play: bool):','func _reset(play: bool):\n\taudio.clear_fight()'),
        ('\t\tprior = mode\n\t\tmode = "pause"','\t\taudio.clear_fight()\n\t\tprior = mode\n\t\tmode = "pause"'),
        ('\t\tAudioServer.set_bus_mute(0,muted)','\t\tAudioServer.set_bus_mute(0,muted)\n\t\tif muted: audio.clear_fight(true)'),
        ('\tduel.tick(a,b)\n\tfor event in duel.events:', '\tduel.tick(a,b)\n\taudio.play_events(duel.events)\n\tfor event in duel.events:'),
        ('\t\taudio.play(event.kind,event.power)\n',''),
        ('\t\tduel.tick(a,b)\n','\t\tduel.tick(a,b)\n\t\taudio.play_events(duel.events)\n'),
        ('\t\t\taudio.play(e.kind,e.power)\n','')]:
        assert delta.count(a)==1,(folder,a)
        delta=delta.replace(a,b)
    patches.append(''.join(unified_diff(src.splitlines(True),delta.splitlines(True),'a/main.gd','b/main.gd',n=2)))
assert patches[0]==patches[1], 'Check context drift before using this patch'
(root/'candidate/main.patch').write_text(patches[-1],encoding='utf-8',newline='\n')
(root/'evidence/sources.json').write_text(json.dumps(snapshots,indent=2),encoding='utf-8')
print('Matching audio hooks across both snapshots')
