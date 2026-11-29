"""pitch/slides/build_pptx.py: every number in the pptx text and notes occurs in pitch/deck.md (the checked source).

The pptx tests need python-pptx (tools environment, see pitch/slides/README.md) and are skipped without it.
"""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DECK_MD = ROOT / "pitch" / "deck.md"
BUILD = ROOT / "pitch" / "slides" / "build_pptx.py"

NUM = re.compile(r"\d+(?:\.\d+)?")
ID_RE = re.compile(r"\b[A-Z]{1,4}\d*-(?=[A-Za-z0-9]*\d)[A-Za-z0-9]+\b")


def numbers(text):
    text = re.sub(r"`[^`]*`", " ", text)
    return set(NUM.findall(ID_RE.sub(" ", text)))


def test_deck_md_has_ten_slides_with_ledger_ids():
    text = DECK_MD.read_text(encoding="utf8")
    slides = re.findall(r"^## Slide (\d+)\. ", text, flags=re.M)
    assert slides == [str(i) for i in range(1, 11)]
    assert "BIZ-03" in ID_RE.findall(text) and "P11-01" in ID_RE.findall(text)


@pytest.fixture(scope="module")
def deck(tmp_path_factory):
    pytest.importorskip("pptx")
    spec = importlib.util.spec_from_file_location("build_pptx", BUILD)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["build_pptx"] = mod
    spec.loader.exec_module(mod)
    out = tmp_path_factory.mktemp("deck") / "deck.pptx"
    mod.build(out)
    from pptx import Presentation
    return Presentation(str(out))


def slide_texts(slide):
    parts = []
    for sh in slide.shapes:
        if sh.has_text_frame:
            parts.append(sh.text_frame.text)
        if getattr(sh, "has_table", False) and sh.has_table:
            parts += [c.text for r in sh.table.rows for c in r.cells]
    return "\n".join(parts), slide.notes_slide.notes_text_frame.text


def test_pptx_numbers_and_ids_come_from_deck_md(deck):
    source = DECK_MD.read_text(encoding="utf8")
    allowed, ids = numbers(source), set(ID_RE.findall(source))
    for i, slide in enumerate(deck.slides, 1):
        for label, t in zip(("slide", "notes"), slide_texts(slide)):
            bad = numbers(t) - allowed
            assert not bad, f"pptx slide {i} {label}: numbers not in deck.md: {sorted(bad)}"
            assert set(ID_RE.findall(t)) <= ids, f"pptx slide {i} {label}: ledger id not in deck.md"


def test_pptx_slides_are_labelled_simulated_with_footer(deck):
    assert len(deck.slides) == 11  # ten talk slides plus the demo slot
    for i, slide in enumerate(deck.slides, 1):
        body, _ = slide_texts(slide)
        assert "SIMULATED" in body and "No utility data." in body, f"slide {i}"
        assert "Ledger:" in slide_texts(slide)[1]


def test_ai_word_only_on_slide_four(deck):
    hits = [i for i, s in enumerate(deck.slides, 1) if re.search(r"\bAI\b", slide_texts(s)[0])]
    assert hits == [4]
