"""The narration: a free scratch voice from the computer, or the moment of every word in a real recording.

    python3 run.py voice scratch             the computer's own voice reads the script: free, for the animatic. Writes audio/vo.json and audio/vo/scratch.wav
    python3 run.py voice align take.mp3      finds when each word is spoken in audio/vo/take.mp3, without a speech recogniser. Writes audio/vo.json

The computer's voice reads the text and reports where each of its words starts: macOS through marks.swift, Windows through marks.ps1, Linux through
espeak-ng. Without a voice, scratch writes silence with estimated times, and align refuses. To align, both recordings become sound
fingerprints (MFCC), dynamic time warping lays one over the other, and the word times are carried across.
"""
import concurrent.futures, ctypes, json, os, re, subprocess, sys, tempfile, wave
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


class NoVoice(Exception):
    """This computer cannot read the text aloud; the message says why."""


def ask(cmd, end=None):
    """What a program prints. One that prints end as its last line has succeeded, whatever its exit code."""
    try:
        e = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    except FileNotFoundError:
        raise NoVoice(f"{cmd[0]} is not installed")
    if e.stdout.split()[-1:] != [end] if end else e.returncode:
        raise NoVoice(f"{os.path.basename(cmd[0])} failed with code {e.returncode}: " + " ".join((e.stderr.strip() or e.stdout.strip() or "no message").split())[:300])
    return e.stdout


# Each of these speaks one line into a wav file and returns {position of a word in the text: second it starts}

def mac(text, wav):
    marks = os.path.join(ROOT, "audio", "marks")
    if not os.path.exists(marks):
        try:
            ask(["swiftc", "-O", os.path.join(ENGINE, "marks.swift"), "-o", marks])
        except NoVoice as e:
            raise NoVoice(f"{e}. Apple's command line tools are needed: xcode-select --install")
    said = ask([marks, text, wav])
    rate, size = float(re.search(r"RATE ([\d.]+)", said)[1]), float(re.search(r"BYTES ([\d.]+)", said)[1])
    return {int(p): int(b) / size / rate for b, p in re.findall(r"^W (\d+) (\d+)", said, re.M)} or by_word(text, wav, marks)


def by_word(text, wav, marks):
    """macOS 26 speaks but does not report the words: each word is spoken alone, and the row of them is laid over the sentence."""
    row, at, begin, found = [], 0, {}, list(re.finditer(r"\S+", text))
    with concurrent.futures.ThreadPoolExecutor(8) as pool:   # speaking one takes about a second, nearly all of it waiting
        list(pool.map(lambda m: ask([marks, m[0], f"{wav}.{m.start()}.wav"]), found))
    for m in found:
        x = pcm(f"{wav}.{m.start()}.wav")
        loud = np.nonzero(np.abs(x) > 0.004)[0]
        if not len(loud):
            return {}
        x = np.append(x[loud[0]:loud[-1] + 1], np.zeros(RATE // 5 * (m[0][-1] in ",.:;?!"), np.float32))
        begin[m.start()] = at / HOP
        at += len(x)
        row.append(x)
    path, _ = warp(prints(np.concatenate(row)), prints(pcm(wav)))
    return {p: float(np.interp(k, np.arange(len(path)), path)) * HOP / RATE for p, k in begin.items()}


def windows(text, wav):
    with open(wav + ".txt", "w", encoding="utf-8") as f:   # a file, so that no quote or accent is lost on the command line
        f.write(text)
    said = ask(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(ENGINE, "marks.ps1"), wav + ".txt", wav], end="END")
    return {int(p): int(t) / 1e7 for t, p in re.findall(r"^W (\d+) (\d+)", said, re.M)}


class Event(ctypes.Structure):   # espeak_EVENT in espeak-ng/speak_lib.h
    _fields_ = [("type", ctypes.c_int), ("message", ctypes.c_uint), ("position", ctypes.c_int), ("length", ctypes.c_int), ("ms", ctypes.c_int),
                ("sample", ctypes.c_int), ("user", ctypes.c_void_p), ("id", ctypes.c_char * 8)]


def linux(text, wav):
    try:
        lib = ctypes.CDLL("libespeak-ng.so.1")
    except OSError:
        raise NoVoice("espeak-ng is not installed")
    sound, when = [], {}

    @ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(Event))
    def heard(data, n, events):
        if data and n > 0:
            sound.append(ctypes.string_at(data, 2 * n))
        i = 0
        while events and events[i].type:   # 0 ends the list, 1 is the start of a word
            if events[i].type == 1:
                when[events[i].position] = events[i].ms / 1000
            i += 1
        return 0

    rate = lib.espeak_Initialize(2, 0, None, 0)   # 2: synchronous, the sound goes to the callback
    if rate <= 0 or lib.espeak_SetVoiceByName(b"en-us") and lib.espeak_SetVoiceByName(b"en"):
        raise NoVoice("espeak-ng has no English voice")
    raw = text.encode()
    lib.espeak_SetSynthCallback(heard)
    lib.espeak_Synth(raw, ctypes.c_size_t(len(raw) + 1), 0, 1, 0, 1, None, None)   # from the start, UTF-8
    lib.espeak_Synchronize()
    lib.espeak_Terminate()
    with wave.open(wav, "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes(b"".join(sound) + bytes(2 * (rate // 5)))   # it stops at once, but align needs the pause that a reader makes after a sentence
    first = min(when, default=0)   # it counts the characters from 1
    return {p - first: t for p, t in when.items()}


def guess(text, wav):
    """No voice: silence as long as the text would take, with estimated word times."""
    when, t = {}, 0.0
    for m in re.finditer(r"\S+", text):
        when[m.start()] = t
        t += 0.02 + 0.055 * len(m[0]) + 0.2 * (m[0][-1] in ",.:;?!")
    with wave.open(wav, "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(bytes(2 * round(t * RATE)))
    return when


def spoken(speak):
    """Every line, read by one of the voices above. Returns the words, the second each one starts, and the sound of each line."""
    words, start, parts, at = [], [], [], 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for line in (x for x in LINES if isinstance(x, str)):   # a longer text than one sentence loses its word marks
            text, spots = "", []
            for w in line.split():
                spots.append(len(text))
                text += re.sub(r"\d+", lambda m: SPOKEN.get(m[0], m[0]), w) + " "
            when = speak(text.strip(), tmp + "/v.wav")
            part = pcm(tmp + "/v.wav") if when else []
            heard = [when[p] for p in sorted(when)]
            if not heard or heard != sorted(heard) or len(set(heard)) < 0.8 * len(heard) or heard[-1] >= len(part) / RATE:
                raise NoVoice(f"the voice gave no usable word times ({len(heard)} words, the last at {max(heard, default=0):.2f} of {len(part) / RATE:.2f} s) for: {line}")
            start += [at + when[min(when, key=lambda p: abs(p - s))] for s in spots]
            words += line.split()
            parts.append(part)
            at += len(parts[-1]) / RATE
    return words, start, parts


SPEAK = {"darwin": mac, "win32": windows}.get(sys.platform, linux)


def save(take, words, times, quiet, length, **more):
    json.dump({**more, "take": take, "words": [[w, round(float(t), 3)] for w, t in zip(words, times)], "quiet": quiet, "length": length}, open(os.path.join(ROOT, "audio", "vo.json"), "w"))


def scratch():
    """Each line is trimmed and followed by a third of a second of quiet, so that every line can start a shot or follow a hold."""
    estimate = {}
    try:
        words, start, parts = spoken(SPEAK)
    except NoVoice as why:
        print(f"NO VOICE: {why}.\nThe film gets silence, and its word times are only an ESTIMATE.")
        words, start, parts = spoken(guess)
        estimate = {"estimate": True}
    out, times, quiet, k, at, base = [], [], [], 0, 0.0, 0.0
    gap = np.zeros(round(0.33 * RATE), np.float32)
    for line, x in zip((x for x in LINES if isinstance(x, str)), parts):
        n = len(line.split())
        a = max(0, round((start[k] - base) * RATE))
        z = min(len(x), int(np.nonzero(np.abs(x) > 0.004)[0][-1]) + round(0.05 * RATE)) if x.any() else len(x)
        times += [at + (t - base) - a / RATE for t in start[k:k + n]]
        out += [x[a:z], gap]
        end = at + (z - a) / RATE
        quiet.append((end, end + len(gap) / RATE))
        k, base, at = k + n, base + len(x) / RATE, end + len(gap) / RATE
    sound = np.concatenate(out)
    with wave.open(os.path.join(VO, "scratch.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    save("scratch.wav", words, times, quiet, len(sound) / RATE, **estimate)
    print(f"{'estimate, no voice' if estimate else 'scratch voice'}: {len(words)} words, {len(sound) / RATE:.1f} s before the speed-up")


def align(take):
    try:
        words, start, parts = spoken(SPEAK)
    except NoVoice as why:
        sys.exit(f"voice align compares your recording with the computer's own voice, and there is none: {why}. Nothing was changed.")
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
    args = sys.argv[sys.argv.index("--") + 1:]
    {"scratch": scratch, "align": align}[args[0]](*args[1:])
