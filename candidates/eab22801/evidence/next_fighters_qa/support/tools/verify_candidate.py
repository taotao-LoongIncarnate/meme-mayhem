"""Read-only check of a pinned source tree and, optionally, its exact Godot import."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct

from check_source import main as preflight, manifest_bytes
from freeze_retake import check, fingerprint, listing, verify_textures

PINNED = {
    'visual/fighter_motion.gd': '2feab2cf73e39054d9b36a46d7e6059ee5abc54ca4cf952b27ffc2ddc03b1a0a',
    'fighters/oath.glb': '65610c876e5c0e489269d95d767ad1dac0d265d51d2b0fd368ee5fddf57cfc04',
    'fighters/echo.glb': 'd887dacd58e6b92e5db7802a4678099d12308bb25353e607af1bd0b98ced1a8d',
    'visual/fighter_material.gd': '91a17b9746a2efe24cb5f27a8755464e321d6bf517030db962e9d9575c604cee',
    'visual/fighter_surface.gdshader': 'b73f0b630ceead663a0e39cefbe04932f8cf4ba83b7002eaf2870c942b0e8844',
}
BASE = 'f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30'


def digest(table):
    return sha256(manifest_bytes(table)).hexdigest()


def verify(args):
    source = args.source.resolve(strict=True)
    if args.base:
        check(digest(fingerprint(args.base)) == BASE, 'unexpected baseline')
    preflight(source, args.base)
    table = fingerprint(source)
    check(digest(table) == args.sha.lower(), 'unexpected source fingerprint')
    check(all(table.get(k) == v for k,v in PINNED.items()), 'stable GLBs or material V2 changed')
    for role,count in [('echo',127248),('oath',105330)]:
        buf = (source/'fighters'/(role+'.glb')).read_bytes()
        glb = json.loads(buf[20:20+struct.unpack_from('<I',buf,12)[0]])
        surfaces = [p for mesh in glb['meshes'] for p in mesh['primitives']]
        check(all(p.get('mode',4)==4 for p in surfaces), role+' triangle mode')
        total = sum(glb['accessors'][p['indices']]['count'] for p in surfaces)
        check(total==count*3,role+' triangle count')
        print(role,'triangles',count)
    print('MOTION',table['visual/fighter_motion.gd'])
    if args.imported:
        game = args.imported.resolve(strict=True)
        folder = game.parent
        check((folder/'manifest.json').read_bytes() == manifest_bytes(table), 'source manifest')
        check((folder/'game.sha256').read_bytes()==listing(table).encode(), 'source file list')
        cache = fingerprint(game)
        check(all(cache.get(k)==v for k,v in table.items()), 'source drift in imported copy')
        check((folder/'imported.sha256').read_bytes()==listing(cache).encode(), 'imported file list')
        textures = verify_textures(game)
        check((folder/'textures.tsv').read_bytes()==textures.encode(), 'cache mapping')
        check(len(textures.splitlines())==10, 'expected 2 scenes and 7 PNG imports')
        print('IMPORTED_LIST',sha256(listing(cache).encode()).hexdigest())
    print('VERIFIED',digest(table))


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--source',type=Path,required=True,help='pure game directory, without .godot')
    cli.add_argument('--sha',required=True,help='approved SHA256 of canonical manifest.json')
    cli.add_argument('--imported',type=Path,help='untouched snapshot game directory including .godot')
    cli.add_argument('--base',type=Path,help='archived f0d3fa29 game directory')
    verify(cli.parse_args())
