# Video: heavy steps for the compute queue

Internal build runbook, not a judge-facing document. Everything the video shows is SIMULATED on SimBench. No time or memory figure is quoted here: every chunk
writes its own record to `build/<cut>/beat_memory.json` (the summary cut: `build/beat_memory.json`), and
the build prints the real lengths.

For the orchestrator's one-at-a-time compute queue: one step at a time, nothing heavy beside it, each long
step as a one-shot hidden scheduled task (CLAUDE.md, Compute). Run from the repository root of the checkout
being built. Set once:

```
export SHAHID_PY="<main checkout>/.venv/Scripts/python.exe" PYTHONIOENCODING=utf8 SHAHID_WORKERS=2
export SHAHID_VIDEO_PY="C:/Study/shahid-wt-T10/video/.venv/Scripts/python.exe"   # see the note on environments
V="$SHAHID_VIDEO_PY"
```

Environments: the pinned video environment is expected at `video/.venv`, but on this laptop it lives in the
T10 worktree (`C:/Study/shahid-wt-T10/video/.venv`, same pins: manim, av, pycairo, numpy as in
`video/requirements.lock`); point `SHAHID_VIDEO_PY` at it. `measure_beats.py` runs with `$SHAHID_PY` (it needs
psutil) and starts Manim with `$SHAHID_VIDEO_PY`; every other step runs with `$V`.

Output folders: the summary cut works in `video/build/`, any other cut in `video/build/<cut>/`; nothing under
`video/build/` is tracked. Order matters: `scenes` and `console` read the beat lengths that `voice` writes,
`assemble` needs all of them. Scenes render in chunks of at most `--chunk-frames` frames per Manim process
(`video/README.md`, "Rendering in chunks"); every chunk runs under the watcher with the `6 GB` free-space floor.

## Queue, in order

| # | Command | Pass when | Output |
|---|---|---|---|
| 0 | `$SHAHID_PY video/measure_beats.py --cut short --quality 240p --scene SIdeaShort --beat 1 --max-chunks 2 --max-wall 600`, then `$SHAHID_PY video/build.py --cut short --quality 240p seams` | both chunks finish, each clip's frames equal its stop file's `stop - start`, the second starts where the first stopped, `seams` reports no `JUMP` (a `JUMP` where the scene adds a mobject at that play boundary, such as `self.add(pval)`, is not a seam fault: a single long render shows it too; extract the two frames and judge; keyframe noise alone, where almost no pixel changes by more than `64` grey levels, no longer counts as a `JUMP`) | `build/short/scenes/240p/` |
| 1 | `$SHAHID_PY video/measure_beats.py --cut short --quality 240p`, then `$SHAHID_PY video/build.py --cut short --quality 240p seams` | every chunk finishes, every scene joins (`[join]` lines), no `JUMP` | the whole short cut's scenes at `240p`: a dress rehearsal of the chunking |
| 2 | short cut, full HD: `$SHAHID_PY video/measure_beats.py --cut short`, then `$SHAHID_PY video/build.py --cut short seams`, then `$V video/build.py --cut short console assemble` | as step 1; `assemble` prints the length | `build/shahid_demo_short.mp4`, `_subtitled.mp4`, `.srt` |
| 3 | summary cut: `$V video/build.py voice cards`, then `$SHAHID_PY video/measure_beats.py`, then `$SHAHID_PY video/build.py seams`, then `$V video/build.py console assemble` | as step 2 | `build/shahid_demo.mp4`, `_subtitled.mp4`, `.srt` |
| 4 | silent console fallback: `$V video/build.py --cut short fallback` | it prints the file and its length | `build/shahid_console_fallback.mp4` (the file `pitch/demo_script.md` opens) |

**Known risk for step 0 (probes of 2-3 Dec, records in `build/short/beat_memory.json` of the VIDEO worktree):**
chunk 0 of `SIdeaShort` beat 1 finished at `240p` with a correct stop file, but chunk 1 was stopped at the
floor inside its first play, before drawing a frame. Both are the plays where a bar grows and its number is
redrawn as new text every frame (`always_redraw` with `T(...)`); a chunk ends only at a play boundary, so a
smaller `--chunk-frames` cannot cut such a play. Suspected, not proven: each new text string costs native
memory that is never released. Since then those labels draw from glyphs built once (`LiveText`, README,
"Rendering in chunks"), so no play builds text per frame; the render of 4 Dec (below) drew every chunk
with them. On another machine step 0 is still the gate that shows whether it removes the growth (compare `drawn_frames` and the peak memory per chunk with the
earlier records). If step 0 still fails the same way, do not run steps 1-3: free space on C: (the budget per
process is free space minus the floor), or ship step 4 with the explainer, and tell the team lead. If a
`LiveText` label fails at its creation (`glyph ...: Pango laid out ... shapes`), that is a code fault: report it.

If a chunk is stopped at the floor (`free space fell to ...: stopped` in the output and in `beat_memory.json`):
the build has already deleted empty cached SVGs; rerun the same step with `--chunk-frames 30` (a smaller
budget per process). If that is stopped too, rerun with `--quality 720p` (for `measure_beats.py`, `seams` and
`assemble` alike; the cut is then written as `<name>_720p.mp4`). If 720p is stopped too, ship step 4 with the
explainer in `docs/media/` and tell the team lead. Step 1 may be skipped once step 0 passes, at the cost of
finding a problem only in the full-HD run.

**Render of 4 Dec (queue log in `C:/Study/shahid-video-backup/queue/`):** the console take finished, with
beats 2, 3 and 6 printed as overrun by under two seconds each (the walk then waits for the next absolute
mark, so the lag does not add up; judge it on the assembled cut). Step 1 with `--chunk-frames 30` finished:
every chunk drawn, every scene joined at its planned frame count. `seams` then stopped the queue on nine
`JUMP`s. Eight were keyframe noise (every chunk opens on a fresh keyframe; at `240p` that moves text edges
by up to about `50` grey levels, almost no pixel past `64`); `seams` now lets a cut pass when fewer than
`0.1` % of its pixels change by more than `64` grey levels (`build.py` `seam_check`, `test_seams.py`). One
was real: `LiveText` left stray digits on screen until the end of a count-up (README, "Rendering in
chunks"), fixed in `style.py`. Over the clips of that render the new rule flags only that cut. Every
count-up in those `240p` clips still carries the stray digits; rerun step 1 to check the fix in place
before step 2.

The rerun that evening, with the fix: step 1 passed (`seams`: no `JUMP`), step 2 passed after its text
cache was warmed (below; again no `JUMP`, every scene at its planned frame count), and `assemble` wrote the
short cut: Full HD, 30 fps, 2:55, -16.1 LUFS integrated, 41 subtitles; copies in
`C:/Study/shahid-video-backup/short_4dec/`. The crossfade mix inside `assemble` ran at about one frame a
second and took about an hour; the subtitle burn after it ran faster than real time. Looking through the
frames: every count-up clean, but the results header ("Phase 1 policy · held-out urban network · method
frozen · evaluated once") ran into the SIMULATED tag. `caption()` in `style.py` now scales a header that
would not fit (`test_layout.py`); that header is the only one, in `SResultsShort` and in the summary cut's
`S05Results`. That scene was rendered again (`$SHAHID_PY video/measure_beats.py --cut short --scene
SResultsShort --chunk-frames 30`, which renders and joins it), then `seams` and `assemble`: the header
now ends clear of the tag.

A check of every subtitle against the picture (the subtitled cut against the plain one, at the middle of
each cue) found two more faults. The cue "From their own history, the silent customers should use M:"
filled its first line to the wrap limit, left "M:" alone on the second, and ran into the M bar's label;
`wrap()` now breaks at the most balanced space. And the fast-approval caption stayed up through the
tamper test, over the opened copy of the log; it now ends where that test starts (`console_marks.json`,
README, "Extra steps"). The take of 4 Dec predates that file: its marks were measured from its frames
(the caption's fade-in where `console.mp4` first differs from `console_body.mp4` in the caption's box,
the tamper test where the plain capture first changes there, the guard step where the CONSTRUCTED chip
ends) and written to `build/short/console_marks.json` by hand. The other cues that sit on picture are in
the console part, on their dark box over a full-screen capture, and stay readable. To bring the cut up to
date: `$V video/build.py --cut short overlays assemble` (run 4 Dec: the frames at both places checked, the
subtitle check left only the console cues on their box). The explainer in `docs/media/` kept the old
wrap until it was rebuilt on 5 Dec (below).

The silent fallback (`build/shahid_console_fallback.mp4`, built 3 Dec in the VIDEO worktree) had the same
caption over the opened copy of the log. Its take (`console_body.mp4`, `console.mp4`) was copied to
`build/short/fallback/`, its marks were measured from its frames the same way and written to
`console_marks.json` there, and `$V video/build.py --cut short overlays` draws its overlays again and copies
it to the fallback file. It has no voice and no subtitles, so nothing else changes.

**Explainer rebuild of 5 Dec:** after a restart of the laptop freed space on C:, the queue rebuilt the explainer
from the current narration (`fonts voice`, then the scenes with `--chunk-frames 30`, under an hour). `seams`
stopped on one `JUMP`, inside the evidence-strength beat of `S03Idea`: the count-up lands on "> 0.999" on the first
frame of the next play, and a chunk cut fell on that play boundary, so a large text change meets the cut.
The frames on both sides are what one continuous render draws. A `JUMP` at a play boundary where the scene
itself changes text is a false alarm: check the frames on both sides by eye, then run `assemble` by hand. The
subtitle check above, run on the explainer, found every cue clear of the picture. Its frames showed one more
fault, in the short cut too (missed on 4 Dec): the items card (policy v1.2) began at the frame's left edge,
its note ran from edge to edge, and the dashed promise line crossed the bar labels. `items_card()` in
`style.py` now puts each label left of its bar and the note on two lines (`test_layout.py`); the summary
cut's `S05Results` uses the same card. To bring both cuts up to date: `SResultsShort` again for each
(`measure_beats.py --cut <cut> --scene SResultsShort --chunk-frames 30`), `seams` for the short cut, then
`assemble` for both, with `media` for the explainer. Done the same day: the short cut passed `seams`, the
explainer's only `JUMP` was that count-up again, both were assembled, and every subtitle of the explainer
is clear of the picture. `docs/media/` holds the explainer of 5 Dec, and the deck's still
(`pitch/slides/explainer_still.png`) was taken again with its command in `pitch/slides/README.md`. The silent
loop and the poster now end at the verdict, before the guard beat (`preview_window()` in `build.py`): the
scene draws the guard card on an empty screen, without the SIMULATED tag, and the first poster of 5 Dec was
that card. The guard card itself stood without the tag; `Timed.clear_keep_tag()` now clears a beat but
keeps the tag (a test fails on any scene that fades out every mobject), so `S03Idea` beat 5 is rendered again.

**Cold text cache (VIDEOFIX probes, 4 Dec):** in a fresh checkout or worktree, `build/<cut>/media/<quality>/texts/`
is empty and every Text is laid out by Pango again. A probe of `SIdeaShort` beats 1-2 at `240p` in such a
worktree was stopped at the floor in its first chunk without drawing a frame. Run again after the main
checkout's cached SVGs of that quality were copied in, with the same code, every chunk of both beats drew
its frames, each process peaking near `1.4` GB, free space staying above `10` GB; the count-ups were clean
and `seams` passed. The first full-HD run of the same evening stopped the same way in `SIdeaShort` beat 2
chunk 0: the `1080p` cache held only the texts of the chunks before it, while the `240p` cache held them
all. Since then the build copies every cached SVG of the other cuts and qualities into the cache of the
one it renders before every chunk (README, "Rendering in chunks"). It cannot help in a fresh checkout,
whose `video/build/` is empty: render from the main checkout, or copy its non-empty SVGs of
`media/<quality>/texts/` across first.

Notes on the steps:
- The short cut's voice (`build/short/audio/`, `durations.json`, `cues.json`) exists in the main checkout
  from the WP-10 run; rerun `$V video/build.py --cut short voice` first only if `video/cuts.py` SHORT changed.
- Step 3 `cards` runs the whole `pytest -q`, `check_numbers` and `check_tables`: schedule it as its own heavy
  job, after the restamp, so the closing card quotes the final counts.
- `console` and `fallback` start Streamlit on a local port and write `ui/operator_log.jsonl` (they reset the
  session first). The file is git-ignored; keep a copy if the take must be audited. They stop if the approval
  is not flagged as fast.
- The `.srt` comes out of `assemble` (`srt()`); there is no separate subtitle render. The English subtitles
  are the narration text itself; a cue longer than `56` characters becomes two lines, broken at the space
  that makes the longer line shortest. To re-burn after a text fix:
  `$V video/build.py --cut short subtitles`.
- Explainer cut (`docs/media/` copies rebuilt 5 Dec, above): rebuild if the narration of `cuts.py`
  EXPLAINER or a scene it uses changes: `$V video/build.py --cut explainer fonts voice`, then
  `$SHAHID_PY video/measure_beats.py --cut explainer --chunk-frames 30`, `seams` (expect the one count-up
  `JUMP` in `S03Idea`; check it by eye), then `$V video/build.py --cut explainer assemble media`, which also
  rewrites `docs/media/`. Check its frames and subtitles, take the deck's still again, then a documents gate.
- After the numbers change (restamp), re-read the numbers on screen against their ledger rows
  (`video/STORYBOARD.md` traces each one), then repeat the voice and the scenes (they carry the numbers).
- After any interrupted render, empty cached SVGs under `media/<quality>/texts/` break the next run with
  `ParseError`; the build deletes them before every chunk and after a stopped one.

## What the open decisions change

- **D6, voice** (text-to-speech or a recorded human). Local Kokoro is built in, free and rebuildable by one
  command. A human voice replaces step 1 only: record one WAV per scene to `build/<cut>/audio/<scene>.wav`
  (24 kHz mono), and write `durations.json` and `cues.json` from the real beat lengths; this needs a small
  importer in `build.py`, not written. Every narration edit then means a re-recording, so freeze the text first
  (after G3). Pronunciations in `SAY` (narration.py) and `tts.py` become the speaker's script notes.
- **D7, length and file limits.** The short cut is 2:55 (the render of 4 Dec; about 17 MB with or without
  burnt subtitles) against the 3:00 ceiling in `cuts.py` (a working assumption, not an organiser limit), the
  summary cut 4:51 (estimated before the v1.2 beats; the build prints the real length). If the organisers allow less, trim `cuts.py` SHORT (drop whole beats, then shorten sentences) and rerun steps 1-4;
  if they cap the file size, lower the encode quality in `assemble()` (`-crf 18`) and `burn()`, or raise it for
  quality, then re-run `assemble` or `subtitles` only (steps 4 or 6). Record the final length and size in
  `video/README.md` once measured.
