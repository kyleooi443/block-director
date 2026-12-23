# Stage 1: script

Read `brand.py` first: the opening line, the tone, the returning phrases and the facts mode come from there. If something in this file does not fit the brand's tone, the brand wins. Then read `examples/dog-shogun/script.md` once, for the craft and not for its voice.

## Find the story

A good story for a Short can be said in one breath, forces one person into trouble, and can be *shown*. Prefer a situation that changes sides on the way (it first hurts the hero, then helps). This works for an odd law, a school topic, a game's hero, a product that solves a problem, or pure fiction. Offer three ideas with the first line and the biggest risk; recommend one.

**`FACTS = "true"`:** research before writing. Two independent sources for the main fact, better a museum, archive or paper than a blog. Where sources disagree on a number, leave the number out. Never write a claim first and look for its source later. Give one source with each of the three ideas.

**`FACTS = "fiction"`:** no sources needed. But do not present an invented thing as real, and check any real person, place, date or product claim that slips in. For a shop, the user confirms every claim about the product.

## Write it

1. **Open with the opening line from `brand.py`.** With `None`, start straight in the story. Either way the first sentence holds the danger or the absurdity. The picture starts in the middle of an action; the problem is seen in the first two seconds.
2. **Second sentence:** place the viewer (where, when, who), or use the brand's returning phrase.
3. **Full, connected sentences.** Join them with so, but, until, while, because, which. Lists of fragments ("No token. Fined. Run.") feel dumb and tell no story. Read it aloud: each sentence must cause the next one.
4. **Something new every 10 to 15 seconds:** the plan fails, the problem gets worse, a stranger arrives.
5. **One running joke or returning detail,** planted early and paid off twice (a shop sign that keeps changing).
6. **One silent second** before the biggest joke or turn, and one quiet moment without a joke. A number in `LINES` is such a hold.
7. **The last line runs into the first.** It breaks off where the opening can follow, so the film loops. A brand that needs a clear ending, such as a call to visit a shop, ends on that instead.
8. Simple words, no lecture. Explain why something is so in one clause, not a paragraph.

A serious brand keeps the tension and the turns and drops the jokes.

Length: the voice speaks about 3.3 to 3.9 words a second at `SPEED` 1.25, and about 2.6 to 3.1 at 1. At 1.25, 180 to 260 words give 55 to 85 seconds. If it runs long, let the film be longer: do not speed up the voice.

## Hand over

`script.md` has: the story in one line, the narration table (Scene, Time, Line; one sentence in a row), the loop, and what is invented; for a true story also a facts table with sources. Offer three hooks in a small table when the first sentence is open. Add `director.md` (one page): what the film is about, whose side the camera is on, screen direction, a row for each scene with camera, colour and light, and the two moments to protect.

After the yes: put the same sentences in `LINES` and numbers as spoken in `SPOKEN`. A hold stands between two sentences, never first or last. Replace the demo's `SHOTS` too: until stage 4, one plain shot for each sentence, cue `(line, 0)`, set `yard`. Then run `python3 shots.py`, `python3 run.py voice scratch` and `python3 run.py animatic timing`. The pictures of stages 2 and 3 need this.
