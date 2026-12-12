# Figures

| File | Made by | Notes |
|---|---|---|
| `console_situation.png` | `video/.venv/Scripts/python video/console_walk.py --figure` (from the repository root) | Operator console, Situation view of the `showcase` replay at 1920x1080, SIMULATED chip visible; byte-identical on a second capture. Used by the report (Fig. 2), `docs/EXTENDED_REPORT.md` and the deck. |
| `robust_balance.pdf` | `python -I scripts/paper_robust_figure.py` (from the repository root) | Missed outages and coverage, version 1 against the robust balance, from `results/paper/robust_pooled.json`; SIMULATED (P17-01). Used by the report. |
| `web_demo.png` | `python -m shahid.web_demo screenshot`: headless Chrome or Edge, window 1440x1120, of `web/shahid_demo.html#day=feeder_outage_morning&t=27&g=5` (the page's deep link: day, replay interval, silent group) | Offline web demo, Watch a day view at the 06:00 feeder outage's decision, SIMULATED chip visible. Used by the README. |
