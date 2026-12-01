"""Tighten-only acceptance of shared shape parameters (protocol 13 addendum B). SIMULATED.

A receiving node takes from the peer aggregate only what widens its own intervals: both sigma multiplier
vectors and `gap_acf1` as max(local, shared); the rho vectors never (their effect has no cautious sign).
Wider intervals are not fewer OUTAGE verdicts under the Student-t likelihood ratio (addendum B): measured.
"""
import numpy as np

from shahid.p13_poisoning import NL, valid

# coordinates of the p13_poisoning.to_vec layout that may only grow: sigma_mult, sigma1_mult, gap_acf1
WIDEN = np.zeros(4 * NL + 1, bool)
WIDEN[NL:2 * NL] = WIDEN[3 * NL:4 * NL] = WIDEN[4 * NL] = True


def accept(local_vec, shared_vec):
    """Accepted vector: max(local, shared) on the WIDEN coordinates, local elsewhere; local if shared is invalid."""
    local = np.array(local_vec, float)
    shared = np.asarray(shared_vec, float)
    if shared.shape != local.shape or not valid(shared):
        return local
    local[WIDEN] = np.maximum(local[WIDEN], shared[WIDEN])
    return local
