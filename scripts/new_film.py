"""Starts a new film: python3 new_film.py <new folder> "<Title>" [brand.py]. With a brand file it is copied into the film. Downloads and installs nothing."""
import os, shutil, subprocess, sys
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(SKILL, "library")


def copy(src, dst):
    # cp -c makes copies that share their space on a Mac's disk
    if sys.platform != "darwin" or subprocess.run(["cp", "-c", "-R", src, dst], stderr=subprocess.DEVNULL).returncode:
        shutil.copytree(src, dst, dirs_exist_ok=True)


def main(folder="", title="", brand=""):
    if not (folder and title):
        sys.exit(__doc__)
    folder, brand = (p and os.path.abspath(os.path.expanduser(p)) for p in (folder, brand))
    if brand and not os.path.isfile(brand):
        sys.exit(f"No brand file at {brand}. Nothing was changed.")
    if os.path.lexists(folder):
        sys.exit(f"{folder} already exists. Nothing was changed.")
    if not os.path.isdir(os.path.join(LIB, "polyhaven")):
        sys.exit(f"library/polyhaven is missing: run {os.path.join(SKILL, 'scripts', 'get_textures.py')} first (81 MB, ask the user).")
    if not os.path.isdir(os.path.join(LIB, "sfx")):
        sys.exit("library/sfx is missing: copy the recordings back first.")
    shutil.copytree(os.path.join(SKILL, "template"), folder)
    if brand:
        shutil.copyfile(brand, os.path.join(folder, "brand.py"))
    os.chdir(folder)
    os.rename("gitignore", ".gitignore")
    os.makedirs(os.path.join("audio", "vo"))
    copy(os.path.join(LIB, "polyhaven"), os.path.join("assets", "polyhaven"))
    copy(os.path.join(LIB, "sfx"), os.path.join("audio", "sfx"))
    for name in ("shots.py", "PROGRESS.md"):
        with open(name, encoding="utf-8") as f:
            text = f.read()
        with open(name, "w", encoding="utf-8") as f:
            f.write(text.replace("000 · The Beard Token", title.replace("\\", "").replace('"', "'")))
    for script in ("shots.py", os.path.join("engine", "captions.py")):   # captions.py fails here, not later, when the brand file lacks a field
        if subprocess.run([sys.executable, script], stdout=subprocess.DEVNULL).returncode:
            sys.exit(f"{script} failed: see above.")
    sys.stdout.reconfigure(encoding="utf-8")
    python = "python" if sys.platform == "win32" else "python3"
    print("Created", folder)
    print("Next: cd there, then run one after the other:", *(f"  {python} run.py {step}" for step in ("voice scratch", "animatic timing", "film set yard", "film sheet yard")), sep="\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
