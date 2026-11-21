"""Baseline: greedy bit loading with a linear scan (code from the track guide).

Energy for b bits on tone i:   e_i(b) = gap / g_i * (2**b - 1)
Cost of ONE MORE bit:          gap / g_i * 2**b   (doubles every time)

Start with 0 bits everywhere. Repeatedly buy the cheapest next bit among
tones that are not full (bits < bmax). Stop when it is too expensive.
"""
import numpy as np


def greedy_scan(g, gap, energy_budget, bmax):
    """Allocate bits by scanning all tones for the cheapest next bit.

    g             : array of N channel-to-noise ratios (all > 0)
    gap           : SNR gap Gamma (linear, >= 1)
    energy_budget : total energy E_max (>= 0)
    bmax          : max bits per tone
    Returns (bits, energy_used): bits is an int array of length N.
    """
    g = np.asarray(g, dtype=float)
    bits = np.zeros(len(g), dtype=int)
    cost = gap / g                      # cost of the first bit on each tone
    remaining = float(energy_budget)

    while True:
        eligible_cost = np.where(bits < bmax, cost, np.inf)   # full tones = inf
        i = np.argmin(eligible_cost)        # cheapest; first index on ties
        if eligible_cost[i] > remaining:
            break
        remaining -= eligible_cost[i]
        bits[i] += 1
        cost[i] *= 2.0

    return bits, float(energy_budget) - remaining
