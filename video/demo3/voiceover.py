"""DEMO3 voice-over with ElevenLabs: one request per line of narration3.LINES.

Each request carries its neighbours' text (previous_text, next_text), so the voice keeps one prosody across the
film, and asks for character timings (the with-timestamps endpoint), so build_hf.py lands each line's first word
on its anchor and times the captions on the words. Writes, per line:
  voice/<id>.mp3               the raw take as ElevenLabs returned it (committed: a new request gives other audio)
  hf/assets/voice/<id>.mp3     the film's take: the raw one TEMPO faster, pitch kept
  voice/<id>.json              text, spoken text, voice, model, settings, raw and scaled character alignment,
                               duration, speech bounds (measured on the audio), hash
A line whose spoken text, voice, model and settings are unchanged is not requested again (--force redoes all);
--reprocess remakes the film's takes from the raw ones after a TEMPO change, without a request.

  set ELEVENLABS_API_KEY (or pass --key-file PATH), then:
  python video/demo3/voiceover.py --account              plan, characters used and left this period
  python video/demo3/voiceover.py --list                 female voices in the account, with their labels
  python video/demo3/voiceover.py --sample ID[,ID...]    the opening 26 s read by each voice -> build/demo3/voice_samples/
  python video/demo3/voiceover.py [--voice ID] [--model eleven_v4] [--only l03,l08] [--force]
The key is read from the environment or the named file only; it is never written or printed.
"""
import argparse, base64, hashlib, json, os, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

import narration3 as N

HERE = Path(__file__).resolve().parent
OUT_AUDIO = HERE / "hf" / "assets" / "voice"
OUT_META = HERE / "voice"
SAMPLES = HERE.parent / "build" / "demo3" / "voice_samples"
API = "https://api.elevenlabs.io"
VOICE = "pFZP5JQG7iQjIQuC4Bku"  # Lily (ElevenLabs premade), chosen 10 Dec from three samples; voice/voice.json records it
MODEL = "eleven_v4"
SETTINGS = {"stability": 0.5, "similarity_boost": 0.75}
FORMATS = ["mp3_44100_192", "mp3_44100_128"]
SEED = 1796
TEMPO = 1.06  # the film plays each take 6 % faster, pitch kept: Lily reads about 2.3 words a second


def key(path):
    k = Path(path).read_text(encoding="utf8").strip() if path else os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not k:
        sys.exit("[voiceover] no key: set ELEVENLABS_API_KEY or pass --key-file PATH")
    return k


def call(k, method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"xi-api-key": k, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read().decode()), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:600], {}


def tts(k, voice, model, text, prev, nxt):
    """(mp3 bytes, alignment or None, request facts). Drops what the model refuses, once each, and says so."""
    body = {"text": text, "model_id": model, "voice_settings": SETTINGS, "seed": SEED}
    if prev:
        body["previous_text"] = prev
    if nxt:
        body["next_text"] = nxt
    fmts = FORMATS  # a refused format stays dropped for the rest of the run
    for _ in range(6):
        st, js, hd = call(k, "POST", f"/v1/text-to-speech/{voice}/with-timestamps?output_format={fmts[0]}", body)
        if st == 200:
            return (base64.b64decode(js["audio_base64"]), js.get("alignment"),
                    dict(format=fmts[0], request_id=hd.get("request-id", ""), stitched="previous_text" in body or "next_text" in body))
        msg = str(js)
        if st == 401:
            sys.exit(f"[voiceover] the key was refused (401): {msg[:200]}")
        if "output_format" in msg and len(fmts) > 1:
            print(f"[voiceover] {fmts[0]} refused ({st}); trying {fmts[1]}")
            fmts.pop(0)
        elif ("previous_text" in msg or "next_text" in msg) and ("previous_text" in body or "next_text" in body):
            print(f"[voiceover] stitching refused by {model} ({st}); requesting without it")
            body.pop("previous_text", None)
            body.pop("next_text", None)
        elif "seed" in msg and "seed" in body:
            body.pop("seed")
        else:
            sys.exit(f"[voiceover] request failed ({st}): {msg}")
    sys.exit("[voiceover] request kept failing")


def duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, check=True)
    return round(float(r.stdout.strip()), 3)


def speech_bounds(p):
    """(first sound, last sound) in s, from ffmpeg silencedetect. The alignment runs its last character to the end of
    the file, trailing silence included, so a line's speech ends at the earlier of the two."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(p), "-af", "silencedetect=noise=-45dB:d=0.08", "-f", "null", "-"],
                       capture_output=True, text=True)
    starts = [float(l.split("silence_start: ")[1].split()[0]) for l in r.stderr.splitlines() if "silence_start: " in l]
    ends = [float(l.split("silence_end: ")[1].split()[0]) for l in r.stderr.splitlines() if "silence_end: " in l]
    d = duration(p)
    first = ends[0] if starts and starts[0] <= 0.01 and ends else 0.0
    last = starts[-1] if starts and (len(ends) < len(starts) or ends[-1] >= d - 0.02) else d
    return [round(first, 3), round(last, 3)]


def words(alignment):
    """[{text, start, end}] from the character alignment (spaces split words)."""
    if not alignment:
        return []
    ch, s0, s1 = (alignment["characters"], alignment["character_start_times_seconds"],
                  alignment["character_end_times_seconds"])
    out, cur = [], None
    for c, a, b in zip(ch, s0, s1):
        if c.isspace():
            if cur:
                out.append(cur)
            cur = None
        elif cur is None:
            cur = dict(text=c, start=a, end=b)
        else:
            cur["text"] += c
            cur["end"] = b
    if cur:
        out.append(cur)
    return out


def bounds(w, p):
    a, b = speech_bounds(p)
    return [round(max(a, w[0]["start"]), 3), round(min(b, w[-1]["end"]), 3)] if w else [a, b]


def digest(voice, model, text):
    return hashlib.sha256(json.dumps([voice, model, SETTINGS, text]).encode()).hexdigest()[:16]


def process(lid):
    """The film's take from the stored raw one: TEMPO faster with the pitch kept (ffmpeg atempo), timings scaled,
    speech bounds measured on the result. No request is made."""
    mp, raw, out = OUT_META / f"{lid}.json", OUT_META / f"{lid}.mp3", OUT_AUDIO / f"{lid}.mp3"
    m = json.loads(mp.read_text(encoding="utf8"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-af", f"atempo={TEMPO}", "-c:a", "libmp3lame",
                    "-b:a", "192k", str(out)], check=True)
    al = m["alignment_raw"]
    m["alignment"] = al and {k: [round(t / TEMPO, 4) for t in v] if k != "characters" else v for k, v in al.items()}
    m["words"] = words(m["alignment"])
    m.update(tempo=TEMPO, duration=duration(out), speech=bounds(m["words"], out))
    mp.write_text(json.dumps(m, indent=1) + "\n", encoding="utf8", newline="\n")
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--key-file")
    ap.add_argument("--account", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--sample")
    ap.add_argument("--voice", default=VOICE)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--reprocess", action="store_true", help="remake the film's takes from the stored raw ones (no request)")
    a = ap.parse_args()
    if a.reprocess:
        for lid, *_ in N.LINES:
            m = process(lid)
            print(f"[voiceover] {lid} {m['duration']:.2f} s, speech {m['speech']}")
        return
    k = key(a.key_file)

    if a.account:
        st, js, _ = call(k, "GET", "/v1/user/subscription")
        if st != 200:
            sys.exit(f"[voiceover] subscription read failed ({st}): {js}")
        need = sum(len(N.spoken(x)) for _, _, _, x in N.LINES)
        print(f"plan {js.get('tier')}, characters {js.get('character_count')} of {js.get('character_limit')} used; "
              f"the narration is {need} characters")
        return

    if a.list:
        st, js, _ = call(k, "GET", "/v1/voices")
        if st != 200:
            sys.exit(f"[voiceover] voice list failed ({st}): {js}")
        for v in js["voices"]:
            lab = v.get("labels") or {}
            if lab.get("gender") == "female":
                print(f"{v['voice_id']}  {v['name']:28} {', '.join(f'{x}={y}' for x, y in lab.items() if x != 'gender')}"
                      f"  [{v.get('category', '')}]  {(v.get('description') or '')[:80]}")
        return

    if a.sample:
        SAMPLES.mkdir(parents=True, exist_ok=True)
        text = " ".join(N.spoken(x) for _, _, _, x in N.LINES[:3])
        st, js, _ = call(k, "GET", "/v1/voices")
        names = {v["voice_id"]: v["name"] for v in js.get("voices", [])} if st == 200 else {}
        for vid in a.sample.split(","):
            audio, _, info = tts(k, vid, a.model, text, "", "")
            p = SAMPLES / f"{names.get(vid, vid).split(' ')[0].lower()}_{vid[:6]}.mp3"
            p.write_bytes(audio)
            print(f"[voiceover] sample {p} ({duration(p)} s, {info['format']})")
        return

    if not a.voice:
        sys.exit("[voiceover] no voice chosen: pass --voice ID (see --list and --sample)")
    OUT_AUDIO.mkdir(parents=True, exist_ok=True)
    OUT_META.mkdir(parents=True, exist_ok=True)
    st, js, _ = call(k, "GET", f"/v1/voices/{a.voice}")
    vname = js.get("name", "") if st == 200 else ""
    (OUT_META / "voice.json").write_text(json.dumps(dict(voice_id=a.voice, name=vname, model=a.model,
                                                         settings=SETTINGS), indent=1) + "\n", encoding="utf8", newline="\n")
    only = set(a.only.split(",")) if a.only else None
    texts = [N.spoken(x) for _, _, _, x in N.LINES]
    for i, (lid, anchor, tag, text) in enumerate(N.LINES):
        if only and lid not in only:
            continue
        meta_p, raw_p = OUT_META / f"{lid}.json", OUT_META / f"{lid}.mp3"
        h = digest(a.voice, a.model, texts[i])
        if not a.force and meta_p.exists() and raw_p.exists() and json.loads(meta_p.read_text()).get("hash") == h:
            print(f"[voiceover] {lid} unchanged")
            continue
        prev = " ".join(texts[max(0, i - 2):i])
        nxt = texts[i + 1] if i + 1 < len(texts) else ""
        audio, al, info = tts(k, a.voice, a.model, texts[i], prev, nxt)
        raw_p.write_bytes(audio)
        meta = dict(id=lid, text=text, spoken=texts[i], voice_id=a.voice, voice=vname, model=a.model,
                    settings=SETTINGS, hash=h, raw_duration=duration(raw_p), **info, alignment_raw=al)
        meta_p.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf8", newline="\n")
        m = process(lid)
        print(f"[voiceover] {lid} {m['duration']:.2f} s, speech {m['speech']}, {info['format']}"
              f"{', stitched' if info['stitched'] else ''}")


if __name__ == "__main__":
    main()
