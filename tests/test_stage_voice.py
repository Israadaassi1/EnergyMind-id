"""The opening film's voice-over (stage/voice.py): its words are the film's captions, and the recording is the one described."""
import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

STAGE = Path(__file__).resolve().parents[1] / "stage"
spec = importlib.util.spec_from_file_location("stage_voice", STAGE / "voice.py")
voice = importlib.util.module_from_spec(spec)
spec.loader.exec_module(voice)


def test_the_voice_says_the_captions():
    js = (STAGE / "src" / "film.js").read_text(encoding="utf8")
    block = js[js.index("export const CAPTIONS"):]
    caps = [c.replace("<br>", " ") for c in re.findall(r'\[[\d.]+, [\d.]+, "([^"]+)"\]', block[:block.index("];")])]
    title = re.search(r'id="film-title"><b>(.+?)</b><span>(.+?)</span>', (STAGE / "src" / "index.html").read_text(encoding="utf8"))
    assert voice.LINES == caps + [f"{title[1]}. {title[2].capitalize()}."]


def test_the_name_is_in_arabic_script_everywhere():
    # SHAA-hid (witness): sheen, alif (the long a), ha, dal. A ya before the dal would make it sha-HEED (martyr)
    letters = [c for c in voice.NAME if not "\u064b" <= c <= "\u0652"]  # without the vowel marks
    assert letters == ["\u0634", "\u0627", "\u0647", "\u062f"]
    assert "SHAHID" not in " ".join(voice.spoken())
    assert sum(s.count(voice.NAME) for s in voice.spoken()) == 2


def test_line_times_follow_the_characters():
    text = voice.DELIVERY + "\n\n".join(voice.spoken())
    n = range(len(text))
    got = voice.line_times({"characters": list(text), "character_start_times_seconds": [i / 10 for i in n],
                            "character_end_times_seconds": [(i + 1) / 10 for i in n]})
    for (a, b), s in zip(got, voice.spoken(), strict=True):
        assert text[round(a * 10):round(b * 10)] == s


def test_the_recording_is_the_one_described():
    mp3, meta = STAGE / "media" / "intro_voice.mp3", STAGE / "media" / "intro_voice.json"
    if not mp3.exists():
        pytest.skip("no recording yet: the film plays silent")
    m = json.loads(meta.read_text(encoding="utf8"))
    assert hashlib.sha256(mp3.read_bytes()).hexdigest() == m["sha256"]
    assert m["text"] == voice.DELIVERY + "\n\n".join(voice.spoken())
    assert len(m["processing"]["source_sha256"]) == 64 and "formant=preserved" in m["processing"]["ffmpeg"]  # from `master`
    flat = [t for line in m["lines"] for t in line]
    assert len(m["lines"]) == len(voice.LINES) and flat == sorted(flat)
