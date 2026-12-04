---
name: style-study
description: Study a creator's or channel's edit style from their videos and put it on a Figma or Canva style board (one row of stills per video, then one section per editing device with its anatomy, its motion and every example). Downloads the videos (YouTube, Shorts, reels, playlists, channels) or takes local files, transcribes them with word timing, detects every shot, measures pace, pulls stills and contact sheets, then Claude finds the patterns and writes the board. Asks whether you want a Figma board or a Canva board. Use when someone says "study this channel's edit style", "style study of <creator>", "break down how <creator> edits", "build a style board", "Figma board of these videos", "Canva board of this style", "style-study". Not for editing or cutting videos.
---

# style-study: videos in, a style board out

You (Claude) run the scripts in this folder and do the looking and the writing. Setup and commands: `README_FOR_CLAUDE.md`. People without Claude Code follow `SOP.txt` (double-click launchers + Claude chat).

**Say these limits plainly when they matter.** Claude cannot watch motion or hear sound. It reads contact sheets, stills, frame strips and transcripts. Music, SFX and voice tone are not studied, unless the person describes them. Fonts are described by look ("heavy condensed sans"), never named unless the video shows the name or the person confirms it. Measured numbers come from the scripts; everything else is Claude's reading, and the board says which is which.

## Model routing
| work | who |
|---|---|
| downloads, transcription, shot detection, pace numbers, stills, sheets, strips, board rendering | scripts, no model |
| reading sheets and transcripts, finding patterns, notes, board.json, style_guide.md | the strongest model you have (Opus) |
| placing images in Figma or Canva | the same session, by the cheapest route that works (step 7) |

## 0. Intake (ONE message)
Ask only what the request did not already say:
1. **The videos.** Links (single videos, Shorts, reels, a playlist, a channel's `/videos` or `/shorts` page) and/or local files or a folder. For a playlist or channel: how many, and newest or most viewed.
2. **Figma board or Canva board?** Always ask, unless already said. If Figma: an existing file link, or make a new one. If Canva: a new design, or an existing one (link).
3. **Focus**, if any: everything (default), or certain devices only (captions, hooks, B-roll, transitions, framing, cards, pace).
4. **Speech language** (default auto; for Hinglish say `en`).
5. **Where the study folder goes.** Default `~/Documents/style-studies/<name>`. Never inside this skill folder.

Copyright: the videos are downloaded for private study. The board quotes stills to teach a style; it is not for re-publishing the videos. Say so if the person plans to post the board publicly.

## 1. Get the videos
```
PY -I engine/stylestudy.py get "<study>" <links, files, folders or a .txt list> [--limit 10] [--pick newest|popular]
```
- Each video gets an id V01, V02, ... used everywhere after.
- Private, age-gated or Instagram links usually need the person's own browser sign-in: add `--cookies-from-browser chrome` (or safari, firefox, edge). Ask before using it; it reads that browser's cookies for those sites.
- A failed link is listed, not fatal. Tell the person which failed and why.
- Big channel? Start with 5-10 videos. More videos means more sheets to read; the board stays useful at 5-15.

## 2. Analyse
```
PY -I engine/stylestudy.py analyse "<study>" [--lang auto] [--threshold 0.3]
```
Per video: shots (hard cuts found by ffmpeg), pace (average and median shot, cuts per minute, cuts in the first 3 s, pace by quarter), letterbox bars, word-timed transcript with `|` where the picture cuts, one still per shot, an overview sheet (24 shots) and full shot sheets.
- Dissolves, fast whips and on-screen motion can fool the shot finder (missed or doubled cuts). Too many tiny shots in a motion-graphics video: re-run that video with `--threshold 0.4 --only V03 --force`. Too few: `0.2`.
- Long videos take longer to transcribe; run in the background when the harness allows and say so.

## 3. Read (budget: each image once, small)
1. `for_claude/summary.md`: the numbers for all videos.
2. Every `sheets/Vxx_overview.jpg`.
3. Every `transcripts/Vxx.md`: hooks (first lines), how cuts land on words, recurring phrasings.
4. Only then the full `Vxx_shots_NN.jpg` sheets, for the videos and stretches that need it.
5. For a closer look: `stills "<study>" V02@0:34.20 ...` (full-size). For motion (a caption pop, a zoom, a transition): `strip "<study>" V02@0:34.0 --dur 0.8 --frames 8`. Read the strip as a sequence; say "from the strip" when you describe motion.

## 4. Find the patterns
Go device by device. A pattern counts when it shows in at least 2 videos; a one-off is noted as one.
- **Hook:** the first 1-3 s: first line, first picture, text on screen, cuts in the first 3 s.
- **Captions:** position (as % of frame height), size, case, words per line, colour, highlight, box or stroke, how they come on (from strips).
- **Text cards, titles, numbers, counters, lists, name tags, UI pop-ups, maps.**
- **A-roll vs B-roll:** share of shots, what kind of B-roll (stock, film clips, screenshots, archive, memes), how it matches the word.
- **Framing:** shot sizes, where the face sits, eye line, headroom, punch-ins, split screens.
- **Transitions:** hard cut share, whips, zooms, flashes, match cuts (from strips).
- **Pace:** the measured numbers, and how pace changes across the video (pace by quarter).
- **Colour and look:** grade, grain, letterbox, borders, backgrounds.
- **Ending:** CTA, end card, loop back to the hook.
Each finding notes: what it is, where (video + timecode), how often, and whether it was measured or read by eye.

## 5. Write board.json and style_guide.md (into the study folder)
`board.json`, the board's content. Stills are `"Vxx@m:ss.ss"`.
```json
{
  "title": "<creator>: edit style board",
  "subtitle": "optional line under the Video by video heading",
  "rows": { "V01": ["V01@0:01.20", "V01@0:04.80"], "V02": ["..."] },
  "sections": [
    {
      "title": "Captions",
      "intro": "One or two sentences: the rule in plain words.",
      "anatomy": [
        { "still": "V02@0:34.20", "crop": null,
          "notes": [ { "text": "Two lines, centred, at 78 % of frame height.", "side": "L", "x": 50, "y": 78 } ] }
      ],
      "motion": [
        { "strip": "V02@0:34.00", "dur": 0.8, "frames": 6, "cols": 3 },
        { "text": "1. Word pops in at 120 %, settles to 100 % in 3 frames.\n2. Highlight colour lands on the stressed word." }
      ],
      "examples": ["V01@0:12.40", "V02@0:34.20", "V04@1:02.00"]
    }
  ]
}
```
- `rows` (the "Video by video" part): one row per studied video, every video gets a row, its distinct devices (6-10 stills). Leave it out to get 8 stills spread over each video.
- One section per pattern, titled with the device ("Captions", "Hook", "Number cards"); the board numbers them. Always include a **Framing** section and a **Pace** section (numbers from summary.md).
- `notes.x / y`: the point on the frame the arrow goes to, in % from the top-left. `side` L or R puts the note left or right of the frame.
- `crop`: `[x, y, w, h]` in source pixels, to zoom into a detail.
- `anatomy` fills the Anatomy column, `motion` the Motion column, `examples` the Every example column: every still of that device you found across the videos.
- Keep notes short and concrete: numbers, positions, colours, timing.

`style_guide.md`: the same findings as text, a rule list someone can edit from, each with its evidence (video + timecode) and measured/read-by-eye label.

## 6. Build the board
```
PY -I engine/stylestudy.py board "<study>" --target figma|canva
```
Writes `board/`: one PNG per section (3000 px wide; very tall sections split into parts under 8000 px), `board.pdf` (one page per section), `board.html` (look in a browser) and `board_manifest.json` (files, sizes, X/Y to stack them). Look at each PNG once, small. Fix board.json and rebuild if a note or arrow is wrong.

## 7. Place the board
**Figma** (page "Style board", sections at 100 %, stacked top to bottom at the X/Y in the manifest). Use the first route that works, and per step whichever costs fewer tokens:
1. The Figma desktop app (computer use; the person is signed in).
2. figma.com in the person's browser (Claude in Chrome). Placing many images is usually cheaper here: the page's `figma` global through the JavaScript tool, or drag the files onto the canvas, then set X/Y.
3. The Figma MCP connector, last: its calls can be limited by plan. Count and batch the calls first.
4. None works: tell the person to drag the PNGs in by hand, in file-name order, with the X/Y from the manifest.
Check every image loaded (no grey placeholders). Write `board/figma_board.md`: file link, page, order, and how to replace a section after a rebuild.

**Canva:**
1. Fastest: canva.com > Create a design > Import file > `board.pdf`. It opens as an editable design, one page per section. In the browser (Claude in Chrome), or the person does it by hand.
2. Or: a custom-size design 3000 px wide, one page per PNG (Canva caps a page side at 8000 px; the build already splits taller sections).
3. A Canva connector, if the session has one, for what it can do (create designs, upload from a public link). It cannot read files on this computer.
Write `board/canva_board.md`: design link, page order.

Never sign in, change a plan, or pay. If a route needs a sign-in, ask the person to sign in themselves and wait.

## 8. Hand-over
- The board link (Figma or Canva) and whether every section is placed and checked. If not placed, say "board not placed" in those words and leave the PNGs/PDF path.
- The full path of the study folder, `style_guide.md`, `board/`.
- Which videos were studied (id, title, link) and which failed.
- What was measured and what was read by eye; what was not checked (sound, music, fonts by name).

## Known limits (v1.0)
- Shot detection finds hard cuts. Dissolves and heavy motion graphics give missed or extra cuts; tune `--threshold`.
- No face or text detection: framing and caption positions are read off the stills by Claude.
- Downloads depend on yt-dlp and the platforms. When a site changes, downloads fail until yt-dlp is updated (`Update downloader` launcher, or `yt-dlp -U`).
- Claude chat (no Claude Code) cannot place the board in Figma or Canva itself; the person drags it in (SOP.txt).
