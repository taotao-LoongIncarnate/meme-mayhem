"""Audit a pose_trace JSON or compare it to the Godot replay report."""
import argparse
import csv
import json
import math
from pathlib import Path


def bone(actor, name):
    world = actor["skeletons"][0]["world"]
    return world[name if name in world else name.replace(".", "_")][3]


def delta(a, b):
    return [u-v for u, v in zip(a, b)]


def axis_clearance(a, b, p):
    line = delta(b, a)
    t = sum(x*y for x, y in zip(line, delta(p, a)))/sum(x*x for x in line)
    return math.dist(p,[x+max(0.,min(1.,t))*y for x,y in zip(a,line)])


def from_trace(path):
    for row in json.loads(path.read_bytes()):
        if row['step'] not in (281,282,283,594,617,685,894,1099):
            continue
        by_id = {a["id"]:a for a in row["actors"]}
        oath, echo = by_id["oath"], by_id["echo"]
        wrist, glove, tip = [bone(oath, x) for x in ('hand.L','glove.L','fist_socket.L')]
        chest, neck, palm = [bone(echo, x) for x in ('chest','neck','palm_socket.R')]
        lr = delta(bone(echo, 'upper_arm.L'),bone(echo,'upper_arm.R'))
        gaze = delta([(x+y)*.5 for x,y in zip(bone(echo,'eye.L'),bone(echo,'eye.R'))],bone(echo,'head'))
        yield dict(step=row["step"],mirror=int(row["mirror"]),
                   tip_past_neck=oath["face"]*(tip[0]-neck[0]),
                   coil_clearance=min(axis_clearance(wrist,glove,t) for t in (neck,chest)),
                   palm_past_chest=echo["face"]*(palm[0]-bone(oath,"chest")[0]),
                   front_chest=echo["face"]*lr[0]/math.hypot(*lr), front_face=gaze[2]/math.hypot(*gaze))


def audit(rows):
    seen=set()
    failures=0
    for row in rows:
        step,side=int(row["step"]),int(row["mirror"])
        if step not in (281,282,283,617,685,894,1099):
            continue
        seen.add((step,side))
        tip,clear,palm,front,face=[float(row[k]) for k in
            ('tip_past_neck','coil_clearance','palm_past_chest','front_chest','front_face')]
        if step in (281,282,283,1099):
            ok = tip<=.10 and clear>=.115 and (step!=282 or tip>=-.38)
            notes=f"tip_past_neck={tip:+.5f} coil_clearance={clear:.5f}"
        elif step==894:
            ok=front>=.22 and face>=.20
            notes=f"front_chest={front:.4f} face={face:.4f}"
        else:
            ok=-.41<=palm<=.12
            notes=f"palm_past_chest={palm:+.5f}"
        print(f'{step}/{side}', 'OK' if ok else 'FAIL', notes)
        failures+=not ok
    if len(seen)!=14: raise ValueError("incomplete capture")
    return failures


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument('file',type=Path)
    source=ap.parse_args().file
    if source.suffix=='.json':
        failed=audit(from_trace(source))
    else:
        with source.open(encoding='utf-8-sig') as csv_file:
            failed=audit(csv.DictReader(csv_file))
    raise SystemExit(int(failed>0))
