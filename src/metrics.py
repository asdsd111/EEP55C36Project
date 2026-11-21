"""Small helper functions for checking and summarising results."""
import itertools

import numpy as np
from scipy import stats


def allocation_energy(bits, g, gap):
    """Total energy sum_i gap/g_i * (2**b_i - 1) needed by an allocation."""
    bits = np.asarray(bits)
    g = np.asarray(g, dtype=float)
    return float(np.sum(gap / g * (2.0 ** bits - 1.0)))


def brute_force(g, gap, energy_budget, bmax):
    """Try EVERY allocation (only for tiny problems).

    Returns (max total bits that fit the budget, smallest energy for that total).
    """
    best_bits, min_energy = -1, np.inf
    for b in itertools.product(range(bmax + 1), repeat=len(g)):
        e = allocation_energy(b, g, gap)
        if e > energy_budget * (1 + 1e-12):     # doesn't fit
            continue
        if sum(b) > best_bits or (sum(b) == best_bits and e < min_energy):
            best_bits, min_energy = sum(b), e
    return best_bits, min_energy


def mean_ci(x):
    """Mean and 95% confidence interval (Student t) of one value per case."""
    x = np.asarray(x, dtype=float)
    m = x.mean()
    half = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return m, m - half, m + half
