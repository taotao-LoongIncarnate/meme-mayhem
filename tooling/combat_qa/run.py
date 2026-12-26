"""Run independent Godot probes in a verified, disposable copy of game/."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
HOME = Path.home()
DEFAULT = HERE.parents[1] / "game"
GODOT = HOME / "AppData/Local/Programs/Godot/4.8-stable/Godot_v4.8-stable_win64_console.exe"


def manifest(path):
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(path.rglob("*")) if p.is_file() and ".godot" not in p.relative_to(path).parts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--editor", default=os.environ.get("GODOT4", str(GODOT)))
    parser.add_argument("--keep", action="store_true", help="Keep the snapshot for reruns")
    args = parser.parse_args()
    src = args.source.resolve(strict=True)
    if not (src / "combat/duel.gd").is_file():
        parser.error("Expected game/ with combat/duel.gd")
    temp = Path(tempfile.mkdtemp(prefix="DuelQA-"))
    game = temp / "game"
    try:
        shutil.copytree(src, game, ignore=shutil.ignore_patterns(".godot"))
        hashes = manifest(game)
        if hashes != manifest(src):
            raise RuntimeError("Source changed during copy. Run again.")
        identity = json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
        print("manifest", hashlib.sha256(identity).hexdigest(), "files", len(hashes))
        for key in ("combat/duel.gd", "combat/brain.gd", "main.gd", "visual/overlay.gd",
                    "INTERFACE.md", "stage/market.gd", "ui/hud.gd", "visual/body.gd"):
            print(key, hashes.get(key))
        if args.keep:
            print("Snapshot:", game)
        probe = game / "independent_qa.gd"
        shutil.copyfile(HERE / "probe.gd", probe)
        print("probe", hashlib.sha256(probe.read_bytes()).hexdigest())
        cmd = [args.editor, "--headless", "--path", str(game), "--log-file", str(temp / "qa.log")]
        def execute(options):
            proc = subprocess.run(cmd + options, cwd=game, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, timeout=120, encoding="utf-8", errors="replace")
            log = re.sub(r"\x1b\[[0-9;]*m", "", proc.stdout)
            if options != ["--import"] or proc.returncode or re.search(r"ERROR:|WARNING:", log):
                print(log, flush=True)
            else:
                print("CLEAN_IMPORT_OK", flush=True)
            if proc.returncode or re.search(r"ERROR:|WARNING:", log):
                raise RuntimeError(f"Godot execution failed ({proc.returncode})")
            return log
        execute(["--import"])
        output = execute(["--script", "res://independent_qa.gd"])
        summary = re.findall(r"^QA_DONE\|cases=(\d+) failures=(\d+)$", output, re.M)
        passed = len(re.findall(r"^PASS\|", output, re.M))
        failed = len(re.findall(r"^FAIL\|", output, re.M))
        if (summary != [(str(passed + failed), str(failed))] or passed + failed < 272
                or "BASELINE|144|" not in output):
            raise RuntimeError("Incomplete test run")
        if hashes != manifest(src):
            raise RuntimeError("Source changed during testing. Run again.")
        return int(failed > 0)
    finally:
        if not args.keep:
            shutil.rmtree(temp)


if __name__ == "__main__":
    raise SystemExit(main())
