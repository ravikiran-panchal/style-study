# style-study

Point it at a creator's videos (links to YouTube videos, Shorts, reels, a playlist or a whole channel, or files on your drive) and get back a **style board** in Figma or Canva: one row of stills per video, then one section per editing device (captions, hook, cards, transitions, framing, pace ...) with its anatomy (real frames with arrowed notes), its motion (frame strips of the move) and every example across the videos. Plus a written style guide.

Works with **Claude Code** (Claude runs everything and can place the board in Figma or Canva for you) and with the **free Claude chat** (you double-click three launchers; Claude reads the material and writes the board; you drag the result into Figma or Canva).

## Install with Claude (easiest)
In **Claude Code** (desktop app Code tab, terminal or IDE), just ask:

> Install the style-study plugin from github.com/ravikiran-panchal/style-study

Or type it yourself:
```
/plugin install style-study --marketplace ravikiran-panchal/style-study
```
Then run `/reload-plugins` (or start a new session) and say "style-study of <links>, Figma board". On first use Claude sets up the tools (about 700 MB, once) in `~/style-study` (Windows: `%USERPROFILE%\style-study`), or type `/style-study:setup`.

**Claude chat on the web** can't install programs on your computer. Use the download below and the double-click launchers (`SOP.txt`); chat does the studying.

## Get it (download)
Either download works, with nothing to install by hand:
- **style-study.zip** from [Releases](../../releases) (~750 MB): everything already inside, works offline after.
- **Code > Download ZIP** (small): the first double-click of any launcher in `mac/` or `windows/` downloads the tools (Python, ffmpeg, whisper.cpp, yt-dlp, Deno) and the speech model from this project's release, once (~700 MB, needs internet).

## Start here
- People: **`SOP.txt`**, install and use, step by step.
- Claude: **`README_FOR_CLAUDE.md`**, then **`SKILL.md`**.

## How it works
1. **Get**: downloads the videos (1080p or lower) or takes your files. A channel or playlist gives its newest or most-viewed N.
2. **Analyse**: finds every shot, measures pace (shot length, cuts per minute, cuts in the first 3 seconds, pace across the video), letterbox, transcribes the speech with word timing and marks where the picture cuts inside each line, pulls a still per shot and makes contact sheets.
3. **Claude studies**: reads the numbers, sheets and transcripts, looks closer where it needs to (full-size stills, frame strips for motion), finds the patterns that repeat across videos, and writes `board.json` and `style_guide.md`.
4. **Board**: renders the board as PNG sections, one PDF and an HTML page. It asks: **Figma or Canva?** Figma: the sections are stacked on a page. Canva: import the PDF and it opens as an editable design.

Claude can't watch motion or hear sound: it reads stills, frame strips and transcripts, and the board labels what was measured and what was read by eye.

MIT licence. Bundled tools keep their own licences (`THIRD_PARTY_LICENSES.txt`).
