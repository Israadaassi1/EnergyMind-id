# SHAHID sharing protocol (collective defence design) [SIMULATED]

Status: design document, drafted 25 Nov 2026 (T07 step 1). Everything is SIMULATED on SimBench grids; no
utility data exists and no multi-node network was ever deployed. What was measured is limited to
protocol 08 (two nodes, ledger P2D-10) and protocol 13 (simulated poisoned peers, development data only,
P13-01 to P13-05). The bulletin schema and its signing are built as files (`schemas/bulletin.schema.json`,
`shahid/bulletin.py`, `tests/test_bulletin.py`). Since 2 Dec 2026 (T41) a coordinator and three simulated nodes
exchange them through a shared folder (`shahid/collective.py`, console view Collective, `tests/test_collective.py`): a
demonstration on files, not a network and not a measurement. Since 5 Dec 2026 (EVENTS) the optional `events[]` field
has a producer, the console operator's decisions (`shahid/signatures.py`; section "Failure signatures" below).
The remainder is a PROPOSED design and is labelled so.

## 1. What a node shares, what stays local, and why

| Item | Class | Why |
|---|---|---|
| Shape parameters of the noise model: `rho_by_lead`, `sigma_mult_by_lead`, `rho1_by_lead`, `sigma1_mult_by_lead`, `gap_acf1` (dimensionless) | shared (measured in protocol 08) | carry no readings and no site scale |
| Bulletin of a confirmed event: cause class, lead, group size class, outcome, no identifiers (the optional `events[]` field, produced from operator decisions by `shahid/signatures.py`) | shared (IMPLEMENTED on files, SIMULATED; no measured benefit) | lets other nodes learn failure signatures; shown to a person as context, never an input to a verdict |
| Frozen detector thresholds (`results/detector_params.json`) | knowledge: shared read-only from the frozen release, never re-fitted on a peer's data | a threshold tuned on a peer's data would import that peer's site and any poisoning into the local decision rule; the frozen release is the one reviewed source |
| Silence onsets (time and size of each silent group) | local | an onset time together with a group size can locate the affected customers; only the coarse `events[]` summary (cause, lead, size class, confirmed) may be shared |
| Gap scale and baseline (`gap_sd`, `gap_const`) | local | site-specific, in kWh |
| Meter readings, meter and customer identifiers, addresses | local, never leave the node | personal data and utility asset data |
| Network topology, feeder names, transformer identifiers | local | utility asset data |
| Verdicts and crew decisions | local | authority stays with the local human operator (I5) |

Rule of data minimisation: a field leaves a node only if the receiving node cannot use it to recover any
reading or identity, and only if a measured or argued benefit exists. Protocol 08 measured that sharing
shape parameters gives almost nothing a new site cannot fit itself within a day (P2D-10), so the shared set
is deliberately small.

## 2. Bulletin schema (JSON, version 1, built as a file)

| Field | Type | Unit / values |
|---|---|---|
| `schema` | string | `"shahid-bulletin/1"` |
| `node` | string | pseudonymous node id (random, not a place name) |
| `epoch` | int | fit counter, monotone per node |
| `n_days` | int | days of fault-free data behind the fit |
| `n_groups` | int | silent groups seen (support) |
| `rho_by_lead`, `rho1_by_lead` | float[6] | dimensionless, in [0, 1) |
| `sigma_mult_by_lead`, `sigma1_mult_by_lead` | float[6] | dimensionless multipliers, > 0 |
| `gap_acf1` | float | dimensionless, in [-1, 1] |
| `events` | object[] (optional; produced by `shahid/signatures.py`) | `{cause: "OUTAGE" or "COMMS", lead: int, size_class: "1-2", "3-9" or "10+", confirmed: bool}` |
| `sig` | string | hex HMAC-SHA256 of the canonical JSON (sorted keys, no spaces, without `sig`) in the prototype; Ed25519 signature per node in production |

The machine-readable contract is [schemas/bulletin.schema.json](../schemas/bulletin.schema.json) (closed:
`additionalProperties: false` at every level, so a meter id, reading, customer or address field cannot be
added; `tests/test_bulletin.py` checks this). `shahid/bulletin.py` builds a bulletin from a protocol-13
vector, signs it and verifies it (`python -m shahid.bulletin example` prints one SIMULATED example). The
prototype key is a fixed demo key written in the module (not a secret) and no key file exists. A shared-key
HMAC shows that the bulletin was not altered by anyone without the key; it does not show which node sent
it. Production would use one Ed25519 key pair per node; this is PROPOSED and not built.

Example (SIMULATED, illustrative placeholders in angle brackets stand for fitted floats):
```json
{"schema":"shahid-bulletin/1","node":"n-7f3a","epoch":1,"n_days":28,"n_groups":<int>,
 "rho_by_lead":[<f>,<f>,<f>,<f>,<f>,<f>],"sigma_mult_by_lead":[<f>,<f>,<f>,<f>,<f>,<f>],
 "rho1_by_lead":[<f>,<f>,<f>,<f>,<f>,<f>],"sigma1_mult_by_lead":[<f>,<f>,<f>,<f>,<f>,<f>],
 "gap_acf1":<f>,"events":[],"sig":"<HMAC-SHA256 hex of the fields above>"}
```

### Failure signatures (`events[]`), built as files on 5 Dec 2026 (EVENTS) [SIMULATED]

Phase 1 promised a bulletin of frozen thresholds and anonymous failure signatures. The `events[]` field now has a
producer and a consumer (`shahid/signatures.py`, `tests/test_signatures.py`); it is a demonstration, not a measurement.

- **Producer.** A node's confirmed events come from its own operator log, never from ground truth (I3). For each
  verdict the last decision a person took counts: an approval of an outage or a communication failure (the class the
  person was shown), or an override that names one of those two causes. A fast approval (the console's
  rubber-stamp flag) confirms nothing, and a later deferral or escalation withdraws an earlier confirmation. Uncertain, withheld (UNSUPPORTED, UPSTREAM),
  deferred and escalated items leave nothing. Each event keeps the schema's four coarse fields (cause, decision lead,
  size class, confirmed): no time, item hash, user, reason or meter id leaves the node.
- **Exchange.** In the three-node exchange the console's node (`n-a1b2`) shares the events of its operator log; the
  two other nodes share fixed SIMULATED placeholders written in `shahid/collective.py`. The signature covers the
  events, so a bulletin altered after signing, or one carrying a field the closed schema forbids, is excluded and
  its events count for nothing. The exchange log records how many events each accepted bulletin carried.
- **Consumer.** A node counts its peers' confirmed events by cause, size class and lead, from accepted bulletins
  only and never its own. The console shows the counts in the Collective view and, after an exchange, one template
  sentence in the item detail for the same size class and decision lead. They never enter the detector, a verdict,
  a route or a re-check (I5); the sentence is a template (I6); a test checks that no decision path reads them.
- **Not done.** No study measured whether peers' signatures help a person decide; the two peers' events are
  placeholders, not operator decisions; a member with a valid key can still send false events (they reach a caption,
  not a decision), and the shared demo HMAC key cannot tell which node sent a bulletin (Ed25519 per node is PROPOSED).

## 3. Aggregation and distrust

A receiving node holds its own fit and a set of peer bulletins. Options (all fixed in protocol 13):
- **mean**: coordinate-wise mean over peers (the naive option).
- **median**: coordinate-wise median over peers (robust).
- **trim**: coordinate-wise trimmed mean, dropping the largest and smallest value (robust).

Bulletins are first validated: schema, ranges of section 2, finite numbers. What the protocol 13 code
(`shahid/p13_poisoning.py`, frozen) does today: `aggregate()` drops an invalid peer silently (no log, no
exclusion record), and with fewer than three valid peers the trim rule returns the coordinate-wise median of
those peers; there is no fallback to the node's own fit in that code. The design intent is stronger: log
the exclusion and fall back to the local fit when fewer than three valid peers remain. The three-node exchange of
`shahid/collective.py` (T41) does exactly that, in new code beside the frozen study; in the protocol 13 study it stays PROPOSED and
not built, because the P13 numbers are frozen. Signature checking (`shahid.bulletin.verify`) is a separate
step before aggregation and is not part of the P13 runs. Shared parameters never replace local
calibration: the node keeps checking its own coverage on its own fault-free days.

**What protocol 13 measured** (six simulated peers on one grid, development data, ledger P13-01 to
P13-05; SIMULATED). Only one attack hurt: narrowing the noise multipliers (intervals too tight, so more
false outage verdicts). Against it, the plain mean broke when two peers were coordinated, and so did the
trimmed mean that drops one value per side, because two attackers on the same side survive a one-per-side
trim. The median held with two coordinated attackers and broke at three of six, where every rule broke.
The other four attacks did not break any rule. So the design recommendation is the median, with at most
about a third of peers assumed hostile, and a trim must drop at least as many values per side as there
are assumed attackers. The margins are small and the limits are design choices, so this is a development
result on simulated peers, not a guarantee. A coordinated majority defeats any coordinate-wise rule.

**Tighten-only acceptance (protocol 13 addendum B, built: `shahid/sharing.py`; development-only, post-hoc;
ledger P13-06 to P13-09; SIMULATED).** After aggregation the node accepts from its peers only what widens its
own intervals: each sigma multiplier and the gap autocorrelation become the larger of the local and the shared
value, and the persistence (rho) vectors are never taken from peers, because their effect has no cautious
sign. A bulletin that fails validation is not accepted at all. A peer can then only widen the node's
intervals, never narrow them. Wider intervals are not the same as fewer outage verdicts (with a much wider
COMMS spread, a residual near zero can still turn into OUTAGE), so the effect on verdicts was measured, on the
stored protocol 13 evidence. With the guard no rule broke under any of the five tested attacks up to three of six peers, and under
NARROW the fault-free outage rate stayed at the local-only 0.00042 per meter-day at two and three of six. The guard has a cost: with
honest peers it moves 0.0043 (mean) or 0.0040 (median, trim) of CP5 decisions to UNCERTAIN, about what local
fitting does, and it does not stop widening, which still moves about 0.036 of CP5 decisions to UNCERTAIN at
three of six. So a poisoner can still push the node towards abstention, where a person decides. This guard was
designed after the protocol 13 results were seen and is rescored on the same development data: it is a design
result, not a confirmed defence.

## 4. Mapping to the brief's concepts

- **Lightweight multi-agent**: each substation node is an autonomous agent with local state, a fixed
  message format and no central controller; there is no negotiation and no learning loop.
- **Federated**: only model parameters (never data) are exchanged and combined. There is no gradient
  training, one round only, and the aggregator is a local rule, so "federated" holds in the
  data-stays-local sense only.
- Claims limit: protocol 08 measured two nodes and showed no usable gain from shared parameters. Nothing
  here claims a deployed or scaled network. Event bulletins are built on files with no measured benefit (section "Failure signatures"); an upstream
  coordinator for rotating cuts is PROPOSED.

## 5. Legal note

Meter readings and customer identifiers are treated as personal data and never leave the node, which is
the conservative reading under any personal-data regime. This note is a statement of sources, not legal advice.

**Law in force.** *Loi organique n° 2004-63 du 27 juillet 2004, portant sur la protection des données à
caractère personnel* (Organic Law no. 2004-63 of 27 July 2004 on the protection of personal data). Article 4
defines personal data as information that identifies a person directly or indirectly, and Article 2 applies the
law to automated and non-automated processing by natural or legal persons. Source read on 8 Dec 2026: the
French text of the law on the site of the Tunisian National Institute of Statistics (a government site, not the
Journal Officiel),
<https://www.ins.tn/sites/default/files/2020-04/Loi%2063-2004%20Fr.pdf>. The national authority is the INPDP
(Instance nationale de protection des données personnelles), <https://www.inpdp.tn>. The INPDP site could not be
opened from the work environment on 8 Dec 2026, so its own statement of the law is not confirmed. The Journal
Officiel de la République Tunisienne issue and page of the law are not confirmed.

**Bill.** The proposal (reference [22]) cites a bill of 132 articles heard before the Commission des droits et
libertés of the Assemblée des représentants du peuple on 17 February 2026
(<https://businessnews.com.tn/?p=1388983>, a press report of 18 February 2026, secondary). The report says the
committee had begun its detailed review of the first chapter. A later press report shows the committee still
examining it on 20 May 2026 (<https://fr.allafrica.com/stories/202605210089.html>, secondary). Adoption: not
confirmed. No primary source (the Assembly's site or the Journal Officiel) was reachable, and we found no report
of a plenary vote. We therefore state that Organic Law 2004-63 is the law in force until a primary source says
otherwise.

**What this means for the design.** Readings and meter identifiers stay on the node, and a bulletin carrying a
meter identifier is excluded by the coordinator (`python -m shahid.collective privacy`). We have not assessed
whether the 2004 law requires a prior declaration to the INPDP for a utility deployment; a lawyer or the utility's
data-protection officer must decide that. SHAHID does not claim compliance.

## 6. Node types: neighbourhoods, factories, microgrids (design, PROPOSED)

The brief names three kinds of node. Only the neighbourhood substation is built and evaluated; factory and
microgrid nodes are a design. None was simulated, so nothing in this section is measured.

| Node | Witness for "power lost or only data lost" | What it may share | What differs |
|---|---|---|---|
| Neighbourhood substation (built) | the MV/LV transformer meter, which sees every customer's consumption plus losses | the bulletin of section 2: shape parameters and failure signatures | the evaluated case (SimBench low-voltage grids, SIMULATED) |
| Factory (an industrial customer behind its own transformer or MV connection) | the factory's own MV meter, or the utility's feeder meter when it has none | failure signatures, through the coordinator only; shape parameters fitted on one customer describe that firm's production rhythm, so they would travel only pooled across several factories | a silent group is usually one or two meters, where the transformer's evidence is weakest; process loads switch in steps, so a residential noise model does not transfer |
| Microgrid (local PV and storage, able to run islanded) | the meter at the point of common coupling together with the inverter and storage meters | failure signatures | when it islands, customers keep power while the utility side sees the flow stop: the transformer meter alone would read an outage where there is none. A microgrid group needs its own witnesses; without them the console's withholding route (UNSUPPORTED: the witness cannot serve, a person decides) is the safe default |

- **Pooling by type.** The bulletin has no node-type field today (the schema is closed). A second schema version
  would add one, as a closed list of the three types, so the coordinator aggregates only within a type. Mixing types
  is safe under tighten-only acceptance (a factory's wider spreads can only widen a neighbourhood's intervals), but
  wider intervals send more items to a person. PROPOSED, not built.
- **Privacy.** A factory's load shape is business data, and a small size class with a lead and a pseudonymous node
  id can single out one firm when few factories take part. A factory node therefore sends its failure signatures
  only to the coordinator, which publishes counts pooled over at least as many nodes as the median needs.
- **Authority.** In every node type, verdicts and crew decisions stay with the local operator (I5); no node receives
  another node's verdicts.
