"""Modified method: use a heap (priority queue) to find the cheapest bit.

The baseline scans ALL tones every time it adds one bit.
Here we keep (cost, tone) pairs in a heap, so the cheapest one is always
at heap[0]. Taking it out and putting the new cost back is O(log N)
instead of O(N).

Everything else (costs, budget, stopping rule) is the same as the baseline.
Ties: Python compares tuples by cost first, then by tone index, so equal
costs pick the smallest index -- the same rule as np.argmin in the baseline.

Uses Python's built-in heapq module.
"""
import heapq

import numpy as np


def make_heap(g, gap):
    """Setup: a heap of (cost of first bit, tone index) for every tone."""
    cost = gap / np.asarray(g, dtype=float)
    heap = [(c, i) for i, c in enumerate(cost.tolist())]
    heapq.heapify(heap)
    return heap


def greedy_heap(g, gap, energy_budget, bmax):
    """Same inputs and outputs as baseline.greedy_scan, but uses a heap."""
    heap = make_heap(g, gap)
    bits = [0] * len(heap)
    remaining = float(energy_budget)

    while heap and bmax > 0:
        c, i = heap[0]                  # cheapest next bit
        if c > remaining:               # can't afford it -> stop
            break
        heapq.heappop(heap)
        remaining -= c
        bits[i] += 1
        if bits[i] < bmax:              # tone not full: add its next (doubled) cost
            heapq.heappush(heap, (c * 2.0, i))

    return np.array(bits), float(energy_budget) - remaining


def greedy_python_scan(g, gap, energy_budget, bmax):
    """ABLATION: same Python loop as greedy_heap, but the heap is switched off.

    The cheapest bit is found by checking every tone (min + index), like the
    baseline, but in plain Python. Comparing this with greedy_heap shows the
    effect of the heap alone, without the NumPy-vs-Python difference.
    """
    cost = (gap / np.asarray(g, dtype=float)).tolist()
    bits = [0] * len(cost)
    remaining = float(energy_budget)

    while bmax > 0:
        c = min(cost)
        if c > remaining:
            break
        i = cost.index(c)               # first (smallest) index on ties
        remaining -= c
        bits[i] += 1
        cost[i] = c * 2.0 if bits[i] < bmax else float("inf")   # inf = full

    return np.array(bits), float(energy_budget) - remaining
