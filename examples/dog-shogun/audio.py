"""Sound of the film: the voice, real recordings on every action, room tone for each place and one music bed.

    <Blender's python, for numpy> audio.py      writes audio/mix.wav, audio/captions.srt and prints how far the voice stands above the rest

Run `animatic.py timing` and `animatic.py cut half` (or cut full) first: they make animatic/voice.wav. Sources and licences: assets/ASSETS.md.
A sound is placed by shot and by the action time inside the shot, the same numbers as in blocking.py, so it follows the cut.
"""
import json, os, re, subprocess, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shots import pace
RATE, SFX = 48000, os.path.join(HERE, "audio", "sfx")
K = json.load(open(os.path.join(HERE, "animatic", "timing.json")))
FPS, END = K["fps"], K["frames"] / K["fps"]
SHOT = {s["n"]: (s["f0"] / FPS, s["f1"] / FPS) for s in K["shots"]}
WATER, RIVER = "Bathtub_water_splashes.ogg", "Shallow_small_river_with_stony_riverbed.ogg"
# name: (file, from, seconds, speed, filter)
CUT = {
    "whoosh": ("storm.ogg", 12.9, 1.1, 2.6, "highpass=f=250"), "gust": ("storm.ogg", 64.3, 1.1, 1.4, "highpass=f=150"),
    "lick": ("dog.ogg", 36.0, 1.6, 1, "highpass=f=120"), "bite": ("dog.ogg", 37.75, 0.3, 0.8, "highpass=f=100"), "tail": ("dog.ogg", 0.85, 1.0, 1, ""),
    "sniff": ("dog.ogg", 4.82, 0.3, 1.2, "highpass=f=300"), "snort": ("dog.ogg", 48.65, 0.8, 1.1, "highpass=f=200"), "yawn": ("dog.ogg", 54.6, 2.4, 1.15, "highpass=f=90"),
    "shake": ("dog.ogg", 76.1, 0.9, 1, "highpass=f=150"), "whine": ("dog.ogg", 5.6, 1.3, 2.1, "highpass=f=150"),
    "coo": ("baby.ogg", 98.85, 1.0, 1, "highpass=f=150"), "giggle": ("baby.ogg", 104.6, 0.8, 1, "highpass=f=150"),
    "step": ("gravel.mp3", 0.26, 0.3, 1, ""), "step2": ("gravel.mp3", 1.31, 0.28, 1, ""), "paw": ("gravel.mp3", 0.83, 0.18, 1.5, ""), "shuffle": ("gravel.mp3", 4.6, 1.2, 1, ""),
    "wood": ("pole.ogg", 1.88, 0.2, 0.9, ""), "wood2": ("pole.ogg", 1.28, 0.25, 0.8, ""), "hammer": ("pole.ogg", 3.14, 0.2, 1, ""), "hammer2": ("pole.ogg", 0.09, 0.2, 1, ""),
    "knock": ("knock.ogg", 0.48, 0.5, 1, ""), "thud": ("thud.ogg", 0.0, 0.39, 1, ""), "slap": ("softbook.ogg", 3.9, 0.35, 1.1, ""), "pat": ("softbook.ogg", 2.86, 0.25, 1.2, ""),
    "paper": ("paper.ogg", 25.66, 0.75, 1, ""), "unroll": ("paper.ogg", 75.55, 2.2, 1.2, ""), "shaky": ("paper.ogg", 67.6, 1.0, 1.1, ""), "page": ("page.ogg", 1.15, 1.2, 1.3, ""), "rip": ("cutpaper.ogg", 1.66, 0.36, 1, ""),
    "cloth": ("paper.ogg", 57.85, 1.0, 0.7, "lowpass=f=2200"), "brush": ("pen.ogg", 17.8, 0.9, 1, "highpass=f=700"), "coin": ("coins2.ogg", 0.6, 0.7, 1, ""), "steel": ("clasp.ogg", 12.6, 0.6, 1.2, "highpass=f=900"),
    "creak": ("creak.ogg", 0.04, 1.05, 1, ""), "wheel": ("creak.ogg", 0.04, 1.05, 0.6, ""), "slop": (WATER, 6.55, 1.1, 1, ""), "plop": (WATER, 45.42, 0.3, 1, ""), "flap": (WATER, 17.05, 0.5, 1.3, ""),
    "cheer": ("hurray.ogg", 0.42, 2.2, 1, ""), "flare": ("fire.ogg", 4.0, 0.9, 1, "highpass=f=1200"), "note": ("koto.ogg", 26.05, 1.5, 0.75, ""),
}
# (shot, time of the action in the shot, sound, peak in dB). The voice peaks at -1.5.
CUES = [
    (1, 0.08, "whoosh", -9), (2, 0.0, "lick", -13), (3, 0.45, "lick", -16), (3, 0.7, "bite", -14),
    (4, 0.05, "paw", -17), (4, 0.25, "paw", -16), (4, 0.42, "paw", -15), (4, 0.58, "paw", -14), (4, 0.72, "paw", -13), (4, 0.85, "paw", -12), (4, 0.92, "whoosh", -15),
    (5, 0.3, "cloth", -24), (8, 0.5, "creak", -22), (6, 0.1, "brush", -17), (6, 0.55, "brush", -18), (7, 0.35, "knock", -8), (7, 0.35, "thud", -9),
    (10, 0.0, "shuffle", -17), (10, 0.3, "wood2", -11), (10, 0.52, "wood", -15), (11, 0.1, "brush", -15), (11, 0.6, "page", -18),
    (12, 0.2, "cloth", -17), (12, 0.42, "cloth", -17), (12, 0.64, "cloth", -17), (12, 0.84, "whoosh", -14),
    (13, 0.7, "thud", -10), (13, 0.7, "slop", -11), (14, 0.05, "flap", -16), (14, 0.4, "coin", -17), (14, 0.86, "slap", -8),
    (15, 0.3, "hammer", -9), (15, 0.48, "hammer2", -9), (15, 0.66, "hammer", -8), (15, 0.8, "coin", -17), (16, 0.2, "steel", -15), (16, 0.45, "whoosh", -16),
    (17, 0.12, "paper", -13), (17, 0.4, "wood", -17), (18, 0.35, "creak", -18), (19, 0.8, "knock", -11), (19, 0.92, "plop", -13),
    (20, 0.1, "sniff", -15), (20, 0.3, "sniff", -14), (20, 0.55, "snort", -14), (21, 0.2, "sniff", -14), (22, 0.2, "step", -15), (22, 0.3, "step2", -15), (22, 0.4, "step", -15), (22, 0.5, "step2", -15),
    (23, 0.1, "shuffle", -14), (23, 0.5, "flap", -13), (24, 0.22, "plop", -9), (24, 0.6, "thud", -8), (24, 0.5, "paw", -17), (24, 0.65, "paw", -17), (24, 0.75, "cloth", -15),
    (25, 0.1, "cloth", -15), (26, 0.1, "hammer", -20), (26, 0.27, "hammer2", -22), (26, 0.43, "hammer", -20), (26, 0.6, "hammer2", -21), (26, 0.78, "hammer", -22),
    (27, 0.8, "pat", -11), (27, 0.82, "creak", -19), (28, 0.05, "paper", -15), (28, 0.55, "yawn", -13), (29, 0.0, "wheel", -19), (29, 0.45, "wheel", -19), (29, 0.1, "step", -18), (29, 0.3, "step2", -18), (29, 0.5, "step", -18), (29, 0.7, "step2", -18),
    (30, 0.62, "pat", -11), (31, 0.05, "unroll", -14), (33, 0.5, "bite", -17),
    (34, 0.1, "wood", -21), (34, 0.45, "wood2", -22), (34, 0.8, "wood", -21), (35, 0.2, "wood2", -20), (35, 0.5, "wood", -20), (36, 0.1, "creak", -20), (37, 0.2, "cloth", -19), (37, 0.8, "coo", -18),
    (38, 0.42, "wood2", -17), (38, 0.55, "wood", -27), (38, 0.8, "wood2", -27), (41, 0.45, "giggle", -15), (42, 0.2, "whine", -13), (42, 0.9, "whoosh", -15),
    (43, 0.45, "hammer", -11), (43, 0.62, "hammer2", -11), (43, 0.8, "hammer", -10), (44, 0.05, "brush", -15), (44, 0.3, "brush", -16), (45, 0.1, "flare", -13), (45, 0.5, "lick", -19), (45, 0.8, "whoosh", -14),
    (46, 0.1, "flare", -18), (46, 0.45, "flare", -17), (46, 0.8, "flare", -18), (47, 0.1, "sniff", -13), (47, 0.22, "sniff", -13), (47, 0.42, "brush", -16), (47, 0.86, "slap", -8),
    (48, 0.05, "note", -15), (49, 0.1, "shaky", -16), (49, 0.5, "page", -15), (50, 0.1, "rip", -13), (50, 0.22, "rip", -13), (50, 0.34, "rip", -13), (50, 0.46, "rip", -14), (50, 0.2, "gust", -16), (50, 0.15, "cheer", -20),
    (51, 0.45, "pat", -15), (52, 0.2, "creak", -18), (53, 0.1, "wood2", -16), (53, 0.3, "creak", -21), (53, 0.45, "tail", -14), (54, 0.2, "bite", -10), (54, 0.67, "bite", -9), (55, 0.45, "wood", -17), (55, 0.75, "whoosh", -10),
]
# (first shot, last shot, file, from, loudness in dB, filter)
ROOM = [
    (1, 4, "breeze.ogg", 2, -42, ""), (1, 4, "murmur.ogg", 3, -40, ""), (5, 7, "breeze.ogg", 8, -56, "lowpass=f=700"), (10, 12, "murmur.ogg", 10, -38, ""), (10, 25, "breeze.ogg", 4, -43, ""), (22, 24, "murmur.ogg", 16, -38, ""),
    (26, 33, "breeze.ogg", 12, -41, ""), (34, 42, RIVER, 5, -38, "lowpass=f=5000"), (34, 42, "night.ogg", 4, -42, ""), (43, 47, "fire.ogg", 2, -36, ""), (43, 47, "breeze.ogg", 1, -46, ""),
    (48, 49, "breeze.ogg", 9, -56, "lowpass=f=700"), (50, 55, "breeze.ogg", 3, -42, ""),
]


def load(name, start=0.0, length=None, speed=1.0, filt=""):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start)] + (["-t", str(length)] if length else []) + ["-i", name]
    src = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", name], capture_output=True, text=True, check=True).stdout.strip().strip(",")
    af = ",".join(x for x in (f"asetrate={round(int(src) * speed)}" if speed != 1 else "", filt, f"aresample={RATE}") if x)
    raw = subprocess.run(cmd + ["-af", af, "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"], capture_output=True, stdin=subprocess.DEVNULL, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def when(shot, u):
    """Film time of action time u: the pace of a shot is undone."""
    a, b = SHOT[shot]
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if pace(shot, mid) < u else (lo, mid)
    return a + (b - a) * lo


def faded(x, a, b):
    n, m = min(len(x), max(1, round(a * RATE))), min(len(x), max(1, round(b * RATE)))
    x[:n] *= np.linspace(0, 1, n)
    x[-m:] *= np.linspace(1, 0, m)
    return x


def put(track, x, t):
    i = max(0, round(t * RATE))
    x = x[:max(0, len(track) - i)]
    track[i:i + len(x)] += x


def curve(points, n):
    """Gain over time from (seconds, dB) points, straight in between."""
    t, v = zip(*points)
    return 10 ** (np.interp(np.arange(n) / RATE, t, v) / 20)


def loud(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def main():
    n = round(END * RATE)
    voice = load(os.path.join(HERE, "animatic", "voice.wav"))[:n]
    voice = np.pad(voice, (0, n - len(voice)))
    hits, air, music = (np.zeros(n, np.float32) for _ in range(3))
    made = {}
    for shot, u, what, peak in CUES:
        if what not in made:
            f, a, length, speed, filt = CUT[what]
            x = load(os.path.join(SFX, f), a, length, speed, filt)
            bell = what in ("whoosh", "gust")
            made[what] = faded(x / np.abs(x).max(), len(x) / RATE * 0.5 if bell else 0.004, len(x) / RATE * (0.45 if bell else 0.3))
        put(hits, made[what] * 10 ** (peak / 20), when(shot, u))
    bill, words = K["lines"][8], K["lines"][8]["text"].split()
    clack = load(os.path.join(SFX, "pole.ogg"), 3.55, 0.35, 1.1)
    clack = faded(clack / np.abs(clack).max(), 0.002, 0.1)
    for t, peak in ((bill["words"][words.index("rice,")], -12), (bill["words"][words.index("bean")], -12), (K["lines"][10]["start"], -7)):   # the three trays land on their words
        put(hits, clack * 10 ** (peak / 20), t)
    for first, last, f, a, level, filt in ROOM:
        t0, t1 = SHOT[first][0], SHOT[last][1]
        x = load(os.path.join(SFX, f), a, t1 - t0 + 0.1, 1, filt)
        put(air, faded(x, 0.1, 0.1) * 10 ** ((level - loud(x)) / 20), t0)
    # the music stops with the pole, comes back when Kuma smiles, trips over the bill, is gone before the sardines and over the bridge
    tune, bed, late = load(os.path.join(SFX, "sneaky.mp3")), np.zeros(n, np.float32), SHOT[38][0]
    tune = tune[:round(71 * RATE)]   # its last note has died away by then
    put(bed, tune[:round(late * RATE)], 0)   # the piece is shorter than the film: while the bridge is without it, it waits, so that it ends with the film
    put(bed, tune[round((late - END) * RATE):], late)
    stop, back, paid, again, shh, grill, dead, free = when(1, 0.45), SHOT[4][0], when(30, 0.62), SHOT[31][0], SHOT[32][0], SHOT[43][0], SHOT[48][0], SHOT[50][0]
    music += bed * curve([(0, -13), (stop, -13), (stop + 0.03, -90), (back - 0.01, -90), (back + 0.15, -13), (paid, -13), (paid + 0.04, -90), (again, -90), (again + 0.2, -19), (shh, -19), (shh + 0.5, -90),
                          (grill - 0.1, -90), (grill, -13), (dead, -13), (dead + 0.15, -22), (free, -22), (free + 0.2, -12), (END, -12)], n)
    koto, dusk, quiet, him, whip = load(os.path.join(SFX, "koto.ogg")), SHOT[34][0], K["lines"][15]["start"], K["lines"][16]["start"], when(42, 0.85)
    tune = np.zeros(n, np.float32)
    put(tune, koto, dusk)
    music += tune * curve([(0, -90), (dusk - 0.01, -90), (dusk + 0.1, -15), (quiet + 0.15, -15), (quiet + 0.6, -9), (him - 0.3, -9), (him + 0.1, -15), (whip, -15), (whip + 0.25, -90), (END, -90)], n)
    rest = hits + air + music
    hold = K["lines"][9]   # one second with no sound at all before the biggest joke
    a, b = round((hold["start"] + 0.12) * RATE), round((hold["end"] - 0.005) * RATE)
    rest[a:b] = 0
    rest[a - 1200:a] *= np.linspace(1, 0, 1200)
    win = RATE // 2
    gaps = sorted((loud(voice[i:i + win]) - loud(rest[i:i + win]), i / RATE) for i in range(0, n - win, win) if loud(voice[i:i + win]) > -26)
    print("voice above the rest (dB), smallest five half seconds:", [(round(float(g), 1), t) for g, t in gaps[:5]], "middle", round(float(gaps[len(gaps) // 2][0]), 1))
    raw = np.repeat((voice + rest).astype(np.float32)[:, None], 2, 1).tobytes()
    out = os.path.join(HERE, "audio", "mix.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-af", "alimiter=limit=0.80:attack=2:release=60:level=disabled", "-c:a", "pcm_s16le", out], input=raw, check=True)
    srt(os.path.join(HERE, "audio", "captions.srt"))
    print("WROTE", out, f"{END:.2f} s, {len(CUES)} action sounds")


def srt(path):
    stamp = lambda t: f"{int(t // 3600):02d}:{int(t // 60) % 60:02d}:{int(t) % 60:02d},{round(t % 1 * 1000) % 1000:03d}"
    rows = []
    for ln in K["lines"]:
        part = []
        for w, t in zip(ln.get("text", "").split(), ln["words"]):
            part.append((w, t))
            if w[-1] in ",.:" and len(part) > 3 or len(part) == 9:
                rows.append(part)
                part = []
        rows += [part] if part else []
    ends = [r[0][1] - 0.02 for r in rows[1:]] + [END]
    open(path, "w").write("\n".join(f"{i}\n{stamp(r[0][1])} --> {stamp(min(e, r[-1][1] + 1.2))}\n{' '.join(w for w, _ in r)}\n" for i, (r, e) in enumerate(zip(rows, ends), 1)))


if __name__ == "__main__":
    assert abs(when(15, 0.0) - SHOT[15][0]) < 0.01 and abs(when(5, 1.0) - SHOT[5][1]) < 0.02
    main()
