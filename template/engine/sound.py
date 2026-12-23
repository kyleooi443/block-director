"""The sound of the film: the voice, real recordings on every action, room tone for each place and the music.

    python3 run.py sound      writes audio/mix.wav and audio/captions.srt, and prints how far the voice stands above the rest

What plays when is in sounds.py; the recordings are in audio/sfx and their sources in assets/ASSETS.md. Run it after "animatic cut half" or
"cut full", which make animatic/voice.wav, then cut again. A sound is placed by shot and by the action time inside the shot, the same
numbers as in blocking.py, so it follows the cut.
"""
import json, os, subprocess, sys
import numpy as np
sys.dont_write_bytecode = True
ENGINE = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.dirname(ENGINE)
sys.path[:0] = [HERE, ENGINE]
from shots import pace
from sounds import CUES, CUT, HUSH, MUSIC, ROOM
RATE, SFX = 48000, os.path.join(HERE, "audio", "sfx")
K = json.load(open(os.path.join(HERE, "animatic", "timing.json")))
FPS, END = K["fps"], K["frames"] / K["fps"]
SHOT = {s["n"]: (s["f0"] / FPS, s["f1"] / FPS) for s in K["shots"]}


def load(name, start=0.0, length=None, speed=1.0, filt=""):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start)] + (["-t", str(length)] if length else []) + ["-i", name]
    src = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate", "-of", "csv=p=0", name], capture_output=True, text=True, check=True).stdout.strip().strip(",")
    af = ",".join(x for x in (f"asetrate={round(int(src) * speed)}" if speed != 1 else "", filt, f"aresample={RATE}:ochl=mono:rematrix_maxval=1") if x)   # without the 1, stereo becomes 3 dB louder as mono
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
            bell = what in ("whoosh", "gust")   # these swell and die away; everything else starts hard
            made[what] = faded(x / np.abs(x).max(), len(x) / RATE * 0.5 if bell else 0.004, len(x) / RATE * (0.45 if bell else 0.3))
        put(hits, made[what] * 10 ** (peak / 20), when(shot, u))
    for first, last, f, a, level, filt in ROOM:
        t0, t1 = SHOT[first][0], SHOT[last][1]
        x = load(os.path.join(SFX, f), a, t1 - t0 + 0.1, 1, filt)
        x = np.resize(x, round((t1 - t0 + 0.1) * RATE))   # a short recording starts again
        put(air, faded(x, 0.1, 0.1) * 10 ** ((level - loud(x)) / 20), t0)
    for f, first, points in MUSIC:
        tune = np.zeros(n, np.float32)
        put(tune, np.resize(load(os.path.join(SFX, f)), n), SHOT[first][0])
        music += tune * curve([(when(shot, u), db) for shot, u, db in points], n)
    rest = hits + air + music
    for i in HUSH:   # a hold with no sound at all, before the biggest joke
        a, b = round((K["lines"][i]["start"] + 0.12) * RATE), round((K["lines"][i]["end"] - 0.005) * RATE)
        rest[a:b] = 0
        rest[a - 1200:a] *= np.linspace(1, 0, 1200)
    win = RATE // 2
    gaps = sorted((loud(voice[i:i + win]) - loud(rest[i:i + win]), i / RATE) for i in range(0, n - win, win) if loud(voice[i:i + win]) > -26)
    if gaps:   # none when the voice is only an estimate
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
    open(path, "w", encoding="utf-8").write("\n".join(f"{i}\n{stamp(r[0][1])} --> {stamp(min(e, r[-1][1] + 1.2))}\n{' '.join(w for w, _ in r)}\n" for i, (r, e) in enumerate(zip(rows, ends), 1)))


if __name__ == "__main__":
    main()
