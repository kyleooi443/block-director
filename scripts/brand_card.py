"""One picture that shows a brand file at work: a caption on the left, a thumbnail on the right.

    python3 brand_card.py brand.py card.jpg [picture.jpg] [--title="LINE ONE|LINE TWO|STAMP"]

Without a picture it takes one from examples/demo.jpg. The film folder does not have to exist yet.
"""
import importlib.util, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = [a for a in sys.argv[1:] if not a.startswith("--title=")]
if len(args) < 2:
    sys.exit(__doc__)
spec = importlib.util.spec_from_file_location("brand", args[0])
brand = sys.modules["brand"] = importlib.util.module_from_spec(spec)   # captions.py and thumbnail.py import this one, not the template's
spec.loader.exec_module(brand)
sys.path.insert(0, os.path.join(SKILL, "template", "engine"))
import captions as A, programs, thumbnail

words = brand.NAME.upper().split()
half = -(-len(words) // 2)
title = next((a[8:].split("|") for a in sys.argv if a.startswith("--title=")), [" ".join(words[:half]), " ".join(words[half:]), "STAMP"])
programs.ffmpeg()
A.OUT = tempfile.mkdtemp()
try:
    picture = os.path.join(A.OUT, "picture.png")
    source, crop = (args[2], "") if len(args) > 2 else (os.path.join(SKILL, "examples", "demo.jpg"), "crop=540:960:0:0,")
    A.run(["ffmpeg", "-y", "-i", source, "-vf", crop + "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", picture])
    text = A.chunks_of((brand.OPENING or "Captions look like this.").split())[0][1]
    caption = A.caption_images([text])[0][text]
    thumb = os.path.join(A.OUT, "thumb.png")
    thumbnail.main(thumb, *(title + ["", ""])[:3], picture)
    A.run(["ffmpeg", "-y", "-i", picture, "-i", caption, "-i", thumb, "-filter_complex", f"[0][1]overlay=0:{A.CAP_Y}[c];[c][2]hstack,scale=1080:-2", "-frames:v", "1", "-q:v", "2", args[1]])
finally:
    shutil.rmtree(A.OUT, ignore_errors=True)   # Windows may still hold a file of the browser
print("WROTE", args[1])
