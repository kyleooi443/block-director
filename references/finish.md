# Stages 5 and 6: preview, voice, sound, render, upload

## Half-size preview

Test one `film still` a place, then `film half PLACE` for each. `animatic cut half`, `scan half`. Show `film/preview-half.mp4`. If the words change later, `animatic timing` and `film half` again only add the missing pictures: the others are stretched.

**A changed shot is not redrawn by itself.** Existing pictures are kept, so delete that shot's pictures first: numbers f0 to f1 - 1 in `film/half/timing.json` for half size, in `animatic/timing.json` for full size. After a change in `places.py`, do it for all shots of that place. If the demo was rendered at half size, delete `film/half` before the new film.

## Voice

Use the voice in `brand.py` (`VOICE`, `VOICE_SERVICE`). If it is `None`, ask: their own recording (free, and the most personal), or a voice service they already use. Record the whole script in one take, numbers written as spoken. A service costs the user's credits: say how many characters, and ask first. The user signs in; never type a password. Save the take in `audio/vo/`, then `python3 run.py voice align take.mp3` and `animatic timing`. The film plays it `SPEED` times faster (`brand.py`); keep it at 1.25 or less, and at 1 for a calm film.

Read the rules of the voice service and the user's plan before the upload. For example, ElevenLabs' free plan allowed no commercial use and asked for "elevenlabs.io" or "11.ai" in the video's title (checked 2026-12-17). Put such a line in `CREDITS`, and say it again before the films earn money. The scratch voice (`voice scratch`) is only for timing.

## Sound (`sounds.py`)

- Something is heard on every visible touch: steps, cloth, wood, paper. Two or three layers on the big hits.
- `ROOM`: quiet air in every place, so the cut to another place is heard.
- `MUSIC`: one light tune. It stops dead with the big stop, trips over bad news, is gone for the quiet moment. Silence is the strongest effect: `HUSH`.
- 24 recordings are in `audio/sfx`, logged in `assets/ASSETS.md`. CC BY ones need credit in the description: gravel.mp3, koto.ogg, sneaky.mp3; the exact lines are in `audio/sfx/CREDITS.md`. More from Wikimedia Commons, after a yes.

`python3 run.py sound` prints the five half seconds in which the voice stands out least: keep them at 6 dB or more. A tune or room tone shorter than its place in the film repeats from its start; for a clean join give a second `MUSIC` row.

## Full render

Time one `film look` picture a place, multiply by the frames, and tell the user the hours. An 85-second film (2538 pictures) took about six on a computer with 8 GB of memory. Ask them to keep the computer plugged in and awake. Run it in the background, place after place; it goes on where it stopped. Record and time the final voice first: full pictures are bound to one timing, and the engine refuses to mix two. Then `animatic cut full`, `sound`, `animatic cut full` again, `scan full`. Look at one picture of every shot, then send the finished film: `film/preview-full.mp4`.

## Thumbnail and upload text

`python3 engine/thumbnail.py thumbnail.png "LINE ONE" "LINE TWO" "STAMP" film/full/00123.jpg:0`: the frame with the strongest face, two to four words in all. Font, colours and the stamp come from `THUMBNAIL` in `brand.py`. The stamp is one short fact, such as a place and year, an episode number or a price; `""` leaves it out.

`upload.md`: a title under 70 characters after the pattern `TITLE`; a description that starts with a hook, then lists the credits (`CREDITS`, and every CC BY file that is used) and ends with `HASHTAGS` and one or two for this film; and a pinned comment that asks a question people want to argue about. When `FACTS` is "true", the description also tells the real part, says plainly what is invented and lists the sources. The user uploads.
