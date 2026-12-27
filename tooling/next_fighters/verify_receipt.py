"""Read-only, no third-party dependencies. Check the staged Echo / 02 handoff."""
from pathlib import Path
import ast
import hashlib
import json
import math
import re
import struct
import sys

if not __debug__:
    raise SystemExit("Do not use -O")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ECHO = ROOT / "art/playable/echo"
YU = ROOT / "art/maquette_refinements/02"


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def glb(path, role=None):
    with path.open("rb") as f:
        sig, version, size, n, kind = struct.unpack("<4sIII4s", f.read(20))
        assert (sig, version, kind) == (b"glTF", 2, b"JSON") and size == path.stat().st_size and n < 2**24
        doc = json.loads(f.read(n))
        length, tag = struct.unpack("<I4s", f.read(8))
        base = f.tell()
        assert base + length == size and tag == b"BIN\0" and not doc.get("animations")
        assert len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0]
        assert all("bufferView" in image and "uri" not in image for image in doc.get("images", []))
        assert not any("audio" in ext.lower() for ext in doc.get("extensionsUsed", []))

        def values(index):
            a = doc["accessors"][index]
            view = doc["bufferViews"][a["bufferView"]]
            fmt = struct.Struct("<" + {5121:"B",5123:"H",5126:"f"}[a["componentType"]] * 4)
            stride = view.get("byteStride", fmt.size)
            offset = view.get("byteOffset", 0) + a.get("byteOffset", 0)
            assert a["type"] == "VEC4" and not a.get("sparse") and 0 < fmt.size <= stride <= 256
            assert offset+(a["count"]-1)*stride+fmt.size <= length
            for first in range(0, a["count"], 1024):
                count = min(1024, a["count"] - first)
                f.seek(base+offset+first*stride)
                raw = f.read((count-1)*stride+fmt.size)
                for i in range(count):
                    yield fmt.unpack_from(raw, i*stride)

        if role:
            bones = read(HERE/"rig"/(role+".json"))["bones"]
            skin, = doc["skins"]
            nodes = doc["nodes"]
            ix = {nodes[j]["name"]:j for j in skin["joints"]}
            assert ix.keys() == bones.keys() and len(skin["joints"]) == 45
            for key, b in bones.items():
                if b["parent"]:
                    assert ix[key] in nodes[ix[b["parent"]]]["children"]
            assert all(node.get("skin") == 0 for node in nodes if "mesh" in node)
        else:
            assert not doc.get("skins")
        triangles = vertices = 0
        prims = [q for mesh in doc["meshes"] for q in mesh["primitives"]]
        for q in prims:
            count = doc["accessors"][q["indices"]]["count"]
            assert count % 3 == 0 and q.get("mode", 4) == 4 and not q.get("targets")
            triangles += count//3
            if role:
                a = q["attributes"]
                assert "COLOR_0" in a and "WEIGHTS_1" not in a
                points = doc["accessors"][a["POSITION"]]["count"]
                vertices += points
                assert all(doc["accessors"][a[k]]["count"] == points for k in ("WEIGHTS_0","JOINTS_0"))
                for joints, weights in zip(values(a["JOINTS_0"]),values(a["WEIGHTS_0"]),strict=True):
                    assert max(joints) < 45 and min(weights) >= 0 and math.isclose(sum(weights),1,abs_tol=1e-5)
        return len(doc["meshes"]),len(doc["materials"]),triangles,vertices,len(prims)


def main():
    manifest = read(HERE/"receipt-echo-02.json")
    for rel, h in manifest["received"].items():
        f = ROOT/rel
        assert f.resolve() == f and ROOT in f.parents and f.is_file() and sha(f) == h, rel
        if f.suffix == ".py" or f.name.endswith(".py.source"):
            ast.parse(f.read_text("utf-8-sig"))
    for rel, h in manifest["inputs"].items():
        assert sha(ROOT/rel) == h, rel
    for r in ("echo", "oath"):
        b = read(HERE/"rig"/(r+".json"))
        assert b["role"] == r and len(b["bones"]) == 45
    report = read(ECHO/"audit.json")
    assert sha(ECHO/"echo.glb") == report["sha256"] == "d887dacd58e6b92e5db7802a4678099d12308bb25353e607af1bd0b98ced1a8d"
    assert glb(ECHO/"echo.glb","echo") == (1,7,127248,77383,7)
    assert len(report["live_motion.json"]) == 15 and len(read(ECHO/"live_motion.json")) == 15
    assert set(read(ECHO/"contact.json")) == {"282","894"}
    assert sha(HERE/"motion/fighter_motion.gd").upper() in (ECHO/"STABLE.md").read_text("utf8")
    static = read(YU/"validation.json")
    assert static["native"] == static["imported_glb"] and static["static"] and static["original_files_match"]
    assert not any(static[k] for k in ("actions","nla_tracks","drivers","armatures","sounds","shape_keys","sequence_strips"))
    assert glb(YU/"YuTao.glb")[:3] == (45,38,1195546)
    for name, h in static["sha256"].items():
        assert sha(YU/name) == h, name
    for name, h in static["reference_sha256"].items():
        assert sha(ROOT/"art/maquettes/yu"/name) == h, name
    for name, h in static["concept_sha256"].items():
        assert sha(ROOT/"art/concepts"/name) == h, name
    print("PASS",len(manifest["received"]),"files +",len(manifest["inputs"]),"inputs")
    print("Echo 45 bones / 77383 vertices / 127248 triangles; YuTao static 1195546 triangles")
    print("No Blender launch, rendering, runtime integration or package verification.")


if __name__ == "__main__":
    main()
