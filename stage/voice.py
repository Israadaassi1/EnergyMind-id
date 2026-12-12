"""The opening film's voice-over, made once with ElevenLabs and embedded in the page (the page itself calls nothing).

  python stage/voice.py voices                    list soft American female voices (name, description, preview link)
  python stage/voice.py take --voice ID [...]     one take per voice in stage/takes/ (untracked), to listen to
  python stage/voice.py master stage/takes/X.mp3  a louder, clearer, slightly higher copy of a take (needs ffmpeg, no key)
  python stage/voice.py use stage/takes/X.mp3     choose a take: writes stage/media/intro_voice.mp3 and .json

The API key comes from the ELEVENLABS_API_KEY environment variable, or from the untracked file stage/.elevenlabs_key.
It is sent to api.elevenlabs.io only and never printed. The text sent is LINES below and nothing else. The voice is
synthetic, and the documents say so (stage/README.md).
"""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
API = "https://api.elevenlabs.io"
MODEL = "eleven_v4"  # reads Arabic script inside an English text, and returns the time of every character
# The name is the Arabic word for "witness", SHAA-hid: a long first vowel, then a short i. With the lengths the other
# way round it is another word (sha-HEED, martyr). Phonemes (IPA between slashes) came out as either of the two, take
# by take, so the name is sent in Arabic script with its vowel marks, closed on the d (sukun) as at the end of an Arabic
# phrase. Inside a sentence a comma follows it, or it runs into the English word after it. Listen to every take.
NAME = "شَاهِدْ"
# One line per caption of src/film.js (CAPTIONS), in the same words, then the title. tests/test_stage_voice.py holds
# the two together.
LINES = [
    "A smart city listens to its meters.",
    "Every home reports every fifteen minutes.",
    "A street goes silent. Power lost, or only data?",
    "Each cause leaves its own trace at the transformer.",
    "Its transformer meter still counts the energy.",
    "SHAHID weighs the evidence. It never sends a crew.",
    "SHAHID. The witness.",
]
LOUDNESS = -16  # LUFS, the usual level of speech on the web
DELIVERY = "[warm, soft, smooth, flowing, unhurried] "


def key():
    f = HERE / ".elevenlabs_key"
    k = os.environ.get("ELEVENLABS_API_KEY") or (f.read_text(encoding="utf8") if f.exists() else "")
    if not k.strip():
        sys.exit("no API key: set ELEVENLABS_API_KEY, or put the key in stage/.elevenlabs_key (untracked)")
    return k.strip()


def call(path, body=None, **query):
    url = f"{API}{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    req = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode("utf8"),
                                 headers={"xi-api-key": key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs answered {e.code} on {path}: {e.read().decode('utf8', 'replace')[:400]}")


def spoken():
    return [s.replace("SHAHID ", NAME + ", ").replace("SHAHID", NAME) for s in LINES]


def line_times(alignment):
    """[start, end] in seconds of each line, from the character times."""
    ch, a, b = (alignment[k] for k in ("characters", "character_start_times_seconds", "character_end_times_seconds"))
    text, at, out = "".join(ch), 0, []
    owner = [i for i, c in enumerate(ch) for _ in c]  # text position -> entry
    for s in spoken():
        i = text.find(s, at)
        if i < 0:
            sys.exit(f"the returned timing does not contain the line {s!r}; it reads: {text!r}")
        at = i + len(s)
        out.append([round(a[owner[i]], 3), round(b[owner[at - 1]], 3)])
    return out


def voices():
    seen = set()
    own = call("/v2/voices", page_size=100, gender="female", accent="american")["voices"]
    lib = call("/v1/shared-voices", page_size=40, gender="female", accent="american", language="en",
               use_cases="narrative_story", sort="usage_character_count_1y")["voices"]
    for v in own + lib:
        if v["voice_id"] in seen:
            continue
        seen.add(v["voice_id"])
        lab = v.get("labels") or v
        print(f"{v['voice_id']}  {v['name']}  [{lab.get('age', '')}, {lab.get('descriptive', '')}]"
              f"\n    {(v.get('description') or '').strip()[:170]}\n    {v.get('preview_url')}")


def take(voice, seed, stability):
    text = DELIVERY + "\n\n".join(spoken())
    r = call(f"/v1/text-to-speech/{urllib.parse.quote(voice, safe='')}/with-timestamps", output_format="mp3_44100_128", body={
        "text": text, "model_id": MODEL, "seed": seed, "voice_settings": {"stability": stability}})
    mp3 = base64.b64decode(r["audio_base64"])
    out = HERE / "takes" / f"{re.sub(r'[^A-Za-z0-9]', '', voice)}_{seed}.mp3"
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(mp3)
    (out.parent / f"{out.stem}.raw.json").write_text(json.dumps({k: r.get(k) for k in ("alignment", "normalized_alignment")},
                                                                ensure_ascii=False), encoding="utf8")
    meta = {"service": "ElevenLabs text to speech (synthetic voice)", "model": MODEL, "voice_id": voice, "seed": seed,
            "stability": stability, "text": text, "lines": line_times(r["alignment"]),
            "sha256": hashlib.sha256(mp3).hexdigest()}
    out.with_suffix(".json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")
    print(f"{out}  {meta['lines'][-1][1]:.1f} s")


def master(path, semitones):
    """The service has no pitch or volume control for this model and returns a quiet file (about -25 LUFS). Raises the pitch
    with the voice's own colour kept (formants), evens out the level, lifts the clear range of speech, and brings the
    whole to LOUDNESS. The timing does not change, so the line times stay valid."""
    meta = json.loads(path.with_suffix(".json").read_text(encoding="utf8"))
    if "processing" in meta or hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
        sys.exit(f"{path} is not a take as the service returned it")
    chain = (f"rubberband=pitch={2 ** (semitones / 12):.5f}:formant=preserved:pitchq=quality,highpass=f=80,"
             "acompressor=threshold=-30dB:ratio=3:attack=8:release=140:knee=6,equalizer=f=3200:t=q:w=0.9:g=3")
    run = lambda *a: subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", str(path), *a],
                                    capture_output=True, text=True, check=True).stderr
    level = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", run("-af", chain + ",ebur128", "-f", "null", "-"))[-1])
    chain += f",volume={LOUDNESS - level:.1f}dB,alimiter=limit=0.8:level=disabled"
    out = path.with_name(f"{path.stem}_up{semitones:g}.mp3")
    run("-af", chain, "-ar", "44100", "-b:a", "128k", "-map_metadata", "-1", str(out))
    meta["processing"] = {"source_sha256": meta["sha256"], "ffmpeg": chain}
    meta["sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix(".json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")
    print(out)


def use(path):
    (HERE / "media").mkdir(exist_ok=True)
    for ext in (".mp3", ".json"):
        shutil.copyfile(path.with_suffix(ext), HERE / "media" / f"intro_voice{ext}")
    print("stage/media/intro_voice.mp3 and .json written; rebuild with: node stage/build.mjs")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("voices")
    t = s.add_parser("take")
    t.add_argument("--voice", nargs="+", required=True)
    t.add_argument("--seed", type=int, nargs="+", default=[1])
    t.add_argument("--stability", type=float, default=0.7)
    m = s.add_parser("master")
    m.add_argument("take", type=Path)
    m.add_argument("--semitones", type=float, default=1.5)
    s.add_parser("use").add_argument("take", type=Path)
    o = p.parse_args()
    sys.stdout.reconfigure(encoding="utf8")
    if o.cmd == "voices":
        voices()
    elif o.cmd == "take":
        for v in o.voice:
            for n in o.seed:
                take(v, n, o.stability)
    elif o.cmd == "master":
        master(o.take, o.semitones)
    else:
        use(o.take)
