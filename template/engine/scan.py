"""Finds pictures that flash: one or two frames that differ from both neighbours while those two are alike.

    sh run.sh scan half        (or full)
"""
import os, subprocess, sys, tempfile
import numpy as np
sys.dont_write_bytecode = True
ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)
W, H = 27, 48


def flashes(x):
    """Frame numbers in x (frames, pixels) that flash, for flashes of one or two frames."""
    d = lambda a, b: np.abs(x[a] - x[b]).mean()
    return [f for n in (1, 2) for f in range(1, len(x) - n) if min(d(f, f - 1), d(f + n - 1, f + n)) > 8 + 3 * d(f - 1, f + n)]


def main(size):
    folder = os.path.join(ROOT, "film", size)
    names = sorted(n for n in os.listdir(folder) if n.endswith(".jpg") and ".part" not in n)
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as t:
        t.write("".join(f"file '{os.path.join(folder, n)}'\n" for n in names))
        t.flush()
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", t.name, "-vf", f"scale={W}:{H}:flags=area", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, stdin=subprocess.DEVNULL, check=True).stdout
    x = np.frombuffer(raw, np.uint8).reshape(-1, W * H * 3).astype(np.float32)
    assert len(x) == len(names), (len(x), len(names))
    bad = flashes(x)
    for f in bad:
        print("FLASH", names[f])
    print("FLASHES", len(bad), "in", len(x), "pictures")


if __name__ == "__main__":
    t = np.zeros((20, 9), np.float32) + np.arange(20)[:, None]
    assert flashes(t) == []
    t[7] += 60
    t[12:14] += 60
    assert flashes(t) == [7, 12]
    main(sys.argv[1])
