<h3 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
    <img src="assets/header-light.svg" width="300" alt="Block Director">
  </picture>
</h3>

Block Director is an AI skill that turns your story into a vertical 3D Short with block-style characters. The AI writes, builds, animates and renders the film in Blender, and you approve every stage before the next one starts.

It uses the open [Agent Skills](https://agentskills.io) format, so it is made for any AI coding agent that supports skills, can run commands on your computer and can look at pictures. It has not been tested with every agent yet.

![Three frames from the demo film: Ivan pays the guard, holds up his beard token, and walks through the gate with a bigger beard](examples/demo.jpg)

#### What you get

- The finished film: 1080 x 1920, 30 frames a second, with narration, captions, sound effects and music
- A thumbnail, a title, a description and a comment to pin
- The whole film as a folder you can change: script, characters, places, camera, sound

#### What you need

| | Notes |
|---|---|
| An AI coding agent that supports [Agent Skills](https://agentskills.io) | It must be able to run commands and look at pictures. |
| [Blender 5.2](https://www.blender.org/download/releases/5-2/) | Tested with 5.2.0. |
| [Google Chrome](https://www.google.com/chrome/) | It draws the captions, faces, signs and thumbnail. Microsoft Edge or Chromium works too. |
| [ffmpeg](https://ffmpeg.org/download.html) | It cuts the film and mixes the sound. |
| [Python 3](https://www.python.org/downloads/) | 3.9 or newer. |
| A computer voice | For the timing before the real voice is recorded. English Windows has one; the commands below add what macOS and Linux need. |
| Disk space | 81 MB for the textures, plus up to 100 MB for each film before its pictures are rendered. |

**macOS**, with [Homebrew](https://brew.sh). The last line installs Apple's command line tools, which the timing voice needs.

```sh
brew install --cask blender@lts google-chrome
brew install ffmpeg
xcode-select --install
```

**Windows**, in PowerShell. Open a new window afterwards.

```powershell
winget install -e --id BlenderFoundation.Blender --version 5.2.3
winget install -e --id Google.Chrome
winget install -e --id Gyan.FFmpeg
winget install -e --id Python.Python.3.13
winget install -e --id Git.Git
```

**Linux**, on Debian or Ubuntu. Unpack Blender 5.2 from [blender.org](https://www.blender.org/download/releases/5-2/) in your home folder and get Chrome from its website. Ubuntu's own Chromium is a Snap and does not work here.

```sh
sudo apt install ffmpeg espeak-ng python3 git
```

#### Install

The commands are the same in every terminal, also in PowerShell. On Windows, type `python` or `py` where you read `python3`.

1. **Get the skill.** Clone it into the skills folder of your AI agent. `.agents/skills` works for Codex and Gemini CLI, `.claude/skills` for Claude Code. For another agent, look up its folder and change both lines. The new folder must be called `block-director`.

   ```sh
   git clone https://github.com/kyleooi443/block-director "$HOME/.agents/skills/block-director"
   cd "$HOME/.agents/skills/block-director"
   ```

2. **Get the textures.** Stay in the same terminal window. They are free (CC0) and not in the repo. The script downloads 35 files, 81 MB, from Poly Haven and checks each one.

   ```sh
   python3 scripts/get_textures.py --yes
   ```

3. **Check that it works.** This makes a test film and draws small pictures of the six demo shots. It took about half a minute on the test computer.

   ```sh
   python3 scripts/new_film.py "$HOME/block-director-test" "Test"
   cd "$HOME/block-director-test"
   python3 run.py voice scratch
   python3 run.py animatic timing
   python3 run.py film set yard
   python3 run.py film sheet yard
   ```

   Open the pictures in `animatic/sheet`. If you see two men at a wooden gate, everything works. You can delete the test folder.

#### Make your first film

Start a new session with your AI agent and say what the story is:

> Make a Short with blocky characters about a baker who sells only one loaf a day.

The AI first asks about your brand and then goes through these stages. At the end of each one it shows you something and waits for a clear yes.

| Stage | What you approve |
|---|---|
| 0. Brand (once) | A card with one caption and one thumbnail in your style |
| 1. Script | The text, with sources if the story is true |
| 2. Cast and props | A picture of every character |
| 3. One finished place | Two or three stills in final quality |
| 4. Storyboard and animatic | A rough version of the whole film with captions |
| 5. Preview | The whole film at half size, with all places built |
| 6. Final film | The film with voice and sound, the thumbnail and the upload text |

Ask for changes early. Before the full render a change costs little; after it, a change can cost hours. To go on another day, open your AI agent in the film's folder and ask it to continue: `PROGRESS.md` records where you stopped. You upload the film yourself.

#### Set your brand

The skill has no brand of its own. It asks for your name, topic, tone, opening line, colours, fonts and voice, and saves the answers in one file, `brand.py`. Keep that file next to your films and use it again for the next one. You can also edit it by hand; [template/brand.py](template/brand.py) explains every field.

#### What is in the folders

| Path | What it is |
|---|---|
| `SKILL.md` | The instructions the AI follows |
| `references/` | One guide for each kind of work: brand, script, characters, places, shots, finishing |
| `scripts/` | Start a film, get the textures, make the brand card |
| `template/` | What a new film starts from: the engine and a six-shot demo |
| `library/sfx/` | 24 sound recordings and their credits |
| `library/polyhaven/` | The textures, after you have downloaded them |
| `examples/dog-shogun/` | Script and code of a finished 85-second film, to read. It does not run on its own. |
| `assets/` | The logo and the header |

#### Honest limits

- **Tested on macOS only.** Windows and Linux are new: the code is written for them, but no film has been made there yet.
- **Rendering is slow.** The full render of an 85-second film took about six hours on a computer with 8 GB of memory.
- **New places must be built.** The kit has boards, walls, roofs, trees and signs, not finished cities. Expect a few rounds of corrections.
- **No lip sync.** Faces change expression, but mouths do not follow the words.
- **The free voice is only for timing.** For the finished film, record your own voice or use a voice service. A service may cost money and has its own rules for publishing.
- **It is made for English.** The timing voice and the way captions are split expect English text.
- **The only animal is a dog.** Any other animal needs a new rig.
- **The AI sees stills, not motion, and cannot hear.** Watch and listen to every version yourself.

#### Common problems

| What you see | What to do |
|---|---|
| `library/polyhaven is missing` | Run step 2 of the installation. |
| `Blender 5.2 was not found`, or the same for Chrome or ffmpeg | Install it. If it is in an unusual folder, set `BLENDER`, `CHROME` or `FFMPEG` to the full path of the program: `export BLENDER=/path/to/blender`, in PowerShell `$env:BLENDER = "C:\path\to\blender.exe"`. |
| `NO VOICE` | The computer has no voice for the timing; the line says what is missing. The film is silent and its timing only an estimate until you install one. `voice align` needs one too. |
| `Cannot read file ... .blend` | The place is not built yet. Run `python3 run.py film set PLACE`. Run it again after every change in `places.py`. |
| `LINES differ from script.md` | The narration must be the same, word for word, in `shots.py` and `script.md`. |
| `the script changed after the recording` | Make the voice again: `python3 run.py voice scratch`, or record the new text and run `python3 run.py voice align take.mp3`. |
| `... pictures missing` | Render the pictures of every place before you cut the film. |
| A changed shot still looks the same | Finished half-size and full-size pictures are kept. Delete that shot's pictures, or ask the AI to do it, and render again. |
| `the timing changed since film/full was made` | The words or the voice changed after the full render had started. Move `film/full` away and render again. |
| The captions have the wrong font | The font in `brand.py` is not installed on this computer, so Chrome used another one. |

#### Licences

- **Textures, plants, stones and sky:** [Poly Haven](https://polyhaven.com/license), CC0. No credit is needed.
- **Sounds:** Wikimedia Commons, public domain or CC0, except three that are CC BY. If your film uses `koto.ogg`, `sneaky.mp3` or `gravel.mp3`, put the credit line from [library/sfx/CREDITS.md](library/sfx/CREDITS.md) in the description. The demo uses `sneaky.mp3` and `gravel.mp3`.
- **Every file with its author and page:** [template/assets/ASSETS.md](template/assets/ASSETS.md).
- **Logo and demo picture:** original work made for this project.
- **Code and texts:** [MIT](LICENSE). Use, change and share them, and keep the copyright notice.

Block Director is not affiliated with Roblox. The characters have Roblox-like proportions, but they are original models and drawings. No Roblox logos, avatars or catalogue items are used.
