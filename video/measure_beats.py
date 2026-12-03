"""Render the beats of a cut in chunks, one Manim process at a time, under a memory and disk watcher (audit I-01).

A Manim render's native memory grows for as long as a long scene draws, and free space on C: falls with it
(SESSION_LOG, 2 Dec); a whole beat in one process is still too long for some beats. Every process therefore draws
at most a budget of frames of one beat (build.py CHUNK, --chunk-frames; scenes/style.py Timed). This script is
the evidence and the safety net: it samples each chunk process, with its children, every half second (private
bytes and resident set, psutil), watches the free space of the system drive, stops the chunk if that falls under
the floor, and appends one record per chunk (frames drawn, peak memory, growth rate, memory per frame drawn,
wall time, render speed) to beat_memory.json in the cut's build folder.

  <project python> video/measure_beats.py --cut short                       every beat of the cut, then the join
  <project python> video/measure_beats.py --cut short --quality 240p --scene SIdeaShort --beat 0 1   a probe

Run it with the project environment (it has psutil); Manim runs in the video environment, given by --video-py,
else SHAHID_VIDEO_PY, else video/.venv/Scripts/python.exe. build.py's scenes step uses run_watched() too: in an
environment without psutil the floor still holds and the memory fields are null.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

VIDEO = Path(__file__).resolve().parent
FLOOR_GB = 6.0          # stop a beat when the system drive has less free space than this
INTERVAL = 0.5          # s between samples
DRIVE = (os.environ.get("SystemDrive") or "C:") + os.sep if os.name == "nt" else "/"


def free_gb(drive=DRIVE):
    return shutil.disk_usage(drive).free / 1e9


def _kill_tree(pid, psutil):
    """Stop a process and its children (on Windows the venv's python.exe is a launcher with the real
    interpreter as its child)."""
    if psutil:
        try:
            p = psutil.Process(pid)
            for c in p.children(recursive=True):
                c.kill()
            p.kill()
            return
        except psutil.Error:
            pass
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
    else:
        try:
            os.kill(pid, 9)
        except OSError:
            pass


def _tree_memory(proc, psutil):
    """(private, resident, OS peak private) in MB summed over the process and its children, or None."""
    try:
        procs = [proc, *proc.children(recursive=True)]
        mi = [p.memory_info() for p in procs]
    except psutil.Error:
        return None
    priv = sum((getattr(m, "private", None) or m.rss) for m in mi) / 1e6
    rss = sum(m.rss for m in mi) / 1e6
    peak = sum((getattr(m, "peak_pagefile", None) or 0) for m in mi) / 1e6
    return priv, rss, peak


def slope(samples, skip=2.0):
    """Least-squares growth of private memory in MB/s over the samples after the first `skip` s (start-up)."""
    pts = [(t, m) for t, m in samples if t >= skip]
    if len(pts) < 3:
        return None
    n = len(pts)
    mt, mm = sum(t for t, _ in pts) / n, sum(m for _, m in pts) / n
    var = sum((t - mt) ** 2 for t, _ in pts)
    return round(sum((t - mt) * (m - mm) for t, m in pts) / var, 2) if var else None


def run_watched(cmd, *, env=None, cwd=None, floor_gb=None, interval=INTERVAL, drive=DRIVE, max_wall_s=None):
    """Run `cmd`, sampling memory and the drive's free space every `interval` s. The process (tree) is stopped
    when free space falls under `floor_gb`, or after `max_wall_s` s when given. Returns the record, with the merged stdout and stderr as `output`."""
    floor_gb = FLOOR_GB if floor_gb is None else floor_gb
    try:
        import psutil
    except ImportError:
        psutil = None
    free0 = free_gb(drive)
    rec = {"when": datetime.now(timezone.utc).isoformat(timespec="seconds"), "memory_source": "psutil" if psutil else None,
           "floor_gb": floor_gb, "free_start_gb": round(free0, 2)}
    if free0 < floor_gb:
        return {**rec, "returncode": None, "wall_s": 0.0, "aborted": f"free space {free0:.1f} GB under the "
                f"{floor_gb:g} GB floor before the start", "min_free_gb": round(free0, 2), "samples": 0,
                "start_private_mb": None, "peak_private_mb": None, "peak_rss_mb": None, "os_peak_private_mb": None,
                "growth_mb_s": None, "output": ""}
    t0 = time.monotonic()
    p = subprocess.Popen([str(c) for c in cmd], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf8", errors="replace")
    lines = []
    reader = threading.Thread(target=lambda: lines.extend(p.stdout), daemon=True)
    reader.start()
    proc = psutil.Process(p.pid) if psutil else None
    samples, rss_peak, os_peak, min_free, aborted = [], 0.0, 0.0, free0, None
    while p.poll() is None:
        t = time.monotonic() - t0
        m = _tree_memory(proc, psutil) if psutil else None
        if m:
            samples.append((round(t, 2), round(m[0], 1)))
            rss_peak, os_peak = max(rss_peak, m[1]), max(os_peak, m[2])
        f = free_gb(drive)
        min_free = min(min_free, f)
        if f < floor_gb:
            aborted = f"free space fell to {f:.1f} GB, under the {floor_gb:g} GB floor: stopped"
            _kill_tree(p.pid, psutil)
            break
        if max_wall_s and t > max_wall_s:
            aborted = f"wall-time limit of {max_wall_s:g} s reached: stopped"
            _kill_tree(p.pid, psutil)
            break
        time.sleep(interval)
    p.wait()
    reader.join(timeout=10)
    priv = [m for _, m in samples]
    return {**rec, "returncode": p.returncode, "wall_s": round(time.monotonic() - t0, 1), "aborted": aborted,
            "min_free_gb": round(min_free, 2), "samples": len(samples),
            "start_private_mb": priv[0] if priv else None, "peak_private_mb": max(priv) if priv else None,
            "peak_rss_mb": round(rss_peak, 1) if samples else None,
            "os_peak_private_mb": round(os_peak, 1) if os_peak else None, "growth_mb_s": slope(samples),
            "output": "".join(lines)}


def append_record(path, rec):
    """Append one beat record to the JSON file (written after every beat, so an abort keeps what ran)."""
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf8")) if path.exists() else {"runs": []}
    data["runs"].append(rec)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1), encoding="utf8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cut", default="summary")
    ap.add_argument("--quality", default="1080p")
    ap.add_argument("--scene", help="only this scene")
    ap.add_argument("--beat", type=int, nargs="+", help="only these beats (with --scene)")
    ap.add_argument("--no-join", action="store_true", help="render only; join later with build.py join")
    ap.add_argument("--floor-gb", type=float, default=FLOOR_GB)
    ap.add_argument("--max-wall", type=float, help="stop a chunk after this many seconds (probes)")
    ap.add_argument("--chunk-frames", type=int, help="frames drawn per Manim process (default: build.CHUNK)")
    ap.add_argument("--max-chunks", type=int, help="render only this many chunks of each beat (probes; no join)")
    ap.add_argument("--video-py", default=os.environ.get("SHAHID_VIDEO_PY") or str(VIDEO / ".venv/Scripts/python.exe"))
    a = ap.parse_args()
    if not Path(a.video_py).exists():
        sys.exit(f"video environment not found: {a.video_py} (pass --video-py or set SHAHID_VIDEO_PY)")
    sys.path.insert(0, str(VIDEO))
    import build
    build.VIDEO_PY = Path(a.video_py)
    build.use_cut(a.cut)
    build.set_quality(a.quality)
    jobs = [j for j in build.beat_jobs() if (a.scene in (None, j[0])) and (a.beat is None or j[2] in a.beat)]
    if not jobs:
        sys.exit("no beat matches --scene/--beat")
    log = build.OUT / "beat_memory.json"
    before = len(json.loads(log.read_text(encoding="utf8"))["runs"]) if log.exists() else 0
    try:
        build.render_beats(jobs, floor_gb=a.floor_gb, max_wall_s=a.max_wall, chunk=a.chunk_frames,
                           max_chunks=a.max_chunks)
    finally:
        runs = json.loads(log.read_text(encoding="utf8"))["runs"][before:] if log.exists() else []
        for r in runs:
            print(f"[measure] {r['scene']} beat {r['beat']} chunk {r.get('chunk')} {r['quality']}: wall {r['wall_s']} s, "
                  f"drawn {r.get('drawn_frames')} frames, peak private {r['peak_private_mb']} MB, growth "
                  f"{r['growth_mb_s']} MB/s, {r.get('mb_per_frame_approx')} MB per frame (approx.), min free {r['min_free_gb']} GB"
                  f"{', ' + r['aborted'] if r['aborted'] else ''}")
        print(f"[measure] records: {log}")
    if not a.no_join and not a.max_chunks:
        done = {s for s, _, _ in jobs}
        for s in done:
            if all((s, k) in {(j[0], j[2]) for j in jobs} for k in range(len(build.CUT["narration"][s]))):
                build.join(s)


if __name__ == "__main__":
    main()
