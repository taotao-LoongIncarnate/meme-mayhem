"""Independent source and Win64 release recheck. No files written to the source."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from night.candidate import ENGINE, FILES, manifest

ROOT = Path(__file__).resolve().parent
BASELINE = '4c54c8fd9d23af3821b724451ac2f1c5b5026426a3bd97c79b58e8755731d008'
TEMPLATES = Path.home() / 'AppData/Roaming/Godot/export_templates/4.8.stable'
STEPS = dict(save=8, restart=8, pad=19, coach=24, match=7, cue=4)
FLAGS = ['--headless', '--audio-driver', 'Dummy', '--max-fps', '60', '--single-threaded-scene']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def base_probe(game):
    code = (ROOT / 'probe.gd').read_text(encoding='utf8')
    focus = '\tcheck(main.mode=="pause","focus_out")\n'
    keys = '"前技出盘","后技撤盘","下技蒸汽"'
    if code.count(focus) != 1 or code.count(keys) != 1:
        raise RuntimeError('Review updated historical probe before adapting it')
    code = code.replace(focus, focus + '\tmain.notification(Node.NOTIFICATION_APPLICATION_FOCUS_IN)\n')
    # Recognize both command formats. Match entire affirmative instructions in
    # sequence, never independent characters or whichever directions appear.
    doc = (game / 'INTERFACE.md').read_text(encoding='utf8')
    clause = re.search(r'前\s*[+＋]?\s*技出盘[，,]\s*(?:餐盘在外时)?后\s*[+＋]?\s*技撤盘[，,]', doc)
    steam = re.search(r'下\s*[+＋]?\s*技(?:用蒸汽对空|蒸汽对空)', doc)
    if not clause or not steam or clause.end() >= steam.start():
        raise RuntimeError('Missing forward slide, back recall or down anti-air in INTERFACE.md')
    phrases = re.split('[，,]', clause.group()[:-1]) + [steam.group()]
    adapted = ','.join(json.dumps(p, ensure_ascii=False) for p in phrases)
    print('FIXTURE focus_out + focus_in | document', adapted)
    return code.replace(keys, adapted)


def execute(exe, folder, name, args, verbose=False):
    cmd = [str(exe), *FLAGS, '--log-file', str(folder / (name + '.log')), *args]
    run = subprocess.run(cmd, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         creationflags=subprocess.CREATE_NO_WINDOW, timeout=25 if name in ('boot','packed','mounted') else 180,
                         encoding='utf8', errors='replace')
    log = re.sub(r'\x1b\[[0-9;]*m', '', run.stdout)
    bad = run.returncode != 0 or any(t in log for t in ('ERROR:', 'WARNING:', 'FAIL|'))
    if bad or verbose:
        print(log[-7000:] if bad and not verbose else log, flush=True)
    else:
        for line in log.splitlines():
            if line.startswith(('PASS|cue.', 'PASS|match.', 'PASS|extra.', 'PASS|oath_cross_',
                                'PASS|echo_cross_', 'PASS|cross_vow_', 'QA_DONE|', 'NIGHT_DONE|',
                                'MENU_DONE|', 'EXTRA_DONE|', 'PACK|', 'DUEL READY', 'BASELINE|')):
                print(line)
    print('STEP', name, 'exit', run.returncode, flush=True)
    if bad and name in ('extra', 'packed', 'mounted') and 'EXTRA_DONE|' in log and 'FAIL|' in log:
        return log
    if bad:
        raise RuntimeError(name + ' failed')
    return log


def exact(log, summary, size):
    if (log.splitlines().count(f'{summary}|cases={size} failures=0') != 1
            or len(re.findall('^PASS[|]', log, re.M)) != size):
        raise RuntimeError('Incomplete ' + summary)


def regression(game, wd, engine, baseline, verbose):
    probes = {'base': base_probe(game), 'night': (ROOT/'night/input.gd').read_text(encoding='utf8'),
              'menus': (ROOT/'night/menus.gd').read_text(encoding='utf8')}
    names = ['base'] if baseline else ['base', 'night', 'menus']
    for key in names:
        data = probes[key].encode()
        (game / ('qa_' + key + '.gd')).write_bytes(data)
        print('PROBE', key, digest(data))
    for key in (['base'] if baseline else ['base', 'night', *STEPS]):
        stem = 'menus' if key in STEPS else key
        log = execute(engine, wd, key, ['--path', str(game), '--script', 'res://qa_' + stem + '.gd',
                      '--', key, str(wd / 'preferences.json')], verbose)
        if key == 'base':
            exact(log, 'QA_DONE', 272)
            if 'BASELINE|144|failures=0' not in log.splitlines():
                raise RuntimeError('Incomplete historical subset')
        elif key == 'night':
            exact(log, 'NIGHT_DONE', 43)
        else:
            exact(log, 'MENU_DONE|' + key, STEPS[key])
    print('REGRESSION', 272 if baseline else 385, 'PASS')


def extra(game, wd, engine, hashes, verbose, exe=None):
    entries = {'assets': [], 'exclude': [], 'packed': exe is not None}
    for path in hashes:
        if Path(path).suffix not in {'.gd', '.tscn', '.tres', '.gdshader', '.png', '.jpg'}:
            continue
        excluded = path.startswith('tests/') or path == 'training/verify.gd'
        entries['exclude' if excluded else 'assets'].append('res://' + path)
    listing = wd / 'resources.json'
    listing.write_text(json.dumps(entries), encoding='utf8')
    script = wd / 'recheck.gd'
    shutil.copyfile(ROOT/'night/recheck.gd', script)
    print('PROBE extra', digest(script.read_bytes()))
    args = ['--quit-after', '20', '--script', str(script), '--', str(listing)]
    if exe is None:
        log = execute(engine, wd, 'extra', ['--path', str(game), *args], verbose)
    else:
        log = execute(exe, wd, 'packed', args, verbose)
        if 'PACK|' not in log and 'DUEL READY stage=LanternQuay external HUD=true' in log:
            print('EXTERNAL_SCRIPT_NOT_RUN: release entered main. Mount the same EXE with the editor runtime.')
            log = execute(engine, wd, 'mounted', ['--main-pack', str(exe), *args], verbose)
            if 'PACK|false|' not in log:
                raise RuntimeError('Expected editor runtime for EXE mount')
        elif 'PACK|true|true|true|' not in log:
            raise RuntimeError('Expected release template x86_64')
    passed = len(re.findall('^PASS[|]', log, re.M))
    failed = len(re.findall('^FAIL[|]', log, re.M))
    if (passed + failed != 26 or f'EXTRA_DONE|cases=26 failures={failed}' not in log.splitlines()
            or 'ERROR:' in log or 'WARNING:' in log):
        raise RuntimeError('Incomplete extra checks')
    return int(failed > 0)


def release(game, wd, engine, hashes, verbose):
    templates = wd / 'editor_data/export_templates' / TEMPLATES.name
    templates.mkdir(parents=True, exist_ok=True)
    for filename in ['version.txt', 'windows_release_x86_64.exe', 'windows_release_x86_64_console.exe']:
        shutil.copyfile(TEMPLATES / filename, templates / filename)
    print('TEMPLATE', TEMPLATES.name, digest((templates / 'windows_release_x86_64.exe').read_bytes()))
    out = wd / 'isolated'
    out.mkdir()
    exe = out / 'NightCheck.exe'
    execute(engine, wd, 'export', ['--path', str(game), '--export-release', 'Win64', str(exe)])
    if not exe.is_file() or len(list(out.iterdir())) != 1:
        raise RuntimeError('Expected a self-contained release')
    binary = exe.read_bytes()
    pe = int.from_bytes(binary[60:64], 'little')
    if binary[:2] != b'MZ' or binary[pe:pe+6] != b'PE\x00\x00\x64\x86' or binary[-4:] != b'GDPC':
        raise RuntimeError('Expected Win64 PE with embedded Godot PCK')
    print('WIN64 EMBEDDED', len(binary), digest(binary))
    del binary
    # No project, editor, external packs or test scripts beside the EXE at boot.
    log = execute(exe, out, 'boot', ['--quit-after', '5'], verbose)
    if 'DUEL READY stage=LanternQuay external HUD=true' not in log:
        raise RuntimeError('Missing production main scene ready message')
    return extra(game, out, engine, hashes, verbose, exe)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('--only', choices=['regression', 'extra', 'export'])
    ap.add_argument('--verbose', action='store_true')
    args = ap.parse_args()
    src = args.source.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix='NightExternal-') as tmp:
        wd = Path(tmp)
        game = wd / 'game'
        shutil.copytree(src, game, ignore=shutil.ignore_patterns('.godot'))
        hashes = manifest(game)
        if hashes != manifest(src):
            raise RuntimeError('Source changed during copy')
        fingerprint = digest(json.dumps(hashes, sort_keys=True, separators=(',', ':')).encode())
        baseline = fingerprint == BASELINE
        print('SNAPSHOT', fingerprint, len(hashes), 'a98dc15' if baseline else 'candidate')
        for key in FILES:
            if key in hashes:
                print(key, hashes[key])
        if baseline and args.only in ('extra', 'export'):
            ap.error('Candidate-only checks require the integrated modules')
        if not baseline and set(FILES) - hashes.keys():
            raise RuntimeError('Unknown or incomplete candidate')
        engine = wd / ENGINE.name
        shutil.copyfile(ENGINE, engine)
        (wd / '_sc_').touch()
        print('ENGINE', subprocess.check_output([str(engine), '--headless', '--version'],
              creationflags=subprocess.CREATE_NO_WINDOW, timeout=20, encoding='utf8').strip())
        execute(engine, wd, 'import', ['--path', str(game), '--import'])
        status = 0
        if args.only == 'export':
            status = release(game, wd, engine, hashes, args.verbose)
        else:
            if args.only != 'extra':
                regression(game, wd, engine, baseline, args.verbose)
            if not baseline and args.only != 'regression':
                status = extra(game, wd, engine, hashes, args.verbose)
        if hashes != manifest(src):
            raise RuntimeError('Source changed during run')
        print('SOURCE_UNCHANGED')
        return status


if __name__ == '__main__':
    raise SystemExit(main())
