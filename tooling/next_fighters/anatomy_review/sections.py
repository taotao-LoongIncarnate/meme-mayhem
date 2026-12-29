"""Orthogonal section plots from the fixed GLB snapshots. Never edits images.

At most one GLB part and a single small RGB diagram are held at once.
Only diagnostic 2D contours of the already-authored hands and props.
"""
from inspect_glb import Model, HERE, json
from echo_board import dot, norm, cross, sub, slice_triangle, loc
from math import sqrt
from PIL import Image, ImageDraw, ImageFont
import sys

I, J, K = (1,0,0), (0,1,0), (0,0,1)
Q = sqrt(.5)
fg = "#e88945"
ink = "#143349"
pal = "#0b7385"
hot = "#bb355e"
gold = "#b88611"
violet = "#795aba"
black = "#172535"
grey = "#889cac"


def axes(a, b, c, at=(0,0,0)):
    def xf(pt):
        p = sub(pt, at)
        return dot(p, a), dot(p, b), dot(p, c)
    return xf


def echo_skin(i):
    if 8680 <= i < 8940 or 10165 <= i < 10425:
        return pal
    if 9860 <= i < 10050 or 11985 <= i < 12145:
        return hot
    for j in range(4):
        if (8940+230*j <= i < 9130+230*j or 10425+390*j <= i < 10735+390*j):
            return (fg, violet, fg, violet)[j]


def oath_skin(i):
    for j in range(4):
        if 8609+j*493 <= i < 8890+j*493:
            return (fg, violet, fg, violet)[j]
    if 10581 <= i < 10823:
        return hot
    if 10823 <= i < 10963:
        return gold


def table(i):
    return ink if 19080 <= i < 19416 else None


def red(i):
    if 7378 <= i < 9821:
        return ink
    if 12037 <= i < 12751:
        return hot


def constant(color):
    return lambda i: color


def cases():
    B = norm((11.2,-23.45,-.74))
    A = norm((23.45,11.2,0))
    D = cross(B,A)
    yield ("04", "04_lead", [(16,0,constant(ink)),(17,0,constant(hot))],
           axes(B,A,D,(335.8,1530.8,-123.0)), [-1.1, 25.4, 51.8, 77.8],
           (-40,105,-95,28), "Finger planes through the four nails")
    yield ("04", "04_web", [(16,0,constant(ink)),(17,0,constant(hot))],
           axes(A,B,D,(335.8,1530.8,-123.0)), [5.5,16.5,31.5,46.5],
           (-32,108,-95,28), "Across the fingers from tip to knuckle")
    yield ("04", "04_trail",[(14,0,constant(ink)),(15,0,constant(hot))],
           axes(J,I,K), [1000.5,1022.5,1046.5,1060.5],
           (-465,-280,185,322), "Trailing fingers to palm")
    yield ("14", "14_right", [(20,0,constant(ink)),(21,0,constant(hot))],
           axes(I,J,K), [-550.2,-515.9,-472.2,-418.0],
           (730,885,-154,-27), "Right fingertips through nail centres")
    yield ("14", "14_left", [(23,0,constant(ink)),(24,0,constant(hot))],
           axes(I,J,K), [582.8,548.2,502.9,450.4],
           (760,900,-124,-7), "Left fingertips through nail centres")
    yield ("02", "02_plate", [(23,0,constant(ink)),(33,0,constant(fg)),(34,0,constant(hot))],
           axes(K,I,J), [605.8,571.5,539.2,504.2],
           (-263,-80,928,1097), "Right hand and platter")
    yield ("02", "02_plate_l", [(23,0,constant(ink)),(35,0,constant(fg)),(36,0,constant(hot))],
           axes(K,I,J), [610.3,574.1,542.1,507.4],
           (80,263,928,1097), "Left hand and platter")
    yield ("E11","echo_grip", [(0,1,lambda i: ink if i>=2414 else None),
           (0,2,table),(0,4,lambda i: ink if 5993<=i<6161 else None),(0,0,echo_skin)],
           loc, [26.094,-.042,-24.913,-52.615],
           (-192,-48,-74,58), "Board U | primary fingertip planes")
    yield ("E11","echo_open", [(0,0,echo_skin)],
           axes((-Q,-Q,0),(-Q,Q,0),K), [-113.5,-96.5,-85.5,-69.5],
           (1140,1320,-14,117), "Across open hand | wrist towards tips")
    yield ("E11","echo_open_palm", [(0,0,echo_skin)],
           axes(K,(-Q,Q,0),(-Q,-Q,0)), [32.5,41.5,49.5,56.5],
           (1145,1330,-205,35), "Open hand | depth from back to palm")
    yield ("O11","oath_fist", [(0,6,lambda i: pal if 14521<=i else None),(0,0,oath_skin)],
           axes((-Q,Q,0),(Q,Q,0),K), [1486.5,1440.5,1393.5,1346.5],
           (-150,71,-77,200), "Across fist | index to little finger")
    yield ("O11","oath_thumb", [(0,6,lambda i: pal if 14521<=i else None),(0,0,oath_skin)],
           axes((Q,Q,0),(-Q,Q,0),K), [-33.5,-17.5,-7.5,4.5],
           (1300,1553,-70,204), "Thumb pad and fingers | four planes")
    yield ("O11","oath_red", [(0,6,red),(0,5,lambda i: grey if 10904<=i<=12750 else None)],
           axes(J,I,K), [831.5,900.5,965.5,1020.5],
           (830,1360,-180,370), "Red glove shell | thumb and spring")


def make(case):
    name, stem, parts, xf, levels, bounds, title = case
    m = Model(name)
    sha = m.stamp["sha256"]
    x0, x1, y0, y1 = bounds
    w, h = 396, 296
    scale = min((w-34)/(x1-x0), (h-36)/(y1-y0))
    out = Image.new("RGB",(2*w,2*h+54),"white")
    pen = ImageDraw.Draw(out)
    def note(x,y,text,color=black):
        pen.text((x,y),text,fill=color,font=ImageFont.load_default(size=14))
    note(15,7, title + "     " + name + " / " + sha[:12])
    note(15,28, "Axes in GLB x 1000   |   original triangle intersections   |   grid 20", pal)
    for k, v in enumerate(levels):
        x = w*(k%2)
        y = h*(k//2)+54
        note(x+18, y+2, "plane " + str(v))
        for u in range(20*(int(x0//20)+1),int(x1),20):
            px = x+17+(u-x0)*scale
            pen.line((px,y+24,px,y+24+(y1-y0)*scale),fill="#e0e9ef")
        for u in range(20*(int(y0//20)+1),int(y1),20):
            py = y+24+(y1-u)*scale
            pen.line((x+17,py,x+17+(x1-x0)*scale,py),fill="#e0e9ef")
    for index, prim, col in parts:
        part = m.mesh(index,prim)
        from array import array
        coords = array("f")
        for i in range(part.count):
            coords.extend(xf(part.point(i)))
        for a,b,c in part.triangles():
            color = col(a)
            if color is None:
                continue
            a, b, c = 3*a, 3*b, 3*c
            lo, hi = min(coords[a],coords[b],coords[c]), max(coords[a],coords[b],coords[c])
            if lo > max(levels) or hi < min(levels):
                continue
            for k,v in enumerate(levels):
                if not lo <= v < hi:
                    continue
                pts = slice_triangle([coords[j:j+3] for j in (a,b,c)],0,v)
                if len(pts) != 2:
                    continue
                if any(not (x0<=q[1]<=x1 and y0<=q[2]<=y1) for q in pts):
                    # Clip segments to the viewport, including long plate triangles.
                    keep = True
                    for ax, bound, sign in ((1,x0,1),(1,x1,-1),(2,y0,1),(2,y1,-1)):
                        da,db = ((pt[ax]-bound)*sign for pt in pts)
                        if da<0 and db<0:
                            keep=False
                            break
                        if (da<0) != (db<0):
                            pts[int(db<0)] = [r+(s-r)*da/(da-db) for r,s in zip(*pts)]
                    if not keep:
                        continue
                x = w*(k%2)+17
                y = h*(k//2)+78
                pen.line([(x+(u-x0)*scale,y+(y1-z)*scale) for _,u,z in pts],fill=color,width=2)
        del coords, part
    m.finish()
    dst = HERE / (stem+'_'+sha[:8]+'.png')
    out.save(dst)
    print(dst.name)


if __name__=='__main__':
    for item in cases():
        if item[1] in sys.argv[1:]:
            make(item)
