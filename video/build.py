"""Rebuild the SHAHID demo video from scratch into video/build/.

  video/.venv/Scripts/python video/build.py               summary cut: shahid_demo.mp4, _subtitled.mp4, .srt
  video/.venv/Scripts/python video/build.py --cut short   short cut:   shahid_demo_short.mp4, _subtitled.mp4, .srt

Run from the repository root with the video environment. Needs: ffmpeg on PATH (or the winget link), the project
environment .venv (console and checks), the video environment video/.venv (Manim CE, Kokoro, Playwright).
Cuts are defined in video/cuts.py; the summary cut works in build/, any other cut in build/<cut>/.
Steps can be run alone: python video/build.py [--cut NAME] [--quality 1080p|720p] [--chunk-frames N] voice cards scenes
console assemble
Scenes render in chunks: each Manim process draws at most CHUNK frames of one narration beat (scenes/style.py Timed,
scenes/beats.py), under the watcher of video/measure_beats.py; the chunk clips are joined end to end (step `join`).
`fallback` records the silent console capture on its own (no voice, no scenes).
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")  # the Chromium that setup installs lives inside video/.venv
VIDEO = Path(__file__).resolve().parent
REPO = VIDEO.parent
BUILD = VIDEO / "build"
FONTS = BUILD / "fonts"
PROJECT_PY = Path(os.environ.get("SHAHID_PY") or REPO / ".venv" / "Scripts" / "python.exe")  # project env (checks)
VIDEO_PY = Path(os.environ.get("SHAHID_VIDEO_PY") or sys.executable)  # runs Manim; measure_beats.py sets it too
sys.path.insert(0, str(VIDEO))
sys.path.insert(1, str(VIDEO / "scenes"))

import beats as bt  # noqa: E402  (scenes/beats.py: frame marks, the guard; no Manim import)
from cuts import CUTS  # noqa: E402

LEAD, GAP, TAIL = 0.3, 0.35, 0.5   # s of silence: before a beat, between sentences, after a beat
XFADE = 0.4                        # s crossfade between scenes
FPS = 30
CUT, OUT, ORDER, CUT_NAME = None, None, None, None  # set by use_cut()
# --quality: Manim render size and the size of the assembled cut; the frame rate is FPS for every quality
QUALITIES = {"1080p": (1920, 1080, "h"), "720p": (1280, 720, "m"), "480p": (854, 480, "l"), "240p": (426, 240, "l")}
QUALITY = "1080p"
CONSOLE_WPS = 2.5  # words per second: pace of the console steps when no voice was recorded (fallback only)
PORT = 8599
OPLOG = REPO / "ui" / "operator_log.jsonl"  # the console's operator log (ui/app.py OPLOG without SHAHID_OPLOG)
# Queue grids are canvases (glide-data-grid): a row is clicked in the row-marker column (x of the takes that passed),
# at GRID_ROW_PX per row below a header of the same height (Streamlit 1.65 defaultRowHeight and defaultHeaderHeight).
GRID_X, GRID_ROW_PX = 467, 35
ESCALATE_REASON = "Too close to call: a supervisor decides"  # typed on screen: the console needs a reason (ui/oplog.py)
# Page loaded: no "Running load_..." spinner, no skeleton placeholder, content present. The "Present" toggle shows while
# load_scenario still runs. Copied from video/console_walk.py settle() (not imported: that file sets up the whole walk).
LOADED_JS = ("() => { const t = document.body.innerText.toLowerCase();"
             " return !t.includes('running load_') && !document.querySelector('[data-testid=\"stSkeleton\"]')"
             " && (t.includes('event feed') || t.includes('verdict') || t.includes('audit')); }")
FONT_ZIPS = {"Inter": ("https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip",
                       ["Inter-Regular.ttf", "Inter-SemiBold.ttf", "Inter-Bold.ttf"]),
             "JetBrainsMono": ("https://github.com/JetBrains/JetBrainsMono/releases/download/v2.304/JetBrainsMono-2.304.zip",
                               ["JetBrainsMono-Regular.ttf"])}


def use_cut(name):
    """Select a cut of video/cuts.py: its narration, scenes and console script, and its working folder."""
    global CUT, OUT, ORDER, CUT_NAME
    CUT, OUT, CUT_NAME = CUTS[name], BUILD if name == "summary" else BUILD / name, name
    ORDER = list(CUT["narration"])  # scene order; S04Console is the live capture
    OUT.mkdir(parents=True, exist_ok=True)


use_cut("summary")


def set_quality(name):
    """Full HD (default), 720p, or the preview sizes 480p and 240p: changes the render and output size only."""
    global QUALITY
    if name not in QUALITIES:
        sys.exit(f"--quality must be one of {', '.join(QUALITIES)}")
    QUALITY = name


def size():
    return QUALITIES[QUALITY][:2]


def out_name():
    """File name of the assembled cut: the cut's name, with the quality appended when it is not full HD."""
    return CUT["name"] + ("" if QUALITY == "1080p" else f"_{QUALITY}")


def ffmpeg():
    exe = shutil.which("ffmpeg") or str(Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WinGet/Links/ffmpeg.exe")
    if not Path(exe).exists() and not shutil.which(exe):
        sys.exit("ffmpeg not found: winget install Gyan.FFmpeg")
    return exe


def run(cmd, **kw):
    print("  $", " ".join(str(c) for c in cmd)[:160])
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def ffprobe():
    exe = Path(ffmpeg())
    near = exe.with_name("ffprobe" + exe.suffix)
    return str(near) if near.exists() else shutil.which("ffprobe") or sys.exit("ffprobe not found (it ships with ffmpeg)")


def probe(path):
    """Frame count (packets of the video stream) and the stream parameters that must match for a stream copy."""
    out = subprocess.run([ffprobe(), "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=codec_name,profile,width,height,pix_fmt,r_frame_rate,time_base,nb_read_packets",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    st = json.loads(out)["streams"][0]
    return int(st.pop("nb_read_packets")), st


def probe_seconds(path):
    out = subprocess.run([ffmpeg(), "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


# ---- 1. fonts (SIL OFL 1.1) ------------------------------------------------------------------------------
def fonts():
    FONTS.mkdir(parents=True, exist_ok=True)
    for name, (url, files) in FONT_ZIPS.items():
        if all((FONTS / f).exists() for f in files):
            continue
        print(f"[fonts] {name}")
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url).read()))
        for f in files:
            src = next(n for n in z.namelist() if n.endswith("/" + f) and "/ttf/" in n)
            (FONTS / f).write_bytes(z.read(src))
            lic = next((n for n in z.namelist() if n.upper().endswith(("LICENSE.TXT", "OFL.TXT"))), None)
            if lic:
                (FONTS / f"{name}-LICENSE.txt").write_bytes(z.read(lic))


# ---- 2. narration and beat durations ----------------------------------------------------------------------
def sentences(text):
    return [s for s in re.split(r"(?<=[.?!])\s+", text.strip()) if s]


PENDING = re.compile(r"\[\[NUM:(\w+)\]\]")  # a number that arrives at the numbers freeze (filled from its ledger row)


def pending():
    return sorted({m for beats in CUT["narration"].values() for t in beats for m in PENDING.findall(t)})


def voice():
    import numpy as np
    import soundfile as sf
    from tts import SR, speak
    (OUT / "audio").mkdir(parents=True, exist_ok=True)
    durations, cues = {}, {}
    for scene, beats in CUT["narration"].items():
        print(f"[voice] {scene}")
        track, t, durs, sc = [], 0.0, [], []
        for text in beats:
            text = PENDING.sub("a number to be set at the freeze", text)  # placeholder audio, never final
            start = t
            track.append(np.zeros(int(LEAD * SR), np.float32)); t += LEAD
            for i, s in enumerate(sentences(text)):
                a = speak(s, say=CUT["say"], speed=CUT["speed"])
                sc.append([round(t, 3), round(t + len(a) / SR, 3), s])
                track.append(a); t += len(a) / SR
                track.append(np.zeros(int((GAP if i < len(sentences(text)) - 1 else TAIL) * SR), np.float32))
                t += GAP if i < len(sentences(text)) - 1 else TAIL
            durs.append(round(t - start, 3))
        audio = np.concatenate(track)
        sf.write(OUT / "audio" / f"{scene}.wav", audio, SR)
        durations[scene], cues[scene] = durs, sc
    (OUT / "durations.json").write_text(json.dumps(durations, indent=1))
    (OUT / "cues.json").write_text(json.dumps(cues, indent=1))
    total = sum(map(sum, durations.values())) - XFADE * (len(durations) - 1)
    if pending():
        print(f"[voice] PLACEHOLDER AUDIO: numbers still pending: {', '.join(pending())}")
    print(f"[voice] total {total:.1f} s")


# ---- 3. work-process cards from the real commands -----------------------------------------------------------
def registrations(picks=("00_", "05_", "11_", "14_")):
    """`date · protocol file · commit` for the first commit that added each picked docs/process/protocols file
    (the commit date, not the author date). By file, not by commit subject; the old path covers the history from before the move to the repository root."""
    out, found = [], set()
    for f in sorted((REPO / "docs/process/protocols").glob("*.md")):
        if not f.name.startswith(picks):
            continue
        rel = f.relative_to(REPO).as_posix()
        first = subprocess.run(["git", "log", "--reverse", "--diff-filter=A", "--format=%cs|%h", "--", rel,
                                "shahid-tsyp14-main/" + rel], cwd=REPO, capture_output=True, text=True,
                               check=True).stdout.splitlines()
        if first:
            d, h = first[0].split("|")
            out.append(f"{d} · {f.stem} · {h}")
            found.add(next(p for p in picks if f.name.startswith(p)))
    missing = [p for p in picks if p not in found]
    if missing:
        sys.exit(f"[cards] no protocol registration found in git for: {', '.join(missing)}")
    return out


def cards():
    def last(cmd, keep):
        print(f"[cards] {' '.join(cmd)}")
        p = subprocess.run([str(PROJECT_PY), "-m", *cmd], cwd=REPO, capture_output=True, text=True)
        lines = [l.strip() for l in (p.stdout + p.stderr).splitlines() if l.strip()]
        out = [l for l in lines if re.search(keep, l)]
        return {"ok": p.returncode == 0, "lines": out}
    checks = []
    for cmd, keep, show in [(["pytest", "-q", "-p", "no:warnings"], r"\d+ passed", "python -m pytest -q"),
                            (["shahid.check_numbers"], r"^LEVEL [1-3]", "python -m shahid.check_numbers"),
                            (["shahid.check_tables"], r"^TABLES", "python -m shahid.check_tables")]:
        r = last(cmd, keep)
        lines = [re.sub(r"\s*in [\d.]+s.*$", "", l) for l in r["lines"]]  # drop timings: no host detail
        lines = [re.sub(r"\s*\(documents -> ledger\)|\s*\(ledger -> cited result files\)|\s*\(rounding rule in generated documents\)", "", l) for l in lines]
        checks.append({"cmd": show, "ok": r["ok"], "lines": [[l, r["ok"]] for l in lines]})
    commits = registrations()
    (BUILD / "cards.json").write_text(json.dumps({"checks": checks, "commits": commits}, indent=1), encoding="utf8")
    if not all(c["ok"] for c in checks):
        sys.exit("[cards] a check failed: the narration says every check passes; fix that line first")


# ---- 4. Manim scenes, in chunks of at most CHUNK frames per process ---------------------------------------------
# A long scene cannot render in one Manim process: its native memory grows for as long as it draws (measured
# 2 Dec), and one process per beat is not enough either (a single beat of SIdeaShort reached the free-space
# floor at 240p: video/QUEUE.md, "Known risk"). Each process draws at most CHUNK frames of one
# beat (scenes/style.py Timed, scenes/beats.py): it replays what comes before without drawing, keeps the same
# frame clock as every other process, stops at a play boundary and writes where; the next process starts there.
# The chunk clips are joined end to end, with no crossfade inside a scene.
CHUNK = 60  # frames drawn per Manim process (--chunk-frames); beat_memory.json gives the memory per frame drawn


def scene_dir():
    """Chunk clips and joined scenes, one folder per quality, so a preview never stands in for a full render."""
    return OUT / "scenes" / QUALITY


def media_dir():
    return OUT / "media" / QUALITY


def clip_path(scene, k, j=0):
    """Clip of chunk j of beat k; its stop file (frames drawn, where it stopped) sits beside it as .json."""
    return scene_dir() / f"{scene}_b{k:02d}_c{j:02d}.mp4"


def beat_jobs():
    """(scene, module, beat) for every Manim beat of the cut in narration order; each beat renders in chunks."""
    return [(s, CUT["files"][s], k) for s in ORDER if s in CUT["files"] for k in range(len(CUT["narration"][s]))]


def beat_lengths(scene):
    """The beat lengths the scene renders with: the voice step's durations.json, else the scene's DEFAULT (as
    style.Timed reads them). SystemExit if their number differs from the narration's beats."""
    f = OUT / "durations.json"
    b = json.loads(f.read_text()).get(scene) if f.exists() else None
    if b is None:
        import ast
        src = (VIDEO / "scenes" / f"{CUT['files'][scene]}.py").read_text(encoding="utf8")
        cls = next(n for n in ast.parse(src).body if isinstance(n, ast.ClassDef) and n.name == scene)
        b = next(ast.literal_eval(a.value) for a in cls.body if isinstance(a, ast.Assign)
                 and any(getattr(t, "id", "") == "DEFAULT" for t in a.targets))
    if len(b) != len(CUT["narration"][scene]):
        sys.exit(f"[scenes] {scene}: {len(b)} beat lengths for {len(CUT['narration'][scene])} narration beats; rerun voice")
    return b


def manim_cmd(scene, mod, k, j=0):
    w, h, q = QUALITIES[QUALITY]
    return [VIDEO_PY, "-m", "manim", f"-q{q}", "-r", f"{w},{h}", "--fps", FPS, "--media_dir", media_dir(),
            "--disable_caching", "--progress_bar", "none", "-v", "WARNING", "-o", clip_path(scene, k, j).stem,
            f"{mod}.py", scene]


def beat_env(k, start=0, chunk=None, stop_file=None):
    """Environment of one chunk process: the beat, the first frame to draw, the frame budget, the stop file."""
    env = {**os.environ, "SHAHID_DURATIONS": str(OUT / "durations.json"), bt.ENV: str(k), bt.ENV_FROM: str(start),
           bt.ENV_BUDGET: str(chunk or CHUNK)}
    if stop_file:
        env[bt.ENV_STOP] = str(stop_file)
    return env


def check_beat(scene, k, out):
    """The guard, per beat: a line OVERRUN in a chunk's output stops the build (the voice would drift)."""
    bad = [l for l in out.splitlines() if l.startswith("OVERRUN")]
    if bad:
        sys.exit(f"[scenes] {scene} beat {k} overran its narration: {bad[0]}")


def drawn_frames(out):
    """Frames a chunk process had drawn, from its last DRAWN line (also when it was stopped)."""
    n = [int(l.split()[1]) for l in out.splitlines() if l.startswith("DRAWN ")]
    return n[-1] if n else 0


def clean_texts():
    """Delete empty cached SVGs left by an interrupted render: the next run fails on them with ParseError."""
    for d in (OUT / "media").rglob("texts"):
        for f in d.glob("*.svg"):
            if f.stat().st_size == 0:
                f.unlink()


TEXT_CACHES = ("media/texts", "media/*/texts", "*/media/texts", "*/media/*/texts")  # under BUILD: every cut, quality


def share_texts():
    """Copy into this quality's text cache every non-empty SVG that another cut or quality already cached, without
    overwriting one it has. Manim names a cached text by a hash of the string and its settings (font, size,
    weight, colour; not the render size), so the same name is the same text; a text found in the cache is not
    laid out by Pango again. With an empty cache a chunk's process grew until the free-space floor stopped it
    before it drew a frame (the VIDEOFIX probe and the first full-HD run, 4 Dec). Returns the number copied."""
    dst = media_dir() / "texts"
    dst.mkdir(parents=True, exist_ok=True)
    have = {f.name for f in dst.glob("*.svg") if f.stat().st_size}
    n = 0
    for pattern in TEXT_CACHES:
        for d in sorted(BUILD.glob(pattern)):
            if d.resolve() == dst.resolve():
                continue
            for f in sorted(d.glob("*.svg")):
                if f.name not in have and f.stat().st_size:
                    shutil.copyfile(f, dst / f.name)
                    have.add(f.name)
                    n += 1
    return n


def chunk_loop(run_chunk, max_chunks=None):
    """Run chunk 0, 1, ... of one beat: run_chunk(j, start) renders chunk j from frame `start` and returns its stop
    record {start, stop, done}. Chunk 0 starts at frame 0 (it replays every earlier beat); each next chunk starts
    where the last one stopped; max_chunks stops early (probes). SystemExit when a chunk makes no progress."""
    stops, j, start = [], 0, 0
    while True:
        st = run_chunk(j, start)
        if st["stop"] <= st["start"] or st["start"] < start:
            sys.exit(f"[scenes] chunk {j}: no progress (frames {st['start']} to {st['stop']})")
        stops.append(st)
        if st["done"] or (max_chunks and len(stops) >= max_chunks):
            return stops
        j, start = j + 1, st["stop"]


def render_beat(scene, mod, k, record, floor_gb=None, max_wall_s=None, chunk=None, max_chunks=None):
    """Render one beat in chunks, each in its own Manim process under the watcher (measure_beats.py); every
    chunk's record goes to `record` at once, an aborted one included."""
    import measure_beats
    scene_dir().mkdir(parents=True, exist_ok=True)
    for old in scene_dir().glob(f"{scene}_b{k:02d}_c*"):
        old.unlink()  # chunk clips of an earlier run, perhaps with another chunk size

    def run_chunk(j, start):
        clean_texts()
        shared = share_texts()
        if shared:
            print(f"[scenes] text cache: {shared} SVGs taken from other cuts or qualities", flush=True)
        clip = clip_path(scene, k, j)
        side = clip.with_suffix(".json")
        print(f"[scenes] {scene} beat {k} chunk {j} from frame {start} ({QUALITY})", flush=True)
        r = measure_beats.run_watched(manim_cmd(scene, mod, k, j), env=beat_env(k, start, chunk, side),
                                      cwd=VIDEO / "scenes", floor_gb=floor_gb, max_wall_s=max_wall_s)
        out = r.pop("output")
        rec = {"cut": CUT_NAME, "scene": scene, "beat": k, "chunk": j, "from_frame": start, "quality": QUALITY,
               "chunk_frames": chunk or CHUNK, **r, "drawn_frames": drawn_frames(out)}
        if r["aborted"] or r["returncode"] or not side.exists():
            clean_texts()
            record(rec)
            print(out[-2000:])
            why = r["aborted"] or (f"Manim failed, exit {r['returncode']}" if r["returncode"] else "no stop file written")
            sys.exit(f"[scenes] {scene} beat {k} chunk {j}: {why}")
        st = json.loads(side.read_text(encoding="utf8"))
        made = sorted((media_dir() / "videos" / mod).rglob(clip.name))
        if not made:
            record(rec)
            sys.exit(f"[scenes] {scene} beat {k} chunk {j}: Manim wrote no {clip.name}")
        shutil.move(str(made[0]), clip)
        for part in (media_dir() / "videos" / mod).rglob(f"partial_movie_files/{scene}"):
            shutil.rmtree(part, ignore_errors=True)  # the clip is written; the pieces only fill C:
        n, _ = probe(clip)
        rate = round(n / max(r["wall_s"], 1e-9), 2)
        rec.update(start=st["start"], stop=st["stop"], done=st["done"], frames=n, render_fps=rate,
                   mb_per_frame_approx=round(r["growth_mb_s"] / rate, 2) if r["growth_mb_s"] and rate else None,
                   notes=[l for l in out.splitlines() if l.startswith(("OVERRUN", "FRAMES"))])
        record(rec)
        check_beat(scene, k, out)
        if n != st["stop"] - st["start"]:
            sys.exit(f"[scenes] {scene} beat {k} chunk {j}: clip has {n} frames, the scene drew {st['stop'] - st['start']}")
        return st

    return chunk_loop(run_chunk, max_chunks)


def render_beats(jobs, floor_gb=None, max_wall_s=None, chunk=None, max_chunks=None):
    """Render each (scene, module, beat) job in turn, in chunks; records go to beat_memory.json as they finish."""
    import measure_beats
    log = OUT / "beat_memory.json"
    for scene, mod, k in jobs:
        render_beat(scene, mod, k, lambda rec: measure_beats.append_record(log, rec), floor_gb, max_wall_s, chunk,
                    max_chunks)


def concat_list(clips):
    """ffmpeg concat-demuxer list, one clip per line, in order."""
    return "".join(f"file '{Path(c).as_posix()}'\n" for c in clips)


def join_plan(stops, marks, params):
    """Check a scene's chunks and say how to join them. `stops`: per beat, the stop records of its chunks in order;
    `marks`: the scene's frame marks (beats.marks). The chunks must follow each other with no gap and no overlap
    from frame 0, and every beat must end on its mark within the guard (a beat a frame or so late is caught up by
    the next one). Returns 'copy' (concat demuxer, stream copy) when every clip shares its stream parameters, else
    'reencode'; SystemExit on any gap, overlap or beat off its mark."""
    slack = int(bt.LATE * FPS) + 1
    at = 0
    if len(stops) != len(marks) - 1:
        sys.exit(f"[join] {len(stops)} beats of chunks for {len(marks) - 1} beats")
    for k, beat in enumerate(stops):
        if not beat or not beat[-1]["done"]:
            sys.exit(f"[join] beat {k}: its last chunk is missing")
        for j, st in enumerate(beat):
            if st["start"] != at:
                sys.exit(f"[join] beat {k} chunk {j} starts at frame {st['start']}, the previous chunk stopped at {at}")
            at = st["stop"]
        if abs(at - marks[k + 1]) > slack:
            sys.exit(f"[join] beat {k} ends at frame {at}, planned {marks[k + 1]}")
    return "copy" if all(p == params[0] for p in params) else "reencode"


def join(scene=None):
    """Join every scene's chunk clips (or one scene's) into scene_dir()/<scene>.mp4, end to end, no crossfade."""
    for s in [scene] if scene else [s for s in ORDER if s in CUT["files"]]:
        marks = bt.marks(beat_lengths(s), FPS)
        stops, clips = [], []
        for k in range(len(marks) - 1):
            cs = sorted(scene_dir().glob(f"{s}_b{k:02d}_c*.mp4"))
            stops.append([json.loads(c.with_suffix(".json").read_text(encoding="utf8")) for c in cs
                          if c.with_suffix(".json").exists()])
            clips += cs
        info = [probe(c) for c in clips]
        how = join_plan(stops, marks, [p for _, p in info])
        total = stops[-1][-1]["stop"]
        if sum(n for n, _ in info) != total:
            sys.exit(f"[join] {s}: the clips hold {sum(n for n, _ in info)} frames, the chunks drew {total}")
        dst = scene_dir() / f"{s}.mp4"
        if how == "copy":
            lst = scene_dir() / f"{s}_concat.txt"
            lst.write_text(concat_list(clips), encoding="utf8")
            run([ffmpeg(), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", dst])
        else:
            inputs = [x for c in clips for x in ("-i", c)]
            fc = "".join(f"[{i}:v]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[v]"
            run([ffmpeg(), "-y", "-v", "error", *inputs, "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264",
                 "-crf", "16", "-pix_fmt", "yuv420p", "-r", FPS, dst])
        n, _ = probe(dst)
        if n != total:
            sys.exit(f"[join] {s}: {n} frames after the join, the chunks drew {total}")
        print(f"[join] {s}: {len(clips)} chunks, {n} frames (planned {marks[-1]}), {probe_seconds(dst):.3f} s ({how})")


def gray_frames(clip, first, count):
    """`count` frames of a clip from frame `first`, as grey-level arrays (the clip's own size)."""
    import numpy as np
    _, st = probe(clip)
    w, h = int(st["width"]), int(st["height"])
    raw = subprocess.run([ffmpeg(), "-v", "error", "-i", str(clip), "-vf", f"select=gte(n\\,{first})", "-fps_mode", "passthrough",
                          "-frames:v", str(count), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(float)


def seam_check(before, last, first, floor=0.5, strong=64, share=0.001):
    """A cut between chunks is seamless when the change across it (last frame of one chunk to the first of the
    next, mean absolute grey level) is no larger than twice the change between the two frames before it, or
    under `floor` grey levels (a still picture), or when fewer than `share` of the pixels change by more than
    `strong` grey levels: every chunk opens on a fresh keyframe, and at 240p that alone moves text edges by up
    to about 50 grey levels with almost no pixel past 64, while stray glyphs left on screen moved about half a
    percent of the pixels past 64 (the 240p render of 4 Dec). Returns (across, before, ok)."""
    import numpy as np
    d = abs(first - last)
    across, inner = float(d.mean()), float(abs(last - before).mean())
    weak = float(np.mean(d > strong)) < share
    return round(across, 3), round(inner, 3), across <= max(2 * inner, floor) or weak


def seams():
    """Check every cut between consecutive chunk clips already rendered for this cut and quality. Exit 1 if any
    cut jumps (seam_check)."""
    bad, n = [], 0
    for s in [s for s in ORDER if s in CUT["files"]]:
        clips = sorted(scene_dir().glob(f"{s}_b*_c*.mp4"))
        for a, b in zip(clips, clips[1:]):
            na, _ = probe(a)
            fa = gray_frames(a, max(na - 2, 0), 2)
            fb = gray_frames(b, 0, 1)
            across, inner, ok = seam_check(fa[0], fa[-1], fb[0])
            n += 1
            print(f"[seams] {a.stem} | {b.stem}: change across the cut {across}, just before it {inner} "
                  f"{'ok' if ok else 'JUMP'}")
            if not ok:
                bad.append(f"{a.stem}|{b.stem}")
    print(f"[seams] {n} cuts checked, {len(bad)} jumps")
    if bad:
        sys.exit(f"[seams] jumps at: {', '.join(bad)}")


def scenes(chunk=None):
    """Every beat of every Manim scene of the cut, in chunks of at most CHUNK frames per process, then the join."""
    render_beats(beat_jobs(), chunk=chunk)
    join()


def scene_video(scene):
    v = OUT / "console.mp4" if scene == "S04Console" else scene_dir() / f"{scene}.mp4"
    if not v.exists():
        sys.exit(f"[assemble] {v} is missing: run the {'console' if scene == 'S04Console' else 'scenes'} step")
    return v


# ---- 5. console capture ----------------------------------------------------------------------------------------
CURSOR_JS = """
addEventListener('DOMContentLoaded', () => {
  const c = document.createElement('div');
  c.style.cssText = 'position:fixed;left:0;top:0;width:30px;height:30px;margin:-15px 0 0 -15px;border-radius:50%;' +
    'border:2px solid rgba(226,232,240,.9);background:rgba(59,130,246,.25);pointer-events:none;z-index:2147483647;' +
    'transition:transform .12s ease-out';
  document.body.appendChild(c);
  addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  addEventListener('mousedown', () => c.style.transform = 'scale(.7)', true);
  addEventListener('mouseup', () => c.style.transform = 'scale(1)', true);
});
"""


def uncertain_row(now, onset):
    """Row of the group with this onset in the Uncertain tab at replay time `now`: uncertain groups already
    decided, sorted by onset (results/demo/showcase.json, the file the console replays)."""
    groups = json.loads((REPO / "results/demo/showcase.json").read_text(encoding="utf8"))["groups"]
    rows = sorted(g["onset"][11:16] for g in groups
                  if g["verdict"] == "UNCERTAIN" and g["record"]["decided_at"][11:16] <= now)
    return rows.index(onset)


def console_beats():
    """S04Console beat lengths: from the voice step when it ran, else paced from the narration's words."""
    f = OUT / "durations.json"
    d = json.loads(f.read_text()) if f.exists() else {}
    if "S04Console" in d:
        return d["S04Console"]
    return [round(LEAD + len(t.split()) / CONSOLE_WPS + TAIL, 3) for t in CUT["narration"]["S04Console"]]


def fallback():
    """Silent console capture on its own (no voice, no Manim scenes): the console step's walk, chips and captions,
    paced by console_beats(), in build/fallback/ (summary) or build/<cut>/fallback/, copied to
    build/shahid_console_fallback.mp4 (short cut; other cuts _<cut>). Needs the fonts, the project environment (Streamlit) and Playwright."""
    if "S04Console" not in CUT["narration"]:
        sys.exit("[fallback] this cut has no console part: use --cut short or the summary cut")
    fonts()
    work = OUT / "fallback"
    work.mkdir(parents=True, exist_ok=True)
    console(console_beats(), work)
    dst = fallback_file()
    shutil.copyfile(work / "console.mp4", dst)
    print(f"[fallback] {dst} {probe_seconds(dst):.1f} s, no sound")


def fallback_file():
    return BUILD / ("shahid_console_fallback.mp4" if CUT_NAME == "short" else f"shahid_console_fallback_{CUT_NAME}.mp4")


def console(beats=None, work=None):
    from playwright.sync_api import TimeoutError as PlaywrightTimeout, expect, sync_playwright
    beats = beats or json.loads((OUT / "durations.json").read_text())["S04Console"]
    work = work or OUT
    srv = subprocess.Popen([PROJECT_PY, "-m", "streamlit", "run", "ui/app.py", "--server.headless", "true",
                            "--server.port", str(PORT), "--browser.gatherUsageStats", "false"], cwd=REPO,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw = work / "console_raw"
    shutil.rmtree(raw, ignore_errors=True)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://localhost:{PORT}", timeout=1)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as p:
            b = p.chromium.launch()
            # warm-up page: reset the operator log so the chain starts at genesis
            w = b.new_page(viewport={"width": 1920, "height": 1080})
            w.goto(f"http://localhost:{PORT}/?scenario=showcase")
            w.get_by_role("button", name="Reset session").click()
            w.wait_for_timeout(2500)
            for _ in range(40):  # the reset moves the log to an archive: wait until it is gone or empty
                if not OPLOG.exists() or not OPLOG.read_text(encoding="utf8").strip():
                    break
                w.wait_for_timeout(500)
            else:
                sys.exit("[console] Reset session did not clear ui/operator_log.jsonl")
            # warm the second scenario's cache (load_scenario takes seconds on a first load), so the guard step's
            # reopen is quick
            w.goto(f"http://localhost:{PORT}/?scenario=feeder_outage")
            w.get_by_text("Present", exact=True).wait_for(timeout=60000)
            w.wait_for_function(LOADED_JS, timeout=120000)
            w.close()
            ctx = b.new_context(viewport={"width": 1920, "height": 1080}, record_video_dir=str(raw),
                                record_video_size={"width": 1920, "height": 1080})
            ctx.add_init_script(CURSOR_JS)
            pg = ctx.new_page()

            def open_scenario(name, settle=2500, view=None):
                """Open the console on a scenario (and a view: ui/app.py reads ?view= when a session starts), let its
                first run settle, then switch Present on and check that the toggle took: a click during the first run
                can be lost, and the larger type moves the grids."""
                pg.goto(f"http://localhost:{PORT}/?scenario={name}" + (f"&view={view}" if view else ""))
                pg.get_by_text("Present", exact=True).wait_for(timeout=60000)
                pg.wait_for_function(LOADED_JS, timeout=120000)
                pg.wait_for_timeout(settle)
                # st.toggle in Streamlit 1.65: a react-aria switch, its hidden input has role "switch" and the label
                sw = pg.get_by_role("switch", name="Present", exact=True)
                try:
                    sw.wait_for(state="attached", timeout=10000)
                except PlaywrightTimeout:
                    sys.exit(f"[console] no Present switch found ({name})")
                for _ in range(2):
                    if sw.is_checked(timeout=5000):
                        break
                    pg.get_by_text("Present", exact=True).click()
                    try:
                        expect(sw).to_be_checked(timeout=10000)
                    except AssertionError:
                        pass
                if not sw.is_checked(timeout=5000):
                    sys.exit(f"[console] the Present toggle did not switch on ({name})")
                pg.wait_for_function(LOADED_JS, timeout=120000)

            t_open = time.monotonic()
            open_scenario("showcase")
            pg.mouse.move(960, 600)
            pg.wait_for_timeout(2500)
            t0 = time.monotonic()
            marks = [t0]

            def glide(x, y, steps=18):
                pg.mouse.move(x, y, steps=steps)

            def trace(what):  # SHAHID_WALK_TRACE=1: time of each action from the walk's start, to fit the beats
                if os.environ.get("SHAHID_WALK_TRACE"):
                    print(f"[trace] {time.monotonic() - t0:6.1f} s  {what}", flush=True)

            def click(loc, settle=1100):
                loc.scroll_into_view_if_needed()
                bb = loc.bounding_box()
                glide(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2)
                pg.wait_for_timeout(200)
                loc.click()
                pg.wait_for_timeout(settle)
                trace("click")

            def until(k):
                left = sum(beats[:k + 1]) - (time.monotonic() - t0)
                if left < -0.3:
                    print(f"[console] beat {k} overran by {-left:.1f} s")
                pg.wait_for_timeout(max(0, left) * 1000)
                marks.append(time.monotonic())

            def hover(loc, wait):
                bb = loc.filter(visible=True).first.bounding_box()
                glide(bb["x"] + min(bb["width"] / 2, 160), bb["y"] + bb["height"] / 2, 22)
                pg.wait_for_timeout(wait)
                trace("hover")

            def row(queue, k, onset, settle=700):
                """Select row k of the grid of `queue` (the tab label, ui/theme.py TABS; the grid's alt text is
                '<label> queue') and wait for the card of the item that went silent at `onset` (hh:mm, as the card
                header shows it). Row k is found from the grid's box, so a caption above the grid moves nothing."""
                # the region that holds the grid canvas (its top is the header's top); the glide editor's own testid
                # is not in the DOM of Streamlit 1.65
                grid = pg.locator(f'[data-testid="stDataFrameResizable"][aria-label="{queue} queue"]').filter(visible=True).first
                try:
                    grid.wait_for(timeout=15000)
                except PlaywrightTimeout:
                    sys.exit(f"[console] no visible grid for the {queue} queue")
                grid.scroll_into_view_if_needed()  # the mouse clicks viewport points: an earlier click may have scrolled
                y = grid.bounding_box()["y"] + GRID_ROW_PX * (k + 1.5)
                glide(GRID_X, y); pg.wait_for_timeout(200); pg.mouse.click(GRID_X, y)
                card = pg.locator('[class*="st-key-card_hero_"]').filter(has_text=f"· {onset}").filter(visible=True)
                try:
                    card.first.wait_for(timeout=15000)
                except PlaywrightTimeout:
                    sys.exit(f"[console] clicked row {k} of the {queue} queue (x {GRID_X}, y {y:.0f}): the card of the "
                             f"{onset} item did not open")
                trace(f"card {onset} open")
                pg.wait_for_timeout(settle)

            flag = {}

            def ahead(k, s):
                """Wait until s seconds before beat k ends."""
                pg.wait_for_timeout(max(0, sum(beats[:k + 1]) - s - (time.monotonic() - t0)) * 1000)

            def replay():
                """The replay opens at 10:30, where two items wait in the Provisional lane (the 09:45 concentrator
                failure and a watched single meter); the later events are stepped to in outage(). The Situation view
                holds the beat; its last seconds open the Queues view on the Provisional tab, for comms()."""
                pg.evaluate("document.activeElement && document.activeElement.blur()")
                glide(960, 560)
                ahead(CUT["console"].index("replay"), 4.0)
                click(pg.get_by_role("button", name="inbox"))
                click(pg.get_by_role("tab", name=re.compile("Provisional")))

            def comms():
                """The concentrator failure in the Provisional lane (not human work), its evidence card and re-check
                due time. At 10:30 the lane holds two rows by onset: 08:30 (one meter, watch) and 09:45 (20 meters).
                replay() has opened the Provisional tab."""
                row("Provisional (re-check pending)", 1, "09:45")
                hover(pg.get_by_text(re.compile("Expected if only data lost", re.I)), 1800)
                hover(pg.get_by_text(re.compile("Evidence strength for a communication failure", re.I)), 1700)
                hover(pg.get_by_text(re.compile("stopped reporting at")), 2400)
                hover(pg.get_by_text(re.compile("Re-check due at")), 1700)

            def outage():
                """The replay runs on to 14:15 (13:00, 13:30, 14:15): every queue holds an item and the midday group
                is decided at 14:00. The outage waits for a person, who approves it."""
                for _ in range(3):
                    click(pg.get_by_role("button", name="Next event"), 400)
                pg.evaluate("document.activeElement && document.activeElement.blur()")
                glide(960, 560)
                click(pg.get_by_role("tab", name=re.compile("Outages awaiting approval")))
                row("Outages awaiting approval", 0, "06:15")
                hover(pg.get_by_role("button", name="Approve"), 300)
                click(pg.get_by_role("button", name="Approve"))
                # back to the top: the overlay chips sit at fixed points of the top bar
                pg.evaluate("document.querySelectorAll('[data-testid=\"stMain\"], [data-testid=\"stAppViewContainer\"]')"
                            ".forEach(e => e.scrollTo({top: 0, behavior: 'smooth'})); window.scrollTo({top: 0, behavior: 'smooth'})")

            def uncertain():
                """Too close to call: the midday group goes to a supervisor with its evidence. The console records an
                escalation only with a reason (ui/oplog.py), typed into the item's Reason field before the click."""
                tab = pg.get_by_role("tab", name=re.compile("Uncertain"))
                click(tab)
                # the 12:30 group has the latest onset: the last row, whatever the earlier rows are (tab "... · n")
                n = int(re.search(r"(\d+)\s*$", tab.inner_text()).group(1))
                row("Uncertain", n - 1, "12:30")
                hover(pg.get_by_text(re.compile("Evidence strength for a communication failure", re.I)), 1200)
                box = pg.get_by_role("textbox", name="Reason", exact=True)
                click(box, 300)
                pg.keyboard.type(ESCALATE_REASON, delay=25)
                box.press("Enter")
                pg.wait_for_timeout(600)
                click(pg.get_by_role("button", name="Escalate to supervisor"))
                if pg.get_by_text("needs a reason").count():
                    sys.exit("[console] the console refused the escalation: it needs a reason")

            def audit():
                """The hash-chained log; the approval carries the fast-approval flag from here on."""
                click(pg.get_by_role("button", name="receipt_long"), 0)
                flag["at"] = time.monotonic()
                pg.wait_for_timeout(1100)
                click(pg.get_by_role("button", name="Verify chain"), 900)

            def tamper():
                """Change one digit of a logged value in the copy, then verify it. The fast-approval caption ends
                here: the opened copy of the log fills the part of the Audit view the caption covers."""
                flag["end"] = time.monotonic()
                click(pg.get_by_text("Tamper test"), 900)
                ta = pg.locator("textarea").first
                bb = ta.bounding_box(); glide(bb["x"] + 300, bb["y"] + 30)
                new = ta.evaluate("""t => { const i = t.value.indexOf('"seconds": ') + 11; t.focus();
                                             t.setSelectionRange(i, i + 1); return t.value[i] === '7' ? '8' : '7'; }""")
                pg.keyboard.type(new, delay=120)
                pg.wait_for_timeout(300)
                click(pg.get_by_role("button", name="Verify edited copy"), 1200)

            def guard():
                """A feeder outage the frozen detector calls COMMS at 0.999: the guard (rule G1) sends it to a person.
                The page is reopened on the feeder_outage scenario; at its opening cursor (10:30) the group sits in the
                Outages queue (the first tab of the Queues view, opened by the URL), and its detail shows the guard's
                sentence."""
                open_scenario("feeder_outage", settle=800, view="Queues")  # cache warmed on the warm-up page
                row("Outages awaiting approval", 0, "10:00")
                hover(pg.get_by_text(re.compile("fits neither cause", re.I)), 3000)

            steps = {"guard": guard, "replay": replay, "comms": comms, "outage": outage, "uncertain": uncertain, "audit": audit,
                     "tamper": tamper, "audit_and_tamper": lambda: (audit(), tamper())}
            starts = {}
            for k, name in enumerate(CUT["console"]):  # one step per console beat
                t_step = starts[name] = time.monotonic()
                steps[name]()
                print(f"[console] step {name}: {time.monotonic() - t_step:.1f} s of action", flush=True)  # the beat must be at least this long
                until(k)
            video = pg.video.path()
            ctx.close()
            b.close()
    finally:
        srv.terminate()
    log = [json.loads(l) for l in OPLOG.read_text(encoding="utf8").splitlines() if l.strip()]
    if not any(e["action"] == "APPROVED" and e["fast"] for e in log):
        sys.exit("[console] the approval was not flagged as fast: the narration and the caption say it is; retake")
    if "uncertain" in CUT["console"] and not any(e["action"] == "ESCALATED" for e in log):
        sys.exit("[console] the escalation is not in the operator log: the narration says the case goes to a supervisor")
    start = marks[0] - t_open
    length = max(sum(beats), marks[-1] - marks[0])  # a step that outran its beat is kept whole (assemble trims)
    run([ffmpeg(), "-y", "-ss", f"{start:.3f}", "-i", video, "-t", f"{length:.3f}", "-vf",
         f"fps={FPS},scale=1920:1080,format=yuv420p", "-an", "-c:v", "libx264", "-crf", "16", work / "console_body.mp4"])
    om = {"duration": length, "flag_at": flag["at"] - marks[0],
          "flag_end": flag["end"] - marks[0] if "end" in flag else None,
          "other_at": starts["guard"] - marks[0] if "guard" in starts else None}
    (work / CONSOLE_MARKS).write_text(json.dumps({k: v if v is None else round(v, 3) for k, v in om.items()}, indent=1),
                                      encoding="utf8")
    overlay_console(work=work, **om)


CONSOLE_MARKS = "console_marks.json"  # beside console_body.mp4: the overlay times of the take (s from its start)


def overlays(work=None):
    """Draw the chips and captions over a kept console take again (console_body.mp4 and console_marks.json),
    without a new take: a fix to the overlays needs no new walk through the console. With no `work`, every kept
    take of the cut that has its marks: the cut's own (build/<cut>/) and its silent fallback (build/<cut>/fallback/,
    then copied to the fallback file, as the fallback step does)."""
    if work is not None:
        p = work / CONSOLE_MARKS
        if not p.exists():
            sys.exit(f"[overlays] no {p}: the take predates it; run the console step, or write the marks (video/QUEUE.md)")
        m = json.loads(p.read_text(encoding="utf8"))
        overlay_console(work=work, **{k: m.get(k) for k in ("duration", "flag_at", "flag_end", "other_at")})
        return
    takes = [w for w in (OUT, OUT / "fallback") if (w / CONSOLE_MARKS).exists()]
    if not takes:
        sys.exit(f"[overlays] no {CONSOLE_MARKS} in {OUT} or {OUT / 'fallback'}: run the console or fallback step, "
                 "or write the marks (video/QUEUE.md)")
    for w in takes:
        overlays(w)
        if w == OUT / "fallback":
            shutil.copyfile(w / "console.mp4", fallback_file())
            print(f"[overlays] {fallback_file()}: the fallback with its overlays drawn again")


def fast_seconds():
    """The console's fast-approval threshold (ui/oplog.py FAST_SECONDS), read from its source."""
    v = float(re.search(r"^FAST_SECONDS = ([\d.]+)", (REPO / "ui/oplog.py").read_text(encoding="utf8"), re.M).group(1))
    return f"{v:g}"


def overlay_console(duration, flag_at, work=None, other_at=None, flag_end=None):
    """SIMULATED and CONSTRUCTED DEMONSTRATION DAY chips on the empty part of the top bar, the section
    lower-third for its first 2.8 s, and the fast-approval caption from `flag_at` (s), drawn with Pillow in the
    scene palette. From `other_at` (s; the guard step, which reopens the console on feeder_outage, not the
    constructed showcase day) only the SIMULATED chip is shown. The caption fades out by `flag_end` (s; the tamper
    test opens the copy of the log where the caption sits: in the take of 4 Dec it covered that copy), else by
    `other_at`."""
    from PIL import Image, ImageDraw, ImageFont
    semi = ImageFont.truetype(str(FONTS / "Inter-SemiBold.ttf"), 14)
    reg = ImageFont.truetype(str(FONTS / "Inter-Regular.ttf"), 26)
    work = work or OUT

    def chips(labels=("SIMULATED", "CONSTRUCTED DEMONSTRATION DAY")):
        im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x = 800
        for s in labels:
            w = d.textlength(s, font=semi)
            d.rounded_rectangle([x, 95, x + w + 22, 119], 12, fill=(11, 18, 32, 255), outline=(245, 158, 11, 255), width=2)
            d.text((x + 11, 99), s, font=semi, fill=(245, 158, 11, 255))
            x += w + 34
        return im

    def lower():
        im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([24, 990, 360, 1050], 10, fill=(17, 26, 46, 240))
        d.rectangle([40, 1004, 46, 1036], fill=(59, 130, 246, 255))
        d.text((62, 1004), "Working console", font=reg, fill=(148, 163, 184, 255))
        return im
    def caption():
        """Over the empty lower part of the Audit view, above where the subtitles sit."""
        im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        s = f"Approvals under {fast_seconds()} s are flagged (over-trust check)"
        w = d.textlength(s, font=reg)
        x, y = 1145 - w / 2, 860
        d.rounded_rectangle([x - 24, y - 14, x + w + 24, y + 46], 12, fill=(17, 26, 46, 245), outline=(245, 158, 11, 255), width=2)
        d.text((x, y), s, font=reg, fill=(226, 232, 240, 255))
        return im
    chips().save(work / "ov_chips.png")
    chips(("SIMULATED",)).save(work / "ov_chips_sim.png")
    lower().save(work / "ov_lower.png")
    caption().save(work / "ov_fast.png")
    a = f"{flag_at:.2f}"
    g = f"{duration if other_at is None else other_at:.2f}"
    e_ = min(x for x in (flag_end, other_at, duration) if x is not None)
    e, fo = f"{e_:.2f}", f"{max(flag_at, e_ - 0.3):.2f}"
    run([ffmpeg(), "-y", "-i", work / "console_body.mp4", "-i", work / "ov_chips.png", "-loop", "1", "-t", "3.2",
         "-i", work / "ov_lower.png", "-loop", "1", "-t", f"{duration:.3f}", "-i", work / "ov_fast.png",
         "-i", work / "ov_chips_sim.png", "-filter_complex",
         "[2:v]format=rgba,fade=t=in:st=0:d=0.4:alpha=1,fade=t=out:st=2.4:d=0.4:alpha=1[lt];"
         f"[3:v]format=rgba,fade=t=in:st={a}:d=0.3:alpha=1,fade=t=out:st={fo}:d=0.3:alpha=1[fc];"
         f"[0:v][1:v]overlay=0:0:enable='lt(t,{g})'[a0];[a0][4:v]overlay=0:0:enable='gte(t,{g})'[a];"
         "[a][lt]overlay=0:0:eof_action=pass[b];"
         f"[b][fc]overlay=0:0:enable='between(t,{a},{e})',format=yuv420p[v]",
         "-map", "[v]", "-t", f"{duration:.3f}", "-c:v", "libx264", "-crf", "16", work / "console.mp4"])


# ---- 6. assembly, loudness, subtitles ---------------------------------------------------------------------------
def segment_filter(D):
    """Video and audio of one scene segment, D s long, at the chosen quality's size."""
    w, h = size()
    return (f"[0:v]fps={FPS},scale={w}:{h},tpad=stop_mode=clone:stop_duration=3,trim=duration={D:.3f},setpts=PTS-STARTPTS,format=yuv420p[v];"
            f"[1:a]aresample=48000,apad,atrim=duration={D:.3f},asetpts=PTS-STARTPTS[a]")


def assemble():
    if pending():
        sys.exit(f"[assemble] numbers still pending (set them in narration.py after the freeze): {', '.join(pending())}")
    durs = json.loads((OUT / "durations.json").read_text())
    cues = json.loads((OUT / "cues.json").read_text())
    seg = OUT / "segments"
    seg.mkdir(exist_ok=True)
    lens = []
    for s in ORDER:
        D = sum(durs[s])
        lens.append(D)
        run([ffmpeg(), "-y", "-i", scene_video(s), "-i", OUT / "audio" / f"{s}.wav", "-filter_complex", segment_filter(D),
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "16", "-c:a", "pcm_s16le", seg / f"{s}.mkv"])
    # crossfade chain
    inputs, fv, fa, off = [], [], [], 0.0
    for i, s in enumerate(ORDER):
        inputs += ["-i", seg / f"{s}.mkv"]
    v, a = "[0:v]", "[0:a]"
    for i in range(1, len(ORDER)):
        off += lens[i - 1] - XFADE
        fv.append(f"{v}[{i}:v]xfade=transition=fade:duration={XFADE}:offset={off:.3f}[v{i}]")
        fa.append(f"{a}[{i}:a]acrossfade=d={XFADE}[a{i}]")
        v, a = f"[v{i}]", f"[a{i}]"
    total = sum(lens) - XFADE * (len(ORDER) - 1)
    mix = OUT / "mix.mkv"
    run([ffmpeg(), "-y", *inputs, "-filter_complex", ";".join(fv + fa), "-map", v, "-map", a,
         "-c:v", "libx264", "-crf", "16", "-c:a", "pcm_s16le", mix])
    # two-pass loudness normalisation to -16 LUFS
    m = subprocess.run([ffmpeg(), "-i", str(mix), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    ln = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    out = BUILD / f"{out_name()}.mp4"
    run([ffmpeg(), "-y", "-i", mix, "-af", f"{ln},aresample=48000", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", FPS, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])
    srt(cues, lens)
    burn()
    print(f"[assemble] {out} {probe_seconds(out):.2f} s (expected {total:.2f} s)")


def burn():
    """Subtitles burned in: Inter on a translucent box at the bottom (ASS sizes are on a 288-line canvas)."""
    n = out_name()
    run([ffmpeg(), "-y", "-i", f"{n}.mp4", "-vf",
         f"subtitles={n}.srt:fontsdir=fonts:force_style='FontName=Inter,FontSize=11,PrimaryColour=&H00F0E8E2,"
         "BackColour=&H3820120B,OutlineColour=&H3820120B,BorderStyle=4,Outline=2,Shadow=0,MarginV=6'",
         "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-c:a", "copy", "-movflags", "+faststart",
         f"{n}_subtitled.mp4"], cwd=BUILD)


def wrap(s, n=56):
    """At most two lines: a text longer than n characters breaks at the space that makes the longer line
    shortest. Filling the first line to n instead left a word alone on the second line and a first line wide
    enough to run into the labels near the bottom of a scene (the M bar's label, in the short cut of 4 Dec)."""
    if len(s) <= n:
        return s
    words = s.split()
    if len(words) < 2:
        return s
    k = min(range(1, len(words)), key=lambda i: (max(len(" ".join(words[:i])), len(" ".join(words[i:]))), i))
    return " ".join(words[:k]) + "\n" + " ".join(words[k:])


def srt(cues, lens):
    def ts(t):
        ms = int(round(t * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    rows, start = [], 0.0
    for i, s in enumerate(ORDER):
        for a, b, text in cues[s]:
            # long sentences split at a comma or colon near the middle, timed by length
            parts = [text]
            if len(text) > 96:
                cut = min((m.end() for m in re.finditer(r"[,:;] ", text)), key=lambda k: abs(k - len(text) / 2), default=None)
                if cut:
                    parts = [text[:cut].strip(), text[cut:].strip()]
            t = a
            for p_ in parts:
                d = (b - a) * len(p_) / sum(map(len, parts))
                rows.append((start + t, start + t + d, wrap(p_)))
                t += d
        start += lens[i] - XFADE
    (BUILD / f"{out_name()}.srt").write_text(
        "\n".join(f"{k}\n{ts(a)} --> {ts(b)}\n{t}\n" for k, (a, b, t) in enumerate(rows, 1)), encoding="utf8")


def preview_window(durs, idea_beats):
    """(start, end) in seconds of the explainer's silent loop and poster: from the M and R bars (the idea scene's
    second beat) to the verdict, the end of the last beat before the guard beat ("Policy 1.2 adds a guard"),
    which the scene draws on an empty screen, without the SIMULATED tag. Without a guard beat: the scene's end."""
    idea = sum(durs["S01Hook"]) - XFADE                    # where the idea scene starts in the cut
    b = durs["S03Idea"]
    k = next((i for i, t in enumerate(idea_beats) if "adds a guard" in t), len(b))
    return idea + b[0], idea + sum(b[:k])


def media():
    """Repository copies of the explainer cut in docs/media/: the subtitled video (720p, at most 10 MB), a silent
    loop of the centrepiece (R against M, then the verdict; 960 px, at most 4 MB) and a poster frame."""
    dst = REPO / "docs" / "media"
    dst.mkdir(parents=True, exist_ok=True)
    n, src_n = CUT["name"], out_name()
    for crf in range(18, 40, 2):  # the lowest CRF (best quality) that fits
        out = dst / f"{n}.mp4"
        run([ffmpeg(), "-y", "-i", BUILD / f"{src_n}_subtitled.mp4", "-vf", "scale=1280:720:flags=lanczos", "-c:v", "libx264",
             "-preset", "slow", "-crf", crf, "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", out])
        if out.stat().st_size <= 10e6:
            break
    a0, a1 = preview_window(json.loads((OUT / "durations.json").read_text()), CUT["narration"]["S03Idea"])
    speed = (a1 - a0) / 10.0                                # about 10 s of loop
    src = BUILD / f"{src_n}.mp4"                            # without subtitles
    vf = f"setpts=PTS/{speed:.3f},fps=12,scale=960:-1:flags=lanczos"
    run([ffmpeg(), "-y", "-ss", f"{a0:.2f}", "-to", f"{a1:.2f}", "-i", src, "-filter_complex",
         f"[0:v]{vf},split[x][y];[x]palettegen=max_colors=96:stats_mode=diff[p];[y][p]paletteuse=dither=none", "-loop", "0",
         dst / f"{n}_preview.gif"])
    run([ffmpeg(), "-y", "-ss", f"{a0:.2f}", "-to", f"{a1:.2f}", "-i", src, "-vf", vf, "-c:v", "libwebp", "-lossless", "0",
         "-q:v", "70", "-loop", "0", "-an", dst / f"{n}_preview.webp"])
    gif, webp = dst / f"{n}_preview.gif", dst / f"{n}_preview.webp"
    (webp if webp.stat().st_size < gif.stat().st_size else gif).unlink()  # keep the smaller one
    run([ffmpeg(), "-y", "-ss", f"{a1 - 1.0:.2f}", "-i", src, "-frames:v", "1", dst / f"{n}_poster.png"])
    for f in sorted(dst.glob(f"{n}*")):
        print(f"[media] {f.name} {f.stat().st_size / 1e6:.2f} MB")


STEPS = {"fonts": fonts, "voice": voice, "cards": cards, "scenes": scenes, "console": console, "assemble": assemble,
         "preview": lambda: (set_quality("480p"), scenes()), "join": join, "seams": seams, "subtitles": burn,
         "media": media, "fallback": fallback, "overlays": overlays}  # not in the default run: preview (low-resolution
#   scenes), join (inside scenes), subtitles, media (explainer only), fallback (the silent console capture alone),
#   overlays (the console chips and captions again over the kept take)

if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    args = sys.argv[1:]
    if "--cut" in args:
        i = args.index("--cut")
        use_cut(args[i + 1])
        del args[i:i + 2]
    if "--quality" in args:
        i = args.index("--quality")
        set_quality(args[i + 1])
        del args[i:i + 2]
    if "--chunk-frames" in args:
        i = args.index("--chunk-frames")
        CHUNK = int(args[i + 1])
        del args[i:i + 2]
    default = [s for s in STEPS if s not in ("preview", "join", "seams", "subtitles", "media", "fallback", "overlays")]
    if CUT is not CUTS["summary"]:
        default.remove("cards")  # the work-process cards appear in the summary cut only
    if "S04Console" not in CUT["narration"]:
        default.remove("console")  # a cut without console footage
    if CUT.get("media"):
        default.append("media")  # repository copies in docs/media/
    for name in args or default:
        print(f"== {name}")
        STEPS[name]()
