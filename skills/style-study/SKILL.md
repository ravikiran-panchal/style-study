---
name: style-study
description: Study a creator's or channel's edit style from their videos and put it on a Figma or Canva style board (one row of stills per video, then one section per editing device with its anatomy, its motion and every example). Downloads the videos (YouTube, Shorts, reels, playlists, channels) or takes local files, transcribes them with word timing, detects every shot, measures pace, pulls stills and contact sheets, then Claude finds the patterns and writes the board. Asks whether you want a Figma board or a Canva board. Installs its own tools on first use. Use when someone says "study this channel's edit style", "style study of <creator>", "break down how <creator> edits", "build a style board", "Figma board of these videos", "Canva board of this style", "style-study", or "set up style-study". Not for editing or cutting videos.
---

# style-study (plugin)

The kit lives in one folder on the person's computer, the **kit folder**:
- macOS: `~/style-study`
- Windows: `%USERPROFILE%\style-study`
(or the folder in the `STYLESTUDY_HOME` environment variable, if set).

This plugin brings the kit and a setup script. The tools (Python, ffmpeg, whisper.cpp, yt-dlp, Deno) and the speech model are downloaded into the kit folder once, about 700 MB, and kept across plugin updates.

## Step A: make sure the kit is ready (every time, before anything else)
Run doctor from the kit folder:

| system | command |
|---|---|
| macOS (Apple Silicon) | `~/style-study/mac/tools/python/bin/python3 -I ~/style-study/engine/stylestudy.py doctor` |
| macOS (Intel) | `python3 -I ~/style-study/engine/stylestudy.py doctor` |
| Windows | `%USERPROFILE%\style-study\windows\tools\python\python.exe -I %USERPROFILE%\style-study\engine\stylestudy.py doctor` |

- It prints `READY` and the kit's version: go to step B.
- The command is missing or it says `NOT READY`: install (below).
- It says READY but its version is older than this plugin's (`${CLAUDE_PLUGIN_ROOT}/engine/ss_common.py`, the `VERSION` line): run the installer again. It updates the kit's files in seconds and keeps the tools.

**Install.** First tell the person, in one line, that this downloads about 700 MB once into the kit folder and needs internet, and wait for their yes. Then run it in the background if the harness allows (a few minutes):
- macOS: `bash "${CLAUDE_PLUGIN_ROOT}/setup/install.sh"`
- Windows: `powershell -NoProfile -ExecutionPolicy Bypass -File "${CLAUDE_PLUGIN_ROOT}\setup\install.ps1"`

It ends with doctor's `READY`. If a download fails, run it again: finished parts are kept. Intel Macs need Homebrew (https://brew.sh); the installer says so.

## Step B: do the study
Read the kit's method, `<kit folder>/SKILL.md`, and follow its steps 0 to 8. Its commands use `PY -I engine/stylestudy.py ...`: run them from the kit folder, with `PY` as in the doctor table above. Setup notes and every command: `<kit folder>/README_FOR_CLAUDE.md`.

Study folders go in `~/Documents/style-studies/<name>` (Windows: `%USERPROFILE%\Documents\style-studies\<name>`) unless the person names another place. Never inside the kit folder.

## If you are in Claude chat on the web (no shell on the person's computer)
You cannot install tools or run the scripts here. Say so in one line, and point the person to the double-click route: download `style-study.zip` from https://github.com/ravikiran-panchal/style-study/releases/latest and follow its `SOP.txt`. They run the launchers on their computer and upload the results to you; you then follow `SKILL.md` steps 3 to 5 and write `board.json`.
