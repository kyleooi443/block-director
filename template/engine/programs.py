"""Finds Blender, Chrome and ffmpeg on macOS, Windows and Linux, and draws pages with Chrome.

To use another copy, set BLENDER, CHROME or FFMPEG to the full path of the program. Edge and Chromium draw the same way as Chrome.
"""
import contextlib, functools, glob, os, pathlib, shutil, subprocess, sys, time

if hasattr(sys.stdout, "reconfigure"):   # Windows gives a pipe an old encoding, in which some names and signs cannot be printed
    sys.stdout.reconfigure(encoding="utf-8")

TITLE = {"BLENDER": "Blender 5.2", "CHROME": "Google Chrome (or Edge or Chromium)", "FFMPEG": "ffmpeg"}
NAMES = {"BLENDER": ("blender",), "CHROME": ("google-chrome", "google-chrome-stable", "microsoft-edge", "microsoft-edge-stable", "chromium", "chromium-browser"),
         "FFMPEG": ("ffmpeg",)}
PLACES = {
    "darwin": {"BLENDER": ("/Applications/Blender.app/Contents/MacOS/Blender", "~/Applications/Blender.app/Contents/MacOS/Blender"),
               "CHROME": [f"{root}/{app}.app/Contents/MacOS/{app}" for app in ("Google Chrome", "Microsoft Edge", "Chromium") for root in ("/Applications", "~/Applications")],
               "FFMPEG": ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/opt/local/bin/ffmpeg")},
    "win32": {"BLENDER": ("$ProgramFiles/Blender Foundation/Blender 5.2/blender.exe",),
              "CHROME": [f"{root}/{app}" for app in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe") for root in ("$ProgramFiles", "${ProgramFiles(x86)}", "$LOCALAPPDATA")],
              "FFMPEG": ("$LOCALAPPDATA/Microsoft/WinGet/Links/ffmpeg.exe", "$ProgramFiles/WinGet/Links/ffmpeg.exe", "$ProgramData/chocolatey/bin/ffmpeg.exe", "C:/ffmpeg/bin/ffmpeg.exe")},
    "linux": {"BLENDER": ("~/blender-5.2*/blender", "~/Downloads/blender-5.2*/blender", "/opt/blender-5.2*/blender"), "CHROME": (), "FFMPEG": ()}}


def look(what):
    """The path of a program, or None."""
    usual = [p for place in PLACES.get(sys.platform, PLACES["linux"])[what] for p in sorted(glob.glob(os.path.expanduser(os.path.expandvars(place))), reverse=True)]
    # Ubuntu's Chromium is a Snap, which cannot open files in the temporary folder
    named = [p for p in map(shutil.which, NAMES[what]) if p and not ("chromium" in p and os.path.exists("/snap/bin/chromium"))]
    return next(iter(named + usual if what == "FFMPEG" else usual + named), None)


@functools.lru_cache(None)
def find(what):
    own = os.environ.get(what)
    path = shutil.which(os.path.expanduser(own)) if own else look(what)
    if not path:
        sys.exit(f"{what} is set to {own}, but there is no program at that place." if own else
                 f"{TITLE[what]} was not found. Install it, or set the environment variable {what} to the full path of the program.")
    return path


def ffmpeg():
    """Makes sure that "ffmpeg" and "ffprobe" can be called by name."""
    os.environ["PATH"] = os.path.dirname(os.path.abspath(find("FFMPEG"))) + os.pathsep + os.environ.get("PATH", "")
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        sys.exit("ffprobe was not found. It comes with ffmpeg and must be in the same folder.")


def url(path):
    return pathlib.Path(os.path.abspath(path)).as_uri()


def draw(html, out, w, h, profile, *flags):
    """Draws a page with Chrome into the picture out."""
    base, ext = os.path.splitext(os.path.abspath(out))
    src, part = base + ".html", base + ".part" + ext
    with open(src, "w", encoding="utf-8") as f:
        f.write(html)
    cmd = [find("CHROME"), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--use-mock-keychain", "--no-first-run", "--user-data-dir=" + os.path.abspath(profile),
           "--force-device-scale-factor=1", f"--window-size={w},{h}", *flags, "--screenshot=" + part, url(src)]
    if os.path.exists(part):
        os.remove(part)
    for _ in range(2):   # a browser that is still closing can swallow the next call
        subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        end = time.time() + 5
        while time.time() < end:   # on Windows the browser may come back before the picture is whole
            try:
                with open(part, "rb") as f:
                    whole = f.read().endswith((b"IEND\xaeB`\x82", b"\xff\xd9"))
                if whole:
                    os.replace(part, out)
                    with contextlib.suppress(PermissionError):
                        os.remove(src)
                    return
            except (FileNotFoundError, PermissionError):   # not there yet, or Windows says that the browser still holds it
                pass
            time.sleep(0.1)
    sys.exit(f"The browser drew no picture. Run this to see why:\n{subprocess.list2cmdline(cmd)}")
