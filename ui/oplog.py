"""Operator action log for the UI preview: append-only, hash-chained like the decision log.

Uses the chaining of shahid.explain (SHA-256 over canonical sorted JSON; each entry carries seq and
log_id; a head anchor sits next to the log), so `shahid.explain.verify_log_ex` checks this file too.
No Streamlit import here.

Until an anchor exists the chain proves "no entry was edited in place", not "nothing was deleted".
"""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from shahid.explain import (GENESIS, _hash, anchor_path, append_entry, read_anchor,  # noqa: F401
                            verify_log, verify_log_ex)

ACTIONS = ("OPENED", "APPROVED", "OVERRIDDEN", "DEFERRED", "ESCALATED")  # OPENED: an item was selected (no reason; not a decision)
CAUSES = ("OUTAGE", "COMMS_FAILURE", "UNCERTAIN")
FAST_SECONDS = 5.0  # DESIGN CHOICE (A-UI-FAST); the one definition: append_action flags with it, the console reads ctx["fast_seconds"]
ENTRY_KEYS = {"timestamp", "action", "user", "item", "hash"}


def _need_reason(action, reason):
    """The one rule: Override, Defer and Escalate each need a reason; Open and Approve do not."""
    if action not in ACTIONS:
        raise ValueError(action)
    if action not in ("OPENED", "APPROVED") and not (reason or "").strip():
        raise ValueError({"OVERRIDDEN": "an override needs a reason", "DEFERRED": "a deferral needs a reason",
                          "ESCALATED": "an escalation needs a reason"}[action])


def require(action, reason, replacement=None):
    """What the console demands before it records an action: the reasons of `_need_reason`, and an override also
    needs the replacement cause. Raises ValueError with the message to show."""
    _need_reason(action, reason)
    if action == "OVERRIDDEN" and replacement not in CAUSES:
        raise ValueError("an override needs the replacement cause")


def archives(path):
    """Archived session logs of this log, oldest first."""
    p = Path(path)
    return sorted(p.parent.glob(f"{p.stem}.*.archive{p.suffix}"))


def _archived_head(path):
    """Head hash and entry count of the newest archived session log, or None."""
    for a in reversed(archives(path)):
        ents = read(a)
        if ents:
            return {"archived_log": a.name, "archived_head": ents[-1]["hash"], "archived_entries": len(ents)}
    return None


def append_action(path, item_hash, action, user, reason="", seconds=None, scenario=None, replacement=None, flag=None):
    """Append one operator action that points to a decision-log entry (by its hash).
    seconds: time from opening the item to the action; approvals under FAST_SECONDS are flagged.
    Same reasons as the console (`_need_reason`); the console also asks the replacement of an override.
    flag: a trust flag from state.trust_flag, stored with the entry."""
    _need_reason(action, reason)
    reason = (reason or "").strip()
    if replacement is not None and replacement not in CAUSES:
        raise ValueError(f"unknown replacement cause {replacement}")
    entry = {"timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "action": action, "user": user, "item": item_hash, "reason": reason}
    if replacement:
        entry["replacement"] = replacement
    if flag:
        entry["flag"] = flag
    if scenario is not None:
        entry["scenario"] = scenario
    if seconds is not None:
        entry["seconds"] = round(float(seconds), 1)
        entry["fast"] = action == "APPROVED" and seconds < FAST_SECONDS
    p = Path(path)
    if not (p.exists() and p.stat().st_size):  # first entry of a session: link the archived previous one
        entry.update(_archived_head(p) or {})
    # an anchor with no log means the log was deleted: refuse, so the console shows it instead of restarting
    return append_entry(p, entry, log_id=uuid.uuid4().hex[:16], fresh_ok=read_anchor(p) is None)


def read(path):
    """Readable entries of the log. A malformed line is skipped here; `verify_log_ex` reports it."""
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for x in p.read_bytes().decode("utf8", errors="replace").splitlines():
        try:
            e = json.loads(x)
        except ValueError:
            continue
        if isinstance(e, dict) and ENTRY_KEYS <= set(e) and e["action"] in ACTIONS:
            out.append(e)
    return out


def reset(path):
    """Start a new session. The log (and its anchor) is moved to a dated archive, never deleted; the new
    session's first entry records the archive's head hash. Returns the archive path, or None."""
    p = Path(path)
    a = anchor_path(p)
    if not p.exists() and not a.exists():
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = p.with_name(f"{p.stem}.{stamp}.archive{p.suffix}")
    if p.exists():
        p.replace(dest)
    if a.exists():
        a.replace(anchor_path(dest))
    return dest
