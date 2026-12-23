"""Runs one engine script with the right program: python3 run.py <film|check|scan|voice|sound|animatic|act> [arguments]. See the top of each file in engine/."""
import os, re, subprocess, sys
ENGINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine")
sys.path.insert(0, ENGINE)
sys.dont_write_bytecode = True
import programs

DROP = {"film": r"Saved: |^(Fra:|Time:|$)", "numpy": r"^(Blender |$)"}


def main(what="", *args):
    if what not in ("film", "check", "scan", "voice", "sound", "animatic", "act"):
        sys.exit(f"unknown: {what}\n{__doc__}")
    script = os.path.join(ENGINE, what + ".py")
    if what in ("scan", "voice", "sound", "animatic"):
        programs.ffmpeg()
    if what == "animatic":
        return subprocess.run([sys.executable, script, *args]).returncode
    cmd = [programs.find("BLENDER"), "-b", "--factory-startup", "--python-exit-code", "1"]
    if what == "act":
        return subprocess.run(cmd + ["--python-use-system-env", "-P", script], stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONPATH": ENGINE}).returncode
    drop = re.compile(DROP["film" if what in ("film", "check") else "numpy"])   # scan, voice and sound run in Blender because its Python has numpy
    run = subprocess.Popen(cmd + ["-P", script, "--", *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    for line in run.stdout:
        if not drop.search(line.rstrip("\n")):
            print(line, end="", flush=True)
    return run.wait()


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
