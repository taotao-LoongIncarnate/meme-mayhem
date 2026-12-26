"""Create an original triangular prism with a 0.5 s vertical translation."""
import json
from pathlib import Path
import struct


def make_glb():
    data = bytearray()
    views, accessors = [], []

    def array(values, fmt, kind, **bounds):
        offset = len(data)
        data.extend(struct.pack(f"<{len(values)}{fmt}", *values))
        views.append(dict(buffer=0, byteOffset=offset, byteLength=len(data)-offset))
        data.extend(bytes(-len(data) % 4))
        accessors.append(dict(bufferView=len(views)-1, type=kind,
                              componentType=5126 if fmt == "f" else 5123,
                              count=len(values)//(3 if kind == "VEC3" else 1), **bounds))
        return len(accessors)-1

    pos = array([x for z in (-0.25, 0.25) for p in
                 [(-0.5, 0, z), (0.5, 0, z), (0, 1, z)] for x in p],
                "f", "VEC3", min=[-0.5, 0, -0.25], max=[0.5, 1, 0.25])
    idx = array([0, 2, 1, 3, 4, 5, 0, 1, 4, 0, 4, 3,
                 1, 2, 5, 1, 5, 4, 2, 0, 3, 2, 3, 5], "H", "SCALAR")
    times = array([0, 0.25, 0.5], "f", "SCALAR", min=[0], max=[0.5])
    moves = array([0, 0, 0, 0, 0.25, 0, 0, 0, 0], "f", "VEC3")
    doc = {
        "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "ProbeRoot", "children": [1]}, {"name": "Prism", "mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": pos}, "indices": idx, "material": 0}]}],
        "materials": [{"name": "Jade", "pbrMetallicRoughness": {
            "baseColorFactor": [0.04, 0.64, 0.48, 1], "metallicFactor": 0.1}}],
        "animations": [{"name": "Lift", "samplers": [{"input": times, "output": moves}],
                        "channels": [{"sampler": 0, "target": {"node": 1, "path": "translation"}}]}],
        "buffers": [{"byteLength": len(data)}], "bufferViews": views, "accessors": accessors,
    }
    meta = json.dumps(doc, separators=(",", ":")).encode()
    meta += b" " * (-len(meta) % 4)
    return (struct.pack("<4sII", b"glTF", 2, 28+len(meta)+len(data))
            + struct.pack("<I4s", len(meta), b"JSON") + meta
            + struct.pack("<I4s", len(data), b"BIN\0") + data)


if __name__ == "__main__":
    Path(__file__).with_name("probe.glb").write_bytes(make_glb())
