# SHAHID 3-minute demo video: script, shot list and caption sheet

Everything shown is SIMULATED. Target 2:50 (170 s), hard limit 3:00. 1920x1080, 30 fps, H.264, no voice-over,
burned-in captions, each tagged with the goal it shows (G1 to G4). Console footage is recorded from this
repository's console (`ui/app.py`) by a scripted browser; motion graphics are drawn from the same design tokens
(`ui/theme.py`). Every value on screen is read from the file named in its row; nothing is typed in by hand.

Status: pass 1 of 5. Nothing has been captured or rendered. Section 1 lists the decisions this pass needs.

## 1. Decisions needed before pass 2

### 1a. Brief items the repository cannot show, and what replaces them

| The brief asks for | The repository has | Proposed instead |
|---|---|---|
| SHAP bars over physical evidence (G2) | No SHAP in the product. The decision rests on two energies in kWh; SHAP was used only to inspect the comparison classifiers (`report/sections/07_explanation.tex:17-21`, ledger CLF-11). The handbook's section 9.2 was a Phase 1 plan. | The evidence card: expected against visible energy with their spreads, the evidence strength on its band, the template explanation and its "what would change the call" line, then the balance chart in Trace. |
| EN/FR/AR language switch (G2) | None: no locale or template file in `shahid/`, `ui/`, `configs/` (the handbook's US-4 was a plan) | Dropped. Showing translations the console cannot produce would be a faked screen. |
| Meter states "normal / silent / distrusted / in-event", trust as opacity (G1) | The Network view colours meters by verdict class of their silent group, else "Reporting" (`ui/panels/network.py:25-38`); opacity is only the selection halo | Network view as it is: reporting meters grey, the 37 silent meters red. "Distrusted" data is shown through the Meter health lane (a replaying meter, `all_paths`). |
| Per-meter trust history with change reasons (G4) | None. The Trust view measures trust in the operator, not in meters: fast approvals flagged, the 20% audit sample, overrides (`ui/README.md:106-114`) | Fast-approval flag shown in G3 (over-trust). G4 uses the Collective view only. |
| Grey ABSTAIN card (G3) | Abstained is amber "Uncertain" (`ui/theme.py:14`); grey means no verdict at all (Unsupported or Upstream, T29) | Amber, as the console draws it. A grey abstain would mislabel the class. |
| Naive baseline vs SHAHID on the same replayed data | No such screen. The real comparison is on the same held-out episodes (urban test weeks), not on a replayed day (CLF-07, CLF-03) | A coverage-against-errors plane drawn from `results/studies/classifier_comparison/summary.json`, captioned "same held-out episodes". It is also deliverable 4, the 20-second clip. |
| "Alarm-flood reduction" shown happening | No reduction rate is measured anywhere | Shown as one fact, not a rate: 37 silent meters become one queue item (`results/demo/showcase.json`). The caption claims no percentage. |
| Headline numbers from `results/report_numbers.json` | That file holds three numbers. `reporting_interval_30min_missed` comes from a study whose code is lost and was withdrawn under D2 (`GAPS.md:90`, `DECISIONS.md:72`); the two coverages (RPT-01) are confirmatory-grid values not used elsewhere in the pitch | Close on the held-out numbers already cleared for the current demo video: C7-01 and CLF-03. |
| Architecture block "fusion" | No component of that name. The detector compares two causes: a likelihood ratio of the evidence under each, combined with a prior (`shahid/detect.py`, the explanation text) | Block named "two causes compared". |

Added because they are real and score under "prototype functionality":

- **Live injection (T40)** in the honesty segment: the 10:00 feeder outage injected into the `calm` day and
  decided on demand by the same pipeline. `tests/test_live.py` checks that it reproduces the stored
  `feeder_outage` replay value for value. The wait is cut and tagged "time compressed".
- **Provisional re-check (I5):** the communication failure is held as provisional, re-check due 8 h after the
  silence began.
- **Tamper test** after the chain check: one digit changed in a copy of the log, and verification fails at that entry.
- **Fast-approval flag** (approvals under 5 s, `ui/oplog.py:19`): the over-trust check.
- **Meter health lane:** a replaying meter (falsified or replayed readings, brief goal 1) found by the weekly review.

### 1b. Other decisions

1. **The two background images: recommend not using them.**
   - In this palette green means only "chain verified" (`ui/theme.py:13`). The brief's own direction says grey
     surfaces, with colour only for meaning.
   - Both are portrait (675x1200 and 736x1104), so they would need scaling up about 2.6x for 1920 wide.
   - The second carries a rawpixel watermark and its licence is unknown. `video/CREDITS.md` says the videos use
     no outside images.
   - If you want the TSYP green on the end card only, it can be drawn as a flat colour, with no file.
2. **Sound.** The repository has no music and no sound files (`video/CREDITS.md`). The HyperFrames rules ban
   synthesised tones, so the "alert tone" and "confirm tone" need recorded files. Options:
   - (a) your own licensed track and UI sounds;
   - (b) the HyperFrames media catalog, which needs a HeyGen sign-in;
   - (c) no music, with clicks and state ticks from a CC0 set credited in `CREDITS.md`.
   Recommended: (b) if you have the sign-in, else (c).
3. **End card identity.** The report is anonymous ("Anonymous submission", `report/main.tex:42`), and the
   repository's URL carries a personal account name. Show team names and the repository, or stay anonymous like
   the report?
4. **Timing and which video is submitted.** This pass was finished at 05:24 on Thu 10 Dec; the feature freeze is
   14:00 the same day. HyperFrames is not installed and the capture walk is not written. D5 (8 Dec) names the 2:55
   short cut as the submitted video. One choice:
   - (a) a reduced cut aimed at a **10:00 go/no-go**. If it is finished and passes the label and number checks by
     then, it replaces the short cut. If not, the short cut stays, and nothing else moves. Replacing it changes
     `DECISIONS.md`, the sha256 in `video/README.md`, `README.md` and `pitch/FALLBACK_KIT.md`.
   - (b) the new cut is for the pitch only and is made after submission packaging. The short cut stays the
     submitted video. Work after the freeze is limited to verification and packaging (CLAUDE.md), so this is the
     team lead's call.
5. **HyperFrames usage note.** The HyperFrames skill sends a usage event when it starts (linked to your account if
   signed in). Say no to skip it.

### 1c. Taken on 10 Dec 05:40 (the user: "continue", so the recommendations above)

- Built now, aiming at the 10:00 go/no-go; the short cut stays the submitted video unless the user decides otherwise.
- The substitutions in 1a, as written.
- No background images. End card anonymous, like the report: "IEEE TSYP14 · EnergyMind Tunisia · Phase 2".
- Sound: no HeyGen sign-in, so no music bed. Seven recorded sound effects bundled with the HyperFrames media skill
  (Pixabay Content License, `video/CREDITS.md`): clicks on real clicks, keys under real typing, a low hit when
  the meters go silent, a confirm tone on "chain intact", an error tone when the edited copy fails, one hit on the
  end card. A music bed can be added after a `hyperframes auth login`.
- Shot 7c is drawn as three rows of bars, each on its own labelled axis (0 to 100% for "decides", 0 to 10% for
  the two error rates), not as a plane: easier to read in 8 s, and no bar exaggerates.

## 2. Shot list

Column "chips": SIM = the console's own amber `LINK: SIMULATED REPLAY` chip, repeated as an overlay whenever a push-in
crops the top bar; CON = `CONSTRUCTED DEMONSTRATION DAY` (`showcase` and `all_paths` are constructed days, not
typical days, and their verdicts are not results: `ui/README.md:56-57`). Times are the video clock.

| # | Time | Goal | Picture (hero move) | Caption (burned in) | Values on screen, source | Chips | Sound |
|---|---|---|---|---|---|---|---|
| 1 | 0:00-0:10 | — | Motion graphic. Meter ids drop from a reporting list one by one until 37 rows sit silent; the list splits into two cards: "Outage: send a crew" (red) and "Data lost: send no crew" (blue). | 37 meters go silent at 06:15. A dead feeder, or a dead concentrator? Same alarm, opposite answers. | 37, 06:15, the ids m000, m002, m005 ... (`showcase.json`, group 06:15, `meters`) | SIM | low alert tone at the drop |
| 2 | 0:10-0:26 | all | Motion graphic. The architecture builds left to right on connector lines: meters, then concentrators, then the transformer meter (the witness), then evidence (expected energy M against what the witness still sees, R, in kWh), then two causes compared, then verdict and evidence strength, then the escalation table (policy v1.2), then the hash-chained log, then the collective (3 nodes). | SHAHID: the trust layer between meter data and action. | none | — | one tick per block |
| 3 | 0:26-0:56 | G1 | Console, `showcase`. Situation at 06:00 → **Next event** (cursor click) → clock chip 06:45, KPI tiles move. Push into Network: the 37 meters turn red. Wipe to Queues: one row in "Outages awaiting approval". Then **Next event** to 10:15: 20 meters blue, item in "Provisional (re-check pending)". 4 s cut to `all_paths`, Meter health lane: meter m019, R1_REPLAY, "investigator only". | G1 · 37 silent meters, one item for a person. Decided 30 min after the silence began. / A data concentrator fails: 20 meters, communication failure. / A meter replaying old readings is flagged for an investigator; its silent groups go to integrity review. | 37, 06:15, decided 06:45, latency 2 intervals; 20 meters, 09:45, decided 10:15 (`showcase.json` groups 06:15 and 09:45, `record.decided_at`, `latency_intervals`); 104 meters (`n_meters`); m019 R1_REPLAY (`all_paths.json`, `meter_health.findings`) | SIM, CON | tick on each state change |
| 4 | 0:56-1:24 | G2 | Console. Open the 06:15 item: the evidence card fills the frame (push-in, then hold). Highlight in turn: expected 4.42 kWh against visible 0.0 kWh; spreads 0.11 and 1.25 kWh; the evidence strength 0.003 on its band; the alternative considered; "what would change the call". Pull back to Trace: transformer, reporting meters and the dotted "if only data were lost" line, gap shaded. | G2 · Every verdict says why, in numbers an engineer can check. / The alternative is named, and so is what would change the call. | 4.42, 0.0, 0.11, 1.25, 0.003, 0.32, 0.27, 1.17 (`showcase.json`, group 06:15, `explanation`, `record.evidence`); band 0.03-0.97 | SIM, CON | — |
| 5 | 1:24-1:58 | G3 | Console. Click **Approve** on the 06:15 outage (key chip "Approve"). Queues → Uncertain: the 12:30 card, amber, evidence strength 0.145 inside the band. Click **Override** with an empty reason: the console's warning "an override needs a reason" (key chip "Override: reason required"). Type the reason per character with a caret (proposed: "Seven meters went silent together at midday: treat as outage", only what the card shows); the replacement-cause dropdown opens and "Outage" lands; **Override**. Jump back to 10:15 (by 14:15 the 09:45 item's stored readings have arrived, 13:00, and it has left the queue); Provisional tab: 09:45 item, "Re-check due 17:45". Audit: the approval carries the fast-approval flag; **Verify chain** → green "chain intact"; tamper test: one digit changed in a copy → "verification fails" at that entry. | G3 · An outage never sends a crew by itself: a person approves. / Too close to call: the system abstains, and a person decides, with a reason. / A communication failure stays provisional: re-check 8 h after the silence. / Approvals under 5 s are flagged. Every action is hash-chained. / One digit changed in a copy of the log: verification fails. ("The AI never dispatches a crew or disconnects a customer." runs over the jump to 14:15, after the approval.) | 0.145, band 0.03-0.97, 7 meters, 12:30 (`showcase.json` group 12:30); due 17:45 (`escalation.recheck.due_at`, group 09:45); 5 s (`ui/oplog.py:19`); warning text `ui/oplog.py:28` | SIM, CON | click on each press; confirm tone on chain verified |
| 6 | 1:58-2:16 | G4 | Console, Collective. Dropdown opens on "One bulletin carries a meter id" (it answers the brief's "what is shared, what stays local" directly; "One bulletin is altered after it was signed" is the alternative); **Run exchange**. The coordinator excludes that bulletin with its reason (the closed schema forbids the field). Two bulletins remain, fewer than the three needed, so no median is published and every node keeps its local fit (`shahid/collective.py:37`, `:128-131`). The exchange log is hash-chained. Side legend from the view's own caption: shared = signed noise-shape parameters, anonymous failure signatures (cause, decision lead, size class); stays local = readings, meter ids, verdicts. | G4 · Nodes share signed patterns, never readings or meter ids. / A bulletin carrying a meter id is refused. / No aggregate this round: fewer than three bulletins accepted, so every node keeps its own fit. / Three simulated nodes, on files: a demonstration, not a measurement. | the four exchange names (`ui/panels/collective.py:12-17`); the legend text (`ui/panels/collective.py:44-46`, `ui/README.md:72-77`) | SIM | tick on exclusion |
| 7 | 2:16-2:40 | honesty | (a) [As built: the stored `feeder_outage` replay, section 4.] Console, sidebar "Live injection": base day `calm`, outage of feeder 3 (line 58, 37 meters) at 10:00 for 8 intervals, the stored `feeder_outage` event (`configs/demo_scenarios.yaml:31`); **Inject and decide**; a "time compressed" tag over the wait. The new group: 38 meters, "Comms failure", evidence strength 0.999: wrong (the simulated event is an outage of 37 meters). The policy v1.2 guard routes it to a person: "evidence fits neither cause". (b) `both_at_once`, 11:00: one 52-meter group, communication failure above 0.999; in the simulation an outage of 34 meters and a concentrator failure of 22 at once. (c) Motion graphic: the comparison plane. | Where it fails. A confident wrong verdict: the guard catches it, the detector does not. / Two events at once: the outage is missed. It reaches a person only as a comms item. / The same held-out episodes: the naive rule decides more and errs more; SHAHID hands the rest to a person. (The numbers are on the screen: 87.1% / 6.5% / 2.8% against 72.3% / 0.0% / 0.9%, each row on its own axis.) | 38, 0.999, rule G1-fits-neither (`feeder_outage.json`, group 10:00; live run reproduces it, `tests/test_live.py`); 37 (`feeder_outage_eval.json`, `episodes`); 52, >0.999, R4 (`both_at_once.json` group 11:00); 34, 22 (`both_at_once_eval.json`); 0.871 / 0.065 / 0.028 (CLF-07) against 0.723 / 0.000 / 0.009 (CLF-03) | SIM | low tone on "wrong" |
| 8 | 2:40-2:50 | — | Motion graphic. Three counters land: 72.3% decided, false-outage rate 0.000, missed-outage rate 0.009; the line "held-out events, urban network, method frozen, evaluated once, SIMULATED". Not "0 false outages": the same row counts 10 fault-free false outages in 91 transformer-days (CLF-03). Then the end card (decision 1b.3). | SHAHID: Arabic for "witness". It asks the transformer. | 0.723, 0.000, 0.009 (C7-01, CLF-03) | — | riser into the end card, once |

Total 170 s. Cuts at 2-4 s rhythm inside each segment; the replay clock chip shows every jump in time.

### Captions

- Bottom third, inside title-safe (80%).
- Inter 34 px or larger on a `#111a2e` band, `#e2e8f0` ink, with the goal tag (G1 to G4) in its verdict-neutral grey.
- Held 0.5 s plus 0.3 s a word.
- The caption sheet that pass 4 writes is this table's caption column with its frame ranges.

## 3. Production plan (passes 2 to 5)

1. **Capture.** A scripted browser walk, built from `video/console_walk.py` (its settle and stable-render code)
   and `video/build.py` (`record_video` at 1920x1080), on a `git archive` copy of HEAD, so `ui/operator_log.jsonl`
   is not touched. Every click and keystroke is real. The walk also writes each action's time and the target
   element's box to a marks file. The copy has no `cache/`, and without it the first live injection also builds
   the simulated world (`ui/README.md:148-149`). The walk copies the main checkout's `cache/` (67 MB; the path is
   relative, `shahid/world.py:17`), so the injection is a one-day run. If that is still too slow, shot 7a uses the
   stored `feeder_outage` replay, labelled as a replay.
2. **Composite in HyperFrames.**
   - The marks drive the cursor (eased, slight overshoot), the click ripple and focus halo, the key chips and the
     push-ins. The cursor is drawn over real clicks at their real positions and times; no click is invented.
   - Motion graphics (shots 1, 2, 7c, 8) are HTML in the console's tokens: `BG #0b1220`, `CARD #111a2e`, red
     `#ef4444`, amber `#f59e0b`, blue `#3b82f6`, green `#34d399` only for a verified chain; Inter and JetBrains
     Mono (OFL, already in `video/build/fonts/`).
3. **Audio and captions** as decided in 1b.2.
4. **Checks before delivery.**
   - One frame per second through the whole cut, checked for the SIMULATED label (as for the D5 cut).
   - Every on-screen number read against this table; `check_numbers --doc` on the caption sheet.
   - `ffprobe` for length (at most 3:00) and 1920x1080.
   - Loudness measured at about -16 LUFS: measured, not heard.
5. **Deliverables.**
   - `shahid_demo_3min.mp4` (not committed, like the other renders, D6);
   - the HyperFrames project in `video/demo3/`;
   - this sheet with its final frame ranges;
   - shot 7c as a 20-second silent clip for the deck.

Compute: the capture and the render are heavy jobs and queue behind any job already running (one at a time,
`SHAHID_WORKERS=2`).

## 4. As built (passes 2 to 5, 10 Dec)

The cut follows section 2, with these changes, each made because the take showed something the plan had not:

- **Shot 7a uses the stored `feeder_outage` replay** (cursor 11:30, Outages awaiting approval, the 10:00 group), not a
  live injection. In take 6 the console recomputed the injected day (`ui/live/live.json` was rewritten) but did not
  open it within 10 minutes; the cause was not diagnosed before the freeze. This is the fallback section 3 names.
  The stored group carries the same values as the live recomputation of the warm-up run: 38 meters, comms failure
  0.9992, rule G1-fits-neither, queue outage, decided 10:30. Nothing in the cut says "live".
- **The Provisional beat jumps back to 10:15.** At 14:15 the 09:45 item has left the queue (its stored readings
  arrive at 13:00); at 10:15 it shows "Re-check due at 2016-06-09 17:45:00".
- **G3 captions.** "An outage never sends a crew by itself" and "The AI never dispatches a crew or disconnects a
  customer" became one caption over the approval ("A person approves every outage: the AI never dispatches a crew or
  disconnects a customer."), so each caption is held at least 0.5 s plus 0.3 s a word; the tamper test has its own
  caption ("One digit changed in a copy of the log: verification fails."), over the console's red result.
- **G4 stops before the exchange-log line**: that line prints the log's absolute local path.
- **Both-at-once**: the rule-R4 line was not found on the card in the take; the beat holds on the evidence strength.
- **Capture aids, layout only**: the walk draws the cursor, ripple and focus ring on real events, and adds empty room
  below the page so a target at its end (Approve, Verify edited copy) can be scrolled above the caption band. No
  console text or value is changed.
- **Takes.** Eleven takes on 10 Dec; take 11 is the cut (`video/build/demo3/console.mp4`, 4 min). Earlier takes
  stopped on locators (two buttons named Override, the dropdowns), on a timed approval measured from the G2 opening
  (30.8 s, so not flagged fast; G3 now starts a new console session) and on the injection above.
- **Every beat avoids a bright frame of the take** (a page load): `build_hf.py` reads the take's per-frame luma.
- **Click sounds sit on the press**, 0.10 s after each click mark: the delay measured on take 11 (12 clicks,
  the frame where the cursor's press and ripple first show).

### Caption sheet

Times are the film clock. The exact frame range of each caption (30 fps) is in `hf/captions.json`, which
`build_hf.py --silent` writes with the captions themselves (the voiced build writes its own captions there).

| Time | Goal | Caption |
|---|---|---|
| 0:00.6-0:09.8 | — | 37 meters go silent at 06:15. A dead feeder, or a dead concentrator? Same alarm, opposite answers. |
| 0:10.6-0:25.9 | — | SHAHID: the trust layer between meter data and action. |
| 0:26.4-0:43.2 | G1 | 37 silent meters become one item for a person. Decided 30 min after the silence began. |
| 0:43.5-0:50.3 | G1 | A data concentrator fails: 20 meters, a communication failure. |
| 0:50.6-0:55.8 | G1 | A replaying meter is flagged for an investigator; its silent groups go to integrity review. |
| 0:56.4-1:10.1 | G2 | Every verdict says why, in numbers an engineer can check. |
| 1:10.5-1:23.9 | G2 | The alternative is named, and so is what would change the call. |
| 1:24.3-1:29.7 | G3 | A person approves every outage: the AI never dispatches a crew or disconnects a customer. |
| 1:30.0-1:42.9 | G3 | Too close to call: the system abstains, and a person decides, with a reason. |
| 1:43.2-1:47.5 | G3 | A communication failure stays provisional: re-check 8 h after the silence. |
| 1:47.8-1:51.8 | G3 | Approvals under 5 s are flagged. Every action is hash-chained. |
| 1:52.2-1:57.9 | G3 | One digit changed in a copy of the log: verification fails. |
| 1:58.3-2:05.2 | G4 | Nodes share signed patterns, never readings or meter ids. |
| 2:05.5-2:11.7 | G4 | A bulletin carrying a meter id is refused. No aggregate this round: every node keeps its own fit. |
| 2:12.1-2:15.7 | G4 | Three simulated nodes, on files: a demonstration, not a measurement. |
| 2:16.0-2:25.4 | — | Where it fails. A confident wrong verdict: the guard catches it, the detector does not. |
| 2:25.8-2:31.8 | — | Two events at once: the outage is missed. It reaches a person only as a comms item. |
| 2:32.6-2:39.8 | — | The same held-out episodes: the naive rule decides more and errs more; SHAHID hands the rest to a person. |

The SIMULATED chip (motion graphics) or SIMULATED REPLAY chip (console footage) is on every frame; CONSTRUCTED
DEMONSTRATION DAY is on every `showcase` and `all_paths` beat. Shot 8 has no caption: its text is on the end card.

### Rebuild (10 Dec, about 20 minutes)

1. `<main>/video/.venv/Scripts/python video/demo3/capture.py` with `SHAHID_PY` set to the project venv's Python:
   the take and its marks in `video/build/demo3/` (about 5 min). A failed step before shot 7 stops it with nothing
   written; a missing hover target or a failed shot 7 is reported and the take kept. It then checks the operator
   log for the fast approval and the override.
2. `python video/demo3/build_hf.py --silent`: the footage scenes, overlay, captions and root of `video/demo3/hf/`, the deck
   clip's composition in `video/demo3/hf-deck/`; it warns on any caption held under 0.5 s plus 0.3 s a word.
3. In `video/demo3/hf/`: HyperFrames `check --json`, then `render --fps 30 --quality delivery --workers 2`
   (about 7 min); the same in `video/demo3/hf-deck/` for the 20 s clip.
4. Audio to −16 LUFS with ffmpeg `loudnorm` (two passes, true peak −1.5 dBTP), video stream copied; then the
   checks: `ffprobe` (length, 1920x1080, 30 fps), `ebur128`, and the SIMULATED chip at one frame per second.

## 5. Voice-over (10 Dec, evening)

A voiced version of the same cut, asked for after pass 5: `video/build/demo3/shahid_demo_3min_vo.mp4`. The picture,
the beats and the sound effects are those of section 4. What changes:

- **The voice.** ElevenLabs, voice Lily (premade), model `eleven_v4`, stability 0.5, similarity 0.75, chosen from
  three samples of the opening (Sarah, Lily, Matilda) for the most natural phrasing. One request per line, each
  carrying its neighbours' text so the delivery runs on from line to line; each take plays 6 % faster than
  delivered, pitch kept (ffmpeg `atempo`), because the voice reads about 2.3 words a second against the 2.6 the
  script was written for. The narrator is synthetic and the credits say so (`video/CREDITS.md`).
- **The words.** `narration3.py` holds the 25 lines, written as the screen prints them; its `SAY` table gives how the
  voice reads each number and "SHAHID": the name is sent in Arabic script with its vowel marks, شَاهِد, so the voice says shāhid
  ("witness"), chosen by ear from four takes; the respelling "Shaheed" of the first takes read as shahīd
  ("martyr"). Every line says what the screen shows
  at that moment, or what a silent-cut caption said; nothing new is claimed. In particular it never says "no false
  outages" (shot 8), and 0.999 is said as an evidence strength, not a probability.
- **The timing.** Each line starts on a beat of the take (the same anchors as the captions), its first word on
  that time, from the character timings ElevenLabs returns with the audio. `build_hf.py` stops the build when a
  line would end less than 0.15 s before the next one starts. The key words fall after what they name appears: "fails"
  at 1:56.5, after the red result at about 1:55.5; "excludes" at 2:09.5, when the coordinator's result shows.
- **The captions** are now the spoken words, each sentence shown from its first word, with the goal tag as
  before; the end card's line has no caption, since the card prints it.
- **The mix.** The sound effects play at half their silent-cut level under the voice, at 0.85 of it between lines;
  the whole mix goes to −16 LUFS as before.

### Narration sheet

Times are the film clock, from the first word to the last (`hf/voice.json`).

| Time | Goal | Spoken (as written on screen) | Source |
|---|---|---|---|
| 0:01.6-0:04.9 | — | At 06:15, 37 meters go silent. | 37, 06:15: `showcase.json`, group 06:15 (shot 1) |
| 0:05.1-0:10.3 | — | Did they lose power, or only their data? Same alarm, opposite answers. | shot 1's two cards |
| 0:10.6-0:26.1 | — | SHAHID is the trust layer between meter data and action. The transformer's own meter keeps counting: it is the witness. SHAHID weighs two causes against it, a rule table says who may act, and every step is logged. | shot 2's blocks (witness, two causes, escalation table, hash-chained log) |
| 0:26.4-0:35.0 | G1 | This is the operator console, replaying a simulated day. As the day steps on, the 37 silent meters turn red. | the SIMULATED REPLAY chip; the network map at 07:15 (shot 3) |
| 0:37.2-0:42.6 | G1 | They become one item for a person, decided 30 min after the silence began. | decided 06:45, 2 intervals (shot 3) |
| 0:43.8-0:50.0 | G1 | At 09:45, a data concentrator fails: 20 meters, a communication failure. | 09:45, 20 meters (shot 3) |
| 0:51.0-0:54.8 | G1 | A meter replaying old readings is flagged for an investigator. | m019 R1_REPLAY, investigator only (shot 3) |
| 0:56.2-1:07.2 | G2 | Every verdict says why, in numbers an engineer can check. If only data were lost, the transformer would see 4.42 kWh. It sees nothing. | 4.42, 0.00 on the card (shot 4) |
| 1:07.4-1:13.1 | G2 | Evidence strength for lost data: 0.003. An outage. | 0.003 on the card (shot 4) |
| 1:13.3-1:16.9 | G2 | The alternative is named, and so is what would change the call. | the card (shot 4) |
| 1:18.7-1:22.9 | G2 | The dotted line is what the transformer would track if only data were lost. | the trace's own legend |
| 1:24.1-1:30.0 | G3 | A person approves every outage: the AI never dispatches a crew or disconnects a customer. | silent cut caption (shot 5) |
| 1:31.0-1:37.2 | G3 | This one is too close to call. The system abstains, and a person decides, with a reason. | 0.145 inside the band (shot 5) |
| 1:42.4-1:47.8 | G3 | A communication failure stays provisional: re-checked 8 h after the silence. | due 17:45 for the 09:45 group (shot 5) |
| 1:48.1-1:52.8 | G3 | Approvals under 5 s are flagged, and every action is hash-chained. | 5 s, `ui/oplog.py:19` (shot 5) |
| 1:53.0-1:57.0 | G3 | Change one digit in a copy of the log, and verification fails. | the tamper test (shot 5) |
| 1:58.3-2:05.7 | G4 | Nodes share signed patterns, never readings or meter ids. Here, one bulletin carries a meter id. | the view's text; the exchange's name (shot 6) |
| 2:06.9-2:10.6 | G4 | The coordinator checks each bulletin, and excludes this one. | the view's text: the coordinator checks every bulletin (shot 6) |
| 2:11.8-2:16.1 | G4 | Three simulated nodes: a demonstration, not a measurement. | silent cut caption (shot 6) |
| 2:16.3-2:22.1 | — | Where it fails: a feeder outage, called a comms failure at 0.999. | 38 meters, 0.999 (shot 7a) |
| 2:22.7-2:25.7 | — | The guard catches it. The detector does not. | rule G1-fits-neither (shot 7a) |
| 2:26.1-2:32.3 | — | Two events at once: the outage is missed. It reaches a person only as a comms item. | 52 meters, >0.999 (shot 7b) |
| 2:32.5-2:40.7 | — | Same held-out episodes: a naive rule decides more, and errs more. SHAHID hands the rest to a person. | shot 7c |
| 2:41.1-2:44.7 | — | 72.3% decided without a person. | 0.723 (C7-01, CLF-03; shot 8) |
| 2:45.1-2:49.7 | — | SHAHID, Arabic for witness. It asks the transformer. | the end card (shot 8) |

### Rebuild the voiced cut

1. `ELEVENLABS_API_KEY` set, or `--key-file PATH`: `python video/demo3/voiceover.py` requests each line whose text,
   voice, model or settings changed (the others are kept), stores the raw take and its timings in `voice/`, and
   writes the film's take to `hf/assets/voice/`. `--reprocess` remakes the film's takes from the raw ones, with no
   request. The key is never written or printed.
2. `python video/demo3/build_hf.py` (the voiced cut; `--silent` rebuilds section 4's cut, unchanged), then steps 3
   and 4 of section 4, rendering to `shahid_demo_3min_vo.mp4`.
