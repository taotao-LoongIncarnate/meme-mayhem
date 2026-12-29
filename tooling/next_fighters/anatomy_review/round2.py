"""Second review. Read only the specific December 27 GLBs below.

Fighter coordinates T = (-x+y)/sqrt(2), S = (x+y)/sqrt(2), Z = z.
Units: native GLB coordinate times 1000. No rig evaluation.
"""
from inspect_glb import Model, HERE, WT, BASE, STAT, MODELS, SNAPSHOTS, stamp, json
from sections import Q, K, I, J, axes, cases, make, pal, fg, hot, violet, gold, ink, grey, constant
from line_probe import lines, read_fist
from echo_board import norm, dot, sub, cross
from math import hypot

MODELS.update({
    "O12": WT / "8e98" / BASE.name / "art/playable/oath_v12/oath.glb",
    "04L": STAT / "04_hands/study/Study_L.glb",
    "04R": STAT / "04_hands/study/Study_R.glb",
})
SNAPSHOTS.update({
    "O12": "97c598228d99802befd2da2b48bb77d9e789fcff5ce2bfb5bf906096ae3855d3",
    "04L": "e52e7f66bc3dd92b0bd51be5a0080e28cc749f29f8ba7331f1758dd535b5dcee",
    "04R": "1675a72d9377a3ac98abf2f0c28553d3f65c84348422f8fe1096364731401407",
})
T,S = (-Q,Q,0), (Q,Q,0)
local = axes(T,S,K)
limits = [8609,9052,9495,9932,10370,10749]
names = ["index","middle","ring","little","thumb"]


def digit(i):
    for j in range(5):
        if limits[j] <= i < limits[j+1]:
            return j


def skin(i):
    j = digit(i)
    if j is not None:
        return (fg,violet,fg,violet,hot)[j]


def glove(i):
    if 14550 <= i < 15989:
        return pal


def fresh():
    for c in cases():
        if c[1] not in ("oath_fist", "oath_thumb"):
            continue
        yield ("O12", c[1], [(0,6,glove),(0,0,skin)], *c[3:])
    yield ("O12","oath_web",[(0,6,glove),(0,0,skin)], axes(K,T,S),
           [17.5,56.5,85.5,118.5], (1300,1553,-140,118), "Exposed fingers and glove | layers Z")
    a,b = norm((42.8,58.95,0)),norm((58.95,-42.8,-10.66))
    d = cross(b,a)
    yield ("04L","study_L",[(0,0,constant(ink)),(0,1,constant(hot))],
           axes(a,b,d,(351.07,1514.79,-125.39)), [1.5,7.5,14.5,21.5],
           (-60,145,-122,47), "04 left study | across the bent finger tips")
    yield ("04R","study_R",[(0,0,constant(ink)),(0,1,constant(hot))],
           axes(J,I,K), [993.5,1006.5,1017.5,1030.5],
           (-475,-282,180,341), "04 right study | trailing hand")


def comparison():
    m = Model("O12")
    for mat, label in ((0,digit),(6,glove)):
        part = m.mesh(0,mat)
        assert all(label(a)==label(b)==label(c) for a,b,c in part.triangles())
    for c in fresh():
        make(c)
    old_planes = next(fresh())
    rows,source = lines(old_planes, [x+.13 for x in range(-50,21)])
    read_fist(rows)
    for row in rows:
        if (row["plane"], row["line"]) in [(1486.5,-18.87),(1440.5,-20.87)]:
            print(row)
    m.finish()
    (HERE/"oath_fist_97c59822_lines.json").write_text(json.dumps({
        "input": source, "plane":"oath_fist", "lines":rows},separators=(",",":")),encoding="utf-8")


if __name__=="__main__":
    comparison()
