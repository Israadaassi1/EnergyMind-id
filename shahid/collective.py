"""Three-node collective defence, run end to end on files: signed bulletins, a coordinator, tighten-only receipt.

Run: python -m shahid.collective [honest|poisoned|tampered|privacy] [--out DIR]

Origin: ORIGINAL. Status: IMPLEMENTED; SIMULATED; a demonstration, never a measurement (no rate, no ledger row).
Builds the parts docs/SHARING_PROTOCOL.md left PROPOSED, without touching the frozen protocol 13 code:
  1. Three simulated nodes. Their local shape parameters are three of the six honest vectors of protocol 13
     (results/p13/evidence.npz, key "honest": each fitted on a different development week of semiurb5).
  2. Each node signs its bulletin (shahid.bulletin, HMAC with its own demo key: not a secret) and writes it to a
     shared folder, the file transport: <out>/bulletins/<node>.json. Nothing else leaves a node.
  3. The coordinator reads the folder, checks each bulletin against the closed schema and against the key of the
     node it names, logs every acceptance or exclusion with its reason in a hash-chained log
     (<out>/exchange_log.jsonl), and aggregates the accepted vectors with the median (the protocol 13
     recommendation). With fewer than MIN_PEERS accepted bulletins it publishes no aggregate, and every node keeps
     its local fit: the fallback that SHARING_PROTOCOL section 3 states as the design intent.
  4. Each node takes the aggregate tighten-only (shahid.sharing.accept): its intervals can widen, never narrow.
  5. Anonymous failure signatures (shahid.signatures): each bulletin carries its node's confirmed events (cause,
     decision lead, size class); the console node's come from its own operator log, the two other nodes' are
     fixed placeholders (PLACEHOLDER_EVENTS). The coordinator counts the events of accepted bulletins only, and
     the console node sees its peers' counts as context for a person: they never change a verdict (I5).
Runs: honest (all three honest); poisoned (an insider with a valid key sends NARROW, protocol 13's harmful
attack); tampered (a bulletin altered after signing); privacy (a bulletin that carries a meter id).
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from shahid import bulletin, explain, sharing, signatures
from shahid import p13_poisoning as P

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ui" / "collective"           # console runs write here (git-ignored); never results/ (I7)
NODES = ("n-a1b2", "n-c3d4", "n-e5f6")     # pseudonymous ids (schema: n- and 4 to 16 hex digits, not a place name)
MIN_PEERS = 3                              # DESIGN CHOICE (SHARING_PROTOCOL section 3): fewer -> local fit
EPOCH = 1
N_DAYS = 7                                 # each honest vector was fitted on one development week (p13 build)
N_GROUPS = 0                               # shortcut: protocol 13 does not store the support; 0 = not recorded
RUNS = ("honest", "poisoned", "tampered", "privacy")
ATTACKER = 2                               # the node that misbehaves in the poisoned, tampered and privacy runs
CONSOLE = NODES[0]                         # the node this console is: its events come from its operator log
# fixed SIMULATED placeholder signatures of the two other nodes (not from any run, no rate): what a peer that
# had confirmed a few events would share
PLACEHOLDER_EVENTS = {
    NODES[1]: [{"cause": "OUTAGE", "lead": 0, "size_class": "10+", "confirmed": True},
               {"cause": "COMMS", "lead": 2, "size_class": "3-9", "confirmed": True}],
    NODES[2]: [{"cause": "COMMS", "lead": 2, "size_class": "3-9", "confirmed": True},
               {"cause": "OUTAGE", "lead": 1, "size_class": "1-2", "confirmed": True}],
}


def node_key(node):
    """Per-node demo key (not a secret: derived from the id). Production: one Ed25519 key pair per node (PROPOSED)."""
    return hashlib.sha256(b"shahid-demo-node-key:" + node.encode("utf8")).digest()


KEYRING = {n: node_key(n) for n in NODES}  # the coordinator knows every member's key


def local_vectors():
    """The three nodes' own fits: honest[0..2] of results/p13/evidence.npz."""
    z = np.load(ROOT / P.EVIDENCE, allow_pickle=False)
    return {n: np.array(z["honest"][i], float) for i, n in enumerate(NODES)}


def node_events(console_events=None):
    """Each node's confirmed events: the console node's own (from its operator log; none given: none), the two
    other nodes' fixed placeholders."""
    return {CONSOLE: list(console_events or []), **PLACEHOLDER_EVENTS}


def publish(run, local, events=None):
    """The bulletin each node writes to the shared folder in this run (dict node -> bulletin)."""
    events = events or node_events()
    out = {}
    for i, n in enumerate(NODES):
        vec = local[n]
        if run == "poisoned" and i == ATTACKER:
            vec = P.attack_vec(vec, "NARROW")  # a member with a valid key narrows its multipliers by half
        b = bulletin.build(vec, n, EPOCH, N_DAYS, N_GROUPS, key=KEYRING[n], events=events.get(n, []))
        if run == "tampered" and i == ATTACKER:
            b["sigma_mult_by_lead"] = [x * 0.5 for x in b["sigma_mult_by_lead"]]  # altered after signing
        if run == "privacy" and i == ATTACKER:
            b["meter_id"] = "m042"  # a field the closed schema forbids
        out[n] = b
    return out


def check(b):
    """(accepted, reason) for one bulletin read from the folder: closed schema first, then the named node's key."""
    if not bulletin.is_valid(b):
        return False, "schema: not a valid closed bulletin (unknown field, missing field or out-of-range value)"
    key = KEYRING.get(b["node"])
    if key is None:
        return False, f"unknown node {b['node']}"
    if not bulletin.verify(b, key):
        return False, f"signature: does not match the key of {b['node']}"
    return True, "schema and signature valid"


def run(name="honest", out=None, console_events=None):
    """One exchange, written under <out> (default ui/collective/<name>). console_events: the console node's
    confirmed events (shahid.signatures.events_from_log). Returns the summary dict."""
    if name not in RUNS:
        raise ValueError(f"run must be one of {', '.join(RUNS)}")
    out = Path(out or OUT / name)
    folder = out / "bulletins"
    folder.mkdir(parents=True, exist_ok=True)
    for f in folder.glob("*.json"):
        f.unlink()
    lp = out / "exchange_log.jsonl"
    for f in (lp, Path(str(lp) + ".anchor")):
        f.unlink(missing_ok=True)
    local = local_vectors()
    for n, b in publish(name, local, node_events(console_events)).items():  # transport: one file per node
        (folder / f"{n}.json").write_text(json.dumps(b, sort_keys=True, indent=1), encoding="utf8")
    received = []
    for f in sorted(folder.glob("*.json")):  # the coordinator sees only the folder
        b = json.loads(f.read_text(encoding="utf8"))
        ok, reason = check(b)
        received.append({"file": f.name, "node": b.get("node"), "accepted": ok, "reason": reason, "bulletin": b})
        explain.append_entry(lp, {"kind": "bulletin", "file": f.name, "node": b.get("node"), "accepted": ok,
                                  "reason": reason, "events": len(b.get("events") or []) if ok else 0,
                                  "sig": b.get("sig")}, log_id=f"collective-{name}")
    good = [P.to_vec(r["bulletin"]) for r in received if r["accepted"]]
    agg = P.aggregate(good, "median") if len(good) >= MIN_PEERS else None
    explain.append_entry(lp, {"kind": "aggregate", "rule": "median", "accepted": len(good), "min_peers": MIN_PEERS,
                              "published": agg is not None,
                              "reason": "median of the accepted bulletins" if agg is not None else
                              f"fewer than {MIN_PEERS} accepted bulletins: no aggregate, every node keeps its local fit"})
    nodes = []
    for n in NODES:
        mine = local[n]
        adopted = mine if agg is None else sharing.accept(mine, agg)
        nodes.append({"node": n, "local": mine.tolist(), "adopted": adopted.tolist(),
                      "widened": int((adopted > mine + 1e-12).sum()), "narrowed": int((adopted < mine - 1e-12).sum()),
                      "kept_local": agg is None})
        explain.append_entry(lp, {"kind": "receipt", "node": n, "aggregate": agg is not None,
                                  "widened": nodes[-1]["widened"], "narrowed": nodes[-1]["narrowed"]})
    peers = signatures.peer_counts([r["bulletin"] for r in received if r["accepted"]], exclude=CONSOLE)
    explain.append_entry(lp, {"kind": "signatures", "node": CONSOLE, "from_accepted_bulletins": True,
                              "events": sum(peers.values())})
    summary = {"note": "SIMULATED; a demonstration of the sharing protocol, not a measurement",
               "run": name, "nodes": list(NODES), "min_peers": MIN_PEERS, "rule": "median",
               "received": [{k: v for k, v in r.items() if k != "bulletin"} for r in received],
               "aggregate": None if agg is None else agg.tolist(), "receipts": nodes, "console_node": CONSOLE,
               "shared_events": {r["node"]: (len(r["bulletin"].get("events") or []) if r["accepted"] else 0)
                                 for r in received},
               "peer_signatures": [{"cause": c, "size_class": sc, "lead": ld, "count": k}
                                   for (c, sc, ld), k in sorted(peers.items())],
               "log": str(lp), "log_ok": explain.verify_log(lp)[0]}
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf8")
    return summary


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    if out in args:
        args.remove(out)
    s = run(args[0] if args else "honest", out)
    for r in s["received"]:
        print(f"{r['file']:12s} {'ACCEPTED' if r['accepted'] else 'EXCLUDED':9s} {r['reason']}")
    print("aggregate:", "published (median)" if s["aggregate"] is not None else "none: every node keeps its local fit")
    for r in s["receipts"]:
        print(f"{r['node']}: widened {r['widened']} coordinates, narrowed {r['narrowed']}")
    for r in s["peer_signatures"]:
        print(f"peer signature: {r['cause']:6s} size {r['size_class']:4s} lead {r['lead']}: {r['count']}")
    print("exchange log verifies:", s["log_ok"])


if __name__ == "__main__":
    main(sys.argv[1:])
