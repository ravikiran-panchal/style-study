"""analyse: every video in the study -> shots, pace numbers, word-timed transcript, stills and contact sheets.

Per video (V01, V02, ...):
  work/Vxx/analysis.json      shots (start, end, length), pace, letterbox, words, speech share
  work/Vxx/stills/            one small still per shot (the middle of the shot)
  for_claude/sheets/          Vxx_overview.jpg (24 shots spread over the video) + Vxx_shots_NN.jpg (every shot)
  for_claude/transcripts/     Vxx.md: the words with timecodes
  for_claude/summary.md       all videos side by side + averages: what Claude reads first
"""
import re
import statistics
import subprocess
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path

from ss_common import VERSION, font, grab, model_path, probe, read_json, run, tc, tool, write_json
from ss_get import load_study

SHEET_COLS = 8
SHEET_ROWS = 6


# ---------------------------------------------------------------- shots
def detect_cuts(path, threshold):
    """Scene-change times in seconds (ffmpeg scene score on a small copy of the picture)."""
    cmd = [tool("ffmpeg"), "-hide_banner", "-nostats", "-i", str(path), "-an", "-sn",
           "-vf", f"scale=320:-2,select='gt(scene\\,{threshold})',showinfo", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    times = [float(m) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    out = []
    for t in times:
        if not out or t - out[-1] >= 0.2:     # a flash or a whip makes several hits; keep the first
            out.append(round(t, 3))
    return out


def make_shots(cuts, dur):
    edges = [0.0] + [c for c in cuts if 0.05 < c < dur - 0.05] + [dur]
    return [{"n": i + 1, "start": round(a, 3), "end": round(b, 3), "len": round(b - a, 3)}
            for i, (a, b) in enumerate(zip(edges, edges[1:])) if b - a > 0.02]


def pace(shots, dur):
    lens = [s["len"] for s in shots]
    if not lens:
        return {}
    q = []
    for k in range(4):
        a, b = dur * k / 4, dur * (k + 1) / 4
        inside = [s["len"] for s in shots if a <= (s["start"] + s["end"]) / 2 < b]
        q.append(round(statistics.mean(inside), 2) if inside else None)
    return {"shots": len(lens), "avg_shot_s": round(statistics.mean(lens), 2),
            "median_shot_s": round(statistics.median(lens), 2), "shortest_s": round(min(lens), 2),
            "longest_s": round(max(lens), 2), "cuts_per_min": round((len(lens) - 1) / max(dur, 1) * 60, 1),
            "cuts_first_3s": sum(1 for s in shots[1:] if s["start"] < 3.0),
            "avg_shot_by_quarter": q}


# ---------------------------------------------------------------- picture checks
def letterbox(path, dur, w, h):
    """Black bars measured at five points; % of frame height (top+bottom) and width (left+right)."""
    found = []
    for k in range(1, 6):
        t = dur * k / 6
        r = subprocess.run([tool("ffmpeg"), "-hide_banner", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "8",
                            "-vf", "cropdetect=24:2:0", "-f", "null", "-"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        m = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", r.stderr)
        if m:
            cw, ch, _, _ = map(int, m[-1])
            found.append((cw, ch))
    if not found:
        return None
    cw, ch = max(found, key=lambda x: x[0] * x[1])      # the widest picture seen counts (dark shots fool cropdetect)
    return {"bars_h_pct": round((1 - ch / h) * 100, 1), "bars_w_pct": round((1 - cw / w) * 100, 1)}


# ---------------------------------------------------------------- words
def dtw_preset(model):
    n = Path(model).name.lower()
    for key, preset in (("large-v3-turbo", "large.v3.turbo"), ("large-v3", "large.v3"), ("large-v2", "large.v2"),
                        ("medium.en", "medium.en"), ("medium", "medium"), ("small.en", "small.en"),
                        ("small", "small"), ("base.en", "base.en"), ("base", "base"), ("tiny", "tiny")):
        if key in n:
            return preset
    return None


def transcribe(path, work, lang, model, threads):
    """whisper.cpp with DTW word timing -> [{w, start, end}], language."""
    wav = work / "audio.wav"
    if not wav.exists():
        run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000",
             "-c:a", "pcm_s16le", str(wav)])
    base = work / "whisper"
    cmd = [tool("whisper-cli"), "-m", model, "-f", str(wav), "-l", lang, "-ojf", "-of", str(base), "-np",
           "-t", str(threads)]
    preset = dtw_preset(model)
    if preset:
        cmd += ["-nfa", "--dtw", preset]
    sig = work / "whisper.sig"
    key = " ".join(cmd[1:]) + f" | {wav.stat().st_size}"
    js = Path(str(base) + ".json")
    if not (js.exists() and sig.exists() and sig.read_text(encoding="utf-8") == key):
        run(cmd)
        sig.write_text(key, encoding="utf-8")
    data = read_json(js)
    words = []
    for seg in data.get("transcription", []):
        for t in seg.get("tokens", []):
            txt = t.get("text", "")
            if txt.startswith("[_") or not txt.strip():
                continue
            dtw = t.get("t_dtw", -1)
            at = dtw / 100.0 if (preset and dtw is not None and dtw >= 0) else t["offsets"]["from"] / 1000.0
            if txt.startswith(" ") or not words or words[-1]["_seg"] is not seg:
                words.append({"w": txt.strip(), "start": round(at, 2), "_seg": seg,
                              "end": round(seg["offsets"]["to"] / 1000.0, 2)})
            else:
                words[-1]["w"] += txt.strip()
    for a, b in zip(words, words[1:]):
        a["end"] = round(min(a["end"], max(b["start"], a["start"] + 0.05)), 2)
    lang_found = (data.get("result") or {}).get("language", lang)
    return [{"w": w["w"], "start": w["start"], "end": w["end"]} for w in words if w["w"]], lang_found


def transcript_md(v, words, shots):
    """Sentences with timecodes, and a cut mark '|' where the picture cuts inside the line."""
    cuts = [s["start"] for s in shots[1:]]
    out, cur, t0 = [], [], None
    ci = 0
    for w in words:
        if t0 is None:
            t0 = w["start"]
        while ci < len(cuts) and cuts[ci] <= w["start"]:
            if cur:
                cur.append("|")
            ci += 1
        cur.append(w["w"])
        if re.search(r"[.?!।]['\")\]]*$", w["w"]) or w["end"] - t0 > 8:
            out.append(f"[{tc(t0)}] {' '.join(cur)}")
            cur, t0 = [], None
    if cur:
        out.append(f"[{tc(t0)}] {' '.join(cur)}")
    head = (f"# {v['id']} {v.get('title', '')}\n\n"
            f"Source: {v.get('url') or v.get('file')}\n"
            f"Each line starts at its timecode. `|` = the picture cuts there (use it to see how cuts land on words).\n\n")
    return head + ("\n".join(out) if out else "(no speech found)") + "\n"


# ---------------------------------------------------------------- sheets
def sheet(tiles, out, title, tw):
    """tiles: [(caption, jpeg bytes)] -> one labelled JPG."""
    from PIL import Image, ImageDraw
    ims = []
    for cap, b in tiles:
        try:
            im = Image.open(BytesIO(b)).convert("RGB") if b else None
        except Exception:
            im = None
        ims.append((cap, im))
    th = max((im.height for _, im in ims if im), default=int(tw * 0.5625))
    cols = min(SHEET_COLS, len(ims))
    rows = (len(ims) + cols - 1) // cols
    W = 16 + cols * (tw + 10)
    H = 56 + rows * (th + 34)
    img = Image.new("RGB", (W, H), (18, 18, 18))
    d = ImageDraw.Draw(img)
    d.text((14, 14), title, fill=(255, 220, 120), font=font(22, True))
    f = font(15 if tw >= 200 else 13)
    for k, (cap, im) in enumerate(ims):
        x = 12 + (k % cols) * (tw + 10)
        y = 52 + (k // cols) * (th + 34)
        if im:
            img.paste(im, (x, y))
        else:
            d.rectangle([x, y, x + tw, y + th], fill=(50, 50, 50))
        d.text((x + 2, y + th + 6), cap, fill=(235, 235, 235), font=f)
    img.save(out, quality=80)


def stills_for(v, shots, work, tw):
    sdir = work / "stills"
    sdir.mkdir(parents=True, exist_ok=True)

    def one(s):
        p = sdir / f"{v['id']}_s{s['n']:04d}.jpg"
        if not p.exists():
            t = s["start"] + min(s["len"] * 0.5, max(s["len"] - 0.05, 0))
            b = grab(v["file"], t, width=tw, quality=4)
            if b:
                p.write_bytes(b)
        s["still"] = str(p.relative_to(work.parent.parent)) if p.exists() else None
        s["still_at"] = round(s["start"] + s["len"] * 0.5, 2)
        return s

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, shots))


def make_sheets(v, shots, study, tw):
    sh = study / "for_claude" / "sheets"
    sh.mkdir(parents=True, exist_ok=True)
    for old in sh.glob(f"{v['id']}_*.jpg"):
        old.unlink()

    def tile(s):
        p = study / s["still"] if s.get("still") else None
        b = p.read_bytes() if p and p.exists() else None
        return (f"{v['id']}@{tc(s['still_at'])}  #{s['n']} {s['len']:.1f}s", b)

    made = []
    pick = shots if len(shots) <= 24 else [shots[round(i * (len(shots) - 1) / 23)] for i in range(24)]
    out = sh / f"{v['id']}_overview.jpg"
    sheet([tile(s) for s in pick], out, f"{v['id']} overview: {len(pick)} of {len(shots)} shots  |  {v.get('title', '')[:70]}", tw)
    made.append(out.name)
    per = SHEET_COLS * SHEET_ROWS
    if len(shots) > 24:
        for k in range(0, len(shots), per):
            part = shots[k:k + per]
            out = sh / f"{v['id']}_shots_{k // per + 1:02d}.jpg"
            sheet([tile(s) for s in part], out, f"{v['id']} shots {part[0]['n']}-{part[-1]['n']} of {len(shots)}", tw)
            made.append(out.name)
    return made


# ---------------------------------------------------------------- per video + summary
def analyse_video(v, study, lang, model, threads, threshold, force, transcribe_on=True):
    work = study / "work" / v["id"]
    work.mkdir(parents=True, exist_ok=True)
    out = work / "analysis.json"
    src = Path(v["file"])
    if not src.exists():
        print(f"  {v['id']}: file missing ({src}); skipped")
        return None
    stamp = f"{src.stat().st_size}:{int(src.stat().st_mtime)}:{threshold}:{lang}:{transcribe_on}"
    if out.exists() and not force:
        a = read_json(out)
        if a.get("stamp") == stamp:
            print(f"  {v['id']}: already analysed")
            return a
    info = probe(src)
    dur = info["duration_s"]
    print(f"  {v['id']}: {tc(dur)}  {info.get('width')}x{info.get('height')}  shots ...", flush=True)
    shots = make_shots(detect_cuts(src, threshold), dur)
    tw = 240 if info.get("width", 16) >= info.get("height", 9) else 160
    stills_for(v, shots, work, tw)
    lb = letterbox(src, dur, info["width"], info["height"]) if info.get("has_video") else None
    words, lang_found = [], None
    if transcribe_on and info.get("has_audio"):
        print(f"  {v['id']}: words ...", flush=True)
        words, lang_found = transcribe(src, work, lang, model, threads)
    speech = sum(w["end"] - w["start"] for w in words)
    a = {"id": v["id"], "stamp": stamp, "file": str(src), "probe": info, "aspect": aspect(info),
         "pace": pace(shots, dur), "letterbox": lb, "language": lang_found,
         "words": len(words), "words_per_min": round(len(words) / max(dur, 1) * 60, 1),
         "speech_share_pct": round(min(speech / max(dur, 1), 1) * 100, 1), "shots": shots}
    write_json({"words": words}, work / "words.json")
    tdir = study / "for_claude" / "transcripts"
    tdir.mkdir(parents=True, exist_ok=True)
    (tdir / f"{v['id']}.md").write_text(transcript_md(v, words, shots), encoding="utf-8")
    a["sheets"] = make_sheets(v, shots, study, tw)
    write_json(a, out)
    return a


def aspect(info):
    w, h = info.get("width") or 0, info.get("height") or 0
    if not w or not h:
        return "?"
    r = w / h
    for name, val in (("9:16", 9 / 16), ("4:5", 4 / 5), ("1:1", 1), ("16:9", 16 / 9), ("2.39:1", 2.39), ("4:3", 4 / 3)):
        if abs(r - val) < 0.04:
            return name
    return f"{r:.2f}:1"


def summary(study, s, results):
    rows, avg = [], {}
    for v in s["videos"]:
        a = results.get(v["id"])
        if not a:
            continue
        p = a["pace"]
        lb = a.get("letterbox") or {}
        rows.append(f"| {v['id']} | {(v.get('title') or '')[:48]} | {tc(a['probe']['duration_s'])} | {a['aspect']} | "
                    f"{p.get('shots')} | {p.get('avg_shot_s')} | {p.get('median_shot_s')} | {p.get('cuts_per_min')} | "
                    f"{p.get('cuts_first_3s')} | {a['words_per_min']} | {a['speech_share_pct']} | "
                    f"{lb.get('bars_h_pct', '-')} | {v.get('views') or '-'} |")
        for k in ("avg_shot_s", "median_shot_s", "cuts_per_min", "cuts_first_3s"):
            avg.setdefault(k, []).append(p.get(k) or 0)
        avg.setdefault("words_per_min", []).append(a["words_per_min"])
    head = ("| id | title | length | aspect | shots | avg shot s | median s | cuts/min | cuts in first 3 s | "
            "words/min | speech % | bars % | views |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    means = ", ".join(f"{k} {statistics.mean(x):.2f}" for k, x in avg.items()) if avg else "-"
    per_video = []
    for v in s["videos"]:
        a = results.get(v["id"])
        if not a:
            continue
        per_video.append(f"### {v['id']} {v.get('title', '')}\n"
                         f"- source: {v.get('url') or v.get('file')}\n"
                         f"- file: {a['file']}\n"
                         f"- uploader {v.get('uploader') or '-'}, date {v.get('upload_date') or '-'}, "
                         f"language {a.get('language') or '-'}\n"
                         f"- average shot length by quarter of the video: {a['pace'].get('avg_shot_by_quarter')}\n"
                         f"- sheets: {', '.join('sheets/' + x for x in a['sheets'])}\n"
                         f"- words: transcripts/{v['id']}.md\n")
    text = (f"# Style study: {s.get('name')}\n\n"
            f"Made by style-study {VERSION}. Measured by scripts; everything else (what the devices are, why they "
            f"work) is for Claude to read off the sheets and transcripts.\n\n"
            f"## All videos\n{head}\n" + "\n".join(rows) +
            f"\n\nAverages over {len(rows)} video(s): {means}\n\n"
            f"How to read: a shot is the stretch between two picture cuts that ffmpeg detected (hard cuts; "
            f"dissolves and fast whips can be missed or doubled). Bars % = black letterbox, share of frame height.\n\n"
            f"## Per video\n" + "\n".join(per_video))
    (study / "for_claude" / "summary.md").write_text(text, encoding="utf-8")
    return text


def analyse(study, lang="auto", model=None, threads=4, threshold=0.3, force=False, only=None, transcribe_on=True):
    study = Path(study)
    s = load_study(study)
    if not s["videos"]:
        raise SystemExit("style-study: the study has no videos yet. Run get first.")
    m = model_path(model) if transcribe_on else None
    results = {}
    for v in s["videos"]:
        if only and v["id"] not in only:
            a = study / "work" / v["id"] / "analysis.json"
            if a.exists():
                results[v["id"]] = read_json(a)
            continue
        a = analyse_video(v, study, lang, m, threads, threshold, force, transcribe_on)
        if a:
            results[v["id"]] = a
    summary(study, s, results)
    print(f"\nanalysed {len(results)} video(s). Claude reads: {study / 'for_claude' / 'summary.md'}")
    return results
