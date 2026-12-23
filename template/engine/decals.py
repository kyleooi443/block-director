"""Flat decals in the Roblox avatar style: faces and shirt fronts.

Each decal is drawn as SVG on a 512 x 512 canvas and saved as a transparent PNG with headless
Google Chrome, cached in engine/decals/ by a hash of the drawing. Plain Python (no bpy).

A face canvas covers the head seen from the front: canvas width = head width, canvas centre =
head centre. A shirt canvas covers the front of the torso. The faces are our own drawings
in the general style of Roblox faces; they are not copies of Roblox catalog faces.
"""
import hashlib, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "decals")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
INK, MOUTH, TONGUE, SWEAT = "#161616", "#5A1212", "#E8605A", "#9ED8FF"

# face layout on the canvas; blocky.py turns these into head positions
EYE_DX, EYE_Y, BROW_Y, MOUTH_Y = 79, 215, 150, 340
FACES = ("smile", "happy", "smug", "relieved", "worried", "suspicious", "angry", "shocked", "terrified",
         "sneeze", "neutral", "rage", "shriek", "evil", "dead", "cry", "strain", "ouch", "determined", "yell")


def png(svg, px=1024):
    """Path of a transparent PNG of the SVG drawing, made once and then cached."""
    os.makedirs(CACHE, exist_ok=True)
    key = hashlib.sha1(f"{px}|{svg}".encode()).hexdigest()[:12]
    out = os.path.join(CACHE, key + ".png")
    if not os.path.exists(out):
        src = os.path.join(CACHE, key + ".html")
        with open(src, "w") as f:
            f.write('<!DOCTYPE html><html><body style="margin:0;background:transparent">'
                    f'<svg xmlns="http://www.w3.org/2000/svg" width="{px}" height="{px}" viewBox="0 0 512 512">'
                    f'{svg}</svg></body></html>')
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--use-mock-keychain",
                        "--no-first-run", "--user-data-dir=" + os.path.join(CACHE, ".chrome"),
                        "--force-device-scale-factor=1", f"--window-size={px},{px}",
                        "--default-background-color=00000000", "--screenshot=" + out, "file://" + src],
                       check=True, capture_output=True, timeout=120)
        os.remove(src)
        if not os.path.exists(out):
            raise RuntimeError("Chrome wrote no decal for " + key)
    return out


# ---------- faces ----------

def _line(d, w=11, c=INK):
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def _dot_eye(x, y, rx=20, ry=36):
    return (f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{INK}"/>'
            f'<ellipse cx="{x - rx * 0.32:.1f}" cy="{y - ry * 0.4:.1f}" rx="{rx * 0.34:.1f}" ry="{ry * 0.24:.1f}" fill="#fff"/>')


def _wide_eye(x, y, rx=36, ry=42, pupil=13, look=0):
    return (f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#fff" stroke="{INK}" stroke-width="7"/>'
            f'<circle cx="{x + look}" cy="{y + 3}" r="{pupil}" fill="{INK}"/>'
            f'<circle cx="{x + look - pupil * 0.35:.1f}" cy="{y + 3 - pupil * 0.35:.1f}" r="{max(pupil * 0.3, 2.5):.1f}" fill="#fff"/>')


def _lid_eye(x, y, i, look=0):
    """Half-closed eye: a dot eye cut by a straight lid."""
    return (f'<clipPath id="lid{i}"><rect x="{x - 40}" y="{y - 8}" width="80" height="90"/></clipPath>'
            f'<ellipse cx="{x + look}" cy="{y + 4}" rx="21" ry="30" fill="{INK}" clip-path="url(#lid{i})"/>'
            f'<circle cx="{x + look - 7}" cy="{y + 6}" r="5" fill="#fff"/>' + _line(f"M{x - 30} {y - 8} L{x + 30} {y - 9}", 9))


def _sweat(x, y):
    return (f'<path d="M{x} {y} Q{x + 17} {y + 28} {x} {y + 40} Q{x - 17} {y + 28} {x} {y} Z" fill="{SWEAT}" '
            f'stroke="{INK}" stroke-width="5"/>')


def _open_mouth(path, cid, tongue_y):
    return (f'<clipPath id="{cid}"><path d="{path}"/></clipPath>'
            f'<path d="{path}" fill="{MOUTH}"/>'
            f'<ellipse cx="256" cy="{tongue_y}" rx="34" ry="18" fill="{TONGUE}" clip-path="url(#{cid})"/>'
            f'<path d="{path}" fill="none" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>')


def _o_mouth(rx, ry):
    m = MOUTH_Y
    return _open_mouth(f"M{256 - rx} {m} A{rx} {ry} 0 1 0 {256 + rx} {m} A{rx} {ry} 0 1 0 {256 - rx} {m} Z", "om",
                       m + ry * 0.8)


def _teeth_mouth(path, cid, tongue_y, teeth_bottom):
    """Open mouth with a row of white teeth along the top and a tongue, for over-the-top grins and yells."""
    return (f'<clipPath id="{cid}"><path d="{path}"/></clipPath>'
            f'<path d="{path}" fill="{MOUTH}"/>'
            f'<rect x="120" y="{MOUTH_Y - 40}" width="272" height="{teeth_bottom - MOUTH_Y + 40}" fill="#fff" clip-path="url(#{cid})"/>'
            f'<ellipse cx="256" cy="{tongue_y}" rx="40" ry="20" fill="{TONGUE}" clip-path="url(#{cid})"/>'
            f'<path d="{path}" fill="none" stroke="{INK}" stroke-width="9" stroke-linejoin="round"/>')


def face_svg(kind, mustache=None, look=0):
    """One face. kind is one of FACES; mustache is a colour for a thin painted mustache.
    look: how far the eyes glance sideways, in canvas pixels (+ is to the viewer's right; about 12 for dot and lid
    eyes, 20 for wide eyes). Only smile, smug, worried, suspicious, angry, shocked, neutral and determined glance."""
    L, R, Y, B, M = 256 - EYE_DX, 256 + EYE_DX, EYE_Y, BROW_Y, MOUTH_Y
    s = []

    def brows(left, right, w=12):
        s.extend([_line(left, w), _line(right, w)])

    if kind == "smile":
        s += [_dot_eye(L + look, Y), _dot_eye(R + look, Y), _line(f"M196 {M - 12} Q256 {M + 44} 316 {M - 12}", 9)]
    elif kind == "happy":
        s += [_line(f"M{L - 26} {Y + 10} Q{L} {Y - 24} {L + 26} {Y + 10}", 11),
              _line(f"M{R - 26} {Y + 10} Q{R} {Y - 24} {R + 26} {Y + 10}", 11),
              _open_mouth(f"M194 {M - 16} Q256 {M + 72} 318 {M - 16} Z", "hm", M + 30)]
        s += [f'<ellipse cx="{x}" cy="{Y + 62}" rx="28" ry="14" fill="#FF6B6B" opacity=".45"/>' for x in (L - 30, R + 30)]
    elif kind == "smug":
        s += [_lid_eye(L, Y, 0, 4 + look), _lid_eye(R, Y, 1, 4 + look)]
        brows(f"M148 {B + 14} L206 {B + 16}", f"M306 {B + 6} Q338 {B - 22} 370 {B - 4}")
        s.append(_line(f"M206 {M + 6} Q262 {M + 26} 300 {M + 2} Q314 {M - 8} 320 {M - 22}", 9))
    elif kind == "relieved":
        s += [_line(f"M{L - 26} {Y - 4} Q{L} {Y + 20} {L + 26} {Y - 4}", 11),
              _line(f"M{R - 26} {Y - 4} Q{R} {Y + 20} {R + 26} {Y - 4}", 11)]
        brows(f"M150 {B + 6} Q178 {B - 8} 206 {B + 4}", f"M306 {B + 4} Q334 {B - 8} 362 {B + 6}", 10)
        s += [_line(f"M200 {M - 10} Q256 {M + 36} 312 {M - 10}", 9), _sweat(392, 118)]
    elif kind == "worried":
        s += [_wide_eye(L, Y, pupil=12, look=look), _wide_eye(R, Y, pupil=12, look=look)]
        brows(f"M144 {B + 14} L208 {B - 10}", f"M304 {B - 10} L368 {B + 14}")
        s += [_line(f"M206 {M + 4} Q224 {M - 12} 242 {M + 2} Q260 {M + 16} 278 {M + 2} Q296 {M - 12} 306 {M}", 8),
              _sweat(394, 112)]
    elif kind == "suspicious":
        s += [_lid_eye(L, Y, 0, 9 + look), _lid_eye(R, Y, 1, 9 + look)]
        brows(f"M146 {B - 4} L208 {B + 16}", f"M304 {B + 2} L368 {B - 8}")
        s.append(_line(f"M224 {M + 6} L294 {M - 2}", 9))
    elif kind == "angry":
        s += [_dot_eye(L + look, Y + 4, 19, 30), _dot_eye(R + look, Y + 4, 19, 30)]
        brows(f"M142 {B - 8} L212 {B + 24}", f"M300 {B + 24} L370 {B - 8}", 15)
        s.append(_line(f"M206 {M + 20} Q256 {M - 20} 306 {M + 20}", 9))
    elif kind == "shocked":
        s += [_wide_eye(L, Y, pupil=9, look=look), _wide_eye(R, Y, pupil=9, look=look)]
        brows(f"M144 {B - 12} Q178 {B - 36} 212 {B - 16}", f"M300 {B - 16} Q334 {B - 36} 368 {B - 12}")
        s.append(_o_mouth(26, 34))
    elif kind == "terrified":
        s += [_wide_eye(L, Y, 40, 46, 7), _wide_eye(R, Y, 40, 46, 7)]
        brows(f"M140 {B} L206 {B - 30}", f"M306 {B - 30} L372 {B}")
        s.append(f'<rect x="184" y="{M - 28}" width="144" height="58" rx="24" fill="#fff" stroke="{INK}" stroke-width="8"/>')
        s += [_line(f"M{x} {M - 26} L{x} {M + 28}", 5) for x in (220, 256, 292)]
        s += [_line(f"M188 {M + 1} L324 {M + 1}", 5), _sweat(100, 112), _sweat(400, 104)]
    elif kind == "sneeze":
        s += [_line(f"M{L - 22} {Y - 18} L{L + 16} {Y} L{L - 22} {Y + 18}", 11),
              _line(f"M{R + 22} {Y - 18} L{R - 16} {Y} L{R + 22} {Y + 18}", 11)]
        brows(f"M146 {B + 4} L208 {B + 20}", f"M304 {B + 20} L366 {B + 4}")
        s.append(_o_mouth(40, 30))
    elif kind == "rage":   # red face, V brows, mouth wide open yelling
        s += [_dot_eye(L, Y + 4, 24, 36), _dot_eye(R, Y + 4, 24, 36)]
        s += [f'<ellipse cx="{x}" cy="{Y + 70}" rx="36" ry="22" fill="#FF2E2E" opacity=".6"/>' for x in (L - 34, R + 34)]
        brows(f"M120 {B - 26} L214 {B + 32}", f"M298 {B + 32} L392 {B - 26}", 24)
        s.append(_teeth_mouth(f"M168 {M - 8} Q256 {M + 8} 344 {M - 8} Q334 {M + 96} 256 {M + 100} Q178 {M + 96} 168 {M - 8} Z",
                              "rg", M + 50, M + 22))
    elif kind == "shriek":   # eyes huge, brows up high, mouth a black O
        s += [_wide_eye(L, Y - 4, 50, 58, 16), _wide_eye(R, Y - 4, 50, 58, 16)]
        brows(f"M118 {B - 34} Q170 {B - 62} 214 {B - 30}", f"M298 {B - 30} Q342 {B - 62} 394 {B - 34}", 14)
        s.append(_o_mouth(62, 74))
    elif kind == "evil":   # slit eyes, brows slanting in, wide toothy grin
        s += [_line(f"M{L - 34} {Y + 4} L{L + 30} {Y - 6}", 16), _line(f"M{R - 30} {Y - 6} L{R + 34} {Y + 4}", 16)]
        brows(f"M138 {B + 2} L214 {B + 34}", f"M298 {B + 34} L374 {B + 2}", 16)
        s.append(_teeth_mouth(f"M140 {M - 20} Q256 {M + 26} 372 {M - 20} Q344 {M + 92} 256 {M + 96} Q168 {M + 92} 140 {M - 20} Z",
                              "eg", M + 38, M + 14))
    elif kind == "dead":   # X eyes, slack jaw, tongue out (a corpse)
        for x in (L, R):
            s += [_line(f"M{x - 24} {Y - 24} L{x + 24} {Y + 24}", 13), _line(f"M{x + 24} {Y - 24} L{x - 24} {Y + 24}", 13)]
        s.append(_open_mouth(f"M196 {M} Q256 {M + 46} 316 {M} Q256 {M + 16} 196 {M} Z", "dd", M + 22))
    elif kind == "cry":   # shut eyes, tears, wobbly open frown
        s += [_line(f"M{L - 28} {Y + 6} Q{L} {Y - 22} {L + 28} {Y + 6}", 12),
              _line(f"M{R - 28} {Y + 6} Q{R} {Y - 22} {R + 28} {Y + 6}", 12)]
        brows(f"M140 {B - 6} Q180 {B + 16} 214 {B - 14}", f"M298 {B - 14} Q332 {B + 16} 372 {B - 6}", 12)
        s += [_sweat(L - 36, Y + 26), _sweat(R + 36, Y + 26)]
        s.append(_open_mouth(f"M200 {M + 26} Q256 {M - 24} 312 {M + 26} Q256 {M + 66} 200 {M + 26} Z", "cy", M + 32))
    elif kind == "strain":   # lifting something heavy: eyes squeezed, brows down, gritted teeth, sweat
        s += [_line(f"M{L - 28} {Y - 12} L{L + 22} {Y + 4} L{L - 24} {Y + 16}", 12),
              _line(f"M{R + 28} {Y - 12} L{R - 22} {Y + 4} L{R + 24} {Y + 16}", 12)]
        brows(f"M136 {B + 2} L212 {B + 32}", f"M300 {B + 32} L376 {B + 2}", 15)
        s.append(f'<rect x="190" y="{M - 22}" width="132" height="50" rx="16" fill="#fff" stroke="{INK}" stroke-width="8"/>')
        s += [_line(f"M{x} {M - 20} L{x} {M + 26}", 5) for x in (223, 256, 289)]
        s += [_line(f"M194 {M + 3} L318 {M + 3}", 5), _sweat(404, 110)]
        s += [f'<ellipse cx="{x}" cy="{Y + 66}" rx="32" ry="18" fill="#FF4A3A" opacity=".5"/>' for x in (L - 32, R + 32)]
    elif kind == "ouch":   # just hit the ground: crossed-out eyes, crooked mouth
        s += [_line(f"M{L - 26} {Y - 20} L{L + 20} {Y} L{L - 26} {Y + 20}", 13),
              _line(f"M{R + 26} {Y - 20} L{R - 20} {Y} L{R + 26} {Y + 20}", 13)]
        brows(f"M142 {B + 20} L208 {B - 6}", f"M304 {B - 6} L370 {B + 20}")
        s.append(_line(f"M194 {M + 14} Q214 {M - 14} 234 {M + 8} Q256 {M + 30} 278 {M + 6} Q298 {M - 14} 318 {M + 14}", 10))
    elif kind == "yell":   # furious: V brows, red cheeks, mouth open wide and turned down
        s += [_dot_eye(L, Y + 4, 22, 32), _dot_eye(R, Y + 4, 22, 32)]
        s += [f'<ellipse cx="{x}" cy="{Y + 66}" rx="34" ry="20" fill="#FF2E2E" opacity=".55"/>' for x in (L - 34, R + 34)]
        brows(f"M126 {B - 14} L214 {B + 30}", f"M298 {B + 30} L386 {B - 14}", 20)
        s.append(_teeth_mouth(f"M176 {M + 66} Q180 {M - 22} 256 {M - 24} Q332 {M - 22} 336 {M + 66} Q256 {M + 34} 176 {M + 66} Z", "yl", M + 62, M + 2))
    elif kind == "determined":   # eyes set on the job, mouth pressed flat
        s += [_dot_eye(L + look, Y + 6, 20, 28), _dot_eye(R + look, Y + 6, 20, 28)]
        brows(f"M144 {B + 8} L212 {B + 26}", f"M300 {B + 26} L368 {B + 8}", 14)
        s.append(_line(f"M222 {M + 2} Q256 {M - 8} 292 {M + 2}", 10))
    else:
        assert kind == "neutral", f"no face called {kind!r}: {FACES}"
        s += [_dot_eye(L + look, Y), _dot_eye(R + look, Y), _line(f"M226 {M} L286 {M}", 9)]
    if mustache:
        s.append(_line(f"M252 {M - 34} Q222 {M - 50} 194 {M - 26}", 11, mustache))
        s.append(_line(f"M260 {M - 34} Q290 {M - 50} 318 {M - 26}", 11, mustache))
    return "".join(s)


# ---------- shirt fronts ----------

def _fold(d):
    return f'<path d="{d}" fill="none" stroke="#000" stroke-opacity=".09" stroke-width="18" stroke-linecap="round"/>'


def _sash(belt, y=398):
    return (f'<rect x="0" y="{y}" width="512" height="50" fill="{belt}"/>'
            f'<rect x="0" y="{y + 6}" width="512" height="5" fill="#000" opacity=".15"/>'
            f'<ellipse cx="150" cy="{y + 25}" rx="26" ry="30" fill="{belt}" stroke="#000" stroke-opacity=".25" stroke-width="4"/>'
            f'<rect x="124" y="{y + 44}" width="20" height="{512 - y - 44}" rx="6" fill="{belt}"/>'
            f'<rect x="156" y="{y + 44}" width="20" height="{512 - y - 54}" rx="6" fill="{belt}"/>')


def shirt_svg(style, trim="#7A1A12", belt=None):
    """Front of a shirt. style: rubakha (Russian side-button shirt), kaftan, coat, apron, suit, hanten.

    hanten: a Japanese work jacket, drawn for the upper torso of a jointed body. The wearer's left side lies over the
    right (the viewer sees a "y"); the other way round is how the dead are dressed, so never mirror it."""
    s = [_fold("M118 70 Q104 240 128 380"), _fold("M394 70 Q408 240 384 380"), _fold("M206 240 Q220 300 202 370")]
    if style == "rubakha":
        s.append(f'<path d="M166 0 Q256 92 346 0" fill="none" stroke="{trim}" stroke-width="30"/>')
        s.append(f'<rect x="292" y="22" width="38" height="200" rx="8" fill="{trim}"/>')
        s.append(_line("M302 40 L320 58 L302 76 L320 94 L302 112 L320 130 L302 148 L320 166 L302 184 L320 202", 5, "#F2D27A"))
        s += [f'<rect x="0" y="482" width="512" height="30" fill="{trim}"/>',
              _line("M0 497 " + " ".join(f"L{x} {489 if i % 2 else 505}" for i, x in enumerate(range(16, 520, 16))), 4, "#F2D27A")]
        if belt:
            s.append(_sash(belt, 392))
    elif style == "kaftan":
        s.append(f'<rect x="168" y="0" width="176" height="34" rx="12" fill="#3B2A1E"/>')
        s.append('<path d="M256 34 L256 512" stroke="#000" stroke-opacity=".3" stroke-width="6"/>')
        for y in (82, 142, 202, 262, 322):
            s.append(_line(f"M200 {y} L312 {y}", 12, trim))
            s += [f'<circle cx="{x}" cy="{y}" r="11" fill="{trim}"/>' for x in (200, 312)]
            s.append(f'<circle cx="256" cy="{y}" r="9" fill="#F7E3A3" stroke="#000" stroke-opacity=".3" stroke-width="3"/>')
        if belt:
            s.append(_sash(belt, 392))
    elif style == "coat":
        s.append('<path d="M256 110 L256 512" stroke="#000" stroke-opacity=".35" stroke-width="5"/>')
        for y in range(140, 500, 48):
            s.append(f'<circle cx="276" cy="{y}" r="10" fill="{trim}" stroke="#7A5A14" stroke-width="3"/>')
            s.append(_line(f"M214 {y} L246 {y}", 6, trim))
        for x in (78, 336):
            s.append(f'<path d="M{x} 420 L{x + 98} 420 L{x + 90} 452 L{x + 8} 452 Z" fill="#000" opacity=".18"/>')
        s.append('<path d="M222 0 L290 0 L284 74 Q256 128 228 74 Z" fill="#FFFDF6" stroke="#CFC8B8" stroke-width="4"/>')
        s.append(_line("M234 84 Q256 104 278 84", 4, "#CFC8B8"))
    elif style == "apron":
        s.append(f'<path d="M138 150 L110 0 L144 0 L170 150 Z M374 150 L402 0 L368 0 L342 150 Z" fill="{trim}"/>')
        s.append(f'<rect x="112" y="150" width="288" height="362" rx="22" fill="{trim}"/>')
        s.append('<rect x="290" y="210" width="82" height="96" rx="10" fill="#000" opacity=".18"/>')
        s.append(f'<rect x="306" y="186" width="14" height="70" rx="4" fill="{INK}"/>')
        s.append(_line("M340 196 L352 250 M356 196 L338 250", 7, "#C9CED6"))
    elif style == "hanten":
        s.append('<path d="M196 40 L316 40 L262 300 Z" fill="#F2C48D"/>')   # bare chest in the V
        s.append(f'<path d="M172 40 L214 40 L288 300 L250 330 Z" fill="{trim}"/>')
        s.append(f'<path d="M340 40 L298 40 L176 470 L222 470 Z" fill="{trim}"/>')
        s.append(_line("M298 40 L176 470", 5, "#00000055") + _line("M214 40 L270 236", 5, "#00000055"))
    elif style == "suit":
        s.append('<path d="M196 0 L256 172 L316 0 Z" fill="#FFF4DC"/>')
        s.append(f'<path d="M196 0 L256 172 L232 196 L160 40 Z M316 0 L256 172 L280 196 L352 40 Z" fill="#000" opacity=".28"/>')
        s += [f'<circle cx="256" cy="{y}" r="11" fill="#D9A62E"/>' for y in (250, 322)]
        s.append(f'<path d="M352 112 L400 112 L388 140 L376 124 L364 140 Z" fill="{trim}"/>')
    else:
        raise ValueError(f"no outfit called {style!r}")
    return "".join(s)


if __name__ == "__main__":
    # contact sheet of every face and shirt, for checking the drawings by eye
    cells = [f'<div><img src="{png(face_svg(k), 256)}"><p>{k}</p></div>' for k in FACES]
    cells += [f'<div style="background:#8A8F99"><img src="{png(shirt_svg(k, "#7A1A12" if k != "coat" else "#D9A62E", "#A32418"), 256)}"><p>{k}</p></div>'
              for k in ("rubakha", "kaftan", "coat", "apron", "suit", "hanten")]
    out = os.path.join(CACHE, "sheet.html")
    with open(out, "w") as f:
        f.write('<html><body style="margin:20px;font:16px Arial;display:grid;grid-template-columns:repeat(6,256px);gap:12px">'
                + "".join(c.replace("<div>", '<div style="background:#F2C48D">') for c in cells) + "</body></html>")
    print(out)
