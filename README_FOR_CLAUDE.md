# style-study: setup and run notes for Claude

You are Claude (Claude Code, or another agent that can run commands). This folder is a skill: `SKILL.md` is the method; this file is how to get the tools running and how to call them. The human's guide is `SOP.txt`.

## 0. The user asked you to install style-study for them
If you are Claude Code (you can run commands on their computer):
1. Install the plugin: `claude plugin install style-study --marketplace ravikiran-panchal/style-study`
   (older Claude Code: `claude plugin marketplace add ravikiran-panchal/style-study`, then `claude plugin install style-study@style-study`).
2. Tell them about the tools download (about 700 MB once, into `~/style-study`, Windows `%USERPROFILE%\style-study`) and wait for their yes. Then run the setup script from the installed plugin:
   - macOS: `bash ~/.claude/plugins/cache/style-study/style-study/*/setup/install.sh` (if several versions are there, the newest)
   - Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File <that folder>\setup\install.ps1`
   It copies the kit into the kit folder, downloads the tools and ends with doctor's `READY`.
3. Tell them to run `/reload-plugins` (or open a new session) so the skill loads, and how to start: "style-study of <links>, Figma board" (or Canva).
If you are Claude chat on the web, you can't install programs on their computer: point them to `style-study.zip` on the Releases page and `SOP.txt`.

## 1. Is it already installed?
Run doctor with the bundled Python:

| system | command |
|---|---|
| macOS (Apple Silicon) | `mac/tools/python/bin/python3 -I engine/stylestudy.py doctor` |
| Windows | `windows\tools\python\python.exe -I engine\stylestudy.py doctor` |

It prints `READY` when ffmpeg, ffprobe, whisper-cli, yt-dlp, numpy, Pillow and a Whisper model are found (and notes whether Deno, which yt-dlp needs for YouTube, is there). The Releases zip `style-study.zip` contains everything. A `git clone` or "Download ZIP" copy doesn't (the tools are too big for git): the double-click launchers fetch them on first run, or you run the installer below.

## 2. Install the tools (only if doctor is not READY)
Ask the user first. This downloads about 700 MB.
- **macOS:** `bash mac/install_tools.sh` (Apple Silicon: the ready-made tools; Intel: Homebrew installs ffmpeg, whisper-cpp, Python, yt-dlp and Deno).
- **Windows:** `powershell -ExecutionPolicy Bypass -File windows\install_tools.ps1`.
- macOS only: if a tool is blocked as "unidentified developer", run `xattr -dr com.apple.quarantine <this folder>` (the install script does this).
- Then run doctor again. Don't continue until it says READY.

Tools are found in `mac/tools/bin` or `windows\tools\bin` first, then on PATH, so a system ffmpeg, whisper-cli or yt-dlp also works. The model is any `models/ggml-*.bin` (a bigger one wins), or set the `STYLESTUDY_MODEL` environment variable.

## 3. Install as a Claude Code skill
Copy or link this whole folder to `~/.claude/skills/style-study` (Windows: `%USERPROFILE%\.claude\skills\style-study`). Claude Code then loads `SKILL.md` when the user asks for a style study. Commands still run from this folder.

## 4. Run
Follow `SKILL.md` steps 0-8. The commands (`PY` = the bundled Python above, run from this folder):
```
PY -I engine/stylestudy.py get     "<study>" <links | files | folder | list.txt> [--limit 10] [--pick newest|popular] [--cookies-from-browser chrome]
PY -I engine/stylestudy.py analyse "<study>" [--lang auto] [--threshold 0.3] [--only V01,V03] [--force] [--no-words]
PY -I engine/stylestudy.py stills  "<study>" V01@0:12.40 V02@1:05
PY -I engine/stylestudy.py strip   "<study>" V01@0:12.00 --dur 1.0 --frames 8
PY -I engine/stylestudy.py board   "<study>" --target figma|canva     # reads <study>/board.json
PY -I engine/stylestudy.py status  "<study>"
PY -I engine/stylestudy.py remove  "<study>" V04
```
- The study folder holds everything: `study.json` (video list), `videos/` (downloads), `work/` (per-video data), `for_claude/` (what you read), `board.json` + `style_guide.md` (what you write), `board/` (the built board).
- Re-running `get` adds new videos with the next ids and skips links already in the study. Re-running `analyse` skips videos already done unless `--force`.
- On Windows, quote paths with spaces using double quotes.

## 5. What each file is
| file | job |
|---|---|
| `engine/stylestudy.py` | command line + the double-click wizard |
| `engine/ss_get.py` | links (yt-dlp) and local files to the study's video list |
| `engine/ss_analyse.py` | shots, pace, letterbox, word-timed transcript (whisper.cpp, DTW), stills, contact sheets, summary.md |
| `engine/ss_board.py` | board.json to PNG sections, PDF, HTML and manifest; extra stills and motion strips |
| `engine/ss_common.py` | finding tools, probing media, frames, fonts |
| `mac/*.command`, `windows/*.bat` | double-click launchers for people without Claude Code |
| `.claude-plugin/`, `skills/style-study/`, `commands/setup.md` | the Claude Code plugin: marketplace + manifest, the plugin's skill, `/style-study:setup` |
| `setup/install.sh`, `setup/install.ps1` | copy the kit into the kit folder and fetch the tools (what the plugin runs) |
| `dev/make_release.sh` | maintainer: builds the Releases zips |

## 6. Known limits (tell the user when they matter)
- Shot detection is ffmpeg's scene score: hard cuts are reliable, dissolves and fast motion graphics are not.
- yt-dlp follows the platforms; when downloads that used to work fail, update it (`Update downloader` launcher, or the bundled `yt-dlp -U`).
- Board text uses Helvetica/Arial from the system; on a machine without them it falls back to Pillow's default font.
