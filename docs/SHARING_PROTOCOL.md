# SHAHID sharing protocol (collective defence design) [SIMULATED]

Status: design document, drafted 25 Nov 2026 (T07 step 1). Everything is SIMULATED on SimBench grids; no
utility data exists and no multi-node network was ever deployed. What was measured is limited to
protocol 08 (two nodes, ledger P2D-10) and, once run, protocol 13 (simulated poisoned peers, development
data only). The remainder is a PROPOSED design and is labelled so.

## 1. What a node shares, what stays local, and why

| Item | Class | Why |
|---|---|---|
| Shape parameters of the noise model: `rho_by_lead`, `sigma_mult_by_lead`, `rho1_by_lead`, `sigma1_mult_by_lead`, `gap_acf1` (dimensionless) | shared (measured in protocol 08) | carry no readings and no site scale |
| Bulletin of a confirmed event: cause class, lead, group size class, outcome, no identifiers | shared (PROPOSED, not built) | lets other nodes learn failure signatures |
| Gap scale and baseline (`gap_sd`, `gap_const`) | local | site-specific, in kWh |
| Meter readings, meter and customer identifiers, addresses | local, never leave the node | personal data and utility asset data |
| Network topology, feeder names, transformer identifiers | local | utility asset data |
| Verdicts and crew decisions | local | authority stays with the local human operator (I5) |

Rule of data minimisation: a field leaves a node only if the receiving node cannot use it to recover any
reading or identity, and only if a measured or argued benefit exists. Protocol 08 measured that sharing
shape parameters gives almost nothing a new site cannot fit itself within a day (P2D-10), so the shared set
is deliberately small.

## 2. Bulletin schema (JSON, version 1, PROPOSED)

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
| `events` | object[] (optional, PROPOSED) | `{cause: "OUTAGE" or "COMMS", lead: int, size_class: "1-2", "3-9" or "10+", confirmed: bool}` |
| `sig` | string | hex hash of the canonical JSON (integrity, not authenticity) |

Example (SIMULATED, illustrative placeholders in angle brackets stand for fitted floats):
```json
{"schema":"shahid-bulletin/1","node":"n-7f3a","epoch":1,"n_days":28,"n_groups":<int>,
 "rho_by_lead":[<f>,<f>,<f>,<f>,<f>,<f>],"sigma_mult_by_lead":[<f>,<f>,<f>,<f>,<f>,<f>],
 "rho1_by_lead":[<f>,<f>,<f>,<f>,<f>,<f>],"sigma1_mult_by_lead":[<f>,<f>,<f>,<f>,<f>,<f>],
 "gap_acf1":<f>,"events":[],"sig":"<sha256 of the fields above>"}
```

## 3. Aggregation and distrust

A receiving node holds its own fit and a set of peer bulletins. Options (all fixed in protocol 13):
- **mean**: coordinate-wise mean over peers (the naive option).
- **median**: coordinate-wise median over peers (robust).
- **trim**: coordinate-wise trimmed mean, dropping the largest and smallest value (robust).

Bulletins are first validated: schema, ranges of section 2, finite numbers. An invalid bulletin is
dropped and logged. A node excludes a bulletin that fails validation, records the exclusion, and falls
back to its own local fit when fewer than three valid peers remain. Shared parameters never replace local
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

## 4. Mapping to the brief's concepts

- **Lightweight multi-agent**: each substation node is an autonomous agent with local state, a fixed
  message format and no central controller; there is no negotiation and no learning loop.
- **Federated**: only model parameters (never data) are exchanged and combined. There is no gradient
  training, one round only, and the aggregator is a local rule, so "federated" holds in the
  data-stays-local sense only.
- Claims limit: protocol 08 measured two nodes and showed no usable gain from shared parameters. Nothing
  here claims a deployed or scaled network. Event bulletins and an upstream coordinator are PROPOSED.

## 5. Legal note

Meter readings and customer identifiers are treated as personal data and never leave the node, which is
the conservative reading under any personal-data regime. Tunisia's organic personal-data law is deliberately not cited: the official pages (inpdp.tn, legislation.tn) could not be opened from
the work environment on 25 Nov 2026, and under I4 an unsourced legal statement is not made. A human must
source it before the report cites it.
