"""Replay a read-only integrated candidate using sequential headless processes."""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = Path.home() / 'AppData/Local/Programs/Godot/4.8-stable/Godot_v4.8-stable_win64.exe'
DEFAULT = HERE.parents[2] / 'candidates/9a0c9e3d/game'
FILES = ['main.gd', 'combat/duel.gd', 'combat/brain.gd', 'input/local_controls.gd',
         'visual/overlay.gd', 'INTERFACE.md', 'training/coach.gd', 'training/feedback.gd',
         'training/README.md', 'settings/panel.gd', 'settings/preferences.gd', 'stage/market.gd']


def manifest(game):
    return {p.relative_to(game).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(game.rglob('*')) if p.is_file() and '.godot' not in p.relative_to(game).parts}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source', type=Path, default=DEFAULT, nargs='?')
    ap.add_argument('--only', choices=['legacy', 'menu', 'cue'])
    ap.add_argument('--original-focus', action='store_true', help='Reproduce the old unpaired focus-out event')
    ap.add_argument('--current-wording', action='store_true', help='Check the exact revised move strings in INTERFACE.md')
    args = ap.parse_args()
    src = args.source.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='NightExternal-') as tmp:
        wd = Path(tmp)
        game = wd / 'game'
        shutil.copytree(src, game, ignore=shutil.ignore_patterns('.godot'))
        hashes = manifest(game)
        if hashes != manifest(src):
            raise RuntimeError('Incomplete snapshot')
        print('snapshot', hashlib.sha256(json.dumps(hashes, sort_keys=True, separators=(',', ':')).encode()).hexdigest(), len(hashes))
        for k in FILES:
            print(k, hashes[k])
        engine = wd / ENGINE.name
        shutil.copyfile(ENGINE, engine)
        (wd / '_sc_').touch()
        cases = []
        if args.only in (None, 'legacy'):
            cases += [('base', HERE.parent / 'probe.gd', 'QA_DONE|cases=272 failures=0'),
                      ('night', HERE / 'input.gd', 'NIGHT_DONE|cases=43 failures=0')]
        if args.only != 'legacy':
            sizes = {'save': 8, 'restart': 8, 'pad': 19, 'coach': 24, 'match': 7, 'cue': 4}
            if args.only == 'cue':
                sizes = {'cue': 4}
            cases += [(phase, HERE / 'menus.gd', f'MENU_DONE|{phase}|cases={size} failures=0')
                      for phase, size in sizes.items()]
        for step, probe, _ in cases:
            dest = game / ('external_' + step + '.gd')
            shutil.copyfile(probe, dest)
            if step == 'base' and not args.original_focus:
                # This candidate rejects keyboard events while unfocused. Pair only the
                # missing event after the original focus-out check, in our copy.
                text = dest.read_text(encoding='utf8')
                anchor = '\tcheck(main.mode=="pause","focus_out")\n'
                assert text.count(anchor) == 1
                dest.write_text(text.replace(anchor, anchor + '\tmain.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)\n'), encoding='utf8')
                print('base fixture: emit FOCUS_IN after focus_out assertion')
            if step == 'base' and args.current_wording:
                text = dest.read_text(encoding='utf8')
                old = '"前技出盘","后技撤盘","下技蒸汽"'
                new = '"前＋技出盘","餐盘在外时后＋技撤盘","下＋技用蒸汽对空"'
                if text.count(old) != 1:
                    raise RuntimeError('Legacy help check has changed')
                dest.write_text(text.replace(old, new), encoding='utf8')
                print('base fixture: check revised wording', new)
            print(step, hashlib.sha256(dest.read_bytes()).hexdigest())
        cmd = [str(engine), '--headless', '--audio-driver', 'Dummy', '--max-fps', '60',
               '--single-threaded-scene', '--path', str(game)]
        failed = 0
        for step, _, marker in [('import', None, '')] + cases:
            opts = ['--import'] if step == 'import' else ['--script', 'res://external_'+step+'.gd',
                    '--', step, str(wd / 'preferences.json')]
            result = subprocess.run(cmd + ['--log-file',str(wd / (step+'.log'))] + opts, cwd=game,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=150,
                                    encoding='utf8', errors='replace', creationflags=subprocess.CREATE_NO_WINDOW)
            out = result.stdout.strip()
            bad = result.returncode or marker not in out or any(x in out for x in ('ERROR:', 'WARNING:', 'FAIL|'))
            if step != 'import' or bad:
                print(out)
            print('STEP', step, 'FAILED' if bad else 'OK', 'exit', result.returncode, flush=True)
            failed += int(bool(bad))
            if bad and step == 'import':
                return 2
        if hashes != manifest(src):
            raise RuntimeError('Supplied snapshot changed during run')
        return int(failed != 0)


if __name__ == '__main__':
    raise SystemExit(main())
