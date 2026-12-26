"""Verify the frozen game and movebook. Run only against a fresh, private copy."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

QA = Path(__file__).resolve().parent
DATA = QA.parent / "data"
GAME_HASH = "f0d3fa29ca93f572fe39089c9a449bd8fd3cb5986517225e4a942af617828b30"
DATA_HASHES = {
    "moves.json": "b74a01f9af15d8e32cc2820875b8e38d1b69705a3cd82c22ee39dd44eacae3da",
    "controls.json": "475535c31975d44c021de6ff575055bfa50eb8c1eb31f8e0cf5b2e377f3f0e91",
}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_source(root):
    files = {p.relative_to(root).as_posix(): digest(p)
             for p in root.rglob("*")
             if ".godot" not in p.relative_to(root).parts and p.is_file()}
    fp = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    print("source", len(files), fp, flush=True)
    if len(files) != 104 or fp != GAME_HASH:
        raise ValueError("Wrong game snapshot. Check source bytes, line endings and extra files.")
    for name, expected in DATA_HASHES.items():
        if digest(DATA / name) != expected:
            raise ValueError("Unexpected data bytes: " + name)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--godot", type=Path, help="Run the complete suite on an isolated copy")
    mode.add_argument("--check-only", action="store_true", help="Read and verify source and data hashes only")
    parser.add_argument("--out", type=Path, help="New directory outside the game and movebook")
    args = parser.parse_args()
    src = args.game.resolve(strict=True)
    verify_source(src)
    if args.check_only:
        if args.out:
            parser.error("--check-only does not create an output directory")
        for name, expected in DATA_HASHES.items():
            print(name, "SHA256", expected)
        print("HASHES ONLY: no input tests run")
        return
    binary = args.godot.resolve(strict=True)
    if sys.flags.optimize or os.environ.get("PYTHONOPTIMIZE"):
        raise ValueError("Run without optimization so Python assertions are enabled.")
    work = args.out.resolve() if args.out else Path(tempfile.gettempdir()).resolve()
    if any(work.is_relative_to(p) for p in (src, QA.parent)):
        raise ValueError("Use an independent output directory")
    if args.out:
        work.mkdir(parents=True, exist_ok=False)
    else:
        work = Path(tempfile.mkdtemp(prefix="movebook-", dir=work))
    print("Work:", work, flush=True)
    project = work / "game"
    shutil.copytree(src, project, ignore=shutil.ignore_patterns(".godot"))
    verify_source(project)
    tools = work / "engine"
    tools.mkdir()
    if binary.name.lower().endswith("_console.exe"):
        launcher = binary
        binary = binary.with_name(binary.stem[:-8] + ".exe")
    else:
        launcher = binary.with_name(binary.stem + "_console.exe")
    shutil.copy2(binary, tools / binary.name)
    if os.name == "nt" and launcher.is_file():
        shutil.copy2(launcher, tools / launcher.name)
    else:
        launcher = binary
    (tools / "_sc_").touch()
    env = os.environ.copy()
    env.update(TEMP=str(work), TMP=str(work), TMPDIR=str(work), OMP_NUM_THREADS="1")
    def run(label, options, markers=()):
        log = work / (label + ".log")
        cmd = [str(tools / launcher.name), "--headless", "--audio-driver", "Dummy",
               "--single-threaded-scene", "--max-fps", "60", "--path", str(project),
               "--log-file", str(log), *options]
        result = subprocess.run(cmd, cwd=work, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=360)
        (work / (label + ".stdout")).write_bytes(result.stdout)
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        full = text + "\n" + result.stdout.decode("utf-8", errors="replace")
        if (result.returncode or not text or any(x not in text for x in markers)
                or any(x in full for x in ("ERROR:", "WARNING:", "FAIL ", "SCRIPT ERROR"))):
            raise RuntimeError("Check " + str(log) + " and the corresponding stdout")
        print(label, "PASS", *markers, flush=True)
    run("import", ["--import"])
    verify_source(project)
    def test(name, script, *markers):
        run(name, ["--quit-after", "300", "--script", str(script), "--",
                   str(DATA), str(work), str(QA)], markers)
    test("verify", QA / "verify.gd", "CONDITIONS 114",
         "MOVEBOOK moves=59 runs=750 turns=375 key_errors=0 failures=0")
    subprocess.run([sys.executable, "-B", "-X", "utf8", str(QA / "check.py"), str(work)],
                   check=True, env=env, cwd=work)
    test("independent", QA / "independent.gd", "Independent checks=85 lessons=11 errors=0", "INDEPENDENT PASS")
    test("training", project / "training/verify.gd", "TRAINING checks=1440 failures=0")
    test("controls", project / "tests/local_controls.gd", "INPUT cases=260 failures=0")
    test("throw", project / "tests/throw_symmetry.gd", "THROW_SYMMETRY cases=664 failures=0")
    test("cross", project / "tests/cross_facing.gd", "CROSS pairs=1242 cases=1340 failures=0")
    test("ninth", project / "tests/ninth_lifetime.gd", "NINTH cases=360", "failures=0")
    test("chords", project / "tests/charged_chords.gd", "CHORD cases=215 failures=0")
    verify_source(project)
    verify_source(src)
    print("PASS MOVEBOOK", GAME_HASH[:8])

if __name__ == "__main__":
    main()
