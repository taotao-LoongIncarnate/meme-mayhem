"""Read-only inspection of the selected GLBs. CPython standard library only.

No asset imports, writes outside this directory, external glTF resources,
GPU, Blender, or animation. Only accepts the known layouts of the samples.
Coordinates in this script are GLB bind/static positions x 1000.
"""
from array import array
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from struct import unpack
import json
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]
WT = Path.home() / ".codex/worktrees"
ART = BASE / "art"
STAT = ART / "maquette_refinements"
MODELS = {
    "O11": WT / "8e98" / BASE.name / "art/playable/oath_v11/oath.glb",
    "E11": WT / "6a40" / BASE.name / "art/playable/echo_v11/echo.glb",
    "O": ART / "playable/oath/oath.glb",
    "E": ART / "playable/echo/echo.glb",
    "04": STAT / "face_audit/04/ready/Bolt.glb",
    "14": STAT / "14/v4/Ronaldo.glb",
    "02": STAT / "02/YuTao.glb",
    "61": STAT / "face_audit/61/revised/Einstein.glb",
}

# Only the listed asset layouts have been inspected. Re-map parts and planes
# before using a different revision, even for a file with the same name.
SNAPSHOTS = {
    "O11": "d295dc1783dea563e79d9a889ccc8e637962d5a26dc324dd8bb784707b922de0",
    "E11": "103a78bbd58aacb0fab29b93772a35de122f763ab731f6b7762c63c8d706c8b5",
    "O": "65610c876e5c0e489269d95d767ad1dac0d265d51d2b0fd368ee5fddf57cfc04",
    "E": "d887dacd58e6b92e5db7802a4678099d12308bb25353e607af1bd0b98ced1a8d",
    "04": "3a026064f8b492985c38f777cae15f3d67bb2e17e903b71079e21e220eb57f26",
    "14": "27ca69d089a5b64d9ecf7e4758f093840e708d197a193d3bdd6c420b4311159b",
    "02": "48c2a3f64aca0092d1c13d1716308c2d596042cd477405a94bc3453f9246e3ac",
    "61": "1ab1deed1a90666ca3c5e79e55b35c17d91b7c0de8f6e4548c9730d1d07168c7",
}


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def stamp(path):
    st = path.stat()
    lock = digest(path)
    if path.stat().st_mtime_ns != st.st_mtime_ns:
        raise RuntimeError("input changed")
    return {"sha256": lock, "bytes": st.st_size,
            "utc": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat()}


class Model:
    def __init__(self, key):
        self.key = key
        self.path = MODELS[key]
        self.stamp = stamp(self.path)
        if self.stamp["sha256"] != SNAPSHOTS[key]:
            raise ValueError(f"{key} changed. Re-identify regions for the new revision first.")
        with self.path.open("rb") as stream:
            magic, version, size, count, chunk = unpack("<4sIII4s", stream.read(20))
            assert magic == b"glTF" and version == 2 and size == self.stamp["bytes"]
            assert chunk == b"JSON" and count < 1024 * 1024
            self.j = j = json.loads(stream.read(count))
            binsize, kind = unpack("<I4s", stream.read(8))
            self.offset = stream.tell()
            assert kind == b"BIN\x00" and self.offset + binsize <= size
        self.nodes = {n["mesh"]: n for n in j["nodes"] if "mesh" in n}
        roots = j["scenes"][j.get("scene", 0)]["nodes"]
        parents = {child: node for node in j["nodes"] for child in node.get("children", [])}
        for ix, node in enumerate(j["nodes"]):
            if "mesh" in node:
                assert not any(key in node for key in ("matrix", "rotation", "scale", "weights"))
                if ix not in roots:
                    assert not any(key in parents[ix] for key in ("matrix", "rotation", "scale", "translation"))
        self.joints = []
        if j.get("skins"):
            self.joints = [j["nodes"][x]["name"] for x in j["skins"][0]["joints"]]

    def accessor(self, i):
        a = self.j["accessors"][i]
        buf = self.j["bufferViews"][a["bufferView"]]
        assert not a.get("sparse") and buf["buffer"] == 0 and not a.get("normalized")
        n = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        fmt = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[a["componentType"]]
        data = array(fmt)
        assert buf.get("byteStride", n * data.itemsize) == n * data.itemsize
        assert n * a["count"] * data.itemsize < 4 * 1024 * 1024
        assert sys.byteorder == "little"
        with self.path.open("rb") as f:
            f.seek(self.offset + buf.get("byteOffset", 0) + a.get("byteOffset", 0))
            data.fromfile(f, a["count"] * n)
        return data

    def mesh(self, index=0, prim=0):
        p = self.j["meshes"][index]["primitives"][prim]
        assert p.get("mode", 4) == 4
        offset = self.nodes[index].get("translation", (0, 0, 0))
        return Part(self, p, offset)

    def finish(self):
        if digest(self.path) != self.stamp["sha256"]:
            raise RuntimeError("asset changed while reading")


class Part:
    def __init__(self, model, prim, offset):
        self.model = model
        self.a = prim["attributes"]
        self.pos = model.accessor(self.a["POSITION"])
        self.count = len(self.pos) // 3
        self.off = offset
        self.idx = model.accessor(prim["indices"])
        self.m = prim["material"]

    def point(self, i):
        j = 3 * i
        return ((self.pos[j] + self.off[0]) * 1000, (self.pos[j+1] + self.off[1]) * 1000,
                (self.pos[j+2] + self.off[2]) * 1000)

    def triangles(self):
        stream = iter(self.idx)
        yield from zip(stream, stream, stream)

    def components(self):
        # Use original indices. Duplicated vertices at UV/shading seams are
        # intentionally not welded. Groups are for addressing, not QA verdicts.
        parent = array("I", range(self.count))

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for a, b, c in self.triangles():
            i, j, k = root(a), root(b), root(c)
            parent[i] = parent[j] = parent[k] = min(i, j, k)
        return array("I", (root(i) for i in range(self.count)))

    def components_summary(self, threshold):
        comp = self.components()
        joints = self.model.accessor(self.a["JOINTS_0"])
        weights = self.model.accessor(self.a["WEIGHTS_0"])
        box = {}
        for i, label in enumerate(comp):
            p = self.point(i)
            if abs(p[0]) < threshold:
                continue
            lo, hi, bones = box.setdefault(label, (list(p), list(p), Counter()))
            for j in range(3):
                lo[j], hi[j] = min(lo[j], p[j]), max(hi[j], p[j])
            dom = max(range(4*i, 4*i+4), key=weights.__getitem__)
            bones[self.model.joints[joints[dom]]] += 1
        for label, (lo, hi, bones) in box.items():
            if sum(bones.values()) >= 14:
                print(self.m, label, sum(bones.values()), " ".join(str(round(x, 1)) for x in lo + hi),
                      ",".join(b+":"+str(n) for b, n in bones.most_common(3)))

    def region_hash(self, side, threshold):
        h, n = sha256(), 0
        ix = self.idx
        pos = self.pos
        for i in range(0, len(ix), 3):
            a, b, c = 3*ix[i], 3*ix[i+1], 3*ix[i+2]
            if max(pos[a]*side, pos[b]*side, pos[c]*side) > threshold:
                for j in (a, b, c):
                    h.update(pos[j:j+3].tobytes())
                n += 1
        return n, h.hexdigest()


def hands(model, verbose):
    threshold = .68 if model.key.startswith("E") else .875
    print(model.key, model.stamp)
    for i in range(len(model.j["meshes"][0]["primitives"])):
        part = model.mesh(0, i)
        for side in (-1, 1):
            n, code = part.region_hash(side, threshold)
            if n:
                print(part.m, "L" if side > 0 else "R", n, code)
        if verbose:
            part.components_summary(threshold * 1000)
    model.finish()


if __name__ == "__main__":
    for key in sys.argv[2:]:
        hands(Model(key), sys.argv[1] == "groups")
