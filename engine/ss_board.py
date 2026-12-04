"""board: board.json (written by Claude) -> the study board as PNG sections, one PDF and an HTML page.

Layout, top to bottom:
  00_title.png          title + "Video by video": one row of stills per studied video
  NN_<device>.png       one section per device ("01  Captions"), three columns:
                          Anatomy        real frames with arrows to short notes
                          Motion         frame strips (consecutive frames) + the steps of the move
                          Every example  every still of that device across the videos
  board.pdf             every section as one page (drag it into Canva: it opens as an editable design)
  board.html            every section stacked, to look at in a browser
  board_manifest.json   files, sizes and the x/y to stack them at in Figma or Canva

Stills are named "V03@1:02.40" (video id @ time) and pulled at full resolution with ffmpeg.
"""
import hashlib
import html
from io import BytesIO
from pathlib import Path

from ss_common import font, grab, parse_ref, read_json, secs, tc, wrap, write_json
from ss_get import load_study

W = 3000                    # section width in px (Canva's custom size limit is 8000 px a side)
PAD = 90
BG = (232, 232, 232)
INK = (17, 17, 17)
SOFT = (110, 110, 110)
ACCENT = (226, 54, 54)
GAP_BETWEEN = 200            # vertical gap when the sections are stacked on one canvas
MAX_H = 7800


class Frames:
    """Full-resolution stills, cached in board/frames/."""

    def __init__(self, study, videos):
        self.dir = Path(study) / "board" / "frames"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.videos = {v["id"]: v for v in videos}

    def get(self, ref, crop=None):
        from PIL import Image
        vid, t = parse_ref(ref)
        v = self.videos.get(vid)
        if not v:
            raise SystemExit(f"style-study: board.json uses {vid}, which is not in this study")
        key = hashlib.md5(f"{vid}{t:.3f}{crop}".encode()).hexdigest()[:8]
        p = self.dir / f"{vid}_{t:09.3f}_{key}.jpg"
        if not p.exists():
            b = grab(v["file"], t, crop=crop, quality=2)
            if not b:
                raise SystemExit(f"style-study: could not read a frame at {ref} from {v['file']}")
            p.write_bytes(b)
        return Image.open(p).convert("RGB")


def fit(im, w=None, h=None):
    from PIL import Image
    r = min((w or 10 ** 9) / im.width, (h or 10 ** 9) / im.height)
    return im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)


def text_block(d, xy, text, fnt, width, fill=INK, gap=1.3):
    x, y = xy
    size = fnt.size if hasattr(fnt, "size") else 16
    for line in wrap(d, text, fnt, width):
        d.text((x, y), line, fill=fill, font=fnt)
        y += int(size * gap)
    return y


def text_h(d, text, fnt, width, gap=1.3):
    size = fnt.size if hasattr(fnt, "size") else 16
    return len(wrap(d, text, fnt, width)) * int(size * gap)


def canvas(h):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (W, int(h)), BG)
    return img, ImageDraw.Draw(img)


def arrow(d, a, b, color=INK, width=3):
    import math
    d.line([a, b], fill=color, width=width)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for s in (-0.45, 0.45):
        d.line([b, (b[0] - 18 * math.cos(ang + s), b[1] - 18 * math.sin(ang + s))], fill=color, width=width)
    d.ellipse([b[0] - 6, b[1] - 6, b[0] + 6, b[1] + 6], outline=color, width=width)


# ---------------------------------------------------------------- title + video rows
def title_section(board, frames, study_obj):
    from PIL import ImageDraw
    rows = board.get("rows") or {}
    vids = study_obj["videos"]
    if not rows:                                       # default: 8 shots spread over each video
        for v in vids:
            a = Path(frames.dir.parent.parent) / "work" / v["id"] / "analysis.json"
            if a.exists():
                shots = read_json(a)["shots"]
                pick = shots if len(shots) <= 8 else [shots[round(i * (len(shots) - 1) / 7)] for i in range(8)]
                rows[v["id"]] = [f"{v['id']}@{s['still_at']}" for s in pick]
    portrait = any(frames.get(r[0]).height > frames.get(r[0]).width for r in rows.values() if r)
    th = 360 if portrait else 240
    ft, fs, fl, fc = font(110, True), font(64), font(30, True), font(22)
    sub = board.get("subtitle") or f"{len(rows)} videos, one row each. Every still is tagged with its video and time."
    h = PAD + 140 + 60 + 120 + 90 + 60 + len(rows) * (th + 70) + PAD
    img, d = canvas(min(h, MAX_H * 4))
    title = board.get("title") or f"{study_obj.get('name')}: edit style board"
    tw = d.textlength(title, font=ft)
    d.text(((W - tw) / 2, PAD), title, fill=INK, font=ft)
    y = PAD + 200
    head = "Video by video"
    d.text(((W - d.textlength(head, font=fs)) / 2, y), head, fill=INK, font=fs)
    y += 100
    d.text(((W - d.textlength(sub, font=fc)) / 2, y), sub, fill=SOFT, font=fc)
    y += 80
    names = {v["id"]: v for v in vids}
    for vid, refs in rows.items():
        v = names.get(vid, {})
        lab_w = 420
        yy = text_block(d, (PAD, y + 10), f"{vid}  {v.get('title', '')}", fl, lab_w - 30)
        dt = str(v.get("upload_date") or "")
        dt = f"{dt[:4]}-{dt[4:6]}-{dt[6:]}" if len(dt) == 8 and dt.isdigit() else dt
        meta = " · ".join(str(x) for x in (v.get("uploader"), dt or None,
                                            f"{v['views']:,} views" if v.get("views") else None) if x)
        text_block(d, (PAD, yy + 4), meta, fc, lab_w - 30, SOFT)
        x = PAD + lab_w
        for ref in refs:
            im = fit(frames.get(ref), h=th)
            if x + im.width > W - PAD:
                break
            img.paste(im, (x, y))
            _, t = parse_ref(ref)
            d.text((x, y + th + 8), f"{vid} {tc(t)}", fill=SOFT, font=fc)
            x += im.width + 14
        y += th + 70
    return img.crop((0, 0, W, min(img.height, y + PAD)))


# ---------------------------------------------------------------- one step
COLS = [(PAD, 1150), (PAD + 1150 + 80, 760), (PAD + 1150 + 80 + 760 + 80, W - PAD - (PAD + 1150 + 80 + 760 + 80))]


def _place_notes(d, notes, fn, note_w, y, im_h):
    """Each note sits level with the point its arrow goes to; notes never overlap."""
    placed, bottom = [], y
    for n in sorted(notes, key=lambda n: float(n.get("y", 0) or 0)):
        hgt = text_h(d, n["text"], fn, note_w)
        want = y + im_h * float(n.get("y", 0) or 0) / 100 - 16 if n.get("y") is not None else bottom
        ny = max(bottom, want)
        placed.append((n, ny, hgt))
        bottom = ny + hgt + 30
    return placed, bottom


def anatomy_col(d, img, step, frames, x0, cw, y0, draw=True):
    """Each panel: a frame in the middle, notes left and right, each with an arrow to its point on the frame."""
    fn, ftag = font(24), font(18)
    note_w = 300
    fw = cw - 2 * note_w - 40
    y = y0
    for p in step.get("anatomy", []):
        im = fit(frames.get(p["still"], p.get("crop")), w=fw, h=900)
        fx = x0 + note_w + 20 + (fw - im.width) // 2
        notes = p.get("notes", [])
        left = [n for n in notes if str(n.get("side", "L" if float(n.get("x", 50)) < 50 else "R")).upper() == "L"]
        right = [n for n in notes if n not in left]
        pl, bl = _place_notes(d, left, fn, note_w, y, im.height)
        pr, br = _place_notes(d, right, fn, note_w, y, im.height)
        need = max(im.height + 40, bl - y, br - y)
        if draw:
            img.paste(im, (fx, y))
            for placed, nx in ((pl, x0), (pr, x0 + cw - note_w)):
                for n, ny, hgt in placed:
                    text_block(d, (nx, ny), n["text"], fn, note_w)
                    if n.get("x") is not None and n.get("y") is not None:
                        tx = fx + im.width * float(n["x"]) / 100
                        ty = y + im.height * float(n["y"]) / 100
                        if nx == x0:
                            sx = nx + min(note_w, max(d.textlength(l, font=fn) for l in wrap(d, n["text"], fn, note_w))) + 12
                        else:
                            sx = nx - 12
                        arrow(d, (sx, ny + 14), (tx, ty), ACCENT)
            d.text((fx, y + im.height + 8), p["still"].replace("@", " "), fill=SOFT, font=ftag)
        y += need + 70
    return y


def motion_col(d, img, step, frames, x0, cw, y0, draw=True):
    fn, fc = font(24), font(18)
    y = y0
    for a in step.get("motion", []):
        if a.get("text"):
            if draw:
                y = text_block(d, (x0, y), a["text"], fn, cw)
            else:
                y += text_h(d, a["text"], fn, cw)
            y += 18
            continue
        vid, t0 = parse_ref(a["strip"])
        n = int(a.get("frames", 6))
        dur = float(a.get("dur", 1.0))
        cols = int(a.get("cols", 3))
        tw = (cw - (cols - 1) * 10) // cols
        ims = [fit(frames.get(f"{vid}@{t0 + dur * k / max(n - 1, 1):.3f}", a.get("crop")), w=tw) for k in range(n)]
        th = max(im.height for im in ims)
        for k, im in enumerate(ims):
            x = x0 + (k % cols) * (tw + 10)
            yy = y + (k // cols) * (th + 34)
            if draw:
                img.paste(im, (x, yy))
                d.text((x, yy + im.height + 4), f"{vid} {tc(t0 + dur * k / max(n - 1, 1))}", fill=SOFT, font=fc)
        y += ((n + cols - 1) // cols) * (th + 34) + 24
    return y


def examples_col(d, img, step, frames, x0, cw, y0, draw=True):
    fc = font(18)
    refs = step.get("examples", [])
    if not refs:
        return y0
    sample = frames.get(refs[0])
    cols = 3 if sample.width >= sample.height else 4
    tw = (cw - (cols - 1) * 12) // cols
    y, row_h = y0, 0
    for k, ref in enumerate(refs):
        im = fit(frames.get(ref), w=tw)
        if k % cols == 0 and k:
            y += row_h + 40
            row_h = 0
        x = x0 + (k % cols) * (tw + 12)
        if draw:
            img.paste(im, (x, y))
            d.text((x, y + im.height + 6), ref.replace("@", " "), fill=SOFT, font=fc)
        row_h = max(row_h, im.height)
    return y + row_h + 40


def step_section(n, step, frames):
    fh, fcol, fi = font(76, True), font(44), font(26)
    _, d = canvas(10)
    title = f"{n:02d}   " + (step.get("title") or "Device")
    intro_h = text_h(d, step["intro"], fi, W - 2 * PAD) + 30 if step.get("intro") else 0
    top = PAD + 130 + intro_h + 90
    heights = [anatomy_col(d, None, step, frames, *COLS[0], top, draw=False),
               motion_col(d, None, step, frames, *COLS[1], top, draw=False),
               examples_col(d, None, step, frames, *COLS[2], top, draw=False)]
    h = max(heights) + PAD
    img, d = canvas(h)
    d.text((PAD, PAD), title, fill=INK, font=fh)
    y = PAD + 130
    if step.get("intro"):
        text_block(d, (PAD, y), step["intro"], fi, W - 2 * PAD, SOFT)
    for (x, cw), name in zip(COLS, ("Anatomy", "Motion", "Every example")):
        d.text((x + (cw - d.textlength(name, font=fcol)) / 2, top - 80), name, fill=INK, font=fcol)
        d.line([(x, top - 20), (x + cw, top - 20)], fill=(190, 190, 190), width=2)
    anatomy_col(d, img, step, frames, *COLS[0], top)
    motion_col(d, img, step, frames, *COLS[1], top)
    examples_col(d, img, step, frames, *COLS[2], top)
    return img


def split_tall(img):
    """Canva caps a page at 8000 px: cut taller sections into parts."""
    if img.height <= MAX_H:
        return [img]
    return [img.crop((0, y, img.width, min(img.height, y + MAX_H))) for y in range(0, img.height, MAX_H)]


# ---------------------------------------------------------------- whole board
def build_board(study, board_file=None, target="figma"):
    from PIL import Image
    study = Path(study)
    bf = Path(board_file) if board_file else study / "board.json"
    if not bf.exists():
        raise SystemExit(f"style-study: no board.json at {bf}. Claude writes it after reading the sheets (SKILL.md step 4).")
    board = read_json(bf)
    s = load_study(study)
    frames = Frames(study, s["videos"])
    out = study / "board"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    sections = [("00_title", title_section(board, frames, s))]
    for n, step in enumerate(board.get("sections", []), 1):
        name = f"{n:02d}_" + "".join(c if c.isalnum() else "-" for c in (step.get("title") or "device").lower())[:40].strip("-")
        print(f"  {name}", flush=True)
        sections.append((name, step_section(n, step, frames)))
    files, y = [], 0
    pages = []
    for name, im in sections:
        parts = split_tall(im)
        for k, part in enumerate(parts):
            fname = f"{name}{'' if len(parts) == 1 else f'_part{k + 1}'}.png"
            part.save(out / fname, optimize=True)
            files.append({"file": fname, "path": str((out / fname).resolve()), "width": part.width,
                          "height": part.height, "x": 0, "y": y})
            y += part.height + (0 if k + 1 < len(parts) else GAP_BETWEEN)
            pages.append(part)
    pdf = out / "board.pdf"
    pages[0].save(pdf, save_all=True, append_images=pages[1:], resolution=72)
    page_html = "".join(f'<img src="{html.escape(f["file"])}" alt="{html.escape(f["file"])}">' for f in files)
    (out / "board.html").write_text(
        "<!doctype html><meta charset=utf-8><title>" + html.escape(board.get("title") or "style board") + "</title>"
        "<style>body{margin:0;background:#bbb}img{display:block;width:100%;max-width:3000px;margin:0 auto 60px}</style>"
        + page_html, encoding="utf-8")
    manifest = {"title": board.get("title"), "target": target, "section_width": W, "gap": GAP_BETWEEN,
                "total_height": y - GAP_BETWEEN, "pdf": str(pdf.resolve()), "sections": files}
    write_json(manifest, out / "board_manifest.json")
    print(f"\nboard: {len(files)} section(s) in {out}\n  PDF  {pdf}\n  HTML {out / 'board.html'}")
    return manifest


def extra_stills(study, refs):
    """Full-resolution stills for chosen moments (V01@12.4 ...) into for_claude/extra/, for a closer look."""
    study = Path(study)
    s = load_study(study)
    frames = Frames(study, s["videos"])
    out = study / "for_claude" / "extra"
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for ref in refs:
        im = frames.get(ref)
        im = fit(im, w=1280, h=1280)
        vid, t = parse_ref(ref)
        p = out / f"{vid}_{tc(t).replace(':', '-')}.jpg"
        im.save(p, quality=85)
        made.append(str(p))
    return made


def strip(study, ref, dur=1.0, n=8):
    """Consecutive frames of one move as a single image in for_claude/extra/ (to read an animation)."""
    from PIL import Image, ImageDraw
    study = Path(study)
    s = load_study(study)
    frames = Frames(study, s["videos"])
    vid, t0 = parse_ref(ref)
    ims = [fit(frames.get(f"{vid}@{t0 + dur * k / max(n - 1, 1):.3f}"), w=360) for k in range(n)]
    cols = 4
    th = max(i.height for i in ims)
    img = Image.new("RGB", (cols * 370 + 10, ((n + cols - 1) // cols) * (th + 30) + 10), (18, 18, 18))
    d = ImageDraw.Draw(img)
    f = font(16)
    for k, im in enumerate(ims):
        x, y = 10 + (k % cols) * 370, 10 + (k // cols) * (th + 30)
        img.paste(im, (x, y))
        d.text((x, y + th + 4), f"{vid} {tc(t0 + dur * k / max(n - 1, 1))}", fill=(255, 220, 0), font=f)
    out = study / "for_claude" / "extra"
    out.mkdir(parents=True, exist_ok=True)
    p = out / f"strip_{vid}_{tc(t0).replace(':', '-')}.jpg"
    img.save(p, quality=82)
    return str(p)


__all__ = ["build_board", "extra_stills", "strip", "secs", "BytesIO"]
