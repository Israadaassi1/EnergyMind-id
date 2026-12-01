"""Protocol 8 sharing proof of concept (SIMULATED): the stored result keeps the numbers the documents cite (P2D-10). Fast."""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parents[1] / "results" / "p8" / "shared.json").read_text())


def test_one_day_coverage_cited_in_documents():
    u = R["urban6"]
    assert round(u["local_1"]["coverage90"], 3) == 0.978
    assert round(u["shared_1"]["coverage90"], 3) == 0.96
    assert round(u["oracle"]["coverage90"], 3) == 0.964
    assert (u["local_1"]["outage_verdicts"], u["shared_1"]["outage_verdicts"]) == (4, 9)


def test_h8_verdict_and_label():
    assert R["h8"]["verdict"] == "supported"
    assert "not confirmatory" in R["label"]
