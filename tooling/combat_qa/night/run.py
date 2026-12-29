"""One local headless import and input-only replay on a fresh main/game copy."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2] / "game"
ENGINE = Path.home() / "AppData/Local/Programs/Godot/4.8-stable/Godot_v4.8-stable_win64.exe"


def fingerprint(directory):
    files = {f.relative_to(directory).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
             for f in directory.rglob("*") if f.is_file() and ".godot" not in f.relative_to(directory).parts}
    return hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def run():
    if not (SRC / "main.gd").is_file():
        raise RuntimeError("Expected main project game/ next to tooling/")
    with tempfile.TemporaryDirectory(prefix="DuelInputNight-") as work:
        wd = Path(work)
        game = wd / "game"
        shutil.copytree(SRC, game, ignore=shutil.ignore_patterns(".godot"))
        original = fingerprint(game)
        if original != fingerprint(SRC):
            raise RuntimeError("Source changed during copy")
        print("game", original)
        for name in ("main.gd", "combat/duel.gd", "INTERFACE.md"):
            print(name, hashlib.sha256((game / name).read_bytes()).hexdigest())
        script = game / "night_input.gd"
        shutil.copyfile(HERE / "input.gd", script)
        print("probe", hashlib.sha256(script.read_bytes()).hexdigest())
        # Godot self-contained mode keeps editor settings/cache next to this temporary binary.
        engine = wd / ENGINE.name
        shutil.copyfile(ENGINE, engine)
        (wd / "_sc_").touch()
        cmd = [str(engine), "--headless", "--max-fps", "60", "--single-threaded-scene", "--path", str(game)]
        for step, args in (("import", ["--import"]), ("input", ["--script", "res://night_input.gd"])):
            out = subprocess.run(cmd + ["--log-file", str(wd / (step + ".log"))] + args, cwd=game,
                                 encoding="utf8", errors="replace", stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, timeout=120, creationflags=subprocess.CREATE_NO_WINDOW)
            log = out.stdout
            error = out.returncode or "ERROR:" in log or "WARNING:" in log
            if step == "input" or error:
                print(log.strip(), flush=True)
            if error:
                raise RuntimeError(f"Godot {step} exited {out.returncode} with diagnostics")
            if step == "import":
                print("CLEAN_IMPORT_OK")
        if original != fingerprint(SRC) or "NIGHT_DONE|" not in log:
            raise RuntimeError("Source changed or incomplete probe")
        return int("FAIL|" in log)


if __name__ == "__main__":
    raise SystemExit(run())
