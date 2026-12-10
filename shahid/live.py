"""Live injection: one simulated day recomputed on demand with events a presenter injects from the console.

Run: python -m shahid.live <base scenario> <event> [<event> ...]
     event = outage:feeder=F@HH:MM+N | comms:concentrator=C@HH:MM+N | comms:meter=M@HH:MM+N
     (N = duration in 15-minute intervals), e.g. python -m shahid.live calm outage:feeder=3@10:00+8

Origin: ORIGINAL. Status: IMPLEMENTED; SIMULATED; DEVELOPMENT grid only. The day is the base scenario of
configs/demo_scenarios.yaml with the injected events appended, then exactly the pipeline of shahid.demo_day:
simulate -> observe -> frozen detector -> policy v1.2 (console profile) -> template explanation -> hash-chained
log. "Live" means computed now from an injected simulated event, not real-time data and not a measurement: it
reports no rate and adds no ledger row (I4). The injection is stored beside the replay, under key "live", for the
console banner; the detector never sees it (it reads observed and context tables only, cp5_compare.inputs_of).
Output: ui/live/live.json and ui/live/live_log.jsonl (git-ignored), never results/ (I7).
"""
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import yaml

from shahid import demo_day, detect
from shahid.world import grid_meta

ROOT = Path(__file__).resolve().parents[1]
LIVE_DIR = ROOT / "ui" / "live"
PARAMS = ROOT / "results" / "detector_params.json"   # the frozen detector parameters, read at call time
NAME = "live"
MAX_EVENTS = 4          # DESIGN CHOICE (A-LIVE-MAX): a presenter's day stays readable
MAX_DURATION = 16       # intervals (4 h); DESIGN CHOICE (A-LIVE-MAX)
LEAD = 6                # intervals after the first injected onset where the console opens (the decision is due by then)
DAY = 96                # intervals in the replayed day, the last day of the series, so detect.py:164 (t0 + K + L_max > len(T)) bounds the start


def detector_limits():
    """(K, last start, intervals needed) of what the frozen detector can show in the replayed day, read the way
    the detector reads its parameters: shahid.detect.DEFAULTS overridden by results/detector_params.json "fitted"
    (nothing typed in here).
    K = intervals a meter must be silent to form a group; needed = K + L_max, the intervals from an onset to the end
    of the day that the decision needs; last start = DAY - needed, the last interval index (0 = 00:00) at which an
    event can still be decided, because evidence_table skips an onset t0 with t0 + K + L_max beyond the series."""
    fitted = json.loads(PARAMS.read_text(encoding="utf8"))["fitted"]
    p = {**detect.DEFAULTS, **fitted}
    need = p["K"] + p["L_max"]
    return p["K"], DAY - need, need


@lru_cache(maxsize=2)
def _sizes(grid):
    meta = grid_meta(grid)
    return len(meta["feeders"]), meta["n_meters"]


def bases():
    """Base days a presenter may inject into: every scenario of configs/demo_scenarios.yaml."""
    return list(yaml.safe_load(open(ROOT / demo_day.CFG, encoding="utf8"))["scenarios"])


def grid_of(base):
    d = yaml.safe_load(open(ROOT / demo_day.CFG, encoding="utf8"))
    return {**d["world"], **d["scenarios"][base].get("world", {})}["grid"]


def validate(base, events):
    """The injected events in the scenario form of configs/demo_scenarios.yaml, or ValueError with a plain reason."""
    if base not in bases():
        raise ValueError(f"unknown base day {base!r}")
    if not 1 <= len(events) <= MAX_EVENTS:
        raise ValueError(f"inject between 1 and {MAX_EVENTS} events")
    n_feeders, n_meters = _sizes(grid_of(base))
    out = []
    for ev in events:
        kind, hour, dur = ev.get("type"), ev.get("hour"), ev.get("duration_steps")
        if not isinstance(hour, (int, float)) or hour * 4 != round(hour * 4) or not 0 <= hour <= 23.75:
            raise ValueError("start time must be on the 15-minute grid of the replayed day (00:00 to 23:45)")
        if not isinstance(dur, int) or not 1 <= dur <= MAX_DURATION:
            raise ValueError(f"duration must be 1 to {MAX_DURATION} intervals of 15 minutes")
        k, last, need = detector_limits()
        if dur < k:
            raise ValueError(f"the event must last at least {k} intervals ({k * 15} minutes): a shorter silence "
                             "is not a silent group, so the detector would show nothing")
        if round(hour * 4) > last:
            raise ValueError(f"the detector decides no event that starts after {hhmm(last / 4)} on the replayed day "
                             f"(it needs {need} intervals of readings from the start of an event to the end of "
                             f"the day): start the event at {hhmm(last / 4)} or earlier")
        if round(hour * 4) + dur > DAY:
            raise ValueError("the event must end within the replayed day")
        if kind == "outage":
            f = ev.get("feeder")
            if not isinstance(f, int) or not 0 <= f < n_feeders:
                raise ValueError(f"feeder must be 0 to {n_feeders - 1}")
            out.append({"type": "outage", "feeder": f, "hour": float(hour), "duration_steps": dur})
        elif kind == "comms_failure":
            keys = [k for k in ("concentrator", "meters") if k in ev]
            if len(keys) != 1:
                raise ValueError("a communication failure names one concentrator or one meter")
            if keys[0] == "concentrator":
                c = ev["concentrator"]
                if not isinstance(c, int) or not 0 <= c < n_feeders:
                    raise ValueError(f"concentrator must be 0 to {n_feeders - 1}")
                out.append({"type": "comms_failure", "concentrator": c, "hour": float(hour), "duration_steps": dur})
            else:
                m = ev["meters"]
                if not (isinstance(m, list) and len(m) == 1 and isinstance(m[0], int) and 0 <= m[0] < n_meters):
                    raise ValueError(f"meter must be one id from 0 to {n_meters - 1}")
                out.append({"type": "comms_failure", "meters": [m[0]], "hour": float(hour), "duration_steps": dur})
        else:
            raise ValueError("event type must be outage or comms_failure")
    return out


def hhmm(hour):
    return f"{int(hour):02d}:{round(hour % 1 * 60):02d}"


def describe(ev):
    """One line per injected event for the console banner (the presenter's own input, not a detector output)."""
    what = (f"outage of feeder {ev['feeder']}" if ev["type"] == "outage" else
            f"data concentrator {ev['concentrator']} fails" if "concentrator" in ev else
            f"meter {ev['meters'][0]} stops sending data")
    h, m = divmod(ev["duration_steps"] * 15, 60)
    return f"{hhmm(ev['hour'])} injected: {what} for {h} h {m:02d} min"


def run(base, events, out=None):
    """Recompute the base day with the injected events; write <out>/live.json and its log (out: LIVE_DIR unless
    given; read at call time, so tests can redirect it). Returns the json path."""
    evs = validate(base, events)
    cfg, desc, day0 = demo_day.scenario_cfg(base, path=ROOT / demo_day.CFG, extra_events=evs)
    first = min(round(e["hour"] * 4) for e in evs)
    live = {"base": base, "injected": evs, "shows": [describe(e) for e in evs] +
            ["computed now from the simulated day; not real-time data, not a measurement"],
            "default_cursor": min(first + LEAD, 95)}
    text = f"LIVE INJECTION on the '{base}' day (SIMULATED): " + "; ".join(describe(e) for e in evs)
    cmd = "python -m shahid.live " + base + " " + " ".join(spec_of(e) for e in evs)
    return demo_day.write_day(NAME, cfg, text, day0, Path(out or LIVE_DIR), cmd, extra={"live": live})


SPEC = re.compile(r"^(outage|comms):(feeder|concentrator|meter)=(\d+)@(\d\d):(\d\d)\+(\d+)$")


def parse(spec):
    """'outage:feeder=3@10:00+8' -> the event dict validate() reads."""
    m = SPEC.match(spec)
    if not m:
        raise ValueError(f"cannot read {spec!r}; expected outage:feeder=F@HH:MM+N or comms:concentrator=C@HH:MM+N "
                         "or comms:meter=M@HH:MM+N")
    kind, target, n, hh, mm, dur = m.groups()
    ev = {"type": "outage" if kind == "outage" else "comms_failure", "hour": int(hh) + int(mm) / 60,
          "duration_steps": int(dur)}
    if (kind, target) == ("outage", "feeder"):
        ev["feeder"] = int(n)
    elif (kind, target) == ("comms", "concentrator"):
        ev["concentrator"] = int(n)
    elif (kind, target) == ("comms", "meter"):
        ev["meters"] = [int(n)]
    else:
        raise ValueError(f"{kind} cannot target a {target}")
    return ev


def spec_of(ev):
    t = ev["hour"]
    at = f"@{hhmm(t)}+{ev['duration_steps']}"
    if ev["type"] == "outage":
        return f"outage:feeder={ev['feeder']}{at}"
    return f"comms:concentrator={ev['concentrator']}{at}" if "concentrator" in ev else f"comms:meter={ev['meters'][0]}{at}"


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    print(run(argv[0], [parse(s) for s in argv[1:]]))


if __name__ == "__main__":
    main(sys.argv[1:])
