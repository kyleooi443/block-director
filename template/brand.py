"""The brand: everything that belongs to the person who makes the film, not to the engine. Fill it in once and use it again for every film.

Capture it with the user (stage 0 in SKILL.md). None means "we do not have one". See it with: python3 scripts/brand_card.py brand.py card.jpg
"""
NAME = "My Project"                   # channel, school project, studio or shop
ABOUT = "Short stories with blocky characters."
AUDIENCE = "Everybody, on a phone."
TONE = "Warm and dry. The joke comes from the situation."
FACTS = "fiction"                     # "true": every claim needs a source, inventions are listed. "fiction": no sources needed
OPENING = None                        # how every film starts, with the changing parts in CAPITALS: "One day in PLACE, SOMETHING GOES WRONG."
PHRASES = []                          # lines that return in every film, and where they stand: ["Second sentence: ..."]

# Captions. A font must be installed on this computer, or Chrome quietly takes the next one in the list. A font name with a digit needs 'single quotes' inside the text.
# Write every colour as # and six digits.
CAPTION = dict(font="Arial, Helvetica", weight=700, size=86,   # pixels in a 1080 x 1920 film; 60 to 110 fits
               colour="#FFFFFF", outline=7, outline_colour="#111111",
               centre=0.67,                                    # share of the frame height, from the top
               key_caps=True, key_colour=None)                 # the most important word of each caption: CAPITALS, another colour, or both

# Thumbnail: a title of two lines, and a stamp in the corner or None: dict(colour="#FFFFFF", background="#C62828")
THUMBNAIL = dict(font="Arial Black, Arial", line1="#FFFFFF", line2="#FFE27A", dark="#111111", stamp=None)

# The voice of the finished film. None: not chosen yet, ask before stage 6.
VOICE = None                          # its name in the service
VOICE_SERVICE = None                  # "ElevenLabs", "my own recording"
SPEED = 1.25                          # how much faster the film plays the recording: 1 is as recorded. Faster also sounds higher. Above 1.25 it feels rushed

# Upload text
TITLE = "WHAT IS AT STAKE"            # pattern of the video title, under 70 characters
HASHTAGS = ["#shorts", "#animation"]
CREDITS = ["Animated in Blender. Not affiliated with Roblox."]   # lines for every description, such as an AI voice notice
