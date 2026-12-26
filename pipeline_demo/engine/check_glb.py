"""Probe a standalone GLB using the actual Godot editor import and scene loader."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LOCAL_GODOT = (Path.home() / "AppData/Local/Programs/Godot/4.8-stable"
               / "Godot_v4.8-stable_win64_console.exe")


def godot(exe, work, *args):
    result = subprocess.run(
        [exe, "--headless", "--path", str(work), *args], cwd=work,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
        errors="replace", timeout=180, check=False)
    if result.returncode or "ERROR:" in result.stdout:
        raise RuntimeError(f"Godot {args} exited {result.returncode}\n{result.stdout}")
    for line in result.stdout.splitlines():
        if "WARNING:" in line:
            print(line, file=sys.stderr)
    return result.stdout


def inspect(args):
    src = (args.file or HERE / "probe.glb").resolve(strict=True)
    if src.suffix.lower() != ".glb" or not src.is_file():
        raise ValueError("Expected a .glb file")
    runs = HERE / ".runs"
    runs.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=runs) as temp:
        work = Path(temp)
        for name in ("project.godot", "check_glb.gd"):
            shutil.copyfile(HERE / name, work / name)
        asset = work / "input.glb"
        shutil.copyfile(src, asset)
        with asset.open("rb") as stream:
            digest = hashlib.sha256()
            for block in iter(lambda: stream.read(1048576), b""):
                digest.update(block)
        godot(args.godot, work, "--import")
        if not (work / "input.glb.import").is_file():
            raise RuntimeError("Godot did not create import metadata")
        extra = ["--", "sample_lift"] if args.file is None else []
        if args.sample_bones:
            if not (args.file and args.require_animation):
                raise ValueError("--sample-bones requires a file and --require-animation")
            extra = ["--", "sample_bones", args.require_animation, *args.sample_bones]
        godot(args.godot, work, "--script", "res://check_glb.gd", *extra)
        report = json.loads((work / "report.json").read_text(encoding="utf-8"))
    report.update(file=src.name, sha256=digest.hexdigest())
    errors = report["errors"]
    if not report["version"].startswith("4."):
        errors.append("Expected Godot 4")
    if args.require_rig and not report["bound_meshes"]:
        errors.append("No weighted mesh with skeleton and skin binds")
    clips = {a["name"]: a for a in report["animations"] if a["tracks"] and a["seconds"] > 0}
    if args.require_animation and args.require_animation not in clips:
        errors.append("Missing animation with tracks: " + args.require_animation)
    if args.file is None:
        if (report["meshes"] != 1 or report["triangles"] != 8 or len(report["materials"]) != 1
                or not all(math.isclose(a, b, abs_tol=1e-5) for a, b in zip(report["size"], (1, 1, .5)))
                or "Lift" not in clips or not math.isclose(clips["Lift"]["seconds"], .5, abs_tol=1e-5)
                or len(report.get("lift_y", [])) != 3
                or not all(math.isclose(a, b, abs_tol=1e-5) for a, b in zip(report["lift_y"], (0, .25, 0)))):
            errors.append("Probe dimensions, geometry, material or animation mismatch")
    report["ok"] = not errors
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="Self-contained GLB (default: built-in probe)")
    parser.add_argument("--godot", default=os.getenv("GODOT4") or
                        (str(LOCAL_GODOT) if LOCAL_GODOT.exists() else "godot"))
    parser.add_argument("--require-rig", action="store_true")
    parser.add_argument("--require-animation", metavar="NAME")
    parser.add_argument("--sample-bones", nargs="+", metavar="BONE", help="Sample world poses at 60 Hz")
    try:
        sys.exit(inspect(parser.parse_args()))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"GLB check failed: {exc}", file=sys.stderr)
        sys.exit(1)
