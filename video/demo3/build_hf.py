"""DEMO3: write the HyperFrames footage scenes, captions, chips and the root composition from the capture.

Reads video/build/demo3/marks.json (capture.py) and the edit below (EDL); writes into video/demo3/hf/:
  index.html                 root: 8 scene hosts, the overlay and the captions
  compositions/s3-g1.html, s4-g2.html, s5-g3.html, s6-g4.html, s7a-fail.html   footage scenes (console.mp4 trims)
  compositions/overlay.html  key chips, goal tags, SIMULATED chips, time-compressed tag
  compositions/captions.html burned-in captions: the voice's words (narration3.py), or with --silent the
                             silent cut's captions (CAPTIONS below, from SHOTLIST.md)
  assets/console.mp4         a copy of the take (git-ignored)
  assets/voice/<id>.mp3      the voice-over takes (voiceover.py), placed so each line's first word lands on its anchor
Every console frame is the real take; a cut only chooses which seconds are shown and where the camera looks.
  python video/demo3/build_hf.py            the voiced cut
  python video/demo3/build_hf.py --silent   the silent cut (no voice, captions from CAPTIONS)
"""
import json, shutil, subprocess, sys
from pathlib import Path

import narration3 as N

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
HF = HERE / "hf"
DECK = HERE / "hf-deck"
TAKE = REPO / "video" / "build" / "demo3"
W, H = 1920, 1080
PRESS_LAG = 0.10  # s from a click mark to the frame that shows the press and ripple
SYNC = 0.15  # s: the page is created a little before the recorder's first frame; marks are shifted by this
DUCK, CLEAR = 0.5, 0.85  # voiced cut: sound-effect volume under the voice, and between its lines

# ---- the film: (scene id, start, duration) -------------------------------------------------------------------
SCENES = [("s1-cold", 0, 10), ("s2-arch", 10, 16), ("s3-g1", 26, 30), ("s4-g2", 56, 28), ("s5-g3", 84, 34),
          ("s6-g4", 118, 18), ("s7a-fail", 136, 16), ("s7c-compare", 152, 8), ("s8-close", 160, 10)]
TOTAL = 170

# ---- captions (SHOTLIST.md, section 2), each with its goal tag ---------------------------------------------------
# A caption starts at a film time (motion-graphic scenes) or at a beat of a footage scene, (scene, beat label, n,
# offset s), so it sits over the seconds that show its claim whatever the take's timing. It ends 0.35 s before the
# next caption, and never past its own scene.
CAPTIONS = [
    (0.6, "", "37 meters go silent at 06:15. A dead feeder, or a dead concentrator? Same alarm, opposite answers."),
    (10.6, "", "SHAHID: the trust layer between meter data and action."),
    (("s3-g1", "Next event", 0, 0.4), "G1", "37 silent meters become one item for a person. Decided 30 min after the silence began."),
    (("s3-g1", "jump 10:15", 0, 0.0), "G1", "A data concentrator fails: 20 meters, a communication failure."),
    (("s3-g1", "Meter health", 0, -0.2), "G1", "A replaying meter is flagged for an investigator; its silent groups go to integrity review."),
    (("s4-g2", "row 06:15", 0, 0.4), "G2", "Every verdict says why, in numbers an engineer can check."),
    (("s4-g2", "alternative", 0, 0.0), "G2", "The alternative is named, and so is what would change the call."),
    (("s5-g3", "row 06:15", 0, 0.3), "G3", "A person approves every outage: the AI never dispatches a crew or disconnects a customer."),
    (("s5-g3", "row 12:30", 0, 0.0), "G3", "Too close to call: the system abstains, and a person decides, with a reason."),
    (("s5-g3", "jump 10:15", 0, 0.0), "G3", "A communication failure stays provisional: re-check 8 h after the silence."),
    (("s5-g3", "Audit", 0, 0.0), "G3", "Approvals under 5 s are flagged. Every action is hash-chained."),
    (("s5-g3", "one digit changed", 0, 0.0), "G3", "One digit changed in a copy of the log: verification fails."),
    (("s6-g4", "Collective", 0, 0.3), "G4", "Nodes share signed patterns, never readings or meter ids."),
    (("s6-g4", "One bulletin carries a meter id", 0, 1.0), "G4", "A bulletin carrying a meter id is refused. No aggregate this round: every node keeps its own fit."),
    (("s6-g4", "excluded: meter id", 0, 0.9), "G4", "Three simulated nodes, on files: a demonstration, not a measurement."),
    (("s7a-fail", "Outages awaiting approval", 0, 0.0), "", "Where it fails. A confident wrong verdict: the guard catches it, the detector does not."),
    (("s7a-fail", "row 11:00", 0, 0.0), "", "Two events at once: the outage is missed. It reaches a person only as a comms item."),
    (152.6, "", "The same held-out episodes: the naive rule decides more and errs more; SHAHID hands the rest to a person."),
]


def anchor_time(anchor, plans):
    """A film time, or (scene, beat label, n, offset s) resolved on this take's plan."""
    if not isinstance(anchor, tuple):
        return anchor
    s, label, n, off = anchor
    hits = [b for b in plans[s] if b["label"] == label]
    if len(hits) <= n:
        sys.exit(f"[build_hf] anchor {anchor} has no beat")
    return dict((x, a) for x, a, d in SCENES)[s] + hits[n]["at"] + off


def caption_times(plans):
    """(start, duration, tag, text) in film seconds; warns when a caption is held shorter than 0.5 s + 0.3 s a word."""
    starts = {s: (a, d) for s, a, d in SCENES}
    t = [[round(anchor_time(anchor, plans), 3), tag, text] for anchor, tag, text in CAPTIONS]
    out = []
    for i, (a, tag, text) in enumerate(t):
        scene_end = next(s0 + d for s, (s0, d) in starts.items() if s0 <= a < s0 + d)
        end = min(t[i + 1][0] - 0.35 if i + 1 < len(t) else TOTAL, scene_end - 0.15)
        need = 0.5 + 0.3 * len(text.split())
        if end - a < need:
            print(f"[build_hf] WARNING caption held {end - a:.1f} s, needs {need:.1f} s: {text[:50]}")
        out.append((a, round(end - a, 3), tag, text))
    return out

def voice_times(plans):
    """Per narration line: where its take starts so the first word lands on the anchor, and its caption pieces,
    each shown from its first spoken character. Exits when a line runs into the next one (narration3.GAP)."""
    out = []
    for lid, anchor, tag, text in N.LINES:
        m = json.loads((HERE / "voice" / f"{lid}.json").read_text(encoding="utf8"))
        if not m.get("voice_id"):
            sys.exit(f"[build_hf] voice {lid} is not an ElevenLabs take: run voiceover.py")
        if m["spoken"] != N.spoken(text):
            sys.exit(f"[build_hf] voice {lid} was made from other text: run voiceover.py")
        a = round(anchor_time(anchor, plans), 3)
        s0, s1 = m["speech"]
        al = m.get("alignment")
        times = al["character_start_times_seconds"] if al and len(al["characters"]) == len(m["spoken"]) else None
        pieces = []
        for c, o in zip(N.chunks(text), N.chunk_offsets(text)):
            t = times[o] if times else s0 + (s1 - s0) * o / len(m["spoken"])
            pieces.append([round(a + t - s0, 3), c])
        out.append(dict(id=lid, tag=tag, at=a, clip=round(a - s0, 3), dur=round(min(m["duration"], s1 + 0.35), 3),
                        end=round(a + s1 - s0, 3), pieces=pieces))
    bad = [f"{x['id']} ends {x['end']:.2f}, {y['id']} starts {y['at']:.2f}" for x, y in zip(out, out[1:])
           if x["end"] > y["at"] - N.GAP] + [f"{out[-1]['id']} ends {out[-1]['end']:.2f}"] * (out[-1]["end"] > TOTAL - 0.3)
    if bad:
        sys.exit("[build_hf] voice lines overrun: " + "; ".join(bad))
    return out


def voice_caption_times(vt):
    """(start, duration, tag, text): each caption piece from just before its first word to just before the next
    piece, the line's last piece held 0.6 s past the last word (never into the next line)."""
    out = []
    for i, v in enumerate(vt):
        nxt = vt[i + 1]["at"] if i + 1 < len(vt) else TOTAL
        if v["id"] in N.NO_CAPTION:
            continue
        for j, (t, c) in enumerate(v["pieces"]):
            a = max(0.0, t - 0.08)
            end = v["pieces"][j + 1][0] - 0.12 if j + 1 < len(v["pieces"]) else min(v["end"] + 0.6, nxt - 0.2)
            out.append((round(a, 3), round(end - a, 3), v["tag"], c))
    return out


# ---- the edit: per footage scene, beats on the take; each beat shows [t0, t1) of the take ---------------------
# A beat names a mark (segment, label, n-th occurrence) and the seconds shown before and after it ("pre", "post").
# cam: None = full frame; "box" = push in on the mark's target box; "union" = on the union of this beat's marks.
# chip: the key chip shown at the mark's click.
EDL = {
    "s3-g1": [dict(seg="g1", label="Next event", pre=2.6, post=2.2, chip=True),
              dict(seg="g1", label="Step", n=0, pre=0.4, post=1.3, chip=True),
              dict(seg="g1", label="Step", n=1, pre=0.4, post=2.8, chip=True, cam=dict(x=300, y=140, w=1500, h=860)),
              dict(seg="g1", label="Situation", pre=0.4, post=2.6, chip=True),
              dict(seg="g1", label="Outages awaiting approval", pre=0.4, post=2.6, cam="below"),
              dict(seg="g1", label="jump 10:15", pre=1.0, post=2.2, chip="Jump to 10:15"),
              dict(seg="g1", label="Provisional", pre=0.4, post=3.2, cam="below"),
              dict(seg="mh", label="Meter health", pre=0.3, post=1.0),
              dict(seg="mh", label="meter-health review", pre=0.2, post=3.4, cam="below")],
    "s4-g2": [dict(seg="g2", label="row 06:15", pre=0.8, post=1.6),
              dict(seg="g2", label="expected against visible", pre=0.3, post=2.4, cam="card"),
              dict(seg="g2", label="evidence strength", pre=0.3, post=2.4, cam="card"),
              dict(seg="g2", label="alternative", pre=0.3, post=2.4, cam="card"),
              dict(seg="g2", label="what would change the call", pre=0.3, post=2.8, cam="card"),
              dict(seg="g2", label="Trace", pre=0.4, post=3.6, chip=True)],
    "s5-g3": [dict(seg="g3", label="row 06:15", pre=0.6, post=0.4),
              dict(seg="g3", label="Approve", pre=0.9, post=1.6, chip=True, cam="box2"),
              dict(seg="g3", label="jump 14:15", pre=0.8, post=1.4, chip="Jump to 14:15"),
              dict(seg="g3", label="row 12:30", pre=0.4, post=1.2),
              dict(seg="g3", label="Override", n=0, pre=0.6, post=1.0, chip="Override: reason required", cam="box2"),
              dict(seg="g3", label="an override needs a reason", pre=0.2, post=1.6, cam="box2"),
              dict(seg="g3", label="reason", pre=0.6, post=2.8, cam="box2"),
              dict(seg="g3", label="replacement cause", pre=0.4, post=1.1, cam="box2"),
              dict(seg="g3", label="Outage", pre=0.2, post=0.6, cam="box2"),
              dict(seg="g3", label="Override", n=1, pre=0.5, post=1.2, chip="Override", cam="box2"),
              dict(seg="g3", label="jump 10:15", pre=0.8, post=1.0, chip="Jump to 10:15"),
              dict(seg="g3", label="re-check due", pre=0.6, post=2.0, cam="box2"),
              dict(seg="g3", label="Audit", pre=0.3, post=1.4, chip=True),
              dict(seg="g3", label="Verify chain", pre=0.6, post=1.8, chip=True, cam="box2"),
              dict(seg="g3", label="one digit changed", pre=1.2, post=0.6),
              dict(seg="g3", label="Verify edited copy", pre=0.4, post=0.9, chip=True, cam="box2"),
              dict(seg="g3", label="verification fails", pre=0.2, post=2.2, cam="box2")],
    "s6-g4": [dict(seg="g4", label="Collective", pre=0.3, post=1.6, chip=True),
              dict(seg="g4", label="Exchange", pre=0.5, post=0.9),
              dict(seg="g4", label="One bulletin carries a meter id", pre=0.2, post=0.8),
              dict(seg="g4", label="Run exchange", pre=0.5, post=2.4, chip=True),
              dict(seg="g4", label="excluded: meter id", pre=0.3, post=4.4, cam="box2")],
    "s7a-fail": [dict(seg="live", label="Outages awaiting approval", pre=1.2, post=0.6),
                 dict(seg="live", label="row 10:00", pre=0.3, post=0.8),
                 dict(seg="live", label="evidence strength", pre=0.2, post=1.6, cam="card"),
                 dict(seg="live", label="fits neither cause", pre=0.2, post=2.4, cam="box2"),
                 dict(seg="both", label="row 11:00", pre=0.6, post=0.8),
                 dict(seg="both", label="evidence strength", pre=0.2, post=3.4, cam="card")],
}


def load():
    m = json.loads((TAKE / "marks.json").read_text(encoding="utf8"))
    for x in m["marks"]:
        x["t"] = round(x["t"] - SYNC, 3)
    return m


def find(marks, seg, label, n=0):
    hits = [x for x in marks if x["seg"] == seg and x["label"] == label]
    if len(hits) <= n:
        sys.exit(f"[build_hf] no mark {label!r} #{n} in segment {seg!r}")
    return hits[n]


def cam_for(beat, mk, marks):
    c = beat.get("cam")
    if c is None:
        return None
    if isinstance(c, dict):
        return c
    b = mk.get("box")
    if c == "below" and b:
        return dict(x=max(0, b["x"] - 80), y=max(0, b["y"] - 40), w=1500, h=760)
    if c == "card":  # the evidence card: the hovered line with room around it
        return dict(x=max(0, b["x"] - 240), y=max(0, b["y"] - 260), w=1400, h=760) if b else None
    if c == "box2" and b:
        cx, cy = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
        return dict(x=cx - 650, y=cy - 360, w=1300, h=720)
    return None


def transform(cam):
    """translate and scale (origin 0 0) that put the cam box in the frame, never showing past the take's edges."""
    if not cam:
        return 0.0, 0.0, 1.0
    s = min(W / cam["w"], H / cam["h"], 1.6)
    s = max(s, 1.0)
    cx, cy = cam["x"] + cam["w"] / 2, cam["y"] + cam["h"] / 2
    tx, ty = W / 2 - cx * s, H / 2 - cy * s
    tx = min(0.0, max(W - W * s, tx))
    ty = min(0.0, max(H - H * s, ty))
    return round(tx, 1), round(ty, 1), round(s, 3)


def luma():
    """Mean luma (0-255) of every frame of the take, cached beside it. The console is dark: a bright frame is a page
    being loaded, which no beat may show."""
    src, cache = TAKE / "console.mp4", TAKE / "luma.json"
    key = f"{src.stat().st_size}:{int(src.stat().st_mtime)}"
    if cache.exists():
        d = json.loads(cache.read_text(encoding="utf8"))
        if d.get("key") == key:
            return d["y"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "console.mp4", "-vf",
                    "scale=192:108,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=luma.txt",
                    "-f", "null", "-"], cwd=TAKE, check=True)
    y = [round(float(l.split("=")[1]), 1) for l in (TAKE / "luma.txt").read_text().splitlines() if "YAVG=" in l]
    cache.write_text(json.dumps({"key": key, "y": y}), encoding="utf8")
    return y


BRIGHT = 120


def bright_bounds(y, t):
    """Take seconds of the last bright frame before t and the first one after t (None when there is none)."""
    i = min(max(int(t * 30), 0), len(y) - 1)
    before = next((j for j in range(i, -1, -1) if y[j] > BRIGHT), None)
    after = next((j for j in range(i, len(y)) if y[j] > BRIGHT), None)
    return (None if before is None else (before + 1) / 30, None if after is None else after / 30)


def plan(scene, dur, marks, y):
    """Beats laid end to end, filling the scene's slot exactly. A beat never shows a bright frame. Extra time first
    fills the real gap up to the next beat of the same segment (continuous footage, nothing shown twice), then a
    run's first beat starts earlier; missing time shortens beats evenly, never below 0.4 s after their mark."""
    beats = []
    for b in EDL[scene]:
        mk = find(marks, b["seg"], b["label"], b.get("n", 0))
        lo, hi = bright_bounds(y, mk["t"])
        beats.append(dict(b, mark=mk, t0=mk["t"] - b["pre"], t1=mk["t"] + b["post"],
                          lo=0.0 if lo is None else lo + 0.1, hi=1e9 if hi is None else hi - 0.1))
    for b in beats:
        b["t0"], b["t1"] = max(b["t0"], b["lo"]), min(b["t1"], b["hi"])
    for a, b in zip(beats, beats[1:]):  # beats on one segment never overlap
        if a["seg"] == b["seg"] and b["t0"] < a["t1"]:
            b["t0"] = a["t1"]
    for b in beats:
        if b["t1"] <= b["t0"] + 0.2:
            b["t1"] = b["t0"] + 0.6
    for i, b in enumerate(beats):
        nxt = beats[i + 1] if i + 1 < len(beats) else None
        prv = beats[i - 1] if i else None
        b["cap"] = min(b["hi"], nxt["t0"]) if nxt and nxt["seg"] == b["seg"] else b["hi"]
        b["floor"] = b["t0"] if prv and prv["seg"] == b["seg"] else b["lo"]
    extra = dur - sum(b["t1"] - b["t0"] for b in beats)
    if extra > 0:
        for side in ("t1", "t0"):
            for _ in range(30):
                room = [b for b in beats if (b["cap"] - b["t1"] if side == "t1" else b["t0"] - b["floor"]) > 1e-3]
                if extra <= 1e-3 or not room:
                    break
                share = extra / len(room)
                for b in room:
                    add = min(share, b["cap"] - b["t1"] if side == "t1" else b["t0"] - b["floor"])
                    b[side] += add if side == "t1" else -add
                    extra -= add
        if extra > 0.01:
            sys.exit(f"[build_hf] {scene}: {extra:.2f} s short with no clean footage left; lengthen a beat's pre/post")
    elif extra < 0:
        for _ in range(30):
            room = [b for b in beats if b["t1"] - (b["mark"]["t"] + 0.4) > 1e-3]
            if extra >= -1e-3 or not room:
                break
            share = -extra / len(room)
            for b in room:
                cut = min(share, b["t1"] - (b["mark"]["t"] + 0.4))
                b["t1"] -= cut
                extra += cut
        if extra < -0.01:
            sys.exit(f"[build_hf] {scene}: {-extra:.2f} s too long; drop a beat")
    beats[-1]["t1"] += dur - sum(b["t1"] - b["t0"] for b in beats)  # rounding
    t = 0.0
    for b in beats:
        b["at"] = round(t, 3)
        b["len"] = round(b["t1"] - b["t0"], 3)
        t += b["len"]
    return beats


def footage_scene(scene, dur, beats):
    vids, tweens = [], []
    prev = None
    for i, b in enumerate(beats):
        vid = f"{scene}-v{i}"
        vids.append(f'      <video id="{vid}" class="clip" src="assets/console.mp4" muted playsinline data-start="{b["at"]}" '
                    f'data-duration="{b["len"]}" data-media-start="{round(b["t0"], 3)}" data-track-index="0" '
                    f'style="position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:contain"></video>')
        tx, ty, s = transform(cam_for(b, b["mark"], None))
        start = prev or (0.0, 0.0, 1.0)
        move = 0.55 if (tx, ty, s) != start else 0.01
        tweens.append(f'    tl.fromTo("#{scene}-cam", {{ x: {start[0]}, y: {start[1]}, scale: {start[2]} }}, '
                      f'{{ x: {tx}, y: {ty}, scale: {s}, duration: {move}, ease: "power3.inOut" }}, {b["at"]});')
        prev = (tx, ty, s)
    return f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; background: #0b1220; overflow: hidden; }}
    #{scene}-cam {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; transform-origin: 0 0; }}
  </style>
  <div id="root" data-composition-id="{scene}" data-width="1920" data-height="1080">
    <div id="{scene}-cam">
{chr(10).join(vids)}
    </div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.set("#{scene}-cam", {{ x: 0, y: 0, scale: 1 }}, 0);
{chr(10).join(tweens)}
    tl.to({{}}, {{ duration: 0.01 }}, {dur - 0.02});
    window.__timelines["{scene}"] = tl;
  </script>
</template>
"""


def overlay(plans, take):
    """Key chips at each chipped click, the SIMULATED REPLAY chip over footage, CONSTRUCTED on constructed days,
    the SIMULATED chip over motion graphics, goal tags, and the time-compressed tag."""
    els, tw, sfx = [], [], []
    k = 0
    starts = {s: a for s, a, d in SCENES}
    for s, a, d in SCENES:
        footage = s in plans
        cid = f"ov-sim{k}"; k += 1
        els.append(f'<div id="{cid}" class="clip ov-sim" data-start="{a}" data-duration="{d}" data-track-index="1">'
                   f'{"SIMULATED REPLAY" if footage else "SIMULATED"}</div>')
    for s, beats in plans.items():
        for b in beats:
            for x in take["marks"]:  # every real click or keystroke inside the seconds this beat shows
                if x["seg"] == b["seg"] and b["t0"] <= x["t"] < b["t1"]:
                    ft = starts[s] + b["at"] + (x["t"] - b["t0"]) + 1 / 30
                    if x["kind"] == "click":  # the press shows 0.10 s after the mark (measured on take 11, 12 clicks)
                        sfx.append((ft - 1 / 30 + PRESS_LAG, "click-soft", 0.9, None))
                    elif x["kind"] == "type" and len(x.get("text", "")) <= 3:  # a digit or two: one key each
                        sfx.extend((ft + 0.15 * j, "key-press", 0.6, None) for j in range(len(x.get("text", ""))))
                    elif x["kind"] == "type":
                        sfx.append((ft, "typing", 0.55, round(min(1.5, 0.06 * len(x.get("text", "")) + 0.3), 2)))
                    if x["label"] == "Verify chain":
                        sfx.append((ft + 0.8, "chime", 0.45, None))
                    if x["label"] == "Verify edited copy":
                        sfx.append((ft + 0.8, "error", 0.4, None))
                    if x["seg"] == "live" and x["label"] == "evidence strength":
                        sfx.append((ft, "impact-bass-2", 0.35, None))
            mk = b["mark"]
            at = starts[s] + b["at"] + (mk["t"] - b["t0"])
            if b.get("chip"):
                text = b["chip"] if isinstance(b["chip"], str) else mk["label"]
                cid = f"ov-k{k}"; k += 1
                els.append(f'<div id="{cid}" class="clip ov-key" data-start="{round(at - 0.1, 3)}" data-duration="1.8" '
                           f'data-track-index="2"><div class="ov-key-in" id="{cid}-in"><b>⏎</b> {text}</div></div>')
                tw.append(f'tl.fromTo("#{cid}-in", {{ opacity: 0, y: 10 }}, {{ opacity: 1, y: 0, duration: 0.18, ease: "power3.out" }}, {round(at - 0.1, 3)});')
            if b.get("compress"):
                w0 = find(take["marks"], "live", "injection running")["t"]
                w1 = find(take["marks"], "live", "injection done")["t"]
                cid = f"ov-c{k}"; k += 1
                els.append(f'<div id="{cid}" class="clip ov-comp" data-start="{round(at + 0.4, 3)}" data-duration="2.4" '
                           f'data-track-index="3"><div class="ov-comp-in">Time compressed: the injection ran {w1 - w0:.0f} s, cut here</div></div>')
        con = [b for b in beats if b["seg"] in ("g1", "g2", "g3", "mh")]
        if con:  # showcase and all_paths are constructed days
            a0 = starts[s]
            cid = f"ov-con{k}"; k += 1
            last = max(b["at"] + b["len"] for b in con)
            els.append(f'<div id="{cid}" class="clip ov-con" data-start="{a0}" data-duration="{round(last, 3)}" '
                       f'data-track-index="4">CONSTRUCTED DEMONSTRATION DAY</div>')
    body = "\n    ".join(els)
    sfx += [(1.3, "impact-bass-1", 0.6, None), (164.6, "impact-bass-2", 0.55, None)]
    return sfx, f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    .ov-sim {{ position: absolute; right: 96px; top: 966px; padding: 8px 16px; border-radius: 6px; background: #f59e0b;
              color: #0b1220; font: 700 28px Inter, sans-serif; letter-spacing: 0.05em; line-height: 1.2; }}
    .ov-con {{ position: absolute; right: 450px; top: 966px; padding: 6px 14px; border-radius: 6px; background: #111a2e;
              border: 2px solid #f59e0b; color: #f59e0b; font: 700 28px Inter, sans-serif; letter-spacing: 0.04em; line-height: 1.2; }}
    .ov-key, .ov-comp {{ position: absolute; left: 0; right: 0; display: flex; justify-content: center; }}
    .ov-key {{ top: 48px; }}
    .ov-comp {{ top: 120px; }}
    .ov-key-in {{ padding: 12px 24px; border-radius: 10px;
              background: #16233a; border: 2px solid #334155; color: #e2e8f0; font: 600 30px Inter, sans-serif;
              box-shadow: 0 6px 0 #0b1220; white-space: nowrap; }}
    .ov-key-in b {{ font-family: "JetBrains Mono", monospace; color: #94a3b8; margin-right: 8px; }}
    .ov-comp-in {{ padding: 10px 20px; border-radius: 8px;
               background: #111a2e; border: 2px dashed #94a3b8; color: #e2e8f0; font: 600 28px Inter, sans-serif; white-space: nowrap; }}
  </style>
  <div id="root" data-composition-id="overlay" data-width="1920" data-height="1080">
    {body}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {chr(10).join("    " + t for t in tw)}
    tl.to({{}}, {{ duration: 0.01 }}, {TOTAL - 0.02});
    window.__timelines["overlay"] = tl;
  </script>
</template>
"""


def captions(times):
    els, tw = [], []
    for i, (a, d, tag, text) in enumerate(times):
        cid = f"cap{i}"
        tag_html = f'<span class="cap-tag">{tag}</span>' if tag else ""
        els.append(f'<div id="{cid}" class="clip cap" data-start="{a}" data-duration="{d}" data-track-index="0">'
                   f'<div class="cap-in" id="{cid}-in">{tag_html}<span class="cap-t">{text}</span></div></div>')
        tw.append(f'tl.fromTo("#{cid}-in", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.25, ease: "power3.out" }}, {a});')
    return f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    .cap {{ position: absolute; left: 192px; right: 192px; bottom: 120px; display: flex; justify-content: center; }}
    .cap-in {{ max-width: 1536px; padding: 16px 28px; border-radius: 10px; background: rgba(11,18,32,0.92);
              border: 2px solid #1e293b; display: flex; align-items: baseline; gap: 18px; }}
    .cap-tag {{ font: 700 26px "JetBrains Mono", monospace; color: #0b1220; background: #94a3b8; padding: 2px 10px;
               border-radius: 5px; flex: none; }}
    .cap-t {{ font: 600 36px Inter, sans-serif; color: #f8fafc; line-height: 1.3; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1920" data-height="1080">
    {chr(10).join("    " + e for e in els)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {chr(10).join("    " + t for t in tw)}
    tl.to({{}}, {{ duration: 0.01 }}, {TOTAL - 0.02});
    window.__timelines["captions"] = tl;
  </script>
</template>
"""


def root(sfx=(), voice=()):
    hosts = []
    for s, a, d in SCENES:
        hosts.append(f'<div id="{s}" data-composition-id="{s}" data-composition-src="compositions/{s}.html" '
                     f'data-start="{a}" data-duration="{d}" data-track-index="1" data-track-kind="graphics" '
                     f'data-width="1920" data-height="1080"></div>')
    hosts.append(f'<div id="overlay" data-composition-id="overlay" data-composition-src="compositions/overlay.html" '
                 f'data-start="0" data-duration="{TOTAL}" data-track-index="2" data-track-kind="graphics" '
                 f'data-width="1920" data-height="1080" style="z-index:5"></div>')
    hosts.append(f'<div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" '
                 f'data-start="0" data-duration="{TOTAL}" data-track-index="3" data-track-kind="captions" '
                 f'data-width="1920" data-height="1080" style="z-index:6"></div>')
    lane_end = {}
    lengths = {"chime": 2.5, "error": 1.62, "impact-bass-1": 2.12, "impact-bass-2": 2.59, "typing": 1.5}
    for i, (t, name, vol, dur) in enumerate(sorted(sfx)):
        n = dur or lengths.get(name, 0.37)
        lane = next(l for l in range(5, 14) if lane_end.get(l, -1.0) <= t)
        lane_end[lane] = t + n
        hosts.append(f'<audio id="sfx{i}" class="clip" src="assets/sfx/{name}.mp3" data-start="{round(t, 3)}" '
                     f'data-duration="{n}" data-track-index="{lane}" data-volume="{vol}"></audio>')
    for v in voice:
        hosts.append(f'<audio id="vo-{v["id"]}" class="clip" src="assets/voice/{v["id"]}.mp3" data-start="{v["clip"]}" '
                     f'data-duration="{v["dur"]}" data-track-index="4" data-volume="1"></audio>')
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: #0b1220; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
      {chr(10).join("      " + h for h in hosts)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""


def main():
    silent = "--silent" in sys.argv[1:]
    take = load()
    (HF / "assets").mkdir(parents=True, exist_ok=True)
    (DECK / "compositions").mkdir(parents=True, exist_ok=True)  # the deck clip: shot 7c alone, its own project
    shutil.copyfile(HF / "compositions" / "s7c-compare.html", DECK / "compositions" / "s7c-compare.html")
    shutil.copyfile(TAKE / "console.mp4", HF / "assets" / "console.mp4")
    plans, y = {}, luma()
    for s, a, d in SCENES:
        if s in EDL:
            plans[s] = plan(s, d, take["marks"], y)
            (HF / "compositions" / f"{s}.html").write_text(footage_scene(s, d, plans[s]), encoding="utf8")
    sfx, ov = overlay(plans, take)
    (HF / "compositions" / "overlay.html").write_text(ov, encoding="utf8")
    vt = []
    if silent:
        times = caption_times(plans)
        (HF / "voice.json").unlink(missing_ok=True)
    else:
        vt = voice_times(plans)
        times = voice_caption_times(vt)
        spans = [(v["at"] - 0.1, v["end"] + 0.1) for v in vt]  # sound effects sit lower under the voice
        sfx = [(t, name, round(vol * (DUCK if any(a < t + 0.3 and t < b for a, b in spans) else CLEAR), 3), d)
               for t, name, vol, d in sfx]
    (HF / "compositions" / "captions.html").write_text(captions(times), encoding="utf8")
    (HF / "captions.json").write_text(json.dumps([dict(start=a, duration=d, frames=[round(a * 30), round((a + d) * 30) - 1],
                                                    tag=g, text=x) for a, d, g, x in times], indent=1), encoding="utf8")
    (HF / "index.html").write_text(root(sfx, vt), encoding="utf8")
    if vt:
        (HF / "voice.json").write_text(json.dumps(vt, indent=1), encoding="utf8")
        for v in vt:
            print(f"{v['id']} {v['at']:7.2f}-{v['end']:7.2f}  ({v['end'] - v['at']:.1f} s)")
    edl = {s: [dict(label=b["label"], seg=b["seg"], at=b["at"], len=b["len"], take_from=round(b["t0"], 3)) for b in bs]
           for s, bs in plans.items()}
    (HF / "edl.json").write_text(json.dumps(edl, indent=1), encoding="utf8")
    for s, bs in plans.items():
        print(s, " | ".join(f"{b['label']}:{b['len']:.1f}" for b in bs))


if __name__ == "__main__":
    main()
