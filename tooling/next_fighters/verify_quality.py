"""Offline art checkpoint. Restoration only writes missing files to a separate Git export."""
import argparse
import hashlib
import shutil
import zipfile
from pathlib import Path

from verify_receipt import ROOT, HERE, read, sha, glb
from verify_oath import Page, check_native


def under(root, name):
    path = root/name
    assert name == path.relative_to(root).as_posix() and path.resolve() == path, name
    assert root in path.parents and not any(":" in part for part in name.split("/")), name
    return path


def check(root, entries, optional=False):
    missing = []
    for name, digest in entries.items():
        path = under(root, name)
        if optional and not path.exists():
            missing.append(name)
        else:
            assert path.is_file() and sha(path) == digest, name
    return missing


def restore(snapshot, target, pack):
    """Require a separate export containing the exact verified files. Never overwrite."""
    out = target.resolve(strict=True)
    assert out != ROOT and not (out/".git").exists(), "Use a separate Git export"
    assert sha(out/"tooling/next_fighters/archive-v1.json") == sha(HERE/"archive-v1.json")
    check(out, snapshot["git"])
    check(out, snapshot["dependencies"])
    local = snapshot["supplement"]
    old = snapshot["previous_native"]
    preview = snapshot["from_preview"]
    jobs = {**local, **old, **{n:snapshot["dependencies"][s] for n,s in preview.items()}}
    assert len(jobs) == 26
    check(pack.resolve(strict=True),local)
    for n in jobs:
        f = under(out,n)
        assert not f.exists() and not f.is_symlink(), n
    with zipfile.ZipFile(ROOT/snapshot["previous_zip"]) as archive:
        for n,digest in old.items():
            with archive.open(n) as stream:
                assert hashlib.file_digest(stream,"sha256").hexdigest() == digest, n
        for n in jobs:
            f = under(out,n)
            f.parent.mkdir(parents=True,exist_ok=True)
            if n in old:
                source = archive.open(n)
            else:
                source = (out/preview[n] if n in preview else pack/n).open("rb")
            with source, f.open("xb") as dest:
                shutil.copyfileobj(source,dest,256*1024)
            assert sha(f) == jobs[n], n
    print("Restored and hashed",len(local),"local +",len(old),"previous +",len(preview),"from Git previews")


def verify(snapshot, archive):
    git = snapshot["git"]
    deps = snapshot["dependencies"]
    check(ROOT,git)
    check(ROOT,deps)
    assert not (git.keys() & deps.keys())
    optional = {**snapshot["supplement"], **snapshot["previous_native"],
                **{n:deps[s] for n,s in snapshot["from_preview"].items()}}
    assert len(optional)==26 and not (optional.keys() & (git.keys() | deps.keys()))
    missing = check(ROOT,optional,archive)
    known = {**git,**deps,**optional}
    assert len(snapshot["static_ids"])==len(set(snapshot["static_ids"]))==18
    for key in snapshot["static_ids"]:
        record = read(ROOT/f"design/角色交接记录/{key}/美术验收.json")
        assert record["编号"]==key and record["状态"]=="通过" and not record["用户确认"]
    assert set(snapshot["refinements"]) == {"02","14"} <= set(snapshot["static_ids"])
    assert snapshot["refinements"]["14"] == "art/maquette_refinements/14/v3"
    for key, (prefix, stats) in {"02":("YuTao",(45,38,1195546)), "14":("Ronaldo",(39,32,594082))}.items():
        folder = snapshot["refinements"][key]
        d = ROOT/folder
        r = read(d/"validation.json")
        assert r["static"] and r["native"]==r["imported_glb"]
        assert tuple(r["native"][k] for k in ("meshes","materials","triangles")) == stats
        assert glb(d/(prefix+".glb"))[:3] == stats
        for n,h in r["sha256"].items():
            assert known[folder+"/"+n] == h,n
        for n,h in r["concept_sha256"].items():
            assert deps["art/concepts/"+n] == h
        if key=="14":
            assert r["no_actions_drivers_nla_skins_morphs_sounds"] and r["per_object_geometry_and_material_counts_match"]
            assert len(r["per_object"])==39 and not r["local_user_paths_found"]
            assert not any(obj[k] for obj in r["per_object"].values() for k in
                           ("zero_area","orientation_mismatches","nonmanifold_directed"))
        else:
            assert not any(r[k] for k in ("actions","nla_tracks","drivers","armatures","sounds","shape_keys","sequence_strips"))
            assert not any(r["native"][k] for k in ("hand_and_nail_intersections_with_dish_and_food",
                "nonadjacent_self_intersections_in_hand_and_nail_meshes","zero_area_hand_triangles"))
            distances = [x for hand in r["native"]["hands"].values() for x in hand["nearest_sample_to_dish_mm"].values()]
            assert (len(distances),min(distances),max(distances))==(10,0.116,0.171)
    for role,stats in [("oath",(1,7,105330,87359,7)), ("echo",(1,7,127248,77383,7))]:
        assert glb(ROOT/"art/playable"/role/(role+".glb"),role)==stats
    proof = read(HERE/"receipt-oath-v1.json")
    rows = read(HERE/"native-oath-echo.json")
    for i,role in enumerate(("oath","echo")):
        assert rows[i]["file"]==optional["art/playable/"+role+"/"+role+".blend"]
        assert rows[i+2]["file"]==proof["original_native"][role]
    if not missing:
        check_native(rows,proof)
    allowed = {ROOT/n for n in git.keys() | deps.keys()} | {HERE/"archive-v1.json"}
    page = Page(HERE/"quality.html",allowed)
    print("PASS",len(git),"art files +",len(deps),"fixed inputs,",len(page.targets),"page links")
    print("18 static originals incl. 02 and 14; two refinements. Two original fighter models, runtime pending.")
    print("Local omissions",len(missing),"/",len(optional))
    for n in missing:
        print("LOCAL",n)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--archive",action="store_true",help="Allow only manifest-listed local originals to be absent")
    modes.add_argument("--restore",type=Path,help="Target must be a fresh export of this checkpoint")
    args = parser.parse_args()
    doc = read(HERE/"archive-v1.json")
    if args.restore:
        restore(doc,args.restore,ROOT/doc["supplement_root"])
    else:
        verify(doc,args.archive)
