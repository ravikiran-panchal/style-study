"""Shared helpers for style-study: finding the bundled tools, probing media, frames, JSON, timecodes.

Tools are looked for in this order:
  1. the bundled folder next to the engine: <root>/mac/tools/bin or <root>/windows/tools/bin
  2. the system PATH
The Whisper model is looked for in <root>/models/ (a bigger model first), or set STYLESTUDY_MODEL.
"""
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parent.parent
IS_WIN = os.name == "nt"
PLAT_DIR = ROOT / ("windows" if IS_WIN else "mac") / "tools" / "bin"
EXE = ".exe" if IS_WIN else ""
INSTALLER = "windows/install_tools.ps1" if IS_WIN else "mac/install_tools.sh"


def utf8_console():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def tool(name, required=True):
    """Full path of a tool (ffmpeg, ffprobe, whisper-cli, yt-dlp, deno). Bundled copy first, then PATH."""
    for cand in (name, {"yt-dlp": "yt-dlp_macos"}.get(name, name)):
        p = PLAT_DIR / (cand + EXE)
        if p.exists():
            return str(p)
    found = shutil.which(name)
    if found:
        return found
    if name == "whisper-cli":
        for alt in ("whisper-cpp", "whisper"):
            found = shutil.which(alt)
            if found:
                return found
    if not required:
        return None
    raise SystemExit(f"style-study: can't find {name}. Run the installer for your system ({INSTALLER}) or see SOP.txt.")


def model_path(explicit=None):
    if explicit:
        p = Path(explicit)
        if not p.exists():
            raise SystemExit(f"style-study: model not found: {p}")
        return str(p)
    if os.environ.get("STYLESTUDY_MODEL"):
        return model_path(os.environ["STYLESTUDY_MODEL"])
    for name in ("ggml-large-v3-turbo.bin", "ggml-large-v3.bin", "ggml-medium.bin", "ggml-small.bin", "ggml-small-q5_1.bin"):
        p = ROOT / "models" / name
        if p.exists():
            return str(p)
    any_model = sorted((ROOT / "models").glob("ggml-*.bin"))
    if any_model:
        return str(any_model[0])
    raise SystemExit("style-study: no Whisper model in models/. Run the installer or see SOP.txt (step 1).")


def run(cmd, quiet=True, check=True):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-8:]
        raise SystemExit(f"style-study: command failed: {Path(str(cmd[0])).name}\n" + "\n".join(tail))
    if not quiet:
        print(r.stdout)
    return r


def probe(path):
    out = run([tool("ffprobe"), "-v", "error", "-show_entries",
               "format=duration:stream=index,codec_type,width,height,r_frame_rate,avg_frame_rate:stream_tags=rotate"
               ":stream_side_data=rotation", "-of", "json", str(path)]).stdout
    d = json.loads(out)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    dur = float(d.get("format", {}).get("duration") or 0)
    info = {"duration_s": round(dur, 3), "has_video": bool(v), "has_audio": bool(a)}
    if v:
        num, den = (v.get("avg_frame_rate") if v.get("avg_frame_rate") not in (None, "0/0") else v.get("r_frame_rate", "30/1")).split("/")
        fps = float(num) / float(den or 1)
        w, h = int(v["width"]), int(v["height"])
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(sd["rotation"])
        rot = rot or int((v.get("tags") or {}).get("rotate", 0) or 0)
        if abs(rot) % 180 == 90:
            w, h = h, w
        info.update(width=w, height=h, fps=round(fps, 3))
    return info


def grab(path, t, width=None, crop=None, quality=3):
    """One frame as JPEG bytes. Fast input seek (-ss before -i) is frame-accurate in ffmpeg for re-encoded output."""
    vf = []
    if crop:
        x, y, w, h = crop
        vf.append(f"crop={w}:{h}:{x}:{y}")
    if width:
        vf.append(f"scale={width}:-2")
    cmd = [tool("ffmpeg"), "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", str(path), "-frames:v", "1"]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    cmd += ["-q:v", str(quality), "-f", "image2pipe", "-vcodec", "mjpeg", "-"]
    r = subprocess.run(cmd, capture_output=True)
    return r.stdout if r.returncode == 0 and r.stdout else None


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def write_json(obj, p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def tc(t):
    t = max(0.0, float(t))
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}" if h else f"{int(m)}:{s:05.2f}"


def secs(v):
    """'1:02.5', '62.5', '0:01:02.5' or a number -> seconds."""
    if isinstance(v, (int, float)):
        return float(v)
    parts = str(v).strip().split(":")
    out = 0.0
    for p in parts:
        out = out * 60 + float(p)
    return out


REF = re.compile(r"^\s*(V\d+)\s*@\s*([\d:.]+)\s*$", re.I)


def parse_ref(ref):
    """'V03@1:02.4' -> ('V03', 62.4)."""
    m = REF.match(str(ref))
    if not m:
        raise SystemExit(f"style-study: bad still reference '{ref}'. Use V01@0:12.40 (video id @ time).")
    return m.group(1).upper(), secs(m.group(2))


def slug(text, n=50):
    s = re.sub(r"[^\w\-]+", "-", str(text), flags=re.U).strip("-_").lower()
    return (s[:n].strip("-") or "video")


def font(size, bold=False):
    from PIL import ImageFont
    cands = (["/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/Library/Fonts/Arial.ttf"] if not IS_WIN else
             [r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"])
    cands += ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for c in cands:
        if os.path.exists(c):
            try:
                idx = 1 if (bold and c.endswith("Helvetica.ttc")) else 0
                return ImageFont.truetype(c, size, index=idx)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def wrap(draw, text, fnt, width):
    """Split text into lines that fit `width` pixels."""
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for word in para.split(" "):
            test = (cur + " " + word).strip()
            if draw.textlength(test, font=fnt) <= width or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def system_name():
    return f"{platform.system()} {platform.machine()}"


def open_path(path):
    if os.environ.get("STYLESTUDY_NO_OPEN"):
        return
    try:
        if IS_WIN:
            os.startfile(str(path))
        else:
            subprocess.run(["open", str(path)])
    except Exception:
        pass
