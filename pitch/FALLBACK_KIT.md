# Fallback kit and rehearsal protocol (SIMULATED demo)

Everything the jury sees is a SIMULATED replay. This kit makes the demo survive a dead laptop, a dead network
or a dead console. No numbers here beyond the claims ledger; times are rehearsal targets, not results.

## 1. What goes on the USB key and the second laptop

Two copies of everything: the USB key and a second laptop that has already run the console once.

| Item | Source | Check |
|---|---|---|
| Recorded console fallback (the live demo, same beats, SIMULATED tag) | `video/build/`, made by T10 | plays from a local player, no network, sound off works |
| Demo video, the submitted file (the console short cut, subtitled, SIMULATED) | `video/build/shahid_demo_short_subtitled.mp4` (not tracked; sha256 in `video/README.md`) | sha256 matches; plays offline |
| Explainer (a second video, no console) | `docs/media/shahid_explainer.mp4` | plays offline |
| Web demo (the same stored days, no Python) | `web/shahid_demo.html` | opens offline in two browsers; the Audit tab shows a verified chain |
| Deck as PDF (10 slides) | exported from `pitch/deck.md` | opens in two viewers, fonts embedded |
| One-page cheat sheet | below | printed twice |
| Repository checkout and `.venv` | the Phase 2 commit used for the finals | `python -m shahid.models verify` exits 0 |
| `demo_script.md`, `speaker_script.md`, `qa.md` | `pitch/` | printed |

**Cheat sheet (one page).** The one sentence: "When the meters go quiet, the transformer still talks." Say
SIMULATED in the first 20 seconds. Never say "validated" or "deployed". The AI never dispatches. Promise 1 not
met, and why (ledger P11-09). Ask STEG one question: does the low-voltage side of the transformer have a meter?
(Without it SHAHID has no witness.) Switch rule: 10 seconds late means switch to the video.

## 2. Check the console starts offline (before the slot, 30 minutes ahead)

1. Turn off Wi-Fi and unplug the network cable.
2. From the repository root: follow the README quickstart, then
   `python -m streamlit run ui/app.py --server.headless true --server.address localhost`.
3. `bash scripts/check_quickstart.sh` runs the same commands in a fresh clone; run it once at home, not at the
   venue (it takes time).
4. Open the three scenarios (`feeder_outage` at 10:30, `concentrator_comms`, `small_group`), press verify in
   the Audit tab, and confirm the chain is green.
5. Reset the operator log to the clean demo copy. Close every other program.

## 3. Switch-over rule

As in `demo_script.md`: if the console is not on the expected screen within 10 seconds of a beat, shows an
error, or shows a red chain banner before the tamper test, say "Switching to the recording of the same demo",
play the fallback at the matching beat, and do not return to live.
If no video plays either, open `web/shahid_demo.html` at `#day=feeder_outage_morning&t=27&g=5`: the same stored day,
no Python needed.

## 4. Hostile-juror drill (use `qa.md`)

- **Who asks:** a teammate who did not write the answer plays a harsh power-engineering judge; a second one
  plays an ML judge. They pick questions at random, then add one follow-up of their own.
- **Timing:** 20 questions in two rounds of 10; 30 seconds per answer; the asker stops the clock at 30 s.
- **Scoring (per answer, 0 to 2):** 2 = within 30 s, honest about the limit, cites the ledger row or file;
  1 = correct but long or missing the citation; 0 = overclaims (validated, deployed, real data) or evades.
  Any overclaim is an automatic fail for that question and is rerun until clean.
- **Pass:** every question scores 1 or more, no overclaim, and the six hardest (Q1, Q3, Q5, Q8, Q12, Q15)
  score 2 twice in a row.

## 5. One run by a non-engineer

At least once, someone who is not on the team (a friend or relative) watches the 5-minute talk and the demo,
then answers three questions without help: What problem does it solve? Where is a person in the loop? What
does "simulated" mean here? Rewrite any slide or sentence they cannot answer from. Record their words.

## 6. Rehearsal schedule

At least five full runs (5 minutes of slides plus 3 minutes of demo), between 9 and 13 December, with at least
one on the second laptop and one on the fallback video only. After each run write three lines: total time,
the one sentence that stumbled, and what changed.

## 7. Venue dress rehearsal checklist

| When (slot minus) | Do | Target time |
|---|---|---|
| 60 min | Arrive, power, projector resolution, mirror the screen, sound check | 10 min |
| 45 min | Offline console start (section 2), three scenarios opened | 10 min |
| 30 min | Full dry run of slides and demo at stage speed; Voice and Driver check handover | 8 min |
| 20 min | Switch-over test: play the fallback at one beat and return | 3 min |
| 10 min | Reset operator log, reset scenarios to default cursors, notifications off | 5 min |
| 2 min | Water, clicker, first slide up, the cheat sheet on the table | 2 min |

If the venue offers no time slot for a rehearsal, run sections 2 and the switch-over test in the first 30
minutes after arrival.
