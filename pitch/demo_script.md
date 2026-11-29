# SHAHID live demo script: 3 minutes, offline replay console (SIMULATED)

Everything on screen is a SIMULATED replay of stored simulated days on a SimBench network, run through the
frozen detector and the v1_2m routing policy on an arrival-only replay (the energy content rule E2 is inactive). It is not live data and no operator has used the console. Say
this in the first sentence and leave the amber `LINK: SIMULATED REPLAY` chip visible.

Two people: **Driver** (hands on the console) and **Voice** (speaks). If one person does both, speak only
while the screen settles.

## Before going on stage (offline, no network)

1. `python -m streamlit run ui/app.py --server.headless true --server.address localhost` in the repository root
   (started at least 5 minutes ahead, browser at 125% zoom, presentation toggle on).
2. Reset the operator log to a copy kept for the demo, so the chain starts clean and verifies.
3. Open the first scenario `feeder_outage` at its default cursor (10:30). Open `concentrator_comms` and
   `small_group` in two spare browser tabs, each at its default cursor.
4. Start the recorded fallback video (`video/build/`, made by T10) in a fourth tab, paused at 0:00.
5. Do not use the `showcase` day (its abstention tile and resolution-limit warning mislead).
6. Rehearse once per tab: the screen texts named below must match what the console shows. If a name differs,
   say what the console shows, not what this script says.

## Timeline

| Time | Scenario and tab | Driver does | Voice says (SIMULATED) |
|---|---|---|---|
| 0:00 | `feeder_outage`, cursor 10:30, Situation view | Select silent group 7 (38 meters) in the event feed; show the evidence card | "This is a replay of a simulated day. At 10:00 the largest feeder lost power. A powered meter on another feeder went silent at the same moment and joined the group. Version 1 called this a communication failure at 0.999 and would have handled it alone." |
| 0:25 | same | Point at the route line and the reason text, then the Queues tab: the item sits in the Outage queue | "The Phase 2 policy has a guard. Here the evidence fits neither cause, so it goes to a person, not to a provisional lane. Nobody is dispatched. The person decides." |
| 0:50 | `concentrator_comms`, cursor 58 (14:30) | Show the Provisional lane and the re-check countdown | "A concentrator failed. The test is confident it is a data failure, so this item waits in its own lane. It is not human work. Its re-check is due 8 hours after the silence began, and if the stored readings do not come, it goes to a person." |
| 1:25 | `small_group`, cursor 38 (09:30) | Show the small-group WATCH item and its due time | "Two meters, a small group. The test cannot be sure, so the policy watches it for one hour. If the first reading arrives with power in it, it closes. If not, a person sees it. This is the blind spot: small groups wait." |
| 1:55 | any open outage item | Click Escalate, type a reason, confirm; open Queues, Escalated to supervisor tab | "I am not sure, so I escalate. It moves to the supervisor lane with my reason. The console can approve, override, defer or escalate. It cannot dispatch a crew." |
| 2:25 | Audit tab | Press verify (green); open the tamper test, change one character in the copy, verify again (fails at that entry) | "Every decision and every action goes into a hash chain. I change one character in a copy. Verification fails at that entry." |
| 2:50 | Situation view | Stop moving | "The verdicts came from the frozen method. The data is simulated. When the meters go quiet, the transformer still talks." |

## What the jury should take away

- A confident wrong verdict is caught by the guard and goes to a person (policy v1_2m on arrival-only replay, E2 inactive, SIMULATED;
  ledger P11-03, P11-18, EXP-01).
- A provisional item is not human work and has a visible clock (P11-04).
- Small groups wait for a watch, then a person (P11-17).
- The AI never dispatches; the person always decides (invariant I5, `configs/escalation.yaml`).

## Switch-over point to the recorded fallback

- **Trigger:** the console does not show the expected screen within 10 seconds of a beat's timestamp, the
  browser shows an error, the chain banner shows red before the tamper test, or the clock reaches 0:30 with
  group 7 not selected.
- **Action:** Voice says "Switching to the recording of the same demo" and Driver switches to the fallback
  tab and presses play at the matching beat; the video carries its own timestamps and the SIMULATED tag. Do
  not retry live. Then continue speaking over the video.
- **Return:** never. Finish the demo on the video, then go to slide 7.
- The tamper test is the last live beat. If the console fails after 2:25, say the sentence of 2:25 over the
  video's audit scene.

## If a question comes during the demo

"Please hold it for the Q&A; the answers are in our claims ledger." Then continue.
