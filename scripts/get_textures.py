"""Fetches library/polyhaven again (35 files, 81 MB, CC0) when the skill was copied without it. Ask the user first.

    python3 get_textures.py          lists the files and sizes, downloads nothing
    python3 get_textures.py --yes    downloads them and checks each against Poly Haven's checksum
"""
import hashlib, json, os, sys, urllib.request

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "polyhaven")
TEX = "weathered_planks wood_planks_grey hinoki_planks dirt_floor clay_plaster beige_wall_001 rough_linen sakura_bark".split()
MODELS = "namaqualand_stones_01 grass_medium_01".split()


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "texture-fetch/1.0"}), timeout=120).read()


def files():
    info = lambda k: json.loads(get("https://api.polyhaven.com/files/" + k))
    for t in TEX:
        j = info(t)
        for kind in ("Diffuse", "nor_gl", "Rough"):
            yield f"tex/{t}/{t}_{kind}_2k.jpg", j[kind]["2k"]["jpg"]
    yield "hdri/kloppenheim_06_puresky_4k.hdr", info("kloppenheim_06_puresky")["hdri"]["4k"]["hdr"]
    for m in MODELS:
        g = info(m)["gltf"]["1k"]["gltf"]
        yield f"models/{m}/{m}_1k.gltf", g
        for rel, f in g["include"].items():
            yield f"models/{m}/{rel}", f


total = 0
for rel, f in files():
    path = os.path.normpath(os.path.join(OUT, rel))
    assert path.startswith(OUT + os.sep), rel   # names come from the network
    total += f["size"]
    if "--yes" in sys.argv and not os.path.exists(path):
        data = get(f["url"])
        assert hashlib.md5(data).hexdigest() == f["md5"], "damaged download: " + rel
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "wb").write(data)
    print(f"{f['size'] / 1e6:6.1f} MB  {rel}{'' if os.path.exists(path) else '  (missing)'}")
print(f"{total / 1e6:.1f} MB in all")
