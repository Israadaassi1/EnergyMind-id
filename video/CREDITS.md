# Credits and licences

No music, no stock footage, no images from outside this repository. Every visual is drawn by the build
(Manim scenes, Pillow overlays) or recorded from this repository's own console,
which shows SIMULATED data.

The 3-minute demo cut (`video/demo3/`) adds seven sound effects and nothing else from outside (its voiced version
also has an ElevenLabs voice: see Voice below): `click-soft`,
`key-press`, `typing`, `impact-bass-1`, `impact-bass-2`, `chime` and `error`, in `video/demo3/hf/assets/sfx/`.
They come from Pixabay, bundled with the HyperFrames media skill, under the Pixabay Content License (free use,
modification and redistribution in derived works; no attribution required). HyperFrames (HeyGen) composes and
renders that cut; its graphics are HTML drawn with `ui/theme.py`'s tokens, beside the recorded console.

## Tools

| Tool | Use | Licence |
|---|---|---|
| Manim Community Edition | animation | MIT |
| ManimPango, Pango, Cairo | text and vector rendering | GPL-3.0 (ManimPango), LGPL-2.1 (Pango, Cairo); used as tools, not shipped |
| PyAV | Manim's video writer | BSD-3-Clause |
| Kokoro (library) | text-to-speech | Apache-2.0 |
| misaki | Kokoro's grapheme-to-phoneme front end | Apache-2.0 |
| espeak-ng (via espeakng-loader) | phonemes for words misaki does not know | GPL-3.0; used as a tool, not shipped |
| spaCy, en_core_web_sm | misaki's English tokenizer and model | MIT |
| PyTorch | runs the voice model | BSD-3-Clause |
| Playwright, Chromium | console capture | Apache-2.0, BSD-3-Clause |
| Pillow | overlay chips | MIT-CMU (HPND) |
| SciPy, NumPy | Student-t curves in the scenes | BSD-3-Clause |
| ffmpeg | encoding, crossfades, loudness, subtitles | GPL-3.0 build (gyan.dev); used as a tool |
| Streamlit | the console being recorded | Apache-2.0 |

## Voice

Kokoro-82M model weights and the `af_heart` voice (hexgrad/Kokoro-82M on Hugging Face): Apache-2.0.
The narrator is synthetic; the video does not name the voice.

The voiced 3-minute cut (`video/demo3/`, `shahid_demo_3min_vo.mp4`) has another synthetic narrator: ElevenLabs
text-to-speech, the premade voice Lily, model `eleven_v4`, generated on 10 Dec with the team's own ElevenLabs
account (`video/demo3/voiceover.py`; the takes are in `video/demo3/voice/`). Its use is governed by ElevenLabs'
terms for that account's plan; any attribution those terms ask for is to be checked before the cut is published.

## Fonts

| Font | Use | Licence |
|---|---|---|
| Inter 4.1 (Rasmus Andersson) | all text and subtitles | SIL Open Font License 1.1 |
| JetBrains Mono `2.304` | terminal cards | SIL Open Font License 1.1 |

The console capture also shows the fonts the console itself loads (Streamlit's defaults and Material
Symbols, Apache-2.0).

## Data

Every number comes from this repository's ledger, stamped result files or the paper's press references;
see STORYBOARD.md. The simulated results derive from the SimBench database (ODbL 1.0), as stated in
`dataset/LICENSE.md`.
