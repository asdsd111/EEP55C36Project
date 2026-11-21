"""Evaluation helpers shared by tests and experiments."""
import itertools

import numpy as np
from scipy import stats


def allocation_energy(bits, g, gap):
    """Energy sum_i Gamma/g_i (2**b_i - 1) needed by an allocation.

    bits : (N,) int, g : (N,) float > 0, gap : float. Returns float.
    """
    bits = np.asarray(bits)
    g = np.asarray(g, dtype=float)
    return float(np.sum(gap / g * (2.0 ** bits - 1.0)))


def budget_violation(bits, g, gap, energy_budget):
    """Relative amount by which the allocation exceeds the budget (>= 0).

    Returns (energy - budget) / max(budget, 1e-300), clipped at 0, so a
    tiny positive value means roundoff-level excess.
    """
    excess = allocation_energy(bits, g, gap) - energy_budget
    return max(0.0, excess) / max(energy_budget, 1e-300)


def brute_force(g, gap, energy_budget, bmax):
    """Exhaustively search every capped allocation (tiny N only).

    Returns
    -------
    best_bits : int
        Maximum feasible total bits.
    min_energy : float
        Smallest energy among allocations achieving ``best_bits``.

    Work is (bmax + 1)**N, so use N * log(bmax + 1) small.
    """
    g = np.asarray(g, dtype=float)
    best_bits, min_energy = -1, np.inf
    for b in itertools.product(range(bmax + 1), repeat=len(g)):
        e = allocation_energy(b, g, gap)
        if e > energy_budget * (1 + 1e-12):
            continue
        total = sum(b)
        if total > best_bits or (total == best_bits and e < min_energy):
            best_bits, min_energy = total, e
    return best_bits, min_energy


def mean_ci(x, level=0.95):
    """Mean and t-distribution confidence interval of paired differences.

    x : 1-D array of independent per-case values (one per channel draw,
    never per tone). Returns (mean, low, high).
    """
    x = np.asarray(x, dtype=float)
    n = len(x)
    m = float(np.mean(x))
    if n < 2:
        return m, np.nan, np.nan
    half = stats.t.ppf(0.5 + level / 2, n - 1) * np.std(x, ddof=1) / np.sqrt(n)
    return m, m - half, m + half
