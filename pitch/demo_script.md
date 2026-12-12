# SHAHID live demo script: 3:00, offline replay console (SIMULATED)

Everything on screen is a SIMULATED replay of stored simulated days on a SimBench network. It runs through the
frozen detector and the v1_2m routing policy, with the re-check run on the delivered readings and their energy.
It is not live data, and no operator has used the console. Say this in the opening sentence and leave the amber
`LINK: SIMULATED REPLAY` chip visible. Only behaviour the console really has is shown: detect, explain, route to a
person, wait and re-check, override with a reason, verify the log.

Two people: **Driver** (hands on the console) and **Voice** (speaks). If one person does both, speak only while the
screen settles.

## Before going on stage (offline, no network)

1. `python -m streamlit run ui/app.py --server.headless true --server.address localhost` in the repository root,
   started at least 5 minutes ahead, browser at 125% zoom, presentation toggle on.
2. Reset the operator log to a copy kept for the demo, so the chain starts clean and verifies.
3. Tab 1: scenario `feeder_outage`, replay time 10:45. Tab 2: scenario `concentrator_comms`, replay time 15:00.
4. Tab 3: the recorded console fallback, `video/build/shahid_console_fallback.mp4`, paused at 0:00 (see the fallback
   cue below).
5. Do not use the `showcase` day: its abstention tile and resolution-limit warning mislead.
6. Rehearse once per tab. If a screen text differs from the one named here, say what the console shows.
7. Optional click-through: scenario `all_paths` (a CONSTRUCTED day, not evidence), replay time 23:45: one item of every route the simulator can produce on this day, including Unsupported, Upstream item and the lanes Provisional, Audit sample, Escalated to supervisor and Meter health (all in the Queues view). Say it is constructed: it shows that each path fires, never a rate.

## Timeline (3:00)

| Time | Tab and view | Driver does | Voice says (SIMULATED) |
|---|---|---|---|
| 0:00 | 1, `feeder_outage` 10:45, Situation | Select the silent group "38 m silent" in the event feed; show the evidence card | "This is a replay of a simulated day. At 10:00 the largest feeder lost power. A powered meter on another feeder went silent at the same moment and joined the group. The frozen test called it a communication failure at 0.9992." [EXP-01] |
| 0:30 | 1, route line, then Queues | Point at the route line and the reason text; show the item in the queue for a person | "The Phase 2 policy has a guard. This evidence fits neither cause well enough, so the case goes to a person. Nobody is dispatched. The console cannot dispatch." [P11-03, P11-18] |
| 1:00 | 2, `concentrator_comms` 15:00, Provisional lane | Show the Provisional lane, the re-check clock and the action line on the card (rule R3, ticket kind) | "A concentrator failed at 14:00. The test is confident it is a data failure, so the item waits in its own lane. Not human work: the card names its one automatic action, a ticket for the data team, never a crew. Its re-check is due 8 hours after the silence began." [P11-04] |
| 1:25 | 2, move replay time to 23:45 | Show the outcome of the re-check | "The re-check has run. If the stored readings had not come, a person would have the case. A provisional item is never closed for good without it. Here is what the console shows." |
| 1:55 | 1, the 38-meter group, Override | Click Override, type a reason, choose the replacement cause, confirm | "I am the operator. I override with a reason and a replacement cause: outage. Override, approve, defer or escalate are all the console can do. Every one needs a person." |
| 2:25 | 1, Audit view | Press Verify chain (green); open the tamper test, change one character in the copy, verify again (fails at that entry) | "Every decision and every action goes into a hash chain. I change one character in a copy. Verification fails at that entry." [C9-01] |
| 2:50 | 1, Situation | Stop moving | "The verdicts came from the frozen method. The data is simulated. When the meters go quiet, the transformer still talks." |

## What the jury should take away

- A confident wrong verdict (0.9992) is caught by the guard and goes to a person (policy v1_2m, re-check on delivered
  readings and their energy, SIMULATED; ledger EXP-01, P11-03, P11-18).
- A provisional item is not human work and has a visible 8 h clock (P11-04).
- The person acts with a reason, and the action is in a tamper-evident log (C9-01).
- The AI never dispatches; the person always decides (invariant I5, `configs/escalation.yaml`).

## Live injection (optional, not in the 3:00 timeline)

The console's "Live injection" form refuses, with one sentence, an event that starts after 22:30 or lasts under 2
intervals (30 minutes): the frozen detector shows nothing for it. Inject an event that starts at 22:30 or earlier
and lasts 30 minutes or more. If the day cannot be computed, the console says so and keeps the stored days: carry on
with the stored days and do not retry on stage.

## Web demo (for judges after the talk)

Hand over `web/shahid_demo.html` (USB key or the repository): it opens offline in any browser. Suggest the tab
"Break the grid": the judge picks a power cut or a data failure and sees the stored verdict, including the honest
failures. Every verdict there is precomputed by the same pipeline; say so.

## Fallback cue (the console stalls for 10 seconds)

- **Trigger:** the expected screen does not appear within 10 seconds of a beat's time, the browser shows an error,
  the chain chip shows red before the tamper test, or the clock reaches 0:30 with the 38-meter group not selected.
- **The sentence Voice says, word for word:** "Switching to the recording of the same demo."
- **The file Driver opens:** `video/build/shahid_console_fallback.mp4`, tab 3. It is the silent recording of the
  console walk, built by `video/build.py --cut short fallback` (its own step: no voice, no scenes; see `video/QUEUE.md`), with its
  own SIMULATED chips. If that file is missing, play `video/build/shahid_demo_short.mp4`.
- **Action:** press play at the beat that matches the clock. Voice keeps reading the beats of the table over the
  silent video. Do not retry live. Never return to the console: finish the demo on the video, then go to slide 7.
- If the console fails after 2:25, say the 2:25 sentence over the video's audit scene.

## If a question comes during the demo

"Please hold it for the Q&A; the answers are in our claims ledger." Then continue.
