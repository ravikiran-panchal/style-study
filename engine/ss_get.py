"""get: links (video, Short, reel, playlist, channel) and/or local files -> the study's video list.

Each video gets an id (V01, V02, ...) that every later file uses. Links are downloaded with yt-dlp
(1080p or lower, no subtitles) into <study>/videos/. Local files stay where they are; only their path is kept.
A playlist or channel link takes the newest N videos, or the N most viewed with --pick popular.
"""
import json
import shutil
import time
from pathlib import Path

from ss_common import VERSION, probe, read_json, run, slug, tool, write_json

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi", ".mxf"}


def load_study(study):
    p = Path(study) / "study.json"
    if p.exists():
        return read_json(p)
    return {"tool": f"style-study {VERSION}", "name": Path(study).name, "created": time.strftime("%Y-%m-%d"),
            "videos": []}


def save_study(s, study):
    write_json(s, Path(study) / "study.json")


def expand_sources(items):
    """Files, folders and .txt lists -> flat list of links and file paths."""
    out = []
    for it in items:
        it = str(it).strip().strip('"').strip("'")
        if not it or it.startswith("#"):
            continue
        p = Path(it).expanduser()
        if it.lower().startswith(("http://", "https://", "www.")):
            out.append(it if it.lower().startswith("http") else "https://" + it)
        elif p.is_dir():
            out += sorted(str(f) for f in p.iterdir() if f.suffix.lower() in VIDEO_EXT)
        elif p.suffix.lower() == ".txt" and p.exists():
            out += expand_sources(p.read_text(encoding="utf-8").splitlines())
        elif p.exists():
            out.append(str(p.resolve()))
        else:
            print(f"  skipped (not a link and not a file): {it}")
    return out


def _ytdlp_base(cookies_browser=None):
    y = tool("yt-dlp")
    cmd = [y, "--no-warnings", "--ffmpeg-location", str(Path(tool("ffmpeg")).parent)]
    deno = tool("deno", required=False)
    if deno and "--js-runtimes" in run([y, "--help"], check=False).stdout:
        cmd += ["--js-runtimes", f"deno:{deno}"]
    if cookies_browser:
        cmd += ["--cookies-from-browser", cookies_browser]
    return cmd


def list_link(url, limit, pick, scan, cookies_browser=None):
    """A link -> list of single-video links (a single video gives itself)."""
    r = run(_ytdlp_base(cookies_browser) + ["--flat-playlist", "-J", "--playlist-end", str(max(limit, scan)), url],
            check=False)
    if r.returncode != 0 or not r.stdout.strip():
        print(f"  could not read {url}: {(r.stderr or '').strip().splitlines()[-1:] or ['no answer']}")
        return []
    d = json.loads(r.stdout)
    if d.get("_type") != "playlist":
        return [d.get("webpage_url") or url]
    entries = [e for e in d.get("entries") or [] if e]
    # a channel root lists its tabs (Videos, Shorts) as nested playlists: flatten one level
    if entries and all(e.get("_type") == "playlist" or e.get("ie_key") == "YoutubeTab" for e in entries):
        print(f"  {url} is a channel page with tabs; using its first tab. Link /videos or /shorts directly to choose.")
        return list_link(entries[0].get("url"), limit, pick, scan, cookies_browser)
    if pick == "popular":
        entries.sort(key=lambda e: -(e.get("view_count") or 0))
    links = [e.get("url") or e.get("webpage_url") for e in entries[:limit]]
    return [l if str(l).startswith("http") else f"https://www.youtube.com/watch?v={l}" for l in links if l]


def download(url, vid, vdir, max_height, cookies_browser=None):
    out_tmpl = str(Path(vdir) / f"{vid}__%(title).60B.%(ext)s")
    fmt = (f"bv*[height<={max_height}][ext=mp4]+ba[ext=m4a]/bv*[height<={max_height}]+ba/"
           f"b[height<={max_height}]/bv*+ba/b")
    meta_tmpl = "%(.{title,uploader,channel,upload_date,view_count,like_count,duration,webpage_url})j"
    cmd = _ytdlp_base(cookies_browser) + ["--no-playlist", "-f", fmt, "--merge-output-format", "mp4",
                                          "--no-write-subs", "--no-simulate", "--restrict-filenames",
                                          "--print", meta_tmpl, "--print", "after_move:filepath",
                                          "-o", out_tmpl, url]
    r = run(cmd, check=False)
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    meta = next((json.loads(l) for l in lines if l.startswith("{")), {})
    path = next((l for l in reversed(lines) if not l.startswith("{") and Path(l).exists()), None)
    if r.returncode != 0 or not path:
        err = (r.stderr or "").strip().splitlines()[-3:]
        return None, meta, "\n    ".join(err) or "download failed"
    return path, meta, None


def get(items, study, limit=10, pick="newest", scan=60, max_height=1080, cookies_browser=None):
    study = Path(study)
    (study / "videos").mkdir(parents=True, exist_ok=True)
    s = load_study(study)
    known = {v.get("url") for v in s["videos"]} | {v.get("file") for v in s["videos"]}
    sources = expand_sources(items)
    links, files = [], []
    for src in sources:
        if src.startswith("http"):
            got = list_link(src, limit, pick, scan, cookies_browser)
            print(f"  {src}: {len(got)} video(s)")
            links += got
        else:
            files.append(src)

    def next_id():
        n = max([int(v["id"][1:]) for v in s["videos"]] + [0]) + 1
        return f"V{n:02d}"

    failed = []
    for f in files:
        if f in known:
            continue
        info = probe(f)
        if not info.get("has_video"):
            print(f"  skipped (no picture): {f}")
            continue
        v = {"id": next_id(), "title": Path(f).stem, "source": "file", "file": f, "url": None}
        s["videos"].append(v)
        known.add(f)
        print(f"  {v['id']}  local file  {f}")
        save_study(s, study)
    for url in links:
        if url in known:
            print(f"  already in the study: {url}")
            continue
        vid = next_id()
        print(f"  {vid}  downloading {url} ...", flush=True)
        path, meta, err = download(url, vid, study / "videos", max_height, cookies_browser)
        if err:
            print(f"    FAILED: {err}")
            failed.append((url, err))
            continue
        v = {"id": vid, "title": meta.get("title") or Path(path).stem, "source": "link", "url": url,
             "file": str(Path(path).resolve()), "uploader": meta.get("uploader") or meta.get("channel"),
             "upload_date": meta.get("upload_date"), "views": meta.get("view_count"), "likes": meta.get("like_count")}
        s["videos"].append(v)
        known.add(url)
        save_study(s, study)
        print(f"    {Path(path).name}")
    save_study(s, study)
    print(f"\nstudy: {len(s['videos'])} video(s) in {study}")
    if failed:
        print(f"{len(failed)} link(s) failed. Private, age-gated or Instagram links often need your browser's "
              f"sign-in: run again with --cookies-from-browser chrome (or safari, firefox, edge).")
    return s


def remove_video(study, vid):
    s = load_study(study)
    keep = [v for v in s["videos"] if v["id"] != vid.upper()]
    if len(keep) == len(s["videos"]):
        raise SystemExit(f"style-study: no video {vid} in this study")
    gone = next(v for v in s["videos"] if v["id"] == vid.upper())
    s["videos"] = keep
    save_study(s, study)
    work = Path(study) / "work" / gone["id"]
    if work.exists():
        shutil.rmtree(work)
    print(f"removed {vid} from the list (its downloaded file, if any, is still in videos/)")


def label(v):
    return f"{v['id']} {v.get('title') or ''}".strip()


__all__ = ["get", "load_study", "save_study", "remove_video", "label", "slug"]
