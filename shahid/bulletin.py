"""The sharing bulletin as a closed message: build from a protocol-13 vector, sign (HMAC), verify. SIMULATED.

Schema: schemas/bulletin.schema.json. Design: docs/SHARING_PROTOCOL.md. File transport and coordinator: shahid.collective.
`python -m shahid.bulletin example` prints one example bulletin (deterministic).
"""
import hashlib
import hmac
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

from shahid import p13_poisoning as P

SCHEMA = json.loads((Path(__file__).resolve().parent.parent / "schemas" / "bulletin.schema.json").read_text(encoding="utf8"))
_VALIDATOR = Draft202012Validator(SCHEMA)

# DEMO KEY, not a secret; production uses Ed25519 per-node keys (shortcut: shared-key HMAC proves integrity
# among key holders only, not which node signed; upgrade to Ed25519 when a transport exists).
DEMO_KEY = b"shahid-demo-key-not-a-secret"


def canonical(b):
    """Canonical bytes of a bulletin: sorted keys, no spaces, without `sig`."""
    return json.dumps({k: v for k, v in b.items() if k != "sig"}, sort_keys=True, separators=(",", ":")).encode("utf8")


def sign(b, key):
    """HMAC-SHA256 hex of the canonical bulletin."""
    return hmac.new(key, canonical(b), hashlib.sha256).hexdigest()


def is_valid(b):
    return _VALIDATOR.is_valid(b)


def verify(b, key):
    """True only if the bulletin matches the closed schema and its signature is the HMAC under `key`."""
    return is_valid(b) and hmac.compare_digest(str(b["sig"]), sign(b, key))


def build(vec, node, epoch, n_days, n_groups, key=DEMO_KEY, events=None):
    """Signed bulletin from a 25-value protocol-13 vector (uses p13_poisoning.to_bulletin, so they cannot drift)."""
    b = {"schema": "shahid-bulletin/1", "node": node, "epoch": epoch, "n_days": n_days, "n_groups": n_groups,
         **P.to_bulletin(vec)}
    if events is not None:
        b["events"] = events
    b["sig"] = sign(b, key)
    return b


# fixed SIMULATED placeholder values for the example (not fitted from any run)
_EXAMPLE_VEC = [0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 1.0, 1.0, 1.1, 1.1, 1.2, 1.2,
                0.6, 0.55, 0.5, 0.45, 0.4, 0.35, 0.9, 0.9, 1.0, 1.0, 1.1, 1.1, 0.3]


def example():
    ev = [{"cause": "OUTAGE", "lead": 2, "size_class": "3-9", "confirmed": True}]
    return build(_EXAMPLE_VEC, "n-7f3a", 1, 28, 12, events=ev)


if __name__ == "__main__":
    if sys.argv[1:] != ["example"]:
        sys.exit("usage: python -m shahid.bulletin example")
    print(json.dumps(example(), sort_keys=True, indent=1))
