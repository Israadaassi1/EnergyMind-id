# Video: heavy steps for the compute queue

Internal build runbook, not a judge-facing document. All times below are estimates.

For the orchestrator's one-at-a-time compute queue. Nothing here was run for this note: all times are
**estimates, not measurements** (the first run replaces them). Run from the repository root, with
`SHAHID_WORKERS=2`, one step at a time, and not beside the restamp. Set once:

```
export SHAHID_PY="<main checkout>/.venv/Scripts/python.exe" PYTHONIOENCODING=utf8 SHAHID_WORKERS=2
V=video/.venv/Scripts/python
```

Output folders: the summary cut works in `video/build/`, any other cut in `video/build/<cut>/`; nothing
under `video/build/` is tracked. Order matters: `console` reads the beat lengths that `voice` writes,
`assemble` needs all of them.

| # | Command | Estimate | Output |
|---|---|---|---|
| 0 | `$V video/build.py fonts` (once; needs network) | 1 min | `build/fonts/` |
| 1 | `$V video/build.py --cut short voice` | 5-10 min (Kokoro on CPU, about 3 min of speech) | `build/short/audio/<scene>.wav`, `durations.json`, `cues.json` |
| 2 | `$V video/build.py --cut short scenes` | 30-60 min (Manim, Full HD, 5 scenes) | `build/short/media/videos/...` |
| 3 | `$V video/build.py --cut short console` (after T02 merges) | 5 min (about 3 min of live replay, real time) | `build/short/console.mp4`, raw take in `build/short/console_raw/` |
| 4 | `$V video/build.py --cut short assemble` | 10-20 min (two ffmpeg encodes and the loudness pass) | `build/shahid_demo_short.mp4`, `_subtitled.mp4`, `.srt` |
| 5 | the summary cut, in one command: `$V video/build.py voice cards scenes console assemble` | 20 min voice, 60-120 min scenes, 8 min console, 30 min assemble | `build/shahid_demo.mp4`, `_subtitled.mp4`, `.srt` |
| 6 | `$V video/build.py --cut short subtitles` (only to re-burn after a text fix) | 5-10 min | `build/shahid_demo_short_subtitled.mp4` |

Notes on the steps:
- Step 5 `cards` runs the whole `pytest -q`, `check_numbers` and `check_tables` (about 4.5 min clean, 2.5 warm):
  schedule it as its own heavy job, and after the restamp, so the closing card quotes the final counts.
- `console` starts Streamlit on a local port and writes `ui/operator_log.jsonl` (it resets the session first). The file is
  git-ignored; keep a copy if the take must be audited. It stops if the approval is not flagged as fast.
- The `.srt` comes out of `assemble` (`srt()`); there is no separate subtitle render. The English subtitles are the
  narration text itself, wrapped at 56 characters.
- Explainer cut (88 s, existing `docs/media/` copies): only rebuild if the narration of S01 or S03 changed
  (`cuts.py` EXPLAINER and `narration.py` S01 and S03; this dispatch changed the guard sentence of S03 in the summary cut only).
  Command if needed: `$V video/build.py --cut explainer` (about 30 min), which also rewrites `docs/media/`.
- Recorded console fallback: the build has no separate step. Two options for a live-demo failure. (a) Use
  `console.mp4` of step 3 (page only, SIMULATED and CONSTRUCTED DEMONSTRATION DAY chips, no sound) as the silent
  fallback; copy it to `video/build/shahid_console_fallback.mp4`. (b) Play the finished short cut. Neither
  needs another run. A narrated fallback of the live script (`pitch/demo_script.md`) would need a new capture
  step: not written, ask first.
- After the numbers change (restamp), re-read 9.8, 4.3 and the cost figures: see `docs/process/ledger_pending/T10.md`,
  then repeat steps 1 to 5 (the voice and the scenes carry the numbers).

## What the open decisions change

- **D6, voice** (text-to-speech or a recorded human). Local Kokoro is built in, free and rebuildable by one
  command. A human voice replaces step 1 only: record one WAV per scene to `build/<cut>/audio/<scene>.wav`
  (24 kHz mono), and write `durations.json` and `cues.json` from the real beat lengths; this needs a small
  importer in `build.py`, not written. Every narration edit then means a re-recording, so freeze the text first
  (after G3). Pronunciations in `SAY` (narration.py) and `tts.py` become the speaker's script notes.
- **D7, length and file limits.** The short cut is 2:54 against the 3:00 ceiling in `cuts.py` (a working assumption, not an organiser limit), the
  summary cut 4:51 (estimated before the v1.2 beats; the build prints the real length). If the organisers allow less, trim `cuts.py` SHORT (drop whole beats, then shorten sentences) and rerun steps 1-4;
  if they cap the file size, lower the encode quality in `assemble()` (`-crf 18`) and `burn()`, or raise it for
  quality, then re-run `assemble` or `subtitles` only (steps 4 or 6). Record the final length and size in
  `docs/process/ledger_pending/T10.md` or the status file once measured.
