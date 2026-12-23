"""The narration: a free scratch voice from the Mac, or the moment of every word in a real recording.

    sh run.sh voice scratch             the Mac's own voice reads the script: free, for the animatic. Writes audio/vo.json and audio/vo/scratch.wav
    sh run.sh voice align take.mp3      finds when each word is spoken in audio/vo/take.mp3, without a speech recogniser. Writes audio/vo.json

The Mac voice reads the same text and the system reports where each of its words starts (marks.swift). To align, both recordings become sound
fingerprints (MFCC), dynamic time warping lays one over the other, and the word times are carried across.
"""
import json, os, re, subprocess, sys, tempfile, wave
import numpy as np
sys.dont_write_bytecode = True
ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
sys.path[:0] = [ROOT, ENGINE]
from shots import LINES, SPOKEN
VO = os.path.join(ROOT, "audio", "vo")
RATE, HOP = 16000, 320   # 20 ms


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"], capture_output=True, stdin=subprocess.DEVNULL, check=True).stdout
    return np.frombuffer(raw, np.float32)


def prints(x):
    n, bands = 512, 32
    frames = np.lib.stride_tricks.sliding_window_view(np.pad(x, n // 2), n)[::HOP] * np.hanning(n)
    power = np.abs(np.fft.rfft(frames)) ** 2
    mel = lambda f: 2595 * np.log10(1 + f / 700)
    edges = 700 * (10 ** (np.linspace(mel(80), mel(7600), bands + 2) / 2595) - 1) * n / RATE
    k = np.arange(power.shape[1])
    bank = np.maximum(0, np.minimum((k - edges[:-2, None]) / (edges[1:-1] - edges[:-2])[:, None], (edges[2:, None] - k) / (edges[2:] - edges[1:-1])[:, None]))
    logs = np.log(power @ bank.T + 1e-6)
    dct = np.cos(np.pi / bands * (np.arange(bands) + 0.5)[None] * np.arange(13)[:, None])
    c = logs @ dct.T
    c = np.hstack([c, np.gradient(c, axis=0) * 2])
    return (c - c.mean(0)) / (c.std(0) + 1e-6)


def warp(a, b):
    """For every frame of a, the frame of b that sounds the same at that point of the text."""
    cost = np.sqrt(np.maximum(0, (a ** 2).sum(1)[:, None] + (b ** 2).sum(1)[None] - 2 * a @ b.T)).astype(np.float32)
    n, m = cost.shape
    total, came = np.full((n + 1, m + 1), np.inf, np.float32), np.zeros((n + 1, m + 1), np.int8)
    total[0, 0] = 0
    for d in range(2, n + m + 1):   # one diagonal at a time
        i = np.arange(max(1, d - m), min(n, d - 1) + 1)
        j = d - i
        ways = np.stack([total[i - 1, j - 1], total[i - 1, j] + 1.0, total[i, j - 1] + 1.0])
        best = ways.argmin(0)
        total[i, j], came[i, j] = ways[best, np.arange(len(i))] + cost[i - 1, j - 1], best
    path, i, j = np.zeros(n), n, m
    while i and j:
        path[i - 1] = j - 1
        i, j = i - (came[i, j] != 2), j - (came[i, j] != 1)
    return path, total[n, m] / (n + m)


def mac():
    """The Mac voice reads every line. Returns the words, the second each one starts, and the sound of each line."""
    marks = os.path.join(ROOT, "audio", "marks")
    if not os.path.exists(marks):
        subprocess.run(["swiftc", "-O", os.path.join(ENGINE, "marks.swift"), "-o", marks], check=True)
    words, start, parts, at = [], [], [], 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for line in (x for x in LINES if isinstance(x, str)):   # a longer text than one sentence loses its word marks
            text, spots = "", []
            for w in line.split():
                spots.append(len(text))
                text += re.sub(r"\d+", lambda m: SPOKEN.get(m[0], m[0]), w) + " "
            said = subprocess.run([marks, text.strip(), tmp + "/v.wav"], capture_output=True, text=True, check=True).stdout
            rate, size = float(re.search(r"RATE ([\d.]+)", said)[1]), float(re.search(r"BYTES ([\d.]+)", said)[1])
            when = {int(p): int(b) / size / rate for b, p in re.findall(r"^W (\d+) (\d+)", said, re.M)}
            start += [at + when[min(when, key=lambda p: abs(p - s))] for s in spots]
            words += line.split()
            parts.append(pcm(tmp + "/v.wav"))
            at += len(parts[-1]) / RATE
    return words, start, parts


def save(take, words, times, quiet, length):
    json.dump({"take": take, "words": [[w, round(float(t), 3)] for w, t in zip(words, times)], "quiet": quiet, "length": length}, open(os.path.join(ROOT, "audio", "vo.json"), "w"))


def scratch():
    """Each line is trimmed and followed by a third of a second of quiet, so that every line can start a shot or follow a hold."""
    words, start, parts = mac()
    out, times, quiet, k, at, base = [], [], [], 0, 0.0, 0.0
    gap = np.zeros(round(0.33 * RATE), np.float32)
    for line, x in zip((x for x in LINES if isinstance(x, str)), parts):
        n = len(line.split())
        a = max(0, round((start[k] - base) * RATE))
        z = min(len(x), int(np.nonzero(np.abs(x) > 0.004)[0][-1]) + round(0.05 * RATE))
        times += [at + (t - base) - a / RATE for t in start[k:k + n]]
        out += [x[a:z], gap]
        end = at + (z - a) / RATE
        quiet.append((end, end + len(gap) / RATE))
        k, base, at = k + n, base + len(x) / RATE, end + len(gap) / RATE
    sound = np.concatenate(out)
    with wave.open(os.path.join(VO, "scratch.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    save("scratch.wav", words, times, quiet, len(sound) / RATE)
    print(f"scratch voice: {len(words)} words, {len(sound) / RATE:.1f} s before the speed-up")


def align(take):
    words, start, parts = mac()
    a, b = np.concatenate(parts), pcm(os.path.join(VO, take))
    path, score = warp(prints(a), prints(b))
    times = np.interp(np.array(start) * RATE / HOP, np.arange(len(path)), path) * HOP / RATE
    # the words that follow a pause start exactly where the pause ends: pull them there, and measure how far off they were
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", os.path.join(VO, take), "-af", "silencedetect=n=-38dB:d=0.1", "-f", "null", "-"], capture_output=True, text=True, stdin=subprocess.DEVNULL).stderr
    quiet = list(zip([float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)], [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]))
    anchors = {0: times[0]}
    for k in range(1, len(words)):
        if words[k - 1][-1] in ",.:;?!":
            near = min(quiet, key=lambda q: abs(q[1] - times[k]))
            if abs(near[1] - times[k]) < 0.35:
                anchors[k] = near[1]
    at = sorted(anchors)
    off = [anchors[k] - times[k] for k in at[1:]]
    times = times + np.interp(np.arange(len(words)), at, [anchors[k] - times[k] for k in at])   # the words between two pauses move with them
    times = np.maximum.accumulate(times)
    ends = sum(1 for w in words[:-1] if w[-1] in ",.:;?!")
    print(f"{take}: match {score:.3f}, {len(off)} of {ends} marks have a pause; before the pull they were {np.median(np.abs(off)) * 1000:.0f} ms off (middle), {np.max(np.abs(off)) * 1000:.0f} ms (worst)")
    save(take, words, times, quiet, len(b) / RATE)


if __name__ == "__main__":
    os.makedirs(VO, exist_ok=True)
    {"scratch": scratch, "align": align}[sys.argv[1]](*sys.argv[2:])
