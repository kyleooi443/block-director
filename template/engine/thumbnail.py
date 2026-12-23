"""Shorts thumbnail, 1080 x 1920 PNG: one or two film frames, a two-line title across the middle and a stamp.

    python3 engine/thumbnail.py OUT.png "LINE ONE" "LINE TWO" "STAMP" frame.jpg:SHIFT [frame2.jpg:SHIFT] [--title-y=Y]

One frame fills the picture; two frames are stacked (first on top). SHIFT is how many pixels the frame moves up
inside its panel, to bring a face into view. Y is the title's centre (default: the middle). Each title line shrinks
until it fits on one line. Font, colours and the stamp come from THUMBNAIL in brand.py; "" as STAMP leaves it out.
Rendered with Google Chrome in headless mode.
"""
import html, os, re, shutil, sys, tempfile
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
import programs
from brand import THUMBNAIL as LOOK

W, H = 1080, 1920


def page(line1, line2, stamp, frames, title_y):
    panel_h = H // len(frames)
    panels = "".join(
        f'<div class="p" style="top:{k * panel_h}px;height:{panel_h}px;'
        f'background-image:url(\'{programs.url(f)}\');background-position:0 -{shift}px"></div>'
        for k, (f, shift) in enumerate(frames))
    e, dark = html.escape, LOOK["dark"]
    box = LOOK["stamp"] if stamp else None
    corner = f'<div class="stamp" style="color:{box["colour"]};background:{box["background"]};border-color:{box["colour"]}">{e(stamp)}</div>' if box else ""
    return f"""<!doctype html><html><head><style>
@font-face {{ font-family:"Arial Black"; src:local("Arial Black"), local("Liberation Sans Bold"), local("DejaVu Sans Bold"); }}   /* Linux has no Arial Black */
body {{ margin:0; width:{W}px; height:{H}px; overflow:hidden; background:{dark}; position:relative;
       font-family:{LOOK["font"]}, sans-serif; }}
.p {{ position:absolute; left:0; width:{W}px; background-size:{W}px auto; background-repeat:no-repeat; }}
.shade {{ position:absolute; left:0; top:{title_y - 330}px; width:{W}px; height:660px;
         background:linear-gradient(transparent, {dark}8C 30%, {dark}8C 70%, transparent); }}
.title {{ position:absolute; left:0; top:{title_y}px; width:{W}px; transform:translateY(-50%); }}
.t {{ width:{W}px; text-align:center; line-height:1.05; letter-spacing:-2px; white-space:nowrap;
     -webkit-text-stroke:14px {dark}; paint-order:stroke fill; text-shadow:0 12px 0 {dark}; }}
.l1 {{ font-size:200px; color:{LOOK["line1"]}; }}
.l2 {{ font-size:140px; color:{LOOK["line2"]}; }}
.stamp {{ position:absolute; right:56px; top:150px; transform:rotate(8deg); padding:18px 34px; font-size:72px;
         border:10px solid; border-radius:22px;
         box-shadow:0 10px 0 {dark}; }}
</style></head><body>{panels}<div class="shade"></div>
<div class="title"><div class="t l1"><span>{e(line1)}</span></div><div class="t l2"><span>{e(line2)}</span></div></div>
{corner}
<script>for (const s of document.querySelectorAll(".t span")) {{   // shrink a line until it fits the width
  let px = parseFloat(getComputedStyle(s.parentNode).fontSize);
  while (s.getBoundingClientRect().width > {W - 70} && px > 40) s.parentNode.style.fontSize = (px -= 4) + "px"; }}
</script></body></html>"""


def main(out, line1, line2, stamp, *frames):
    title_y = next((int(f.split("=")[1]) for f in frames if f.startswith("--title-y=")), H // 2)
    frames = [f for f in frames if not f.startswith("--")]
    frames = [(m[1], int(m[2])) if (m := re.fullmatch(r"(.+):(-?\d+)", f)) else (f, 0) for f in frames]   # a Windows path has a colon too
    assert 1 <= len(frames) <= 2 and all(os.path.exists(f) for f, _ in frames), frames
    tmp = tempfile.mkdtemp()
    try:
        picture = os.path.join(tmp, "thumb" + os.path.splitext(out)[1])
        programs.draw(page(line1, line2, stamp, frames, title_y), picture, W, H, os.path.join(tmp, "profile"), "--allow-file-access-from-files")
        shutil.copyfile(picture, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)   # Windows may still hold a file of the browser
    print("WROTE", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
