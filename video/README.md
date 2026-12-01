# Videos

Three cuts, each rebuilt from source by one command: Full HD, 30 fps, H.264 + AAC, −16 LUFS, with
subtitles. Everything shown is SIMULATED; [STORYBOARD.md](STORYBOARD.md) traces every number.

| Cut | Length | Command (from the repository root) |
|---|---|---|
| explainer: hook, the idea, one results card, close; no console | 88 s | `video/.venv/Scripts/python video/build.py --cut explainer` |
| short: the pitching demo, with the console | 2:54 | `video/.venv/Scripts/python video/build.py --cut short` |
| summary: the full demo | 4:51 | `video/.venv/Scripts/python video/build.py` |

The lengths above were measured on earlier text; the narration has since grown (summary 947 words, short 403, explainer 217; the summary is about 6:19 of speech at 2.5 words/s, an estimate). The voice run (WP-10) re-measures all three.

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
4. scenes: renders [scenes/](scenes/), each beat as long as its narration. An animation that outruns its
   narration stops the build.
5. console (short and summary): records the `showcase` replay at Full HD, page only, with SIMULATED
   and CONSTRUCTED DEMONSTRATION DAY chips. It stops if the approval is not flagged as fast, since the
   caption says it is.
6. assemble: crossfades the scenes, normalises loudness in two passes, and writes and burns in the
   subtitles.
7. media (explainer only): writes the files in `docs/media/`.

Extra steps: `preview` renders the scenes at low resolution; `subtitles` re-burns the subtitles.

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
- ffmpeg on PATH: `winget install Gyan.FFmpeg`.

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
| [test_build_cards.py](test_build_cards.py) | fast test of the protocol-registration picker (tmp git repo) |
| [QUEUE.md](QUEUE.md) | the heavy steps in order for the compute queue, with estimates; what D6 and D7 change |
| [CREDITS.md](CREDITS.md) | tools, fonts, voice and data with their licences |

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
