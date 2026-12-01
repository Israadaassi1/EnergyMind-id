# Pitch slides (PowerPoint and Beamer), SIMULATED

Two builds of the same 5-minute deck, both mirroring `../deck.md` (the source of truth, change it first):
`build_pptx.py` makes `deck.pptx` (the main deck, 11 slides: ten talk slides plus the demo slot, tagged
Project, Results, Impact); `deck.tex` is the Beamer PDF fallback. Neither output is committed (`.gitignore`).

## Build the PowerPoint

python-pptx and Pillow live in a tools environment outside the repo, never in `requirements*.lock`:

    python -m venv ../../../shahid-tools-venv   # any folder outside the repo
    <that venv>/Scripts/python -m pip install python-pptx Pillow pytest
    <that venv>/Scripts/python pitch/slides/build_pptx.py            # writes pitch/slides/deck.pptx

Titles, tables and ledger ids are read from `deck.md`; the speaker notes of each slide hold the paragraph of
`../speaker_script.md` and the slide's ledger ids. Figures: `docs/figures/console_situation.png` (slide 1) and
`explainer_still.png` (slide 3); the evidence-strength scale and the before and after bars are drawn as shapes
(the 0.03 ends of the scale are drawn wider than to scale so they stay visible). Every slide carries a
SIMULATED tag and the footer. `tests/test_deck.py` (run it with the tools venv) checks that every number and
ledger id in the pptx text and notes occurs in `deck.md`; without python-pptx it skips the pptx tests.
To get a PDF of the pptx, open it in PowerPoint or LibreOffice and export; the Beamer build below is the
checked PDF fallback.

## Beamer fallback (PDF)

`deck.tex` is the same deck as 11 Beamer frames: slides 1 to 6, the live-demo slot (3 min, see
`../demo_script.md`), then slides 7 to 10. Text and numbers mirror `../deck.md`, which is the source of
truth; change `deck.md` first, then this file. 16:9, white background, black text. Every frame carries the
footer "SIMULATED, SimBench networks. No utility data." Speaker notes are in `\note{}` (from
`../speaker_script.md`) and are not printed. `python -m shahid.check_numbers` checks every number in
`deck.tex` on every run (it is in the checker's document list).

## Build

From the repository root (needs `latexmk` and Beamer; no other packages beyond tikz, booktabs, tabularx):

    cd pitch/slides && latexmk -pdf -interaction=nonstopmode deck.tex

The PDF lands at `pitch/slides/deck.pdf`. Do not commit it. Build outputs (`*.aux`, `*.log`, ...) stay
local. To build in a scratch copy instead: `bash build_scratch.sh <scratch_dir>` (copies the figures that
exist; PDF in `<scratch_dir>/deck.pdf`).

A missing figure does not stop the build: `\fig{...}` prints a framed placeholder naming the file.

## Figures

| Slide | File (searched in results/figs, docs/figures, docs/media) | Made by |
|---|---|---|
| 1 | `console_situation.png` | exists (`docs/figures/`) |
| 3 | `explainer_still.png` (in `pitch/slides/`, committed): frame at 30 s of `docs/media/shahid_explainer.mp4`, the transformer meter as witness with bars M and R | `ffmpeg -ss 30 -i docs/media/shahid_explainer.mp4 -frames:v 1 -vf scale=1280:-1 pitch/slides/explainer_still.png` |
| 6 | drawn in TikZ in `deck.tex` (bars of real outages closed with no person: v1 0.9% to 1.8%, 24.1% under 10 kW load-shaped energy, v1.2 0; numbers from slide 6 of `deck.md`) | no file |
| 4, 8 | drawn in TikZ inside `deck.tex` | no file |
| 2, 5, 7, 9, 10 | tables or text only | no file |
