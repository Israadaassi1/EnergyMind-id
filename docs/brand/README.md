# README artwork

The banners of the repository's [README](../../README.md). Hand-drawn SVG in the palette and logo of the offline web
demo (`ui/web/style.css`, `ui/web/template.html`); GitHub shows them as images, so they use system fonts and CSS or SVG
animation only (no script, no external resource), and they stand still for a reader who asks for reduced motion.

| File | Shows |
|---|---|
| `banner.svg` | the street of homes, a group of smart meters going silent, energy still flowing, the transformer meter as the witness |
| `energy_balance.svg` | the energy balance R against M, and the three answers: power lost, only data lost, SHAHID abstains |
| `pipeline.svg` | the eight stages of the pipeline and their modules in `shahid/`, the evaluation-only labels, the person who dispatches every crew |
| `footer.svg` | the closing strip of the README |

They carry no measured number: bar heights in `energy_balance.svg` are an illustration, and the file says so. Every
result stays in the README's text, where `python -m shahid.check_numbers` checks it against the claims ledger. Each
image is labelled SIMULATED.
