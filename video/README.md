# Videos

Three cuts, each rebuilt from source by one command: Full HD, 30 fps, H.264 + AAC, −16 LUFS, with
subtitles. Everything shown is SIMULATED; [STORYBOARD.md](STORYBOARD.md) traces every number.

| Cut | Length | Command (from the repository root) |
|---|---|---|
| explainer: hook, the idea, the results and policy v1.2 cards, close; no console | rebuilt 5 Dec | `video/.venv/Scripts/python video/build.py --cut explainer` |
| short: the pitching demo, with the console | 2:55 (rendered 4 Dec) | `video/.venv/Scripts/python video/build.py --cut short` |
| summary: the full demo | 4:51 | `video/.venv/Scripts/python video/build.py` |

The short cut's length is the render of 4 Dec (`ffprobe` of `build/shahid_demo_short.mp4`). The explainer was rebuilt on 5 Dec from the current narration; its new length is not quoted, since it came after the number freeze (`ffprobe` of `docs/media/shahid_explainer.mp4` gives it). The summary's was measured on earlier text; the narration has since grown (summary 947 words, short 403, explainer 217; the summary is about 6:19 of speech at 2.5 words/s, an estimate). The voice run (WP-10) re-measures it.

**The submitted demo video** (the team lead's decision D5, 8 Dec, `DECISIONS.md` W9) is the short cut with
subtitles, `video/build/shahid_demo_short_subtitled.mp4`, assembled again on 5 Dec with the items-card fix
(same length), sha256 `5afdfffdedceb96dff180e09e4fc074782117203e9b5c0496c2949ffe31970b3` (the copy in the
team lead's video backup has the same hash). It is uploaded with the submission and not committed, like the
report and deck PDFs (D6). Checked on 8 Dec at one frame per second: every frame carries SIMULATED (the scene
tag, the console's header chip, or the closing card's footer line). The guard card drawn without the tag
(GUARDTAG: fixed in the code on 12 Dec, not rendered again) is in the explainer and the summary, not in this cut. The summary cut also shows two numbers of the
reporting-interval study (CAD-4), withdrawn under D2 because the code that produced them is lost: it is not shown as it
stands. The short cut and the explainer show none of them.

**The 3-minute cut** (task DEMO3, 10 Dec; not the submitted video unless the team lead replaces D5) is built
differently: a scripted walk records the real console (`video/demo3/capture.py`), and HyperFrames composes the
take with motion graphics, burned-in captions tagged G1 to G4 and recorded UI sounds (`video/demo3/build_hf.py`,
project `video/demo3/hf/`). [demo3/SHOTLIST.md](demo3/SHOTLIST.md) is its script, shot list and caption sheet,
with every value's source. Render of 10 Dec: `video/build/demo3/shahid_demo_3min.mp4`, 2:50, −16.0 LUFS,
sha256 `74d2b944cf7e12c7adb4e88727d072af3c7e18d48cbc92b65e478f421f1e8bc4`; every frame at one per second carries
the SIMULATED chip. Shot 7c alone, 20 s and silent, for the deck: `video/build/demo3/shahid_compare_20s_silent.mp4`
(project `video/demo3/hf-deck/`). Neither file is committed (D6).

**The voiced 3-minute cut** (10 Dec, evening; asked for after the silent cut, not the submitted video unless the
team lead replaces D5): the same picture with a synthetic narrator, ElevenLabs voice Lily (model `eleven_v4`),
25 lines in `video/demo3/narration3.py`, each starting on its beat; the captions are the spoken words.
`video/demo3/voiceover.py` makes the takes (it needs an ElevenLabs key, read from the environment or a named file,
never stored), and `build_hf.py` places them (`--silent` rebuilds the silent cut, unchanged). Render of 10 Dec:
`video/build/demo3/shahid_demo_3min_vo.mp4`, 2:50, −16.0 LUFS, sha256
`fba78a1f27a6610df36b10a4ac30afc1edddac548e284ceded9e907942369b6d`; the SIMULATED chip on every frame at one per
second. Its narration sheet, with each line's source, is section 5 of [demo3/SHOTLIST.md](demo3/SHOTLIST.md). Not
committed (D6).

[cuts.py](cuts.py) defines the cuts. Each writes `<name>.mp4`, `<name>_subtitled.mp4` and `<name>.srt`
to `video/build/` (not tracked). The explainer also writes [docs/media/](../docs/media/): the subtitled
video at 720p, a silent preview loop and a poster frame.

## Steps

Steps run in order, or alone: `build.py --cut short scenes assemble`.

1. fonts: downloads Inter and JetBrains Mono (SIL OFL 1.1) into `build/fonts/`.
2. voice: reads the narration and writes one WAV per scene, the beat lengths and the subtitle timings.
3. cards (summary only): runs `pytest`, `shahid.check_numbers` and `shahid.check_tables` and reads the
   registration commit of protocols 00, 05, 11 and 14 (the first commit that added each file; no author shown)
   for the closing scene. It stops with a message if none is found. A failing check stops the build.
4. scenes: renders [scenes/](scenes/) in chunks (below), each beat as long as its narration, then joins
   the chunks of every scene end to end. An animation that outruns its narration stops the build.
5. console (short and summary): records the `showcase` replay at Full HD, page only, with SIMULATED
   and CONSTRUCTED DEMONSTRATION DAY chips. It stops if the approval is not flagged as fast, since the
   caption says it is.
6. assemble: crossfades the scenes, normalises loudness in two passes, and writes and burns in the
   subtitles.
7. media (explainer only): writes the files in `docs/media/`.

Extra steps: `preview` renders the scenes at `480p`; `join` re-joins the chunks already rendered;
`subtitles` re-burns the subtitles; `fallback` records the silent console capture on its own (below);
`overlays` draws the console's chips and captions again over the kept takes (`console_body.mp4`, with the
times the take wrote to `console_marks.json`): the cut's own and its silent fallback (`build/<cut>/fallback/`,
copied again to the fallback file), whichever has its marks, so a fix to them needs no new walk through the
console. The
fast-approval caption ends where the tamper test starts: the opened copy of the log fills the part of the
Audit view it covers.

Options: `--cut NAME`; `--quality 1080p` (default) or `720p` (also `480p` and `240p`, previews), which
changes only the render size of the scenes and the size of the assembled cut (the frame rate stays the
same; a cut that is not Full HD is written as `<name>_720p.mp4`); `--chunk-frames N`, the frames one
Manim process draws.

## Rendering in chunks

A Manim scene's native memory grows for as long as it draws, on every Manim stack tried, and is released
only when the process ends; free space on C: falls with it (measured on this laptop, 2 Dec). One process
per narration beat is still too long for some beats: a single beat of `SIdeaShort` reached the free-space
floor at `240p` ([QUEUE.md](QUEUE.md), "Known risk"). So no process draws more than a fixed number of
frames:

- Each Manim process draws at most `--chunk-frames` frames of one beat (`build.py` `CHUNK`), starting at
  a play boundary. Everything before it replays through Manim's skip path: no frame is written, every
  animation ends in its final state, so the picture at the cut is the one a single long render would show
  (in a diagnostic run the replay held its own memory level while it replayed; the watcher's figure for
  that run was higher, not yet explained). This is not `manim -n`: the scene keeps its own frame counter
  by Manim's frame rule and sets the clock from it after every play, drawn or replayed, so every process
  has the same clock. The flow dots and the section title read their phase from that clock.
- A beat's closing wait is issued in pieces, so a chunk can end inside it. Every beat ends on a fixed
  frame mark (the cumulative beat lengths), so the voice cannot drift from the picture.
- The process writes the frames it drew and where it stopped beside its clip
  (`build/<cut>/scenes/<quality>/<Scene>_b<beat>_c<chunk>.json`); the next process starts there.
- `join` checks that the chunks follow each other with no gap and no overlap and that every beat ends on its
  mark, then joins them with the ffmpeg concat demuxer (stream copy when every clip has the same stream
  parameters, else one re-encode). No crossfade inside a scene; the crossfades between scenes stay.
- The guard holds per chunk (an `OVERRUN` line stops the build) and per scene (the join checks the frame
  marks).
- No updater builds a Text. A label that changes every frame (the M and R bar numbers, the evidence
  strength, the R marker's label) is a `LiveText` ([scenes/glyphs.py](scenes/glyphs.py), `style.py`): the
  glyphs of its characters are built once, measured from Pango's own layout of each character between two
  zeros, and per frame the label only picks pre-built glyphs and moves them. The string comes from the same
  formatter as before (`two_dp`, `pshow`, `r_label`), so the numbers, their rounding and the font are
  unchanged; spacing between characters follows the font's advances rather than a whole-string layout.
  A play's text no longer grows with its frame count; whether that removes the memory growth is what the
  first probe of [QUEUE.md](QUEUE.md) checks.
  A glyph the label drops is made transparent as well as removed, and a glyph taken back from the pool gets
  its opacity again: during a play Manim keeps drawing every mobject it listed when the play began, so a
  glyph only removed from the group stayed on screen until the play ended. That drew stray digits over every
  count-up (the `240p` render of 4 Dec showed ">00.5909..9" where the label read "> 0.999", and a chunk that
  started after the play showed the clean label, so `seams` flagged the cut). `test_livetext.py` checks the
  opacities; a one-play render of the count-up with and without the change shows the same difference.
- `seams` compares the last frame of each chunk with the first of the next. A cut passes when it changes
  no more than twice as much as the two frames before it, when the picture is still, or when fewer than
  `0.1` % of its pixels change by more than `64` grey levels (keyframe noise; `build.py` `seam_check`). That
  last rule makes it blind to a fault smaller than that share, such as one stray digit of the smallest
  label: it is a backstop, not a proof; look at the frames of any cut that matters.
- Before every chunk the build copies into the cache of its own quality (`build/<cut>/media/<quality>/texts/`)
  every non-empty SVG another cut or quality has cached (`build.py` `share_texts`). Manim names a cached text
  by a hash of the string and its settings, not the render size, so the same name is the same text. A text
  that is not cached is laid out by Pango again, and with an empty cache a chunk's process grew until the
  free-space floor stopped it before it drew a frame ([QUEUE.md](QUEUE.md), "Cold text cache").

### Memory measurement

[measure_beats.py](measure_beats.py) runs every chunk as a subprocess, samples its private bytes and resident
set (psutil, with its child processes) and the free space of C: every half second, and stops the chunk when
free space falls under the floor (`6 GB` by default, `--floor-gb`). It appends one record per chunk to
`build/<cut>/beat_memory.json` (the summary cut: `build/beat_memory.json`): frames drawn (also for a
stopped chunk), peak and start memory, growth rate, approximate memory per frame drawn, wall time, render
speed, the lowest free space. That file is the evidence that no process grows without bound; this README
quotes no figure from it. Run it with the project environment (it has psutil); Manim runs in the video
environment (`--video-py`, or `SHAHID_VIDEO_PY`). The build's own `scenes` step uses the same watcher: in an
environment without psutil the floor still holds and the memory fields are empty.

```
$SHAHID_PY video/measure_beats.py --cut short                       # every chunk of the cut, then the join
$SHAHID_PY video/measure_beats.py --cut short --quality 240p --scene SIdeaShort --beat 1 --max-chunks 2   # a probe
```

### Silent console fallback

`build.py --cut short fallback` records the console capture on its own: no voice, no Manim scenes. It runs
the console step's walk (Streamlit from the project environment, Chromium from the video environment) with
its chips and captions and no sound, paced by the voice's beat lengths when the voice step ran, otherwise by
the narration's words. It writes `build/shahid_console_fallback.mp4`, the recorded fallback for the live demo (the summary cut:
`shahid_console_fallback_summary.mp4`) and works in `build/<cut>/fallback/`, so the cut's own `console.mp4`
is untouched. Like the console step, it writes `ui/operator_log.jsonl` (git-ignored). The walk finds each
queue row from its grid's box and waits for that item's card, and it types the reason the console requires
before it escalates. It stops, naming the step, if a card does not open, the Present toggle does not switch
on, the approval is not flagged as fast, or the escalation is missing from the log. The warm-up page loads both scenarios, so the guard step's reopen
is quick; from the guard step on, the overlay drops the CONSTRUCTED DEMONSTRATION DAY chip and the fast-approval
caption (feeder_outage is not the constructed day). `SHAHID_WALK_TRACE=1` prints the time of each click, card and
hover from the walk's start, to fit the steps to the beats (a step longer than its beat prints `overran`).

## Environments

- Project environment `.venv` (console and checks): `py -3.11 -m venv .venv`, then
  `pip install -r requirements.lock -r requirements-dev.txt streamlit==1.65.0`.
- Video environment `video/.venv` (Python 3.11, from the pinned `requirements.lock`; large: the Kokoro model
  goes to the Hugging Face cache and Chromium inside `video/.venv`). With uv:
  `uv venv video/.venv --python 3.11`, then
  `uv pip install --python video/.venv/Scripts/python.exe --extra-index-url https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match -r video/requirements.lock`,
  then `PLAYWRIGHT_BROWSERS_PATH=0 video/.venv/Scripts/python -m playwright install chromium`
  (`build.py` sets the same variable, so the console step finds it).
  The lock pins the CPU PyTorch wheel and `en_core_web_sm` 3.8.0 (a URL line).
- ffmpeg and ffprobe on PATH: `winget install Gyan.FFmpeg`.
- A video environment elsewhere (another checkout): set `SHAHID_VIDEO_PY` to its interpreter for
  `measure_beats.py`; `build.py` itself runs Manim with the interpreter that runs it.

Versions: every package of the video environment is pinned in `requirements.lock` (Manim CE, Kokoro with
its model Kokoro-82M, PyTorch CPU, Playwright with Chromium, spaCy with en_core_web_sm); ffmpeg and Streamlit
are as in the setup above and the project `requirements.lock`.

The build needs no TeX: every symbol is Unicode text.

## Files

| File | Role |
|---|---|
| [STORYBOARD.md](STORYBOARD.md) | scenes, visuals, narration, the source of every number, style sheet |
| [narration.py](narration.py) | the summary narration per beat |
| [cuts.py](cuts.py) | the cuts: narration of the short and explainer cuts, scenes, console steps, voice speed |
| [tts.py](tts.py) | the text-to-speech wrapper and pronunciation fixes |
| [scenes/](scenes/) | one scene per storyboard scene; `short.py` holds the condensed scenes, `style.py` the palette, timing and shared drawings |
| [build.py](build.py) | the build |
| [scenes/glyphs.py](scenes/glyphs.py) | formatters, alphabets and glyph layout of the labels that change every frame (no Manim import) |
| [scenes/beats.py](scenes/beats.py) | frame marks, Manim's frame rule, the chunk window and the guard (no Manim import) |
| [measure_beats.py](measure_beats.py) | renders the chunks under the memory and free-space watcher; `beat_memory.json` |
| [test_glyphs.py](test_glyphs.py) | no updater builds a Text (scan of every scene file); the glyph labels show the old strings |
| [test_console_walk.py](test_console_walk.py) | the console walk against the current console: the queues it clicks are console tabs, its rows and onsets are where the replay puts them, the texts it hovers are on that card, the escalation reason is accepted |
| [test_beats.py](test_beats.py) | fast tests of the chunked render, the join, the quality switch, the watcher, the shared text cache, the fallback, the explainer's loop window, and that no scene clears the SIMULATED tag (no render) |
| [test_layout.py](test_layout.py) | every scene header ends `TAG_GAP` before the SIMULATED tag; only a header that would not fit is scaled, and by under a tenth; the items card (policy v1.2) keeps inside the margins, its bars start together, no text crosses the dashed promise line, and its note stays above the short cut's footnote (needs Manim and the fonts: run it directly with the video environment, `$V video/test_layout.py`) |
| [test_seams.py](test_seams.py) | the seams check on synthetic frames: a still, keyframe noise on text edges and a moving picture pass, stray glyphs fail (no render) |
| [test_livetext.py](test_livetext.py) | a glyph `LiveText` drops is transparent, one taken back is visible again (needs Manim: skipped under the project environment; run it directly with the video environment, `$V video/test_livetext.py`) |
| [test_build_cards.py](test_build_cards.py) | fast test of the protocol-registration picker (tmp git repo) |
| [QUEUE.md](QUEUE.md) | the heavy steps in order for the compute queue, with estimates; what D6 and D7 change |
| [CREDITS.md](CREDITS.md) | tools, fonts, voice and data with their licences |

Fast tests (no render; the project environment, since the video environment has no pytest):
`$SHAHID_PY -m pytest -q video/test_beats.py video/test_glyphs.py video/test_build_cards.py video/test_console_walk.py video/test_seams.py`;
with Manim: `$V video/test_livetext.py` and `$V video/test_layout.py`.

## Console walk and figure

[console_walk.py](console_walk.py) drives the console (Playwright, the video environment's Chromium) on a copy
of `HEAD` in a temporary folder, so the checkout's `ui/operator_log.jsonl` is never touched. SIMULATED replay.

```
video/.venv/Scripts/python video/console_walk.py --runs 5    # one warm-up run (discarded), then 5 runs
video/.venv/Scripts/python video/console_walk.py --figure    # rewrites docs/figures/console_situation.png
```

The walk is detect, explain, escalate (`feeder_outage` 10:45), wait and re-check (`concentrator_comms` 15:00 and
23:45), operator override with a reason, Audit view with "Verify chain". It prints one JSON line per run and,
per step, "identical" or "DIFFER" across the runs; exit 0 only if every run has no browser error or exception,
the chain verifies, the override is logged, and every step is identical. Run-dependent values (chain chip, hash
heads, wall-clock times, the log table) are masked and their meaning asserted. `--figure` captures the
`showcase` Situation view twice and stops unless the two captures are byte-identical.
