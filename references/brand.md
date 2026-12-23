# Stage 0: brand

The engine has no brand of its own. Everything a viewer would recognise comes from the user.

**They already have a brand file** (`brand.py` from an earlier film): use it. Say in one line whose brand it is, and go to stage 1.

**They do not:** ask these in one message, each with a default they can accept. "You choose" is an answer; then use the default.

1. What is the channel or project called? (default: the working title of the film)
2. What is it about? Are the stories true or made up? (default: made up)
3. Who watches, and where? (default: everybody, on a phone)
4. How should it feel: funny, warm, dry, serious, exciting? (default: warm and dry)
5. Does every film start with the same words, or have a phrase that returns? (default: no)
6. Which colours and fonts? A picture, a logo or a link to take them from is fine. (default: white captions in Arial with a thin black outline)
7. Who speaks: their own voice, or a voice service they already use? (default: decide before the final film; a free computer voice is used until then)

Never invent a brand for them: no made-up channel name, slogan or catchphrase. If they ask for ideas, offer three and let them choose. If the brand looks or sounds like another known channel or company, say so. From a link or picture take colours and a font style, nothing else. If the exact font is not on the computer, name the nearest one that is and say so. To list the fonts: `system_profiler SPFontsDataType` on macOS, `fc-list : family` on Linux, `Get-ChildItem C:\Windows\Fonts, $env:LOCALAPPDATA\Microsoft\Windows\Fonts` in PowerShell. If the films move to another system, check the fonts there.

## Make it

1. Copy `template/brand.py` to the folder where their films will live, not into one film, and fill it in. Leave `None` where they have nothing.
2. `python3 scripts/brand_card.py brand.py card.jpg --title="TWO|WORDS|STAMP"` (add a picture of theirs before `--title` if there is one). It shows one caption and one thumbnail.
3. Look at the card: is the text readable at phone size, does the outline separate it from the picture, is it really the font you asked for? Correct, then show it and ask for a yes.

`new_film.py FOLDER "Title" brand.py` copies the file into the new film, so this is done once. When the brand changes later, change the shared file and the copy in the film that is being made.
