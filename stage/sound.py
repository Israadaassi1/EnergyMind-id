"""The opening film's music and sound effects: composed in code, no recordings, no samples, no service.

  python stage/sound.py            writes stage/media/intro_music.mp3 and .json (needs ffmpeg); then: node stage/build.mjs
  python stage/sound.py --preview  also writes stage/takes/preview_mix.mp3 (untracked): the voice and the music as the page adds them

Every sound sits on something the film shows (src/film.js), at the second the voice-over makes it happen, so run this
again after every change of the voice. The tempo is set by the picture: the street going silent and the title fall on
bar lines, six bars apart. Everything is tuned to a low G of 50 Hz, the hum of the electricity grid, and the chords
climb from G minor to G major for the title. The music steps back under the voice, most of all under the name.
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, istft, sosfilt, sosfiltfilt, stft

HERE = Path(__file__).parent
SR = 44100
VOICE_GAIN = 1.35  # src/voice.js plays the voice at this gain; the recording itself is not changed
TAIL = 3.8         # the last chord rings this long into the landing page
R = np.random.default_rng(50)
TAU = 2 * np.pi


# ------------------------------------------------------------------ the film's clock, as src/voice.js and src/film.js set it
def js(name, text):
    return float(re.search(rf"const {name} = ([\d.]+)", text)[1])


def pacing(lines):
    """(x, y, film_time): the anchors and film time as a function of seconds, the same curve as pacing() in src/voice.js."""
    voice, film = ((HERE / "src" / f).read_text(encoding="utf8") for f in ("voice.js", "film.js"))
    caps = film[film.index("export const CAPTIONS"):]
    starts = [float(a) for a in re.findall(r"\[([\d.]+), [\d.]+, \"", caps[:caps.index("];")])] + [js("TITLE_AT", film)]
    lead = js("LEAD", voice)
    x = np.array([0, *[a + lead - 0.15 for a, _ in lines], lines[-1][1] + lead + js("TAIL", voice)])
    y = np.array([0, *starts, js("FILM_LENGTH", film)])
    d = np.diff(y) / np.diff(x)
    m = np.r_[d[0], 2 / (1 / d[:-1] + 1 / d[1:]), d[-1]]

    def film_time(t):
        i = np.clip(np.searchsorted(x, t, side="right") - 1, 0, len(x) - 2)
        h = x[i + 1] - x[i]
        s = (t - x[i]) / h
        r = 1 - s
        return (y[i] * (1 + 2 * s) * r * r + h * m[i] * s * r * r + y[i + 1] * s * s * (3 - 2 * s)
                + h * m[i + 1] * s * s * (s - 1))
    return x, y, film_time


# ------------------------------------------------------------------ instruments (all mono, float)
def hz(semitones):  # from G1 = 50 Hz
    return 50 * 2 ** (semitones / 12)


def secs(d):
    return np.arange(int(d * SR)) / SR


def ramp(t, a, b):
    s = np.clip((t - a) / (b - a), 0, 1)
    return s * s * (3 - 2 * s)


def strings(f, d, cut, att, rel, voices=3, spread=0.006):
    """Bowed ensemble: detuned saws built from partials, so the filter (cut: Hz over time) can open without aliasing."""
    t, out = secs(d), np.zeros(int(d * SR))
    fc = cut(t / d)
    for _ in range(voices):
        det = 1 + spread * (R.random() - 0.5) * 2
        vib = 0.0022 * np.sin(TAU * (4.6 + R.random()) * t + TAU * R.random()) * ramp(t, 0.2, 1.2)
        ph = TAU * f * det * (t + np.cumsum(vib) / SR) + TAU * R.random()
        for k in range(1, int(min(5200, fc.max() * 2.2) / f) + 1):
            out += np.sin(k * ph + k) / k / (1 + (k * f / fc) ** 4)
    return out / voices * ramp(t, 0, att) * (1 - ramp(t, d - rel, d))


def pluck(f, bright):
    """Short low string stroke, the pulse."""
    t = secs(0.42)
    out = sum(np.sin(TAU * f * k * dt * t + k) / k * np.exp(-t * (7 + 1.9 * k / bright)) for k in range(1, 22) for dt in (0.9985, 1.0017))
    return out * ramp(t, 0, 0.006) * (1 - ramp(t, 0.34, 0.42))


def bell(f, d=2.2, index=1.6):
    t = secs(d)
    return np.sin(TAU * f * t + index * np.exp(-t * 7) * np.sin(TAU * f * 3.01 * t)) * np.exp(-t * 3.1 / d * 2) * ramp(t, 0, 0.004)


def drum(f=62, d=1.3, skin=0.35):
    """A large soft drum: a falling tone, its first overtones (heard on small speakers) and a muffled stroke."""
    t = secs(d)
    ph = TAU * np.cumsum(f * (1 + 1.3 * np.exp(-t * 26))) / SR
    body = np.sin(ph) * np.exp(-t * 3.6) + 0.45 * np.sin(1.59 * ph) * np.exp(-t * 7) + 0.3 * np.sin(2.9 * ph) * np.exp(-t * 11)
    return np.tanh(1.5 * body) * 0.7 * ramp(t, 0, 0.003) + skin * band(R.standard_normal(len(t)), 120, 1400) * np.exp(-t * 34)


def boom(d=4.0, f0=74, f1=36):
    t = secs(d)
    ph = TAU * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 3.2)) / SR
    return np.tanh(1.9 * np.sin(ph) * np.exp(-t * 1.25)) * ramp(t, 0, 0.012)


def band(x, lo, hi):
    return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)


def air(d, centre, width, env):
    """Moving air: noise through a band whose centre (Hz) and level follow curves over 0..1."""
    f, t, z = stft(R.standard_normal(int(d * SR)), SR, nperseg=2048)
    u = np.clip(t / d, 0, 1)
    z *= np.exp(-0.5 * (np.log2((f[:, None] + 1) / centre(u)) / width) ** 2)
    x = istft(z, SR, nperseg=2048)[1][:int(d * SR)]
    x = np.pad(x, (0, int(d * SR) - len(x)))
    return x / (np.abs(x).max() + 1e-9) * env(secs(d) / d)


class Bus:
    def __init__(self, n):
        self.dry, self.wet = np.zeros((2, n)), np.zeros((2, n))

    def add(self, t, x, gain, pan=0.0, send=0.25):  # pan -1 left .. 1 right, or a curve as long as x
        i = round(t * SR)
        if i < 0:
            x, i = x[-i:], 0
        n = min(len(x), self.dry.shape[1] - i)
        p = (np.asarray(pan)[:n] if np.ndim(pan) else pan) * np.pi / 4 + np.pi / 4
        s = gain * x[:n] * np.stack([np.cos(p) * np.ones(n), np.sin(p) * np.ones(n)])
        self.dry[:, i:i + n] += s
        self.wet[:, i:i + n] += send * s


def hall(x, length=3.2):
    """A large dark room: noise dying away, the high part faster."""
    t = secs(length)
    out = []
    for ch in x:
        n = R.standard_normal(len(t))
        ir = band(n, 120, 900) * np.exp(-t * 2.1) + 0.8 * band(n, 900, 5200) * np.exp(-t * 3.6)
        out.append(fftconvolve(ch, np.r_[np.zeros(int(0.022 * SR)), ir / np.sqrt((ir ** 2).sum())])[:len(ch)])
    return np.stack(out)


# ------------------------------------------------------------------ the score
def compose(lines):
    x, _, film_time = pacing(lines)
    grid = np.linspace(0, x[-1], 20000)
    at = lambda f: float(np.interp(f, film_time(grid), grid))  # second at which the film reaches time f
    end = x[-1]
    n = int((end + TAIL) * SR)
    b = Bus(n)
    silent, title = at(4.55), at(12.2)
    bar = (title - silent) / 6
    beat = bar / 4
    B = lambda k: silent + k * bar  # bar lines: 0 the street goes silent, 3 the witness wakes, 6 the title
    flat = lambda v: lambda u: np.full_like(u, v)

    # I. the city: one deep note, then the light runs out along the streets and the meters begin to report
    b.add(0.05, boom(4.5), 0.42, send=0.2)
    for s, p in ((0, 0), (7, -0.4), (12, 0.4), (24, 0.1)):
        b.add(0, strings(hz(s), silent + 0.5, lambda u: 350 + 1300 * u, 1.2, 0.5), 0.13 if s else 0.10, p)
    b.add(at(0.2), air(at(2.4) - at(0.2), lambda u: 300 * 14 ** u, 0.5, lambda u: u ** 2 * (1 - ramp(u, 0.9, 1))), 0.17,
          np.linspace(-0.7, 0.7, int((at(2.4) - at(0.2)) * SR)), 0.5)
    notes = [36, 43, 38, 48, 41 + 2, 50, 46, 55]  # G minor with its ninth
    for k, t in enumerate(np.arange(B(-1.5), silent, beat / 2)):  # the meters, one report after the other across the city
        b.add(t + 0.012 * R.random(), bell(hz(notes[k % 8])), 0.06, 1.4 * R.random() - 0.7, 0.7)

    # the pulse: short low strings, 3 + 3 + 2; it stops when the street goes silent and returns with the witness
    def pulse(k0, k1, root, g0, g1, octave=False):
        steps = round((k1 - k0) * 8)
        for i in range(steps):
            acc = 1.0 if i % 8 in (0, 3, 6) else 0.55
            g = (g0 + (g1 - g0) * i / steps) * acc
            s = root + (24 if i % 8 in (0, 3, 6) else 12)
            b.add(B(k0) + i * beat / 2, pluck(hz(s), 1.0 + 1.6 * g1 * 5), g, 0.25 * (-1) ** i, 0.22)
            if octave:
                b.add(B(k0) + (i + 0.5) * beat / 2, pluck(hz(s + 12), 1.4), g * 0.4, -0.35 * (-1) ** i, 0.3)
    pulse(-2, -1, 0, 0.10, 0.14)
    pulse(-1, 0, 8 - 12, 0.14, 0.17)
    b.add(B(-1), drum(), 0.30, send=0.35)
    # the camera dives to the street
    b.add(at(2.9), air(silent - at(2.9), lambda u: 900 * 0.35 ** u, 0.7, lambda u: np.sin(np.pi * u) ** 2), 0.10, send=0.4)

    # II. the street goes silent: its power-down, then almost nothing; a slow heart, and a question left open
    b.add(silent - 0.02, drum(54, 1.6, 0.2), 0.42, send=0.6)
    t = secs(1.7)
    down = np.sin(TAU * np.cumsum(60 + 560 * np.exp(-t * 2.6)) / SR) * np.exp(-t * 1.9) * ramp(t, 0, 0.02)
    b.add(silent + 0.02, np.tanh(2 * down), 0.13, np.linspace(0.1, 0.6, len(t)), 0.6)
    b.add(silent, strings(hz(12), 3 * bar + 0.4, flat(330), 1.0, 0.8), 0.10)
    b.add(silent, strings(hz(43), 3 * bar, flat(1800), 2.0, 1.2, spread=0.003), 0.024, 0.3, 0.9)
    for k in (0.5, 1, 1.5, 2, 2.5):
        b.add(B(k), drum(50, 0.9, 0.05), 0.17, send=0.2)
        b.add(B(k) + 0.21, drum(46, 0.8, 0.03), 0.10, send=0.2)
    # the two causes appear: power lost (left, falls a half step) or only data (right, rises a third)
    two = at(6.95)
    for dt, s, p in ((0, 39, -0.6), (0.42, 38, -0.6), (1.1, 43, 0.6), (1.52, 46, 0.6)):
        b.add(two + dt, bell(hz(s), 2.8, 1.0), 0.055, p, 0.9)
    for s, p in ((5, -0.2), (12, 0.35), (20, -0.35)):
        b.add(B(1.8), strings(hz(s), 1.5 * bar, lambda u: 400 + 900 * u, 1.4, 0.6), 0.10, p, 0.4)

    # the panels of light: a breath of air and two small glints each
    for f in (2.6, 6.75, 8.9):
        b.add(at(f), air(0.5, lambda u: 2200 * 1.8 ** u, 0.35, lambda u: np.sin(np.pi * u) ** 2), 0.035, 0.3, 0.5)
        for j in (0, 1):
            b.add(at(f) + 0.07 * j, bell(hz(60 + 7 * j), 0.5, 0.5), 0.018, 0.35, 0.6)

    # III. the witness wakes: energy crosses the sky, the transformer hums at 50 Hz, its rings sweep the street
    wake = at(8.7)
    b.add(wake - 1.5, air(1.5, lambda u: 200 * 9 ** u, 0.6, lambda u: u ** 3), 0.16, send=0.5)
    b.add(B(3), boom(3.2, 82, 50), 0.30, send=0.25)
    b.add(B(3), drum(60, 1.5), 0.40, send=0.45)
    d = at(11.9) - wake
    t = secs(d)
    hum = sum(a * np.sin(TAU * 50 * k * t) for k, a in ((1, 1), (2, 0.8), (3, 0.35), (4, 0.3), (6, 0.16)))
    b.add(wake, hum * ramp(t, 0, 0.6) * (1 - ramp(t, d - 1.2, d)) * (0.85 + 0.15 * np.sin(TAU * 0.7 * t)), 0.06, send=0.1)
    d = at(11.4) - wake
    t = secs(d)
    sparks = np.where(R.random(len(t)) < 0.0011, R.standard_normal(len(t)), 0) * 5
    crackle = band(fftconvolve(sparks, np.exp(-secs(0.012) * 520) * R.standard_normal(int(0.012 * SR)))[:len(t)], 1800, 7000)
    b.add(wake, crackle * ramp(t, 0, 0.25) * np.exp(-t * 0.75), 0.055, 0.5 * np.sin(TAU * 0.31 * t), 0.35)
    for k in range(5):  # src/film.js draws a ring every half second of film
        t = secs(1.1)
        b.add(at(8.8 + 0.5 * k), np.sin(TAU * hz(36) * t * (1 - 0.02 * t)) * np.exp(-t * 4.2) * ramp(t, 0, 0.02), 0.05 * 0.85 ** k, 0.4, 0.9)
    pulse(3, 4, 0, 0.15, 0.18)
    pulse(4, 5, 8 - 12, 0.18, 0.21, True)
    pulse(5, 5.875, 10 - 12, 0.21, 0.26, True)
    chords = ((3, 0, (0, 12, 19, 27, 31)), (4, 0.2, (-4, 12, 20, 27, 32)), (5, 0.45, (-2, 10, 17, 26, 29)))  # Gm, E flat, F
    for k, lift, chord in chords:
        for j, s in enumerate(chord):
            b.add(B(k) - 0.1, strings(hz(s), bar + 0.5, lambda u, q=lift: 800 + 1600 * q + 700 * u, 0.5, 0.45), 0.11 if j else 0.07, 0.5 * (-1) ** j * (j > 0), 0.35)
    for k, s in ((3, 24), (3.5, 27), (4, 31), (4.5, 32), (5, 34)):  # a line for horn and cello, climbing to the title's G
        d = bar * (0.58 if k < 5 else 1.02)
        b.add(B(k), strings(hz(s), d, lambda u, q=s: 700 + 900 * np.sin(np.pi * u) + 120 * (q - 24), 0.22, 0.3, 4, 0.003), 0.13 + 0.01 * (k - 3), 0.1, 0.5)
    for k, g in ((3.375, 0.16), (3.75, 0.2), (4, 0.3), (4.375, 0.18), (4.75, 0.22), (5, 0.34), (5.375, 0.2), (5.5, 0.16), (5.625, 0.2), (5.75, 0.24)):
        b.add(B(k), drum(64, 1.0), g, 0.2 * R.random() - 0.1, 0.35)
    b.add(B(5), air(bar * 0.97, lambda u: 350 * 11 ** u, 0.55, lambda u: u ** 2.6 * (1 - ramp(u, 0.94, 1))), 0.20, send=0.45)

    # IV. the title: a deep soft hit, then G major opens as the ring closes and the name is said
    b.add(title, boom(5.5, 86, 50), 0.55, send=0.3)
    b.add(title, drum(58, 2.2, 0.8), 0.62, send=0.6)
    for s in (12, 19, 24, 31):  # the hit's body, gone before the name
        b.add(title, pluck(hz(s), 4), 0.20, 0.1 * (s - 20) / 10, 0.8)
    for s, g in ((0, 0.10), (12, 0.16), (19, 0.12)):  # low brass, rounded
        b.add(title, strings(hz(s), end + TAIL - title, lambda u: 260 + 900 * np.exp(-u * 5), 0.06, 3.4, 4, 0.004), g, 0.15 * (s - 10) / 10, 0.4)
    for j, s in enumerate((24, 28, 31, 38, 43)):  # G major with its ninth
        b.add(title + 0.15, strings(hz(s), end + TAIL - title - 0.15, lambda u: 700 + 2300 * ramp(u, 0.12, 0.5), 1.2, 3.4, 5), 0.085, 0.6 * (-1) ** j, 0.55)
    said = lines[-1][1] + js("LEAD", (HERE / "src" / "voice.js").read_text(encoding="utf8"))
    for j, s in enumerate((43, 50, 55)):  # three rising bells once "the witness" has been said
        b.add(said + 0.05 + j * beat / 2, bell(hz(s), 3.2, 1.2), 0.07, 0.35 * (j - 1), 0.9)
    b.add(said, drum(54, 2.0, 0.15), 0.30, send=0.6)
    b.add(title + 0.02, air(3.5, lambda u: 5200 * 0.5 ** u, 0.6, lambda u: np.exp(-u * 4) * ramp(u, 0, 0.03)), 0.055, send=0.6)

    cues = {"street goes silent": silent, "witness wakes": wake, "title": title, "end of the film": end}
    return b.dry + 0.9 * hall(b.wet), {k: round(v, 3) for k, v in cues.items()}


def pcm(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def duck(music, voice, lines, lead):
    """Step back under the voice: a little in the lows, clearly where speech lives, and further under the name."""
    n = music.shape[1]
    v = np.zeros(n)
    i = int(lead * SR)
    v[i:i + len(voice)] = voice[:n - i]
    level = np.sqrt(np.maximum(sosfiltfilt(butter(2, 4, fs=SR, output="sos"), v ** 2), 0))
    on = np.clip(level / 0.03, 0, 1)
    on = np.maximum.reduce([np.roll(on, int(s * SR)) for s in (-0.15, -0.05, 0, 0.1, 0.2)])  # early in, late out: no pumping
    on = sosfiltfilt(butter(1, 2.5, fs=SR, output="sos"), on)
    t = np.arange(n) / SR
    name = np.maximum.reduce([ramp(t, a + lead - 0.08, a + lead + 0.04) * (1 - ramp(t, a + lead + 0.75, a + lead + 1.1)) for a, _ in lines[-2:]])
    low = sosfiltfilt(butter(2, 170, fs=SR, output="sos"), music)
    return low * 10 ** (-(5 * on + 2 * name) / 20) + (music - low) * 10 ** (-(11 * on + 3 * name) / 20)


def encode(x, path):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-b:a", "160k",
                    "-map_metadata", "-1", str(path)], input=x.T.astype(np.float32).tobytes(), check=True)


if __name__ == "__main__":
    o = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    o.add_argument("--preview", action="store_true")
    o = o.parse_args()
    meta = json.loads((HERE / "media" / "intro_voice.json").read_text(encoding="utf8"))
    lead = js("LEAD", (HERE / "src" / "voice.js").read_text(encoding="utf8"))
    voice = pcm(HERE / "media" / "intro_voice.mp3") * VOICE_GAIN
    music, cues = compose(meta["lines"])
    music = sosfilt(butter(2, 30, "high", fs=SR, output="sos"), music)
    music -= 0.35 * sosfiltfilt(butter(1, 95, fs=SR, output="sos"), music)  # leaner below what small speakers play
    music = duck(np.tanh(music * 0.9), voice, meta["lines"], lead)
    music *= 0.35 / np.abs(music).max()  # about 5 to 10 dB under the voice while it speaks, above it at the end
    end = np.arange(music.shape[1]) / SR
    music *= 1 - ramp(end, end[-1] - 1.5, end[-1])
    mp3 = HERE / "media" / "intro_music.mp3"
    encode(music, mp3)
    (HERE / "media" / "intro_music.json").write_text(json.dumps({
        "made_by": "stage/sound.py: synthesised, no recordings or samples", "voice_sha256": meta["sha256"], "voice_gain": VOICE_GAIN,
        "cues_seconds": cues, "sha256": hashlib.sha256(mp3.read_bytes()).hexdigest()}, indent=1) + "\n", encoding="utf8", newline="\n")
    mix = music.copy()
    i = int(lead * SR)
    mix[:, i:i + len(voice)] += voice[:mix.shape[1] - i]
    print(f"{mp3.name}: {music.shape[1] / SR:.1f} s, cues {cues}; peak of the mix {20 * np.log10(np.abs(mix).max()):.1f} dBFS")
    if o.preview:
        (HERE / "takes").mkdir(exist_ok=True)
        encode(mix, HERE / "takes" / "preview_mix.mp3")
