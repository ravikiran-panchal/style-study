"""style-study: study a creator's or channel's edit style and put it on a Figma or Canva board.

Commands (same on macOS and Windows; run from the style-study folder):
  stylestudy.py doctor                                         check the tools; prints READY
  stylestudy.py get STUDY LINK|FILE|FOLDER|LIST.txt ... [--limit 10] [--pick newest|popular]
                                       [--cookies-from-browser chrome]   download / register the videos
  stylestudy.py analyse STUDY [--lang auto] [--threshold 0.3] [--only V01,V02] [--force] [--no-words]
                                                               shots, pace, words, stills, contact sheets
  stylestudy.py stills STUDY V01@0:12.40 V03@1:05 ...          full-size stills for a closer look
  stylestudy.py strip STUDY V01@0:12.40 [--dur 1.0] [--frames 8]   consecutive frames of one move
  stylestudy.py board STUDY [--board board.json] [--target figma|canva]   board.json -> PNG sections + PDF
  stylestudy.py remove STUDY V04                               drop a video from the study
  stylestudy.py status STUDY                                   what is done, what is next

STUDY is a folder (made if missing), e.g. ~/Documents/style-studies/jamculture.
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ss_common import (INSTALLER, ROOT, VERSION, model_path, open_path, read_json, system_name, tool,  # noqa: E402
                       utf8_console)

FIGMA_STEPS = """FIGMA
  1. Open Figma (app or figma.com) and make a new Design file, or open the one for this study.
  2. Make a page called "Style board".
  3. Drag every PNG from the board folder onto the canvas, in file-name order (00_title first).
  4. Stack them top to bottom at 100 % size: X = 0 for all, and Y from board_manifest.json
     (each section sits 200 px under the one before). Check none of them is a grey placeholder."""
CANVA_STEPS = """CANVA
  Fastest: go to canva.com > Create a design > Import file, and pick board.pdf.
  Canva opens it as an editable design, one page per section (00_title first).
  Or: make a design at custom size 3000 px wide, and upload the PNGs, one page each, in file-name order."""


def doctor(model=None):
    ok = True
    print(f"style-study {VERSION} on {system_name()}, Python {sys.version.split()[0]}")
    for t in ("ffmpeg", "ffprobe", "whisper-cli", "yt-dlp"):
        try:
            print(f"  OK  {t}: {tool(t)}")
        except SystemExit as e:
            print(f"  MISSING {t}: {e}")
            ok = False
    deno = tool("deno", required=False)
    print(f"  {'OK ' if deno else 'NOTE'} deno: {deno or 'not found. YouTube downloads may fail or be limited without it'}")
    try:
        import numpy  # noqa: F401
        from PIL import Image  # noqa: F401
        print("  OK  numpy, Pillow")
    except ImportError as e:
        print(f"  MISSING Python package: {e.name}")
        ok = False
    try:
        print(f"  OK  model: {model_path(model)}")
    except SystemExit as e:
        print(f"  MISSING {e}")
        ok = False
    print("READY" if ok else f"NOT READY: run {INSTALLER} or see SOP.txt, step 1")
    return ok


def status(study):
    study = Path(study)
    from ss_get import load_study
    s = load_study(study)
    print(f"study: {study}\nvideos: {len(s['videos'])}")
    done = [v["id"] for v in s["videos"] if (study / "work" / v["id"] / "analysis.json").exists()]
    print(f"analysed: {len(done)} ({', '.join(done) or '-'})")
    print(f"summary: {'yes' if (study / 'for_claude' / 'summary.md').exists() else 'no'}")
    print(f"board.json: {'yes' if (study / 'board.json').exists() else 'no (Claude writes it)'}")
    m = study / "board" / "board_manifest.json"
    print(f"board built: {'yes, ' + str(len(read_json(m)['sections'])) + ' section(s)' if m.exists() else 'no'}")


# ---------------------------------------------------------------- double-click wizard
def _paths(text):
    import shlex
    text = text.strip()
    if not text:
        return []
    try:
        parts = shlex.split(text, posix=os.name != "nt")
    except ValueError:
        parts = text.split()
    return [p.strip().strip('"').strip("'") for p in parts if p.strip()]


def _ask(q, default=""):
    a = input(q + (f" [{default}]" if default else "") + ": ").strip()
    return a or default


def _study(last_file, must_exist=True):
    last = last_file.read_text(encoding="utf-8").strip() if last_file.exists() else ""
    j = _paths(_ask("Study folder (drag it here, or press Enter for the last one)", last))
    if not j or (must_exist and not (Path(j[0]) / "study.json").exists()):
        raise SystemExit("style-study: that folder has no study.json. Run 1 - Get and analyse first.")
    return Path(j[0])


def wizard(step):
    last_file = ROOT / ".last_study"
    print(f"style-study {VERSION}: {step}\n")
    if step == "start":
        name = _ask("Name for this study (creator or channel)", "my-study")
        default_parent = Path.home() / "Documents" / "style-studies"
        study = default_parent / "".join(c if c.isalnum() or c in "-_ ." else "-" for c in name).strip()
        print(f"Study folder: {study}")
        print("\nPaste links (videos, Shorts, reels, a playlist or a channel's /videos or /shorts page)\n"
              "and/or drag video files or a folder into this window. Then press Enter:")
        items = _paths(input())
        if not items:
            raise SystemExit("style-study: nothing given.")
        limit = int(_ask("For a playlist or channel: how many videos", "10"))
        pick = "popular" if _ask("Newest or most viewed? (n/p)", "n").lower().startswith("p") else "newest"
        lang = _ask("Language of the speech: auto, en, hi, or another code", "auto")
        from ss_analyse import analyse
        from ss_get import get
        get(items, study, limit, pick)
        last_file.write_text(str(study), encoding="utf-8")
        analyse(study, lang)
        print(f"\nNext: give Claude everything in\n  {study / 'for_claude'}\n(summary.md first, then the sheets and "
              f"transcripts). Claude writes board.json; save it in\n  {study}")
        open_path(study / "for_claude")
    elif step == "stills":
        study = _study(last_file)
        refs = _paths(input("Paste the still references Claude asked for (V01@0:12.40 ...):\n").replace(",", " "))
        from ss_board import extra_stills
        made = extra_stills(study, refs)
        print(f"{len(made)} stills in {study / 'for_claude' / 'extra'}. Upload them to Claude.")
        open_path(study / "for_claude" / "extra")
    elif step == "board":
        study = _study(last_file)
        bj = study / "board.json"
        dl = Path.home() / "Downloads" / "board.json"
        if dl.exists() and (not bj.exists() or dl.stat().st_mtime > bj.stat().st_mtime):
            if _ask(f"Use the board.json in your Downloads folder ({dl})? (y/n)", "y").lower().startswith("y"):
                import shutil
                shutil.copy2(dl, bj)
        target = "canva" if _ask("Do you want a Figma board or a Canva board? (f/c)", "f").lower().startswith("c") else "figma"
        from ss_board import build_board
        build_board(study, None, target)
        print("\n" + (CANVA_STEPS if target == "canva" else FIGMA_STEPS))
        open_path(study / "board")
    last_file.write_text(str(study), encoding="utf-8")


def main():
    utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("doctor")
    d.add_argument("--model")
    g = sub.add_parser("get")
    g.add_argument("study")
    g.add_argument("items", nargs="+")
    g.add_argument("--limit", type=int, default=10)
    g.add_argument("--pick", choices=["newest", "popular"], default="newest")
    g.add_argument("--scan", type=int, default=60, help="with --pick popular: how many recent videos to rank")
    g.add_argument("--max-height", type=int, default=1080)
    g.add_argument("--cookies-from-browser")
    a_ = sub.add_parser("analyse")
    a_.add_argument("study")
    a_.add_argument("--lang", default="auto")
    a_.add_argument("--model")
    a_.add_argument("--threads", type=int, default=4)
    a_.add_argument("--threshold", type=float, default=0.3)
    a_.add_argument("--only")
    a_.add_argument("--force", action="store_true")
    a_.add_argument("--no-words", action="store_true")
    s = sub.add_parser("stills")
    s.add_argument("study")
    s.add_argument("refs", nargs="+")
    st = sub.add_parser("strip")
    st.add_argument("study")
    st.add_argument("ref")
    st.add_argument("--dur", type=float, default=1.0)
    st.add_argument("--frames", type=int, default=8)
    b = sub.add_parser("board")
    b.add_argument("study")
    b.add_argument("--board")
    b.add_argument("--target", choices=["figma", "canva"], default="figma")
    r = sub.add_parser("remove")
    r.add_argument("study")
    r.add_argument("video")
    stt = sub.add_parser("status")
    stt.add_argument("study")
    w = sub.add_parser("wizard")
    w.add_argument("step", choices=["start", "stills", "board"])
    a = ap.parse_args()

    if a.cmd == "wizard":
        try:
            wizard(a.step)
        except SystemExit as e:
            if e.code not in (0, None):
                print(f"\n{e}")
        except Exception as e:
            print(f"\nstyle-study stopped: {type(e).__name__}: {e}")
        input("\nPress Enter to close.")
        return
    if a.cmd == "doctor":
        sys.exit(0 if doctor(a.model) else 1)
    if a.cmd == "get":
        from ss_get import get
        get(a.items, a.study, a.limit, a.pick, a.scan, a.max_height, a.cookies_from_browser)
    elif a.cmd == "analyse":
        from ss_analyse import analyse
        only = [x.strip().upper() for x in a.only.split(",")] if a.only else None
        analyse(a.study, a.lang, a.model, a.threads, a.threshold, a.force, only, not a.no_words)
    elif a.cmd == "stills":
        from ss_board import extra_stills
        refs = [x for r in a.refs for x in r.replace(",", " ").split()]
        for p in extra_stills(a.study, refs):
            print(p)
    elif a.cmd == "strip":
        from ss_board import strip
        print(strip(a.study, a.ref, a.dur, a.frames))
    elif a.cmd == "board":
        from ss_board import build_board
        build_board(a.study, a.board, a.target)
        print("\n" + (CANVA_STEPS if a.target == "canva" else FIGMA_STEPS))
    elif a.cmd == "remove":
        from ss_get import remove_video
        remove_video(a.study, a.video)
    elif a.cmd == "status":
        status(a.study)


if __name__ == "__main__":
    main()
