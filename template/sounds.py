"""What is heard when. The recordings are in audio/sfx; log every one in assets/ASSETS.md. engine/sound.py mixes them."""

# name: (file, from second, length in seconds, speed, ffmpeg filter)
CUT = {"step": ("gravel.mp3", 0.26, 0.3, 1, ""), "step2": ("gravel.mp3", 1.31, 0.28, 1, ""), "coin": ("coins2.ogg", 0.6, 0.7, 1, ""),
       "cloth": ("paper.ogg", 57.85, 1.0, 0.7, "lowpass=f=2200"), "knock": ("knock.ogg", 0.48, 0.5, 1, "")}
# (shot, action time in the shot as in blocking.py, sound, peak in dB). The voice peaks at -1.5; steps sit near -16, the loudest hits near -8.
CUES = [(1, 0.1, "step", -16), (1, 0.28, "step2", -16), (1, 0.45, "step", -14), (1, 0.6, "cloth", -18), (2, 0.42, "coin", -10), (3, 0.05, "cloth", -17), (4, 0.05, "knock", -12),
        (6, 0.1, "step", -16), (6, 0.35, "step2", -15), (6, 0.6, "step", -14), (6, 0.85, "step2", -13)]
# room tone: (first shot, last shot, file, from second, loudness in dB, filter)
ROOM = [(1, 6, "breeze.ogg", 2, -42, "")]
# music: (file, shot it starts with, ((shot, action time, level in dB), ...)); -90 is silence
MUSIC = [("sneaky.mp3", 1, ((1, 0, -14), (4, 0.95, -14), (5, 0.0, -90), (6, 0.0, -90), (6, 0.03, -13), (6, 1.0, -13)))]
HUSH = [2]   # lines of shots.py that are holds with no sound at all
