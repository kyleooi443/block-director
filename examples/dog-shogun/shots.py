"""Storyboard of the film as data: the narration, the shots, and when each one starts.

Every shot starts on a spoken word, so the picture follows the voice: record the voice again and the cuts move with it.
animatic.py writes storyboard.md from this file and times it; previz.py stages the same shots in Blender.
"""
import re

# One sentence each, word for word from script.md. A number is a hold: seconds without a voice.
LINES = ["In this town, hurting a dog can get you killed, which Kuma just remembered, while the dog walks off with his fish.",   # 0
         "It was a real law in Japan in 1687.",   # 1
         "Born in the Year of the Dog, Shogun Tsunayoshi wants animals protected by law.",   # 2
         "With thirteen death sentences on record, Kuma refuses to be fourteen, so a new plan: ignore the dog, sell a fish.",   # 3
         "But a notice bans selling live fish for food, so Kuma grabs a knife, and the next day another bans rushing to kill them.",   # 4
         "They can't be sold alive or killed in a hurry, so now they're pets.",   # 5
         "Then the dog comes back, and if Kuma feeds him, everyone says it's his dog, but if he doesn't, that's illegal too.",   # 6
         "Eight years later comes a miracle: the government builds giant kennels and sends for the dog, whose paperwork calls him \"honourable dog\", and Kuma happily pulls the cart himself.",   # 7
         "But then he gets the bill, because the town pays for the dogs' food: rice, bean paste, and...",   # 8
         1.0,   # 9
         "sardines.",   # 10
         "So he's still feeding that dog.",   # 11
         "One night, something moves in a basket on the bridge, and Kuma's sure it's another dog, until he finds a baby.",   # 12
         "But the same laws protect sick travellers and abandoned children, so whoever finds a child must keep it safe or find someone who will.",   # 13
         "Kuma looks around for someone,",   # 14
         2.0,   # 15
         "and it's him.",   # 16
         "There's also a puppy with a very familiar face.",   # 17
         "By 1707, Kuma has a kid, a dog and a ban on eel, so they sell \"conger eel\", which is just eel.",   # 18
         "Real teahouses tried it too, until the government banned it by name.",   # 19
         "In 1709, the shogun dies, and his last wish is to keep the animal laws, but they start vanishing within days, while the one protecting abandoned children stays.",   # 20
         "So now nothing protects the dog, but Kuma gives him a fish, and when the dog takes two, up goes the pole, but he's spent twenty-two years living..."]   # 21
SPOKEN = {"1687": "sixteen eighty-seven", "1695": "sixteen ninety-five", "1707": "seventeen oh seven", "1709": "seventeen oh nine"}

SCENES = {1: "Street, 1687", 2: "Shogun's room, 1687", 3: "Street", 4: "Stall: the two notices", 5: "Stall: the dog", 6: "Kennels, 1695", 7: "The bill",
          8: "Bridge, dusk", 9: "Stall, 1707", 10: "Shogun's room and notice board, 1709", 11: "Street, 1709"}

# (scene, (line, word it starts on), set, action, object touched, size, angle, camera move and its reason, expression, transition out, sound)
_ = None
SHOTS = [
    # 1 street, 1687
    (1, (0, 0), "street", "Kuma swings his carrying pole down at the dog. It stops dead a hand's width short.", "carrying pole", "Medium wide", "Low, side on", "Fast push with the swing, stops when the pole stops (follow)", "Kuma `rage`, then `shocked`", "Cut on the stop", "Pole whoosh, cut to nothing. Crowd gasp"),
    (1, (0, 5), "street", "The pole tip trembles above the dog's nose. He goes on chewing.", "pole; fish in the dog's mouth", "Close-up", "Dog's height", "None: the stillness is the joke", "Dog half asleep", "Cut", "Wet chewing, one fly"),
    (1, (0, 10), "street", "Kuma's eyes slide to the crowd, then to the notice. He swallows.", "pole", "Close-up", "Eye level", "Short push (react)", "`rage` to `terrified`", "Cut", "Gulp"),
    (1, (0, 14), "street", "He hides the pole behind his back and bows. The dog trots off at the lens with the fish.", "pole; stolen fish", "Wide", "Ground level", "Tracks back with the dog (follow)", "Kuma `smile`, teeth shut", "The dog runs past the lens (6 frames)", "Paws on dirt, crowd starts to mutter"),
    # 2 shogun's room
    (2, (1, 0), "room", "The shogun writes. Two officials bow until their heads touch the floor.", "brush, paper", "Wide", "High, centred", "None: power does not move", "Shogun calm", "Cut", "Room tone, cloth on straw mat. The street is gone"),
    (2, (2, 7), "room", "He finishes a stroke, looks up and holds out the paper.", "brush, paper", "Medium close", "Low, frontal", "Slow push (reveal his face)", "Shogun `smile`", "Cut on the paper", "Brush on paper"),
    (2, (2, 12), "room", "The seal comes down on the law.", "seal, paper", "Insert", "Top-down", "Small bounce with the hit (react)", _, "Cut on the hit", "Heavy wooden thump"),
    (2, (2, 0), "room", "The shogun turns to the lens. The dog on the next cushion turns too, at the same moment.", "fan", "Medium", "Frontal, symmetrical", "None", "Shogun `neutral`, dog the same", "Cut", "Two small head-turn creaks, together"),
    (2, None, "room", "An official looks at the lens, then very quickly away.", "floor", "Close-up", "Eye level, at the floor", "None", "Official `worried`, eyes left", "He slaps the notice on the lens (6 frames)", "Paper slap"),
    # 3 street
    (3, (3, 0), "street", "The crowd steps back from Kuma in a ring. He turns, alone in the middle.", "pole, dropped", "Wide", "Top-down", "Slow rise (reveal how alone he is)", "Kuma `worried`", "Cut", "Many sandals shuffle, pole clatters"),
    (3, (3, 3), "street", "A clerk's brush adds stroke thirteen to a list. Line fourteen is empty.", "brush, ledger", "Insert", "Over the clerk's shoulder", "Tilt down one line, to 14 (reveal)", _, "Cut", "Brush strokes, page rustle"),
    (3, (3, 6), "street", "The clerk looks up at Kuma, brush ready. Kuma shakes his head and both hands.", "brush, ledger", "Medium, then close", "Over the shoulder", "Push to Kuma's eyes (react)", "Kuma `terrified`", "Whip pan right (6 frames)", "Sleeves flapping, whip of air"),
    # 4 stall, two notices
    (4, (3, 11), "street", "Kuma heaves a tub of fish onto the table, his back to the dog. The dog sits and stares.", "fish tub", "Medium wide", "Eye level", "Drifts right to find the dog (reveal)", "Kuma `determined`", "Cut on the splash", "Tub thud, water slop"),
    (4, (3, 18), "street", "He holds up a fish by the tail. A customer reaches out with a coin.", "live fish, coin", "Medium close", "Slightly low", "None", "Kuma `happy`", "The notice slaps the lens (5 frames)", "Fish flapping, coin"),
    (4, (4, 0), "street", "An official nails NO LIVE FISH to the stall post. The customer takes the coin back.", "hammer, nail, notice, coin", "Medium", "Eye level", "Pulls back off the paper (reveal)", "Kuma `happy` to `shocked`", "Cut on the last hammer hit", "Three hammer hits, coin"),
    (4, (4, 9), "street", "Kuma's hand slams on a knife and lifts it. The fish on the board looks at him.", "knife, chopping board", "Close-up", "Low, from the board", "Tilts up with the knife (follow)", "Kuma `evil`", "Match cut on the falling knife", "Knife scrape, ring of steel"),
    (4, (4, 14), "street", "A second notice slides between knife and fish. The knife stops on the paper's edge.", "knife, notice", "Insert", "Side on, table height", "None", _, "Cut", "Paper hiss, knife stops: silence"),
    (4, (5, 0), "street", "The official leans in, nose to nose. Kuma lowers the knife by inches.", "notice, knife", "Medium two-shot", "Eye level", "Slow push (react)", "Official `neutral`, Kuma `strain`", "Cut", "Floorboard creak"),
    (4, (5, 10), "street", "Kuma stares into the lens and hangs the sign: PETS.", "brush, stall sign", "Medium close", "Eye level", "None, then a small tilt up to the sign (reveal)", "Kuma `neutral`", "Cut", "Sign knocks on the post. One fish plops"),
    # 5 stall, the dog
    (5, (6, 0), "street", "We creep along the table edge towards the fish. Kuma's head turns and finds us.", "table edge", "Medium", "Dog's-eye view", "Creeps forward, then stops when seen (follow)", "Kuma `suspicious`", "Cut on the look", "Sniffing, close and wet"),
    (5, (6, 5), "street", "Kuma holds out a small fish, arm as long as it goes.", "small fish", "Medium", "Over the dog's shoulder", "None", "Kuma `suspicious`, checks left and right", "Cut", "Sniff"),
    (5, (6, 10), "street", "Four neighbours pop up and point. He whips the fish behind his back.", "small fish", "Medium wide", "Eye level", "Quick pull back (reveal)", "Kuma `shocked`", "Cut", "Four quick footsteps, sharp breaths"),
    (5, (6, 15), "street", "The dog has the tail. They pull. The dog is not even trying.", "small fish", "Medium", "Low, side on", "None", "Kuma `strain`", "Cut on the pull", "Wet stretch, sandals scrape"),
    (5, (6, 19), "street", "The official's head slides in from the right. Kuma lets go and falls over.", "small fish, notice", "Medium wide", "Eye level", "None", "Kuma `cry`", "The shop curtain sweeps across (7 frames)", "Pop, body thump, paws trot away"),
    # 6 kennels
    (6, (7, 0), "street", "Kuma pushes the curtain aside. Light falls on him: an official bows and unrolls an order.", "shop curtain, scroll", "Medium close", "Eye level", "Slow push into the light (react)", "Kuma `suspicious` to `happy`", "Cut on the light", "Curtain swish, birds"),
    (6, (7, 6), "kennels", "Roof after roof of new kennels. Carpenters hammer, carts roll in.", "hammers, beams", "Very wide", "Rising", "Crane up over the gate (reveal the size)", _, "Cut", "Many hammers, far barking"),
    (6, (7, 11), "kennels", "Two officials lift the dog onto a cushion on the cart. He does not help.", "dog, cushion, cart", "Medium", "Low", "Rises with the lift (follow)", "Dog bored", "Cut on the landing", "Cushion puff, cart creak"),
    (6, (7, 16), "kennels", "An official reads the order and bows to the dog. The dog yawns.", "order tagged HONOURABLE DOG", "Medium close", "Over the dog's shoulder", "None", "Official `neutral`", "Cut on the yawn", "Paper, long yawn"),
    (6, (7, 22), "kennels", "Kuma pulls the cart at a run. The camera swings round to his face.", "cart shafts", "Medium wide to close", "Side, then front", "Follows the cart, then swings to his face (follow, reveal)", "Kuma `happy`", "Cut on his wave", "Wheels, quick steps, music lifts"),
    # 7 the bill
    (7, (8, 0), "kennels", "He waves goodbye. A bill is put into the waving hand.", "folded bill", "Medium", "Eye level", "None", "Kuma `happy`, then eyes to his hand", "Cut", "Paper pat. The music stumbles"),
    (7, (8, 6), "kennels", "The bill unrolls: past his belt, past his knees, along the ground.", "bill", "Full, tilting", "Eye level to ground", "Tilts down with the paper (follow)", "Kuma `worried`", "Cut", "Paper unrolling, on and on"),
    (7, (8, 14), "kennels", "Dishes are set down before the dog: rice, bean paste, and after one silent second, sardines. Kuma reads on behind.", "trays, bill", "Medium wide", "Locked, frontal", "None at all: locked shot", "Kuma `neutral`, dog calm", "Cut", "Clack. Clack. ONE SECOND OF NO SOUND. Clack"),
    (7, (11, 0), "kennels", "Kuma looks slowly from the paper to the lens. The sun goes in.", "bill", "Close-up", "Eye level", "Very slow push (react)", "Kuma `dead`", "The light sinks to dusk; tray matches moon (8 frames)", "A cloud of quiet, one bite"),
    # 8 bridge
    (8, (12, 0), "bridge", "Dusk. Kuma crosses the bridge alone with a lantern and an empty basket pole.", "lantern, pole", "Very wide", "Low, from the water", "Slow drift with him (follow)", _, "Cut", "River, frogs, his sandals on wood"),
    (8, (12, 4), "bridge", "Near us, a basket. Far behind it, his lantern stops.", "lantern", "Wide, basket in front", "Ground level", "None", "Kuma `neutral`", "Cut", "Steps stop"),
    (8, (12, 10), "bridge", "He leans in with the lantern, ready to be annoyed.", "lantern", "Medium close", "From the basket", "Slow push (react)", "Kuma `suspicious`", "Cut", "Lantern creak"),
    (8, (12, 16), "bridge", "The cloth is lifted. A baby looks up at the light.", "cloth", "Insert", "Top-down", "None", "Baby `neutral`, then `smile`", "Cut", "Cloth, one small breath"),
    (8, (13, 0), "bridge", "Kuma kneels and sets the lantern down. Behind him a man helps a sick traveller over the bridge.", "lantern; traveller's arm", "Wide", "Low", "Slow push (reveal the two behind him)", "Kuma `worried`, soft", "Cut", "Lantern set on wood, two slow pairs of feet"),
    (8, (13, 10), "bridge", "He offers one hand. A very small hand lands on it.", "the baby's hand", "Insert", "Side on", "None", _, "Cut", "River only"),
    (8, (14, 0), "bridge", "He looks left. He looks right. The bridge is empty.", "basket edge", "Medium", "Eye level", "None", "Kuma `worried`", "Cut", "River only"),
    (8, (15, 0), "bridge", "THE QUIET MOMENT. He lifts the basket with both hands and holds it to his chest.", "basket", "Medium wide", "Low, still", "Almost still: one slow breath forward", "Kuma `relieved`, then `smile`", "Cut", "River, one cricket. Music is a single held note"),
    (8, (17, 0), "bridge", "Something moves in the cloth: a puppy with a dark patch over one eye. Kuma shuts his eyes.", "cloth", "Close-up", "Eye level", "Small push to the puppy (reveal)", "Kuma `smile` to `neutral`", "Whip pan right (6 frames)", "Small yip"),
    # 9 stall, 1707
    (9, (18, 0), "street", "An older Kuma and the child, 11, grill eel. A NO EEL notice is nailed up behind them.", "fan, grill, notice", "Medium wide", "Eye level", "Drifts right to the notice (reveal)", "Kuma `neutral`, child `smile`", "Cut on the hammer", "Fat sizzles, hammer"),
    (9, (18, 13), "street", "The child paints CONGER in front of EEL. Both smile at the customer, far too much.", "brush, stall sign", "Medium", "Low", "None", "Both `smug`", "Cut", "Brush, sizzle"),
    (9, (18, 18), "street", "Eel on the grill. The dog, older, looks at us.", "eel", "Insert", "Table height", "None", "Dog calm", "Whip pan right (5 frames)", "Hard sizzle"),
    (9, (19, 0), "street", "Stall after stall: CONGER EEL. Every seller looks at the sky.", "fans", "Wide", "Eye level", "Tracks along the row (reveal)", "Sellers `neutral`, eyes up", "Cut", "Whistling, three sizzles"),
    (9, (19, 5), "street", "The official sniffs the smoke, dips his brush, writes and slaps the notice on the lens.", "brush, notice", "Medium close", "Eye level", "None", "Official `suspicious`", "The notice slaps the lens (5 frames)", "Two sniffs, brush, paper slap"),
    # 10 shogun's room and notice board, 1709
    (10, (20, 0), "room", "The same room, the same frame as shot 5. The cushion is empty.", "floor", "Wide", "High, centred", "None", "Officials bow", "Cut", "Room tone only. One bell, far off"),
    (10, (20, 5), "room", "An old official reads the last wish aloud. The one beside him nods, and is already rolling up the law.", "scroll, the old law", "Medium", "Frontal", "Slides to the second man (reveal)", "First `cry`, second `neutral`", "Cut on the roll", "Paper shaking, paper rolling"),
    (10, (20, 15), "street", "Hands pull notice after notice off the board. The wind takes them.", "notices, nails", "Medium wide", "Low", "Tilts up after the paper (follow)", _, "A flying notice crosses the lens (6 frames)", "Nails squeak, paper in wind"),
    (10, (20, 21), "street", "One notice left. A hand reaches for it and stops. The child, 13, smooths it flat; Kuma stands beside.", "the last notice", "Close, then medium", "Eye level", "Pulls back from the hand (reveal)", "Child `determined`, Kuma `smile`", "Cut", "Wind drops. A palm on paper"),
    # 11 street, 1709
    (11, (21, 0), "street", "The frame of shot 1. The old dog has another fish. Kuma, grey now, lifts the pole. Nobody gasps; the official shrugs.", "carrying pole", "Medium wide", "Low, side on", "Same push as shot 1, slower (follow)", "Kuma `determined`", "Cut at the top of the swing", "Pole creak, shoulders, petals"),
    (11, (21, 6), "street", "He puts the pole down, kneels and holds out a fish. The dog comes to him, right to left.", "pole, fish", "Medium", "Low", "None", "Kuma `smile`", "Cut on the bite", "Wood on dirt, knees crack, tail thumps"),
    (11, (21, 12), "street", "The dog takes the fish, then a second one out of the basket.", "two fish, basket", "Close-up", "Dog's height", "Small tilt to the basket (follow)", "Dog calm", "Cut", "Chomp. Pause. Chomp"),
    (11, (21, 18), "street", "Kuma's smile goes. The pole goes up. The dog is already running.", "carrying pole", "Medium close to wide", "Low, side on", "Pulls back to the frame of shot 1 (follow)", "Kuma `smile`, `suspicious`, `rage`", "Match cut on the raised pole to shot 1", "Wind-up whoosh, joins the first frame"),
]
# How a shot spends its time when the line is longer or shorter than the one it was staged for: (share of the new length, share of the
# staged length) pairs. A shot that is not listed plays all of it evenly.
PACE = {5: ((0, 0.12), (1, 0.64)), 11: ((0, 0.35), (1, 1)), 1: ((0, 0), (0.46, 0.6), (1, 1)), 3: ((0, 0), (0.3, 0.5), (1, 1)), 16: ((0, 0), (0.6, 0.85), (1, 1)), 17: ((0, 0), (0.28, 0.42), (1, 1)), 19: ((0, 0.28), (1, 1)), 20: ((0, 0.3), (1, 1)), 25: ((0, 0), (1, 0.82)),
        43: ((0, 0), (0.7, 0.5), (1, 1)), 47: ((0, 0.22), (1, 1)), 52: ((0, 0.25), (1, 1)), 55: ((0, 0.25), (0.36, 0.78), (1, 1))}
KEYS = ("scene", "cue", "set", "action", "object", "size", "angle", "camera", "face", "out", "sound")
# A shot keeps its number for good, because blocking.py and the pictures go by it. The cue decides the order; a shot without a cue is cut.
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
            i, w = i + 1, 0
            continue
        end = nxt[1] if i == nxt[0] else len(words_of(i))
        out.append(" ".join(words_of(i)[w:end]))
        i, w = i + 1, 0
    return " ".join(out)


if __name__ == "__main__":   # self-check: the lines are the approved script, the cues are in order, every word is in one shot
    import os
    text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "script.md")).read().split("## Narration")[1].split("### The planted")[0]
    script = " ".join(r for r in re.findall(r"^\| .*?\| .*?\| (.+?) \|$", text, re.M) if not r.startswith(("Line", "---", "(")))
    assert " ".join(x for x in LINES if isinstance(x, str)) == script, "LINES differ from script.md"
    cues = [s["cue"] for s in SHOTS]
    assert cues == sorted(set(cues)) and cues[0] == (0, 0) and all(w < max(1, len(words_of(i))) for i, w in cues)
    assert " ".join(line_of(s) for s in SHOTS).replace("(hold 1.0 s) ", "").replace("(hold 2.0 s) ", "") == script
    print(len(SHOTS), "shots,", len(script.split()), "words")
    for s in SHOTS:
        print(s["n"], "|", line_of(s))
