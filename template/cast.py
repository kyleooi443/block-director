"""Who is in the film, what their dogs look like, and this film's own things to hold.

LOOKS: arguments of blocky.jointed(): skin, shirt, pants, outfit (rubakha, kaftan, coat, apron, hanten, suit, None), trim, sash, boots,
hair (short, bowl, curly, topknot), hat (fur, guard, tiara, mitre, cap, top), beard (small, big, huge), and a colour for each.
Faces are chosen shot by shot in blocking.py. Body sizes are fixed (exact Roblox proportions): only SIZE scales a whole person.
"""
import blocky as B, look as L

S = B.STUD
IVAN = dict(shirt="#B8452E", pants="#33415A", outfit="rubakha", trim="#F0D9A0", sash="#E0B040", boots="#3A2A1E", hair="bowl", hair_color="#8A4A20", beard_color="#A85A24")
LOOKS = {"ivan": dict(IVAN, beard="big"),
         "ivan2": dict(IVAN, beard="huge"),
         "guard": dict(shirt="#2F5A46", pants="#22302A", outfit="coat", trim="#D9A62E", sash="#1B2420", boots="#17130F", hat="guard", hat_color="#7A1F1A", skin="#E9BC8C", hair="short", hair_color="#2A1C12")}
SIZE = {}   # share of a grown-up: {"child": 0.66, "teen": 0.78}
DOGS = {"dog": {}}   # arguments of dog.build(): fur, cream, dark


def token(root, col, arg):   # a copper disc with a beard on it, faces -Y
    copper, dark = B.mat("#B8733A", 0.32, 0.9), B.mat("#5A3218", 0.6, 0.6)
    B.cyl("token", 0.42 * S, 0.1 * S, (0, 0, 0), col, copper, root, rot=(90, 0, 0), bevel=0.006)
    B.cyl("token rim", 0.36 * S, 0.11 * S, (0, 0, 0), col, dark, root, rot=(90, 0, 0), bevel=0.004)
    B.cyl("token face", 0.33 * S, 0.12 * S, (0, 0, 0), col, copper, root, rot=(90, 0, 0), bevel=0.004)
    for x, z, wide, tall, metal, out in ((0, -0.06, 0.42, 0.26, dark, 0), (0, -0.16, 0.26, 0.26, dark, 0), (0, 0, 0.16, 0.06, copper, 0.02),   # beard, its tip, mouth
                                         (-0.08, 0.07, 0.18, 0.07, dark, 0.02), (0.08, 0.07, 0.18, 0.07, dark, 0.02), (0, 0.13, 0.07, 0.1, dark, 0),   # moustache, nose
                                         (-0.12, 0.19, 0.06, 0.06, dark, 0), (0.12, 0.19, 0.06, 0.06, dark, 0)):   # eyes
        B.ball("token beard", (wide * S, 0.05 * S, tall * S), (x * S, (-0.06 - out) * S, z * S), col, metal, root)


PROPS = {"token": token}   # name: function(root, col, arg). Everything else shot.thing() knows is in engine/stage.py
