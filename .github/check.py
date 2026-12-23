"""Makes a small film without textures and without rendering, to see that every step runs on this system: python3 .github/check.py

It needs Blender 5.2, Chrome, ffmpeg and a voice, and a folder library/polyhaven, which may be empty. Blender draws nothing here.
"""
import atexit, glob, json, os, shutil, subprocess, sys, tempfile
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(REPO, "template", "engine"))
import programs

tmp = tempfile.mkdtemp()
FILM = os.path.join(tmp, "a film's é")   # a space, a quote and an accent, as in real folder names


def run(*cmd, fails=False):
    done = subprocess.run([sys.executable, *cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    print(">", *cmd, "\n" + done.stdout, flush=True)
    assert (done.returncode != 0) == fails, f"exit code {done.returncode}"
    return done.stdout


def pixels(path):
    """Width, height and the opacity of every pixel."""
    size = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout
    w, h = map(int, size.strip().strip(",").split(","))
    return w, h, subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "rgba", "-"], stdin=subprocess.DEVNULL, capture_output=True, check=True).stdout[3::4]


for what in programs.TITLE:
    print(what, programs.find(what))
programs.ffmpeg()
run(os.path.join(REPO, "scripts", "new_film.py"), FILM, "Test · é")
os.chdir(FILM)
run("run.py", "nonsense", fails=True)
run("run.py", "voice", "nonsense", fails=True)
run("run.py", "act")

problems = []   # of the voice: the other steps do not need it, so they are still tried
atexit.register(lambda: print("VOICE:", *problems or ["no problems"], sep="\n"))   # last, so that it is always in the part of the output that GitHub shows
if "NO VOICE" in run("run.py", "voice", "scratch"):
    problems.append("no voice")
    text = os.path.join(tmp, "say.txt")
    with open(text, "w", encoding="utf-8") as f:
        f.write("Here, a beard costs money.")
    wav, ps = os.path.join(tmp, "say.wav"), ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass"]
    for cmd in {"win32": (ps + ["-File", "engine/marks.ps1", text, wav],
                          ps + ["-Command", "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices() | % { $_.VoiceInfo.Name + ' ' + $_.VoiceInfo.Culture.Name + ' ' + $_.Enabled }"]),
                "darwin": (["audio/marks", "Here, a beard costs money.", wav], ["sh", "-c", "sw_vers; say -v '?' | grep Samantha"])}.get(sys.platform, ()):
        done = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
        problems.append(f"{cmd[-1][:40]} gave code {done.returncode}: {done.stdout[:500]} {done.stderr[:700]}")
with open("audio/vo.json") as f:
    voice = json.load(f)
print(voice["words"])
times = [t for _, t in voice["words"]]
assert times == sorted(times) and times[-1] < voice["length"]
line, (pause, _) = [t for w, t in voice["words"][:14]], voice["quiet"][0]   # the words of the first sentence must lie about where their letters are
assert "estimate" in voice or all(abs((t - line[0]) / (pause - line[0]) - i / 14) < 0.2 for i, t in enumerate(line)), "the word times do not follow the text"
shutil.copyfile("audio/vo/scratch.wav", "audio/vo/take.wav")
run("run.py", "voice", "align", "take.wav", fails="estimate" in voice)
with open("audio/vo.json") as f:
    after = json.load(f)
moved = [(w, a, b) for a, (w, b) in zip(times, after["words"]) if abs(a - b) >= 0.15]
if "estimate" not in voice:   # a word after a mark must start where a pause in the sound ends
    said = voice["words"]
    late = [(said[k][0], said[k][1]) for k in range(1, len(said)) if said[k - 1][0][-1] in ",.?!" and min(abs(said[k][1] - end) for _, end in after["quiet"]) > 0.2]
    if late:
        problems.append(f"words that do not start after a pause: {late}, pauses {after['quiet']}")
if moved:
    problems.append(f"align moved words of the same recording: {moved}, pauses {after['quiet']}")

run("run.py", "animatic", "timing")
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=540x960", "-frames:v", "1", "gray.jpg"], stdin=subprocess.DEVNULL, check=True)
for name in "weathered_planks wood_planks_grey hinoki_planks dirt_floor clay_plaster beige_wall_001 rough_linen sakura_bark".split():   # stand-ins for the photos
    os.makedirs(f"assets/polyhaven/tex/{name}", exist_ok=True)
    for kind in ("Diffuse", "nor_gl", "Rough"):
        shutil.copyfile("gray.jpg", f"assets/polyhaven/tex/{name}/{name}_{kind}_2k.jpg")
assert "FAULTS 0" in run("run.py", "check")
run("engine/decals.py")
with open("animatic/timing.json") as f:
    frames = json.load(f)["frames"]
os.makedirs("animatic/frames")
for f in range(frames):
    shutil.copyfile("gray.jpg", f"animatic/frames/{f:05d}.jpg")
run("run.py", "animatic", "cut")
run("run.py", "sound")
shutil.copytree("animatic/frames", "film/half")
assert "FLASHES 0" in run("run.py", "scan", "half")

for path in sorted(glob.glob("animatic/caps/0*.png")):
    w, h, seen = pixels(path)
    ink = [i for i, a in enumerate(seen) if a > 200]
    rows, cols = [i // w for i in ink], [i % w for i in ink]
    assert (w, h) == (1080, 400) and ink and min(rows) > 20 and max(rows) < 380 and min(cols) > 5 and max(cols) < 1074, f"{path} is empty or cut off"
run("engine/thumbnail.py", "thumb.png", "A LONG LINE ONE", "LINE TWO", "", "gray.jpg:0")
assert pixels("thumb.png")[:2] == (1080, 1920)
run(os.path.join(REPO, "scripts", "brand_card.py"), "brand.py", "card.jpg")
os.chdir(REPO)
shutil.rmtree(tmp, ignore_errors=True)
print("ALL STEPS RAN on", sys.platform)
if problems:
    sys.exit("but the voice has problems")
