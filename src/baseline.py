"""Baseline: greedy discrete bit loading with a linear scan (Track D).

Model (track guide, page 1-2). For tone i with channel-to-noise ratio g_i,
gap Gamma >= 1 and integer bits b_i, the energy needed is

    e_i(b_i) = Gamma / g_i * (2**b_i - 1).

The marginal cost of the next bit is

    Delta_i(b_i) = e_i(b_i + 1) - e_i(b_i) = Gamma / g_i * 2**b_i,

which doubles every time a bit is added to the same tone. The greedy
algorithm starts from b = 0 and repeatedly buys the globally cheapest
affordable increment among tones below the cap ``bmax``. Ties are broken
by the lowest tone index (``np.argmin`` returns the first minimum).

This file is the BASELINE and is kept unchanged for the final comparison.
"""
import numpy as np


def greedy_scan(g, gap, energy_budget, bmax):
    """Allocate bits by scanning all tones for the cheapest increment.

    Parameters
    ----------
    g : array_like, shape (N,), float, > 0
        Channel-to-noise ratio per unit energy for each tone.
    gap : float, >= 1
        SNR gap Gamma (linear, not dB).
    energy_budget : float, >= 0
        Total energy E_max available.
    bmax : int, >= 0
        Maximum bits per tone.

    Returns
    -------
    bits : ndarray, shape (N,), int
        Allocated bits b_i in {0, ..., bmax}.
    energy_used : float
        Sum of the purchased marginal costs (equals sum_i e_i(b_i) up to
        roundoff).

    Cost: O(N) per allocated bit, so O(B N) in total for B bits.
    The input ``g`` is not modified.
    """
    g = np.asarray(g, dtype=float)
    N = g.shape[0]
    bits = np.zeros(N, dtype=int)
    cost = gap / g                 # new array: g is not mutated
    remaining = float(energy_budget)

    while True:
        eligible_cost = np.where(bits < bmax, cost, np.inf)
        i = np.argmin(eligible_cost)          # first index breaks ties
        if eligible_cost[i] > remaining:      # also stops when all capped
            break
        remaining -= eligible_cost[i]
        bits[i] += 1
        cost[i] *= 2.0

    return bits, float(energy_budget) - remaining
