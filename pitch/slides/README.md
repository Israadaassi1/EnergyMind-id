# Pitch slides (Beamer), SIMULATED

`deck.tex` is the 5-minute deck as 11 Beamer frames: slides 1 to 6, the live-demo slot (3 min, see
`../demo_script.md`), then slides 7 to 10. Text and numbers mirror `../deck.md`, which is the source of
truth; change `deck.md` first, then this file. 16:9, white background, black text. Every frame carries the
footer "SIMULATED, SimBench networks. No utility data." Speaker notes are in `\note{}` (from
`../speaker_script.md`) and are not printed.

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
| 1 | `shahid_explainer_poster.png` | exists (`docs/media/`) |
| 3 | `shahid_explainer_still.png`: one frame of `docs/media/shahid_explainer.mp4` (R against M) | extract a still by hand; not yet made |
| 6 | `p11_before_after.png`: bars of real outages closed with no person, v1 against v1.2 | not yet made; name is a placeholder, to be produced by the restamp or a small plot script and renamed here |
| 4, 8 | drawn in TikZ inside `deck.tex` | no file |
| 2, 5, 7, 9, 10 | tables or text only | no file |
