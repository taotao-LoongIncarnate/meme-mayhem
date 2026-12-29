"""Trace low-memory probe lines through fixed cross-sections.

The intervals are directional chords, NOT signed minimum distances.
Only complete, even boundary pairs are used for overlap measurements.
"""
from inspect_glb import Model, HERE, json
from sections import cases, fg, violet, hot, pal, ink
from echo_board import slice_triangle, blend
from array import array
from collections import defaultdict
import sys


def lines(case, coords):
    name, stem, parts, xf, levels, bounds, title = case
    m = Model(name)
    by_level = {level:defaultdict(list) for level in levels}
    for index, prim, col in parts:
        part = m.mesh(index,prim)
        xyz = array("d")
        for i in range(part.count):
            xyz.extend(xf(part.point(i)))
        low, high = min(levels), max(levels)
        for a,b,c in part.triangles():
            tint = col(a)
            if tint is None:
                continue
            a,b,c = 3*a,3*b,3*c
            lo, hi = min(xyz[a],xyz[b],xyz[c]), max(xyz[a],xyz[b],xyz[c])
            if lo > high or hi < low:
                continue
            for level in levels:
                if not lo <= level <= hi:
                    continue
                seg = slice_triangle([xyz[j:j+3] for j in (a,b,c)],0,level)
                if len(seg) == 2:
                    by_level[level][tint].append(seg)
        del part, xyz
    result = []
    for level, groups in by_level.items():
        for pos in coords:
            row = {"plane":level, "line":pos}
            for tint, segs in groups.items():
                rays = sorted(blend(a,b,(pos-a[1])/(b[1]-a[1]))[2]
                              for a,b in segs if (a[1] > pos) != (b[1] > pos))
                if rays:
                    row[tint]=[round(x, 4) for x in rays]
            result.append(row)
    m.finish()
    return result, m.stamp


def read_fist(rows):
    for cut in sorted(set(row["plane"] for row in rows)):
        for color in (fg,violet):
            best = None
            for row in rows:
                if row["plane"] != cut or hot not in row or color not in row:
                    continue
                if len(row[hot]) != 2 or len(row[color]) != 2:
                    continue
                a,b = row[hot]
                c,d = row[color]
                ov = min(b,d)-max(a,c)
                if not best or ov > best[0]:
                    best = (round(ov,3), row)
            if best:
                print(cut, color, best)


def read_plate(rows):
    for cut in sorted(set(row["plane"] for row in rows)):
        under, over = [], []
        for row in rows:
            if row["plane"] != cut or ink not in row or fg not in row:
                continue
            if len(row[ink]) != 2 or len(row[fg]) not in (2,4):
                continue
            a, b = row[ink]
            c = (a+b)/2
            for lo,hi in zip(row[fg][::2],row[fg][1::2]):
                if hi < c:
                    under.append((round(a-hi,3),row["line"]))
                if lo > c:
                    over.append((round(lo-b,3),row["line"]))
        print(cut, "selected bottom/top", min(under,default=None), min(over,default=None))


def run(stem):
    case = next(c for c in cases() if c[1] == stem)
    coords = {
        "04_web": [0.1,13.0,26.1,39.,52.1,65.,78.1],
        "oath_fist": [x+.13 for x in range(-50,21,1)],
        "02_plate": [x+.13 for x in range(-237,-105)],
        "02_plate_l": [x+.13 for x in range(105,237)],
    }[stem]
    rows, source = lines(case,coords)
    if stem == "04_web":
        for row in rows:
            print(row)
    elif stem == "oath_fist":
        read_fist(rows)
    else:
        read_plate(rows)
    dest=HERE/(stem+"_"+source["sha256"][:8]+"_lines.json")
    dest.write_text(json.dumps({"input":source,"plane":stem,"lines":rows},
                               separators=(",",":")),encoding="utf-8")


if __name__ == "__main__":
    for s in sys.argv[1:]:
        run(s)
