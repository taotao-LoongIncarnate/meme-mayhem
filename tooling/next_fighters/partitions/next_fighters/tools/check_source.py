"""Asset and release preflight. Read only, no engine start or render."""
from pathlib import Path
import argparse
import hashlib
import json
import struct


def manifest_bytes(files):
    """Use the exact JSON encoding shared by repository intake and independent QA."""
    return json.dumps(files,sort_keys=True,separators=(',',':')).encode('utf8')


def require(value, message):
    if not value:
        raise ValueError(message)


def glb(path, role):
    with path.open('rb') as stream:
        magic, version, size, length, kind = struct.unpack('<4sIII4s', stream.read(20))
        require((magic, version, kind) == (b'glTF', 2, b'JSON') and size == path.stat().st_size, str(path))
        data = json.loads(stream.read(length))
    nodes, skins = data["nodes"], data["skins"]
    require(len(skins) == 1, f"{role} requires a single skeleton")
    joints = {nodes[i]["name"].replace('_L', '.L').replace('_R', '.R') for i in skins[0]["joints"]}
    required = set('root pelvis spine chest neck head jaw pack_socket belt_socket'.split())
    required.update(name + suffix for name in
                    'clavicle upper_arm forearm hand palm_socket prop_socket glove fist_socket thigh shin foot toe eye lid brow hair thumb fingers'.split()
                    for suffix in ('.L', '.R'))
    require(not (required - joints), f"{role} missing {sorted(required - joints)}")
    require('inverseBindMatrices' in skins[0], f"{role} missing bind matrices")
    vertices = 0
    for node in nodes:
        if 'mesh' not in node:
            continue
        require(node.get('skin') == 0, f"{role} detached mesh")
        for surface in data["meshes"][node["mesh"]]["primitives"]:
            attrs = surface['attributes']
            counts = {data['accessors'][attrs[key]]['count'] for key in ('POSITION','NORMAL','JOINTS_0','WEIGHTS_0')}
            require(len(counts) == 1, f"{role} inconsistent skin")
            require('material' in surface, f"{role} unpainted surface")
            vertices += counts.pop()
    require(vertices, f"{role} empty model")
    for obj in data.get('buffers', []) + data.get('images', []):
        require('uri' not in obj or obj['uri'].startswith('data:'), f"{role} external files")
    print(role, 'joints', len(joints), 'vertices', vertices, 'materials', len(data["materials"]),
          'embedded images', len(data.get('images', [])))


def main(game, base):
    require(not (game/'.godot').exists(), "use clean source, omit .godot")
    for role in ('oath', 'echo'):
        glb(game/'fighters'/(role+'.glb'), role)
    for rel in ('visual/fighter_motion.gd','visual/fighter_material.gd','visual/fighter_surface.gdshader',
                'visual/guard_field.gd','visual/cast_shadow.gd','visual/cast_shadow.gdshader','visual/body.gd','ui/portraits.png','ui/portraits.png.import'):
        require((game/rel).stat().st_size, rel)
    project = (game/'project.godot').read_text('utf8')
    for flag in ('run/max_fps=60', 'window/vsync/vsync_mode=1','common/physics_ticks_per_second=60'):
        require(flag in project.splitlines(), flag)
    export = (game/'export_presets.cfg').read_text('utf8')
    require('export_filter="all_resources"' in export and 'exclude_filter="tests/*,training/verify.gd"' in export,
            "export preset changed")
    for script in game.rglob('*.gd'):
        if "tests" in script.relative_to(game).parts:
            continue
        text = script.read_text('utf8')
        for pattern in ('res://tests/', 'res://training/verify.gd','VSYNC_DISABLED','Engine.max_fps = 0'):
            require(pattern not in text, f'{script} includes {pattern}')
    files = {f.relative_to(game).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
             for f in game.rglob('*') if f.is_file()}
    portable=(game/"fonts").is_dir()
    if portable:
        for name in ('ui_fonts.gd','game_theme.tres','NOTICE.txt','OFL.txt','coverage.txt',
                     'QuayArenaSC-Bold.tres','QuayArenaSC-Medium.tres','QuayArenaSC-Black.tres'):
            require((game/'fonts'/name).stat().st_size>0,name)
        require('theme/custom="res://fonts/game_theme.tres"' in project,'missing offline theme')
        require('include_filter="fonts/*.txt"' in export,'export must include font license')
    if base:
        for name in ('combat/duel.gd','combat/brain.gd','input/local_controls.gd','visual/sound.gd'):
            require((game/name).read_bytes()==(base/name).read_bytes(),name)
        expected_project=(base/'project.godot').read_bytes()
        expected_export=(base/'export_presets.cfg').read_bytes()
        if portable:
            expected_project=expected_project.replace(b'[physics]',b'[gui]\ntheme/custom="res://fonts/game_theme.tres"\n\n[physics]')
            expected_export=expected_export.replace(b'include_filter=""',b'include_filter="fonts/*.txt"')
        require((game/'project.godot').read_bytes()==expected_project,'unexpected project settings')
        require((game/'export_presets.cfg').read_bytes()==expected_export,'unexpected export settings')
    listing = ''.join(f"{files[key]}  {key}\n" for key in sorted(files))
    print('SOURCE', len(files), hashlib.sha256(manifest_bytes(files)).hexdigest())
    print('LIST_FILE_ONLY', hashlib.sha256(listing.encode()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--game', type=Path, default=Path(__file__).resolve().parents[1]/'game')
    parser.add_argument('--base', type=Path)
    args = parser.parse_args()
    main(args.game, args.base)
