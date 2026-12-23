"""Captions: 1 to 4 words on two lines, one key word stressed. Font, colours, size and height come from CAPTION in brand.py."""
import functools, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brand import CAPTION as LOOK

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "animatic")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CAP_W, CAP_H = 1080, 400
CAP_Y = round(1920 * LOOK["centre"] - CAP_H / 2)        # top edge of the caption strip in the frame
STOP = set("a an the and or but of to in on at for from is are was were be been am i you he she it we they me him "
           "her us them my your his its our their this that these those with as by so if not no up do does did".split())
STOP |= {"that's", "they're", "who's", "he's", "there's", "it's", "which", "while", "until", "because", "when", "then", "can't", "just", "about"}   # never the key word when there is a better one
WEAK = set("a an the of to in on at by from with into his her their its my your and or but so that who".split())


def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         check=True, capture_output=True, text=True).stdout
    return float(out)


def chrome_shot(html, path, w, h):
    src = path + ".html"
    open(src, "w").write(html)
    run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--use-mock-keychain", "--no-first-run",
         "--user-data-dir=" + os.path.join(OUT, ".chrome"), "--force-device-scale-factor=1", f"--window-size={w},{h}",
         "--default-background-color=00000000", "--screenshot=" + path, "file://" + src])
    os.remove(src)


CAP_CSS = (f"font-family:{LOOK['font']};font-weight:{LOOK['weight']};font-size:{LOOK['size']}px;color:{LOOK['colour']};"
           f"-webkit-text-stroke:{LOOK['outline']}px {LOOK['outline_colour']};paint-order:stroke fill;"
           "text-shadow:0 4px 8px rgba(0,0,0,.45);line-height:1.08;text-align:center")


def chunks_of(raw):
    """Splits where a reader would: try every way to cut each phrase into 1-3 word chunks and keep the one that never ends a
    chunk on a small word ("the", "of", "his"...) and avoids one-word chunks (4 words are allowed at a small cost).
    Returns [(index of the chunk's first word, html)]."""
    segs, cur = [], []
    for k, w in enumerate(raw):
        cur.append(k)
        if w[-1] in ",.?!;:":
            segs.append(cur)
            cur = []
    if cur:
        segs.append(cur)

    @functools.lru_cache(None)
    def best(ids, alone):
        if not ids:
            return 0, []
        opts = []
        for sz in (1, 2, 3, 4)[:len(ids)]:
            cost, rest = best(ids[sz:], alone)
            last = raw[ids[sz - 1]].strip('".,?!;:').lower()
            cost += 1 + 5 * (last in WEAK and sz < len(ids)) + 2 * (sz == 1 and not alone) + 2 * (sz == 4)
            opts.append((cost, [ids[:sz]] + rest))
        return min(opts, key=lambda o: o[0])

    out = []
    for seg in segs:
        for ids in best(tuple(seg), len(seg) == 1)[1]:
            words = [raw[k] for k in ids]
            core = [w.strip('".,?!;:') for w in words]
            cand = [j for j, c in enumerate(core) if c.lower() not in STOP] or list(range(len(core)))
            key = max(cand, key=lambda j: (len(core[j]), j))
            if LOOK["key_caps"]:
                words[key] = words[key].upper()
            if LOOK["key_colour"]:
                words[key] = f'<span style="color:{LOOK["key_colour"]}">{words[key]}</span>'
            top = -(-len(words) // 2)
            out.append((ids[0], " ".join(words[:top]) + ("<br>" + " ".join(words[top:]) if len(words) > 1 else "")))
    return out


def caption_images(texts):
    """One transparent CAP_W x CAP_H image per distinct caption chunk, from a single Chrome screenshot."""
    uniq = sorted(set(texts))
    cols = 4
    rows = (len(uniq) + cols - 1) // cols
    cells = "".join(f'<div style="width:{CAP_W}px;height:{CAP_H}px;display:flex;align-items:center;justify-content:center;'
                    f'{CAP_CSS}"><div>{w}</div></div>' for w in uniq)
    sheet = os.path.join(OUT, "caps-sheet.png")
    chrome_shot(f'<html><body style="margin:0;background:transparent;display:grid;grid-template-columns:repeat({cols},{CAP_W}px)">'
                f'{cells}</body></html>', sheet, cols * CAP_W, rows * CAP_H)
    shutil.rmtree(os.path.join(OUT, "caps"), ignore_errors=True)
    os.makedirs(os.path.join(OUT, "caps"))
    paths = {}
    for k, w in enumerate(uniq):
        p = os.path.join(OUT, "caps", f"{k:03d}.png")
        run(["ffmpeg", "-y", "-i", sheet, "-vf", f"crop={CAP_W}:{CAP_H}:{(k % cols) * CAP_W}:{(k // cols) * CAP_H}", p])
        paths[w] = p
    blank = os.path.join(OUT, "caps", "blank.png")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=black@0.0:s={CAP_W}x{CAP_H},format=rgba", "-frames:v", "1", blank])
    return paths, blank


if __name__ == "__main__":   # self-check
    LOOK = {**LOOK, "key_caps": True, "key_colour": None}
    assert [h for _, h in chunks_of("Three fingers were cut from his right hand".split())] == ["Three<br>FINGERS", "were<br>CUT", "from his<br>RIGHT hand"]
    print("captions.py self-check passed")
