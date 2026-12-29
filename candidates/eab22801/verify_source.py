"""Read-only retake02 source receipt. Python 3.11+. Does not launch a game or editor."""
from pathlib import Path
import base64
import hashlib
import json
import re
import stat

BASE = Path(__file__).resolve().parent
PIN = 'eab22801856c7a8cdaafb219cc49625ebf85996c5d700eefb9b6413a5215c2cc'
INDEX = 'd18dcafe025229b6e4604cc3e1990c00b9cc9354a82049c73af91a7b1339cc3e'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify():
    root = BASE/'game'
    require(root.resolve()==root and root.is_dir(), 'game root')
    require(digest(BASE/'manifest.json')==PIN and digest(BASE/'intake.json')==INDEX, 'receipt')
    receipt=json.loads((BASE/'intake.json').read_bytes())
    require(receipt['qa_fingerprint']==PIN, 'QA pin')
    expected=json.loads((BASE/'manifest.json').read_bytes())
    require(digest(BASE/'game.sha256')==receipt['sha256_list'] and
            digest(BASE/'files.tsv')==receipt['sha256_table'], 'lists')
    found={}
    sizes={}
    folders={p.as_posix() for name in expected for p in Path(name).parents}
    for path in root.rglob('*'):
        name=path.relative_to(root).as_posix()
        info=path.lstat()
        require(path.resolve()==path and not path.is_symlink() and
                not getattr(info,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT, name)
        if path.is_dir():
            require(name in folders, 'unexpected directory '+name)
            continue
        require(path.is_file() and name in expected, name)
        sizes[name]=info.st_size
        found[name]=digest(path)
        require(found[name]==expected[name], 'content '+name)
    require(found==expected and len(found)==141 and sum(sizes.values())==20799220, 'inventory')
    canonical=json.dumps(found,sort_keys=True,separators=(',',':')).encode('utf8')
    require(hashlib.sha256(canonical).hexdigest()==PIN, 'canonical SHA-256')
    for group in ['components','fonts']:
        for name,sha in receipt[group].items():
            require(found[name]==sha,name)
    for name in found:
        if name.endswith('.import'):
            require(name[:-7] in found and ('source_file="res://'+name[:-7]+'"') in (root/name).read_text('utf8'),name)
        if name.endswith('.uid'):
            require(name[:-4] in found,name)
    project=(root/'project.godot').read_text('utf8')
    for key in ('run/max_fps=60','window/vsync/vsync_mode=1','common/physics_ticks_per_second=60','theme/custom="res://fonts/game_theme.tres"'):
        require(key in project.splitlines(),key)
    for weight in ['Medium','Bold','Black']:
        text=(root/'fonts'/('QuayArenaSC-'+weight+'.tres')).read_text('utf8')
        content=re.search(r'data = PackedByteArray\("([^"]+)"\)',text)
        require(content and 'allow_system_fallback = false' in text and
                base64.b64decode(content.group(1),validate=True).startswith(b'\0\1\0\0'),weight)
    print('PASS retake02 141 files, 20799220 bytes, 5 component locks, 10 font files')
    print(PIN)


if __name__=='__main__':
    verify()
