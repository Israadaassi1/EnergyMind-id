"""Runtime-hook seam: one registry through which later tracks add behaviour at replay time, one module each.

A hook module (shahid/hooks/<name>.py, listed in HOOK_MODULES) exports a plain dict HOOK with optional entries:
  record(rec, group, ctx) -> rec or None      add keys to the verdict record (never change an existing one)
  route(rec, route) -> route dict or None     a new route for the group; the seam merges and guards it (reroute)
  explain(rec, route, text) -> str or None    the stored and shown explanation (templates only, I6)
  day(E, A, T, meters, inputs, day0, ctx) -> list of flag dicts or None
  sink(kind, rec, route, text, entry_hash, ctx) -> None    after each chained verdict or re-check entry
  ui_items(scn, c) -> list of lane items      the console's FLAGS lane (default: the hook's logged flags)
  kinds: tuple of log-entry kinds its flags carry;  lanes: optional console lanes it fills ("PLANNED", "FLAGS")
With no hook module present every function here is the identity or a no-op, so every stored output is unchanged.
record and day run only when the day has a runtime config (`context`), sink only when it has an outbox folder, so
an outbox alone never changes a stored day (I7); route, explain and ui_items also run in the console, which has no ctx: they must read only what `record` wrote on the
record. The seam enforces the guards; nothing here reads a label, and the frozen detector never sees a hook (I3).
SIMULATED. I5: a hook route is handled by a person; nothing here dispatches a crew or acts on a customer.
"""
import copy
import functools
import importlib
import json
import os
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
HOOK_MODULES = ("shahid.hooks.t42_outbox", "shahid.hooks.t43_consistency", "shahid.hooks.t44_drift")
ROUTES = ROOT / "configs" / "runtime_routes.yaml"
RESERVED_KINDS = frozenset({"verdict", "recheck", "meter_health"})  # the log's own entry kinds
FLAG_FORBIDDEN = ("cause", "verdict", "route")  # a flag is never a verdict
PROTECTED = ("A1-integrity", "G1-fits-neither")  # with every "U-" rule, every route with the communication
# re-check and every route of a communication verdict (cause COMMS_FAILURE: R3, R4, the watch): never replaced by a
# hook route (integrity, the fits-neither guard, no verdict, and I5: a communication verdict keeps its own route,
# its re-check and its escalation)
COMMS_RECHECK = "backlog"  # policy.route: the R3 re-check kind (the watches use "watch" and "watch_outage")
QUEUES = ("outage", "comms", "uncertain", "provisional", "integrity", "planned")  # schemas/verdict.schema.json
OPTIONAL_LANES = ("PLANNED", "FLAGS")
ROUTE_KEYS = frozenset({"rule", "action", "handled_by", "urgency", "queue", "reason"})  # a hook route says no more
URGENCIES = ("immediate", "provisional", "deferred")  # schemas/verdict.schema.json, route.urgency
HOOK_QUEUES = ("outage", "uncertain", "integrity", "planned")  # a hook route never parks a case in the provisional or
HOOK_URGENCIES = ("immediate", "deferred")  # comms lane: those belong to verdicts with a re-check (policy.route)
FORBIDDEN_WORDS = ("dispatch", "disconnect", "cut off", "switch off", "auto-close", "auto_close", "close automatically",
                   "closed automatically")  # I5: no hook route may name an act on the grid or a customer
KEYS = {"record", "route", "explain", "day", "sink", "ui_items", "kinds", "lanes"}


@functools.lru_cache(None)
def _load(mods):
    """(module name, HOOK) for every listed module that exists. Only the listed module's own absence is skipped."""
    out, kinds = [], {}
    for name in mods:
        try:
            m = importlib.import_module(name)
        except ModuleNotFoundError as e:
            if e.name == name:
                continue
            raise
        h = getattr(m, "HOOK", None)
        if not isinstance(h, dict):
            raise TypeError(f"{name}: HOOK must be a dict")
        if set(h) - KEYS:
            raise ValueError(f"{name}: unknown HOOK keys {sorted(set(h) - KEYS)}")
        for k in h.get("kinds", ()):
            if not isinstance(k, str) or k in RESERVED_KINDS or k in kinds:
                raise ValueError(f"{name}: flag kind {k!r} is reserved or already declared by {kinds.get(k)}")
            kinds[k] = name
        if set(h.get("lanes", ())) - set(OPTIONAL_LANES):
            raise ValueError(f"{name}: lanes must be among {OPTIONAL_LANES}")
        out.append((name, h))
    return tuple(out)


def hooks():
    return _load(tuple(HOOK_MODULES))


def _calls(key):
    return [(n, h[key]) for n, h in hooks() if callable(h.get(key))]


def load_runtime_route(rid, path=ROUTES):
    """One rule of configs/runtime_routes.yaml as a route fragment {rule, handled_by, urgency, queue, action}."""
    rules = yaml.safe_load(open(path, encoding="utf8"))["rules"]
    r = {"rule": rid, **rules[rid]}
    _check_route(r)
    return r


def context(cfg, day0, out, outbox=None, runtime=None):
    """The day's hook context. outbox falls back to env SHAHID_OUTBOX, runtime to cfg['runtime']. An outbox under
    the repository's results/ folder or under the day's own out folder is refused (I7: stamped files only)."""
    outbox = outbox if outbox is not None else (os.environ.get("SHAHID_OUTBOX") or None)
    runtime = runtime if runtime is not None else (cfg or {}).get("runtime")
    if outbox is not None:
        ob = Path(outbox).resolve()
        for bad in (ROOT / "results", Path(out).resolve() if out is not None else None):
            if bad is not None and ob.is_relative_to(bad.resolve()):
                raise ValueError(f"outbox {ob} is inside {bad}: refused")
        outbox = ob
    return {"cfg": cfg, "day0": day0, "out": Path(out) if out is not None else None, "outbox": outbox,
            "runtime": runtime or None}


def triggered(ctx):
    """record and day hooks run only on a runtime config; an outbox alone triggers only the sink."""
    return bool(ctx) and bool(ctx.get("runtime"))


def record(rec, group, ctx):
    """The verdict record after every record hook; a hook may add keys, never change or drop one."""
    if not triggered(ctx):
        return rec
    for name, f in _calls("record"):
        new = f(copy.deepcopy(rec), copy.deepcopy(group), copy.deepcopy(ctx))  # copies: an in-place edit never counts
        if new is None:
            continue
        if not isinstance(new, dict) or any(k not in new or new[k] != v for k, v in rec.items()):
            raise ValueError(f"{name}: a record hook may add keys, never change or drop one")
        rec = new
    return rec


def _check_route(r):
    if not isinstance(r.get("rule"), str) or not isinstance(r.get("action"), str):
        raise ValueError("a hook route needs a rule id and an action text")
    if r.get("handled_by") != "HUMAN":
        raise ValueError(f"hook route {r['rule']}: handled_by must be HUMAN (I5), not {r.get('handled_by')!r}")
    text = json.dumps(r).lower()
    for w in FORBIDDEN_WORDS:
        if w in text:
            raise ValueError(f"hook route {r['rule']}: names {w!r}; the AI never dispatches or acts on a customer (I5)")
    if set(r) - ROUTE_KEYS:
        raise ValueError(f"hook route {r['rule']}: unknown keys {sorted(set(r) - ROUTE_KEYS)} (only {sorted(ROUTE_KEYS)})")
    if r.get("queue") not in HOOK_QUEUES:
        raise ValueError(f"hook route {r['rule']}: queue {r.get('queue')!r} not among {HOOK_QUEUES}")
    if r.get("urgency") not in HOOK_URGENCIES:
        raise ValueError(f"hook route {r['rule']}: urgency {r.get('urgency')!r} not among {HOOK_URGENCIES}")
    if r.get("reason") is not None and not isinstance(r["reason"], str):
        raise ValueError(f"hook route {r['rule']}: reason must be text or None")


def protected(route, rec=None):
    rid = route.get("rule") or ""
    rc = route.get("recheck")
    comms = isinstance(rec, dict) and rec.get("cause") == "COMMS_FAILURE"
    return (comms or rid in PROTECTED or rid.startswith("U-")
            or (isinstance(rc, dict) and rc.get("kind") == COMMS_RECHECK))


def reroute(rec, route):
    """The route after every route hook. A1-integrity, the G1 fits-neither guard, the U- routes (no verdict), every
    route with the communication re-check and every route of a communication verdict (I5) are never replaced; each hook sees copies of rec and route. A hook route
    keeps policy_version and profile of the route it replaces, names it in `replaces`, has no re-check, carries only
    its own reason (None unless the hook gives one) and gives the verdict (no verdict_withheld); it must be handled by
    a person, carry only the keys of ROUTE_KEYS, a queue of HOOK_QUEUES and an urgency of HOOK_URGENCIES, and name no
    act of FORBIDDEN_WORDS (a word list: it catches the named acts only)."""
    for name, f in _calls("route"):
        if protected(route, rec):
            return route
        new = f(copy.deepcopy(rec), copy.deepcopy(route))  # copies: an in-place edit of the route never counts
        if new is None:
            continue
        _check_route(new)
        merged = {k: v for k, v in route.items() if k != "verdict_withheld"}
        route = {**merged, "reason": None, **new, "recheck": None, "replaces": route.get("rule")}
    return route


def explain(rec, route, text):
    for name, f in _calls("explain"):
        new = f(copy.deepcopy(rec), copy.deepcopy(route), text)
        if new is not None:
            if not isinstance(new, str):
                raise TypeError(f"{name}: explain must return text")
            text = new
    return text


def _check_flag(name, h, fl):
    if not isinstance(fl, dict) or fl.get("kind") not in tuple(h.get("kinds", ())):
        raise ValueError(f"{name}: a flag needs a kind the hook declares in HOOK['kinds']")
    if fl["kind"] in RESERVED_KINDS:
        raise ValueError(f"{name}: flag kind {fl['kind']!r} is reserved")
    if any(k in fl for k in FLAG_FORBIDDEN):
        raise ValueError(f"{name}: a flag carries no {FLAG_FORBIDDEN} key (a flag, never a verdict)")
    if not isinstance(fl.get("meters"), list) or not isinstance(fl.get("text"), str):
        raise ValueError(f"{name}: a flag needs 'meters' (list) and 'text' (template text)")


def _ro(x):
    """A read-only copy of an array: a day hook never edits the readings the day goes on to use, even through
    .base or by setting the flag back (it then writes only its own copy)."""
    if isinstance(x, np.ndarray):
        v = x.copy()
        v.flags.writeable = False
        return v
    return x


def day_flags(E, A, T, meters, inputs, day0, ctx):
    """Flags of the day from every day hook, in hook order; [] without a trigger."""
    if not triggered(ctx):
        return []
    out = []
    for name, h in hooks():
        if not callable(h.get("day")):
            continue
        # copies of everything: the day goes on to use inputs (evidence_table) and ctx (its stamp)
        for fl in h["day"](_ro(E), _ro(A), _ro(T), list(meters), copy.deepcopy(inputs), day0, copy.deepcopy(ctx)) or []:
            _check_flag(name, h, fl)
            out.append(dict(fl))
    return out


def sink(kind, rec, route, text, entry_hash, ctx):
    """After a chained entry: kind 'verdict' (rec, its route, explanation) or 'recheck' (the group's record, the
    policy.recheck result, the re-check explanation). Only with an outbox folder."""
    if not ctx or ctx.get("outbox") is None:
        return
    for _, f in _calls("sink"):
        f(kind, copy.deepcopy(rec), copy.deepcopy(route), text, entry_hash, copy.deepcopy(ctx))


def entry_kinds():
    return {k for _, h in hooks() for k in h.get("kinds", ())}


def ui_items(scn, c):
    """FLAGS lane items: a hook's ui_items, or by default its logged flags (scn['hook_log']) visible from their
    at_interval (0 when absent), as {kind, meters, text, hash}."""
    out = []
    for _, h in hooks():
        if callable(h.get("ui_items")):
            out += list(h["ui_items"](scn, c) or [])
            continue
        for k in h.get("kinds", ()):
            out += [{"kind": e["kind"], "meters": e.get("meters", []), "text": e.get("text", ""), "hash": e.get("hash")}
                    for e in scn.get("hook_log", {}).get(k, []) if c >= e.get("at_interval", 0)]
    return out
