"""Meter-side injectors of protocol 12: drift, biased and falsified readings (observation layer only).

Origin: ORIGINAL. Status: SIMULATED. Every setting is a DESIGN CHOICE of
docs/process/protocols/12_meter_health.md (section 2); nothing is calibrated on utility data.

The truth (power flow, true energy, transformer), the voltage channel and delivery are never touched:
only the energy value one meter reports changes, from its onset, and is re-quantised to the register
resolution. No function here draws random numbers, so a scenario with injection uses exactly the same
observation draws as the same scenario without it (`scenario.simulate`, config key `inject`, default off).

Spec (one dict per corrupted meter): {"class": <name>, "meter": <index>, "value": <setting>,
"start_step": <row>, "duration_steps": <rows, optional: to the end>}.
"""
import numpy as np
import pandas as pd

from shahid import observe as ob

DAY, WEEK = 96, 672  # 15-min rows per day and per week
LABELS = {"drift": "METER_DRIFT", "offset": "METER_BIAS", "gain": "METER_BIAS",
          "scale": "FALSIFIED_SCALE", "replay": "FALSIFIED_REPLAY", "frozen": "FALSIFIED_FROZEN"}
PERSISTENT = {"drift", "offset", "gain", "scale"}  # replay and frozen last 7 days (protocol 12)


def corrupt(x, cls, value, t0, t1):
    """Copy of one meter's reported series x with rows [t0, t1) replaced by the class rule (unquantised).

    drift  y = (1 + r (t - t0) / 672) x     r per week (0.02 = 2% per week)
    offset y = x + b                          b kWh per interval
    gain   y = g x
    scale  y = (1 - f) x                      under-reporting by f
    replay y(t) = x(t0 - 96 + (t - t0) mod 96)   the day before onset, looped
    frozen y(t) = x(t0 - 1)                   the last reading before onset, constant
    """
    if cls not in LABELS:
        raise ValueError(cls)
    if cls in ("replay", "frozen") and t0 < DAY:
        raise ValueError("replay and frozen need one day of readings before onset")
    y = np.array(x, dtype=float, copy=True)
    k = np.arange(t1 - t0)
    seg = y[t0:t1]
    if cls == "drift":
        y[t0:t1] = (1 + value * k / WEEK) * seg
    elif cls == "offset":
        y[t0:t1] = seg + value
    elif cls == "gain":
        y[t0:t1] = value * seg
    elif cls == "scale":
        y[t0:t1] = (1 - value) * seg
    elif cls == "replay":
        y[t0:t1] = x[t0 - DAY + k % DAY]
    else:
        y[t0:t1] = x[t0 - 1]
    return y


def span(spec, n_rows):
    t0 = int(spec["start_step"])
    t1 = min(n_rows, t0 + int(spec["duration_steps"])) if spec.get("duration_steps") else n_rows
    return t0, t1


def apply(e_obs, specs, quant_kwh, index):
    """Simulator side: corrupted copy of the T x N reported matrix and the label table.

    Each corrupted segment is re-quantised to quant_kwh. Labels go to labels/meter_faults (evaluation
    side only); labels/episodes and labels/cells are not changed.
    """
    out = np.array(e_obs, dtype=float, copy=True)
    rows = []
    for s in specs:
        m = int(s["meter"])
        t0, t1 = span(s, len(out))
        y = corrupt(out[:, m], s["class"], s["value"], t0, t1)
        out[t0:t1, m] = ob.quant(y[t0:t1], quant_kwh)
        rows.append({"meter": m, "class": s["class"], "label": LABELS[s["class"]],
                     "value": float(s["value"]), "start": index[t0],
                     "end": index[t1 - 1] + (index[1] - index[0])})
    return out, pd.DataFrame(rows, columns=["meter", "class", "label", "value", "start", "end"])


def trafo_fault(t_obs, spec):
    """Simulator side (T29): copy of the OBSERVED transformer series with one fault, for the constructed demo day only.

    spec: {"mode": "frozen"|"missing", "start_step": <row>, "duration_steps": <rows, optional: to the end>}.
    frozen: rows [t0, t1) repeat the reading of row t0 - 1; missing: they are NaN (no reading). Truth, meters and
    delivery are untouched and nothing is drawn, so the default (no spec) leaves every series byte-identical.
    A transformer meter that stops together with its meters is `missing` starting at the group's onset.
    """
    if spec["mode"] not in ("frozen", "missing"):
        raise ValueError(spec["mode"])
    y = np.array(t_obs, dtype=float, copy=True)
    t0, t1 = span(spec, len(y))
    if t0 < 1:
        raise ValueError("a transformer fault needs a reading before its onset")
    y[t0:t1] = y[t0 - 1] if spec["mode"] == "frozen" else np.nan
    return y


def reported_matrix(sim, cfg):
    """Simulator side: every meter's reported reading before delivery, as `scenario.simulate` drew it.

    `simulate` draws the meter error first from default_rng(seed), so the same call reproduces it. Only
    valid at the 15-min cadence; tests/test_inject.py checks it against every delivered reading.
    """
    if int(cfg.get("cadence_min", 15)) != 15:
        raise ValueError("reported_matrix needs the 15-min cadence")
    rng = np.random.default_rng(cfg["seed"])
    return ob.meter_readings(sim["truth"]["meter_energy_true"].to_numpy(), rng, cfg["meter"])


def posthoc(E_obs, x_rep, spec, quant_kwh):
    """Study side, for speed: the hook's result for one spec, applied to the observed wide matrix.

    E_obs: T x N delivered readings (NaN = never arrived); x_rep: that meter's reported series before
    delivery (`reported_matrix`). Delivery is unchanged, so missing cells stay missing.
    """
    m = int(spec["meter"])
    t0, t1 = span(spec, len(E_obs))
    y = ob.quant(corrupt(x_rep, spec["class"], spec["value"], t0, t1)[t0:t1], quant_kwh)
    col = E_obs[:, m].copy()
    seg = col[t0:t1]
    ok = ~np.isnan(seg)
    seg[ok] = y[ok]
    col[t0:t1] = seg
    return col
