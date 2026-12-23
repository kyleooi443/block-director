"""Timing, storyboard table and cutting. The shots themselves are in shots.py.

    python3 run.py animatic timing       cuts the narration together, writes animatic/timing.json and storyboard.md
    python3 run.py animatic cut          animatic/animatic.mp4 and animatic/storyboard.jpg, from the rough pictures
    python3 run.py animatic cut half     film/preview-half.mp4, from the half-size pictures (cut full: film/preview-full.mp4)

The words come from audio/vo.json, which voice.py makes from the scratch voice or from the real recording.
"""
import array, bisect, json, os, shutil, subprocess, sys, wave
sys.dont_write_bytecode = True
ENGINE = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.dirname(ENGINE)
sys.path[:0] = [HERE, ENGINE]
import captions as A
from brand import SPEED
from shots import LINES, LOW, SCENES, SHOTS, TITLE, line_of, pace

OUT = A.OUT
FPS, LEAD = 30, 0.06
PAUSE = {".": 0.26, ",": 0.14}      # the longest pause left after a sentence and after a comma, seconds in the film


def narration():
    """One continuous wav from the recorded take: long pauses shortened, the planned silences put in, SPEED times faster.

    Cuts fall only inside pauses, never in a word. Returns the start time of every word and the length in seconds."""
    d, rate = json.load(open(os.path.join(HERE, "audio", "vo.json"))), 48000
    raw = array.array("h", subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(HERE, "audio", "vo", d["take"]), "-f", "s16le", "-ac", "1", "-ar", str(rate), "-"],
                                          capture_output=True, stdin=subprocess.DEVNULL, check=True).stdout)
    if d.get("estimate"):
        print("ESTIMATE: there is no voice, so the word times are only a guess")
    assert [w for w, _ in d["words"]] == [w for x in LINES if isinstance(x, str) for w in x.split()], "the script changed after the recording"
    holds, n = {}, 0
    for x in LINES:
        if isinstance(x, str):
            n += len(x.split())
        else:
            holds[n] = x * SPEED
    out, t, shift, moved = array.array("h"), 0.0, 0.0, []
    for a, b in d["quiet"]:
        k = next((k for k, (_, at) in enumerate(d["words"]) if abs(at - b) < 0.02), None)   # the word this pause leads to
        if k is None or not k:
            continue
        keep = holds.get(k) or min(b - a, PAUSE["." if d["words"][k - 1][0][-1] in ".?!" else ","] * SPEED)
        edge = min(keep, b - a) / 2
        out += raw[round(t * rate):round((a + edge) * rate)]
        out += array.array("h", bytes(2 * round((keep - 2 * edge) * rate)))
        moved.append((b, shift))
        shift += keep - (b - a)
        t = b - edge
        holds.pop(k, None)
    assert not holds, f"no pause in the recording for the planned silence before word {holds}"
    out += raw[round(t * rate):round((d["length"] - 0.02) * rate)]
    moved.append((1e9, shift))
    words = [(at + next(s for b, s in moved if at < b - 0.02)) / SPEED + LEAD for _, at in d["words"]]
    plain = os.path.join(OUT, "vo", "take.wav")
    with wave.open(plain, "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes(out.tobytes())
    A.run(["ffmpeg", "-y", "-v", "error", "-i", plain, "-af", f"asetrate={round(rate * SPEED)},aresample={rate},adelay={round(LEAD * 1000)}", os.path.join(OUT, "vo", "fast.wav")])
    return words, A.duration(os.path.join(OUT, "vo", "fast.wav"))


def timing():
    os.makedirs(os.path.join(OUT, "vo"), exist_ok=True)
    (words, length), lines, n = narration(), [], 0
    for i, text in enumerate(LINES):
        if isinstance(text, str):
            many = len(text.split())
            lines.append({"text": text, "start": round(words[n], 3), "words": [round(x, 3) for x in words[n:n + many]]})
            n += many
        else:
            lines.append({"start": round(words[n] - text, 3), "words": [round(words[n] - text, 3)]})
    for ln, after in zip(lines, lines[1:] + [{"start": length}]):
        ln["end"] = after["start"]
    total = round(length * FPS)
    starts = [0] + [round((lines[i]["words"][w] - 0.04) * FPS) for i, w in (s["cue"] for s in SHOTS[1:])]
    shots = [{"n": s["n"], "f0": a, "f1": b} for s, a, b in zip(SHOTS, starts, starts[1:] + [total])]
    assert all(s["f1"] - s["f0"] >= 10 for s in shots), [s for s in shots if s["f1"] - s["f0"] < 10]
    json.dump({"fps": FPS, "frames": total, "lines": lines, "shots": shots}, open(os.path.join(OUT, "timing.json"), "w"), indent=1)
    words = sum(len(x.split()) for x in LINES if isinstance(x, str))
    ln = sorted((s["f1"] - s["f0"]) / FPS for s in shots)
    print(f"{len(shots)} shots, {total / FPS:.1f} s, average {total / FPS / len(shots):.2f} s, shortest {ln[0]:.2f}, longest {ln[-1]:.2f}, {words / (total / FPS):.2f} words a second overall")
    table(shots, total)


def table(shots, total):
    """storyboard.md, written from shots.py so the two never disagree."""
    out = [f"""# {TITLE}: storyboard

**{len(shots)} shots in {total / FPS:.1f} seconds, {total / FPS / len(shots):.2f} seconds each on average.** This file is written by `animatic.py timing` from `shots.py`: change the shots there.

Times come from the recorded narration. Each shot starts on a spoken word.
"Out" is the transition to the next shot. No white flashes are used. Faces in `code` are the names in `engine/decals.py`.
"""]
    for sc, name in SCENES.items():
        out.append(f"\n## {sc}. {name}\n\n| # | Time | Line | Action | Object touched | Size | Angle | Camera move (why) | Expression | Out | Sound |\n|---|---|---|---|---|---|---|---|---|---|---|")
        for s, k in zip(SHOTS, shots):
            if s["scene"] == sc:
                c = [str(s["n"]), f"{k['f0'] / FPS:.1f}–{k['f1'] / FPS:.1f}", line_of(s)] + [s[x] or "none" for x in ("action", "object", "size", "angle", "camera", "face", "out", "sound")]
                out.append("| " + " | ".join(c) + " |")
    open(os.path.join(HERE, "storyboard.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")


def link(src, dst):
    try:
        os.link(src, dst)
    except OSError:   # not every disk has links, and one file can have only so many
        shutil.copyfile(src, dst)


def name(f):
    """00012.jpg, or 00012.50.jpg for a moment between two frames."""
    return f"{int(f):05d}" + (f"{f % 1:.2f}"[1:] if f % 1 else "") + ".jpg"


def made(k):
    """The timing the half-size pictures were first made with. The first run saves it; shots added later are put behind its end."""
    path = os.path.join(HERE, "film", "half", "timing.json")
    old = json.load(open(path)) if os.path.exists(path) else {**k, "shots": []}
    have = {s["n"] for s in old["shots"]}
    end = max([s["f1"] for s in old["shots"]], default=0)
    for s in k["shots"]:
        if s["n"] not in have:
            old["shots"].append({"n": s["n"], "f0": end, "f1": end + s["f1"] - s["f0"], "was": {"f0": s["f0"], "lines": k["lines"]}})
            end = old["shots"][-1]["f1"]
    old["frames"] = end
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(old, open(path, "w"), indent=1)
    return old


def same_timing(k):
    """Full-size pictures are numbered by the film's frames, so they fit one timing only."""
    path = os.path.join(HERE, "film", "full", "timing.json")
    if os.path.exists(path):
        assert json.load(open(path))["shots"] == k["shots"], "the timing changed since film/full was made: move film/full away, then render again"
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(k, open(path, "w"))


def recycled(k):
    """The half-size picture for every frame of the film: those made for an earlier voice are used again, a little slower or faster.

    A number with a fraction (12.5) is an in-between that film.py adds where a shot now lasts longer."""
    out, was = [], {s["n"]: s for s in made(k)["shots"]}
    for new in k["shots"]:
        old = was[new["n"]]
        n, last = new["f1"] - new["f0"], old["f1"] - old["f0"] - 1
        for i in range(n):
            u, step = i / (n - 1), 1 / (n - 1)
            speed = (pace(new["n"], u) - pace(new["n"], u - step) if i else pace(new["n"], step) - pace(new["n"], 0)) * last
            grid = 1 if speed > 0.85 else 2 if speed > 0.4 else 4
            out.append(round(pace(new["n"], u) * last * grid) / grid + old["f0"])
    return out


def cut(size=None):
    """The film with captions and voice. size: nothing for the animatic, "half" or "full" for the pictures film.py made."""
    k = json.load(open(os.path.join(OUT, "timing.json")))
    total, chunks = k["frames"], []
    for ln in k["lines"]:
        if "text" in ln:
            for idx, html in A.chunks_of(ln["text"].split()):
                chunks.append([max(0.0, ln["words"][idx] - 0.05), html, ln["end"] + 0.4])
    chunks[0][0] = 0.0   # a caption on the very first frame
    paths, blank = A.caption_images([c[1] for c in chunks])
    seq = os.path.join(OUT, "capseq")
    shutil.rmtree(seq, ignore_errors=True)
    os.makedirs(seq)
    per = [blank] * total
    for c, n in zip(chunks, chunks[1:] + [None]):
        for f in range(round(c[0] * FPS), min(total, round((min(n[0], c[2]) if n else c[2]) * FPS))):
            per[f] = paths[c[1]]
    for f, p in enumerate(per):
        link(p, os.path.join(seq, f"{f:05d}.png"))
    wav = os.path.join(OUT, "voice.wav")
    A.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(OUT, "vo", "fast.wav"), "-af", f"aformat=channel_layouts=stereo,apad,atrim=0:{total / FPS:.3f},loudnorm=I=-14:TP=-1.5,aresample=48000", wav])
    mix = os.path.join(HERE, "audio", "mix.wav")   # sound.py makes it from voice.wav
    if size and os.path.exists(mix) and os.path.getmtime(mix) > os.path.getmtime(os.path.join(OUT, "timing.json")):
        wav = mix
    y = str(A.CAP_Y)
    for s in k["shots"]:
        if s["n"] not in LOW:
            continue
        share = LOW[s["n"]]   # overlay counts its frames from 1
        y = f"if(between(n\\,{s['f0'] + 1}\\,{s['f1']})\\,{round(1920 * share - A.CAP_H / 2)}\\,{y})"
    if size == "full":
        same_timing(k)
    pics = os.path.join(HERE, "film", size) if size else os.path.join(OUT, "frames")
    if size == "half":
        names, shown = recycled(k), os.path.join(OUT, "halfseq")
        shutil.rmtree(shown, ignore_errors=True)
        os.makedirs(shown)
        have = sorted((float(x[:-4]), x) for x in os.listdir(pics) if x.endswith(".jpg") and ".part" not in x)
        for f, at in enumerate(names):   # an in-between that was not rendered is shown as its nearest neighbour
            x = name(at)
            if not os.path.exists(os.path.join(pics, x)):
                i = bisect.bisect(have, (at, ""))
                x = min(have[max(0, i - 1):i + 1], key=lambda h: abs(h[0] - at))[1]
            link(os.path.join(pics, x), os.path.join(shown, f"{f:05d}.jpg"))
        pics = shown
    missing = [f for f in range(total) if not os.path.exists(os.path.join(pics, f"{f:05d}.jpg"))]
    assert not missing, f"{len(missing)} pictures missing, first {missing[0]}"
    os.makedirs(os.path.join(HERE, "film"), exist_ok=True)
    out = os.path.join(HERE, "film", f"preview-{size}.mp4") if size else os.path.join(OUT, "animatic.mp4")
    A.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(pics, "%05d.jpg"), "-framerate", str(FPS), "-i", os.path.join(seq, "%05d.png"), "-i", wav,
           "-filter_complex", f"[0:v]scale=1080:1920:flags=lanczos,setsar=1[p];[1:v]format=rgba[c];[p][c]overlay=0:y='{y}':eval=frame[v]", "-map", "[v]", "-map", "2:a",
           "-c:v", "libx264", "-crf", "17" if size == "full" else "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", out])
    print(f"WROTE {out} ({A.duration(out):.1f} s)")
    if size:
        return
    middle = os.path.join(OUT, "middle.txt")
    open(middle, "w").write("".join(f"file 'frames/{(s['f0'] + s['f1']) // 2:05d}.jpg'\n" for s in k["shots"]))
    A.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", middle, "-vf", f"scale=216:384,tile=8x{-(-len(k['shots']) // 8)}:padding=4:color=white", "-frames:v", "1", "-q:v", "3", os.path.join(OUT, "storyboard.jpg")])
    os.remove(middle)


if __name__ == "__main__":
    {"timing": timing, "cut": cut}[sys.argv[1]](*sys.argv[2:])
