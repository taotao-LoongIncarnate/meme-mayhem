"""14 v4 only. Sample skin containment of every nail vertex in GLB space."""
from collections import defaultdict
from echo_board import turn, Model, HERE, json


def hits(q, a, b, c):
    projected = turn(a, b, c)
    if abs(projected) < 1e-11:
        return None
    v = turn(a, b, q) / projected
    u = turn(c, a, q) / projected
    if u >= 0 and v >= 0 and u + v <= 1:
        return a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])


def check(m, skin, nails):
    p, n = m.mesh(skin), m.mesh(nails)
    labels = n.components()
    grid = defaultdict(list)
    for i in range(n.count):
        q = n.point(i)
        grid[(int(q[0]//4), int(q[1]//4))].append((i, q))
    rs = defaultdict(list)
    for tr in p.triangles():
        if min(p.pos[3*j+1] for j in tr) > .962:
            continue
        tri = [p.point(i) for i in tr]
        xx, yy, _ = zip(*tri)
        for x in range(int(min(xx)//4), int(max(xx)//4)+1):
            for y in range(int(min(yy)//4), int(max(yy)//4)+1):
                for i, q in grid.get((x, y), []):
                    z = hits(q, *tri)
                    if z is not None:
                        rs[i].append(z)
    for root in sorted(set(labels)):
        vals = []
        for i, label in enumerate(labels):
            if root != label:
                continue
            pts = sorted(set(round(t, 7) for t in rs[i]))
            q = n.point(i)
            if len(pts)%2 == 0 and pts:
                vals.append((sum(x < q[2] for x in pts)%2 == 1, i))
        yield {"nail_mesh": nails, "skin_mesh": skin, "first": root,
               "sampled": len(vals), "inside": sum(b for b, i in vals),
               "inside_example": next((i for b, i in vals if b), None),
               "outside_example": next((i for b, i in vals if not b), None)}


if __name__ == "__main__":
    m = Model("14")
    r = {"input": m.stamp, "nails": [*check(m, 20, 21), *check(m, 23, 24)]}
    m.finish()
    print([q["inside"] for q in r["nails"]])
    (HERE/"14_nails_27ca69d0.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
