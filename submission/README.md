# Phase 2 submission

Everything a judge needs, in one folder. All results are SIMULATED on SimBench networks; there is no utility data.

| Deliverable | File | Source |
|---|---|---|
| Full project report (complete workflow, escalation logic, collective-defense design) | [Project_Report.pdf](Project_Report.pdf) | [../report/](../report/main.tex), Overleaf package in [latex/](latex/) |
| Research paper (IEEE conference format) | [Research_Paper.pdf](Research_Paper.pdf) | [../docs/paper/](../docs/paper/main.tex), Overleaf package in [latex/](latex/) |
| Presentation (5 minutes) | [Presentation.pdf](Presentation.pdf), [Presentation.pptx](Presentation.pptx) | |
| Presentation, 3D version (one offline HTML file: open it in a browser; N shows the speaker notes) | [SHAHID_Pitch_Deck.html](SHAHID_Pitch_Deck.html) | [pitch_deck_source/](pitch_deck_source/README.md) |
| Demo video (2:59, a tour of the 3D stage with live injection; synthetic voice by elevenlabs.io; SIMULATED) | [Demo_Video.mp4](Demo_Video.mp4) | [../stage/](../stage/README.md), [../video/](../video/README.md) |
| IEEE society membership (bonus) | [IEEE_Membership_Proof.jpg](IEEE_Membership_Proof.jpg) | also the last figure of the report |
| Solution code | [../shahid/](../shahid/) | |
| Trained models | [../models/](../models/MANIFEST.yaml) | |
| Application (operator console) | [../ui/](../ui/README.md) | |
| Dataset and how the anomalies were generated | [../dataset/](../dataset/), [../docs/anomaly_generation.md](../docs/anomaly_generation.md) | |

To check the results yourself, follow the 10-minute path in [../READ_ME_FIRST.md](../READ_ME_FIRST.md).
The research paper's experiments rerun with `scripts/paper_robust_balance.py` and `scripts/paper_robust_pool.py`
(protocol [17](../docs/process/protocols/17_robust_balance.md)); every number traces to
[../docs/CLAIMS_LEDGER.md](../docs/CLAIMS_LEDGER.md).
