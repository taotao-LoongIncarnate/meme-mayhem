"""Bounded, static section measurements on the two Echo GLBs in the report.

Only the indices listed here are selected. Keep the original report when the
model changes. Re-identify the surfaces before updating the index map.
"""
from inspect_glb import Model, HERE, sha256, json
from struct import pack
from math import hypot


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def cross(a, b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def norm(a):
    d = hypot(*a)
    return tuple(x/d for x in a)


def blend(a, b, t):
    return tuple(x+t*(y-x) for x, y in zip(a, b))


def clip(poly, f):
    if not poly:
        return poly
    out, prev, d0 = [], poly[-1], f(poly[-1])
    for x in poly:
        d = f(x)
        if (d >= 0) != (d0 >= 0):
            out.append(blend(prev, x, d0/(d0-d)))
        if d >= 0:
            out.append(x)
        prev, d0 = x, d
    return out


def area(poly):
    return sum(hypot(*cross(sub(a, poly[0]), sub(b, poly[0]))) * .5
               for a, b in zip(poly[1:], poly[2:]))


def slice_triangle(tri, axis, level):
    edges = []
    for a, b in zip(tri, tri[1:]+tri[:1]):
        if (a[axis] >= level) != (b[axis] >= level):
            edges.append(blend(a, b, (level-a[axis])/(b[axis]-a[axis])))
    return edges


def rounded(pts):
    return [round(q, 5) for q in pts]


# Tablet axes recovered from large face triangles and long casing edges.
# The origin is a nearby point in the GLB frame x 1000.
N = norm((-.131344, .109145, .98531))
V = norm((.109145, .131344, 0.))
U = cross(V, N)
C = (885.75, 1027.5, 81.8)


def loc(a):
    p = sub(a, C)
    return tuple(dot(p, q) for q in (U, V, N))


def turn(a, b, p):
    return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])


def hull2(points):
    pts = sorted(set(points))
    def side(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and turn(h[-2], h[-1], p) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return side(pts) + side(reversed(pts))


def dist2(p, a, b):
    v = sub(b, a)
    d = dot(v, v)
    k = max(0., min(1., dot(sub(p, a), v)/d)) if d else 0
    q = blend(a, b, k)
    return hypot(p[0]-q[0], p[1]-q[1]), q, k


def edges(poly):
    return zip(poly, poly[1:]+poly[:1])


def faces(part, start, count):
    end = start + count
    points = [loc(part.point(i)) for i in range(start, end)]
    for tri in part.triangles():
        if start <= tri[0] < end:
            assert all(start <= i < end for i in tri)
            yield [points[i-start] for i in tri]


def trace_surface(part, start, count):
    key = sha256()
    key.update(part.pos[3*start:3*(start+count)].tobytes())
    for tr in part.triangles():
        if start <= tr[0] < start+count:
            assert all(start <= i < start+count for i in tr)
            key.update(pack("<3I", *(x-start for x in tr)))
    return key.hexdigest()


def casing(model):
    profiles = {}
    for pi, start in ((1, 2414), (2, 19080), (2, 19248), (4, 5993)):
        part = model.mesh(0, pi)
        points = [loc(part.point(i)) for i in range(start, start+168)]
        hull = hull2([tuple(round(v, 3) for v in p[1:]) for p in points])
        assert 8 <= len(hull) <= 24
        # Surface intersections across the grip must follow this profile
        # even though the corners at the outer left/right of the case round off.
        for level in (-85., -50., -22., 0., 25., 85.):
            worst = 0
            count = 0
            for tr in faces(part, start, 168):
                for pt in slice_triangle(tr, 0, level):
                    count += 1
                    worst = max(worst, min(dist2(pt[1:], a, b)[0] for a, b in edges(hull)))
            assert count and worst < .003, (pi, start, level, count, worst)
        profiles[str(start)] = hull
    return profiles


def measure(part, start, count, shells, sign):
    # In this contact strip the casing is a straight extrusion along U.
    # A projection onto V,N gives a conservative distance lower bound.
    # For separated triangles the closest point is a vertex-to-edge pair
    # in this projection. Halfspace clipping tests intersections separately.
    tris = list(faces(part, start, count))
    positive = sign > 0
    face = max(sign*p[1] for hull in shells.values() for p in hull)
    surface = min(sign*v[2] - face for tr in tris
                  for v in clip(tr, lambda p: p[1]+130))
    best = (float('inf'),)
    inside = 0.
    hit = []
    for key, h in shells.items():
        for tr in tris:
            assert max(abs(p[0]) for p in tr) <= 85
            # Restrict to the bottom half of the profile only for closest-
            # point evaluation. Test penetration against the complete hull.
            section = tr
            for a, b in edges(h):
                section = clip(section, lambda p: turn(a, b, p[1:]))
                if not section:
                    break
            if section:
                inside += area(section)
                hit.extend(section)
                best = (0., key, rounded(section[0]), rounded(section[0][1:]))
            if best[0] == 0:
                continue
            for a, b in edges(h):
                if min(a[0], b[0]) >= 0:
                    continue
                for p in tr:
                    d, q, _ = dist2(p[1:], a, b)
                    if d < best[0]:
                        best = d, key, rounded(p), rounded(q)
                if a[0] < 0:
                    for p, q in edges(tr):
                        d, _, t = dist2(a, p[1:], q[1:])
                        if d < best[0]:
                            best = d, key, rounded(blend(p, q, t)), rounded(a)
    def gap_band(limit):
        patch = 0.
        for tr in tris:
            poly = clip(tr, lambda p: p[1]+130)
            poly = clip(poly, lambda p: limit+face-sign*p[2])
            patch += area(poly)
        return round(patch, 3)
    wrap = [p for tr in tris for p in
            clip(clip(tr, lambda q: q[2]+.12), lambda q: 1.159-q[2])]
    return {"front" if positive else "back": round(surface, 4),
            "nearest": [round(best[0], 4), *best[1:]],
            "outer_side_gap": round(-144.488-max(p[1] for p in wrap), 4) if wrap else None,
            "crossing_area": round(inside, 3),
            "crossing_uvw_bounds": [[round(min(v), 3), round(max(v), 3)] for v in zip(*hit)],
            "flat_patch_0_0.5_1_2": [gap_band(t) for t in (0., .5, 1., 2.)]}


def dimensions(tris):
    return [(min(d), max(d)) for d in zip(*(p for t in tris for p in t))]


def aabb_gap(a, b):
    return hypot(*(max(0., x-w, z-y) for (x, y), (z, w) in zip(a, b)))


def details(model):
    for pi, start, end in ((2, 19416, 19704), (4, 6161, 7050), (6, 0, 154)):
        p = model.mesh(0, pi)
        c = p.components()
        members = {}
        for i in range(start, end):
            members.setdefault(c[i], []).append(loc(p.point(i)))
        for k, v in members.items():
            yield (pi, k), [(min(d), max(d)) for d in zip(*v)]


def analyze():
    model = Model("E11")
    base = Model("E")
    part = model.mesh(0, 0)
    orig = base.mesh(0, 0)
    shells = casing(model)
    extras = list(details(model))
    result = {"source": model.stamp, "old": base.stamp, "basis": [C,U,V,N],
              "shells": shells, "source_primitive_0": {}}
    for start, n in ([(i, 190) for i in (8940, 9170, 9400, 9630, 9860)] +
                     [(i, 310) for i in (10425, 10815, 11205, 11595)] + [(11985, 160)]):
        old = start + (1016 if start < 10000 else 976)
        code = trace_surface(part, start, n)
        row = {"count": n, "old_start": old, "xyz_faces": code,
               "identical": code == trace_surface(orig, old, n)}
        if start >= 10425:
            row.update(measure(part, start, n, shells, -1 if n == 160 else 1))
            bounds = dimensions(faces(part, start, n))
            d, group = min((aabb_gap(bounds, bb), g) for g, bb in extras)
            row["decoration_box_lower_bound"] = [round(d, 4), group]
        result["source_primitive_0"][start] = row
        print(start, row)
    model.finish()
    base.finish()
    dest = HERE / ("echo_contact_" + model.stamp["sha256"][:10] + ".json")
    dest.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    analyze()
