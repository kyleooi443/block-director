"""The film as data: the narration, the shots, and when each one starts.

Every shot starts on a spoken word, so the picture follows the voice: record the voice again and the cuts move with it.
Check it with: python3 shots.py
"""
import os, re, sys

TITLE = "000 · The Beard Token"
# One sentence each, word for word from script.md. A number is a hold between two sentences: seconds without a voice.
LINES = ["Here, a beard costs money, so Ivan pays the guard and gets a token.",   # 0
         "This really was the law in Russia in 1698.",   # 1
         1.0,   # 2
         "But nobody said how big, so..."]   # 3
SPOKEN = {"1698": "sixteen ninety-eight"}   # numbers as the voice says them
SCENES = {1: "Town gate, 1698"}

# (scene, (line, word it starts on), set, action, object touched, size, angle, camera move and its reason, expression, transition out, sound)
# A shot keeps its number for good, because blocking.py and the pictures go by it. The cue decides the order; a cue of None cuts the shot.
SHOTS = [
    (1, (0, 0), "yard", "The guard blocks the gate with an open hand. Ivan stops short and grabs his beard.", "beard", "Wide", "Low, side on", "Short push, stops when Ivan stops (follow)", "Ivan `shocked`, guard `neutral`", "Cut", "Two steps on gravel"),
    (1, (0, 5), "yard", "Ivan drops a coin into the guard's hand.", "coin", "Medium close", "Eye level", "None", "Ivan `worried`", "Cut on the coin", "Coin"),
    (1, (0, 10), "yard", "He holds the token up to the light.", "token", "Close-up", "Low", "Slow push (reveal)", "Ivan `happy`", "Cut", "Cloth"),
    (1, (1, 0), "yard", "The notice by the gate.", None, "Insert", "Low, dutch", "Push (read it)", None, "Cut", "Knock on wood"),
    (1, (2, 0), "yard", "Ivan and the guard look at each other. Nothing moves but the eyes.", None, "Medium", "Frontal", "None: the silence is the joke", "Ivan `neutral` to `smug`, guard `suspicious`", "Cut", "Nothing"),
    (1, (3, 0), "yard", "Ivan walks through the gate with a beard down to his belt. The guard's head follows it.", "token", "Wide", "Low", "Tracks back with Ivan (follow)", "Ivan `smug`, guard `shocked`", "Loop to shot 1", "Steps"),
]
# Which moment of the staged shot is seen at which share of its length, when the action must land earlier or later: {shot: ((share, moment), ...)}
# A row goes from (0, ...) to (1, ...) and never back.
PACE = {}
LOW = {4: 0.86}   # shots whose caption sits lower (centre, share of the frame height), to keep a sign in view

KEYS = ("scene", "cue", "set", "action", "object", "size", "angle", "camera", "face", "out", "sound")
SHOTS = sorted((dict(zip(KEYS, s), n=i + 1) for i, s in enumerate(SHOTS) if s[1]), key=lambda s: s["cue"])


def pace(n, u):
    """Which moment of the staged shot (0 to 1) is seen at share u of shot n."""
    knots = PACE.get(n, ((0, 0), (1, 1)))
    (a, x), (b, y) = next((p for p in zip(knots, knots[1:]) if u <= p[1][0]), knots[-2:])
    return x + (y - x) * (u - a) / (b - a)


def words_of(i):
    return LINES[i].split() if isinstance(LINES[i], str) else []


def line_of(shot):
    """The words heard during a shot."""
    nxt = min([s["cue"] for s in SHOTS if s["cue"] > shot["cue"]], default=(len(LINES), 0))
    out, (i, w) = [], shot["cue"]
    while (i, w) < nxt and i < len(LINES):
        if not words_of(i):
            out.append(f"(hold {LINES[i]} s)")
        else:
            out.append(" ".join(words_of(i)[w:nxt[1] if i == nxt[0] else None]))
        i, w = i + 1, 0
    return " ".join(out)


if __name__ == "__main__":   # self-check: the lines are the script, the cues are in order, every word is in one shot
    sys.stdout.reconfigure(encoding="utf-8")   # for Windows
    text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "script.md"), encoding="utf-8").read().split("## Narration")[1].split("\n## ")[0]
    script = " ".join(r for r in re.findall(r"^\|.*?\|.*?\| (.+?) \|$", text, re.M) if not r.startswith(("Line", "---", "(")))
    assert " ".join(x for x in LINES if isinstance(x, str)) == script, "LINES differ from script.md"
    cues = [s["cue"] for s in SHOTS]
    assert cues == sorted(set(cues)) and cues[0] == (0, 0) and all(w < max(1, len(words_of(i))) for i, w in cues)
    assert re.sub(r"\(hold [\d.]+ s\) ?", "", " ".join(line_of(s) for s in SHOTS)).strip() == script
    print(len(SHOTS), "shots,", len(script.split()), "words")
    for s in SHOTS:
        print(s["n"], "|", line_of(s))
