"""Modification: priority-queue (binary min-heap) selection for bit loading.

WHAT CHANGES. Only the step "find the tone with the cheapest next
increment". The baseline (``src/baseline.py``) rescans all N tones for every
bit, O(N) per bit. Here the candidate increments live in a binary min-heap
of ``(marginal_cost, tone_index)`` pairs:

* setup: build the list of N pairs and ``heapify`` it, O(N);
* per bit: pop the minimum, O(log N); if the tone is still below the cap,
  push its doubled cost back, O(log N).

Total O(N + B log N) instead of O(B N) for B allocated bits. The objective,
the energy model, the stopping rule and the arithmetic of every cost and of
the remaining budget are unchanged.

TIE RULE. Python compares tuples lexicographically, so equal costs are
ordered by the smaller tone index. That reproduces ``np.argmin``'s
first-index rule, so the allocation is expected to be *identical* to the
baseline's (tested in ``tests/test_modified.py``), not merely equally good.

ATTRIBUTION. Using a priority queue for the "repeatedly extract the minimum"
step is the standard textbook technique (binary heap: J. W. J. Williams,
"Algorithm 232: Heapsort", CACM 7(6), 1964; Cormen et al., *Introduction to
Algorithms*, ch. 6). Its use for greedy bit loading is suggested in the track
brief. Implemented here with Python's standard-library ``heapq``.

ABLATION. ``greedy_python_scan`` is the same Python loop with the heap
switched off (a linear minimum search instead), so heap-vs-scan can be
separated from NumPy-vs-Python interpreter effects.
"""
import heapq

import numpy as np


def build_heap(g, gap):
    """Setup step: heap of first-bit costs.

    Parameters
    ----------
    g : array_like, shape (N,), float > 0
    gap : float >= 1

    Returns
    -------
    heap : list of (float, int)
        Valid binary min-heap of ``(gap / g[i], i)``.
    """
    cost = (gap / np.asarray(g, dtype=float)).tolist()   # same doubles as baseline
    heap = list(zip(cost, range(len(cost))))
    heapq.heapify(heap)
    return heap


def allocate_from_heap(heap, N, energy_budget, bmax):
    """Allocation step: greedy loop driven by a prepared heap.

    The ``heap`` list is consumed (modified in place).

    Returns
    -------
    bits : ndarray, shape (N,), int
    energy_used : float
    """
    bits = [0] * N
    remaining = float(energy_budget)
    if bmax <= 0:
        return np.zeros(N, dtype=int), 0.0
    heappop, heappush = heapq.heappop, heapq.heappush

    while heap:
        c, i = heap[0]                 # cheapest increment (first index on ties)
        if c > remaining:
            break
        heappop(heap)
        remaining -= c
        bits[i] += 1
        if bits[i] < bmax:             # capped tones leave the queue
            heappush(heap, (c * 2.0, i))

    return np.array(bits, dtype=int), float(energy_budget) - remaining


def greedy_heap(g, gap, energy_budget, bmax):
    """Modified allocator: setup + heap-driven allocation.

    Same inputs and outputs as ``src.baseline.greedy_scan``. ``g`` is not
    modified.
    """
    heap = build_heap(g, gap)
    return allocate_from_heap(heap, len(heap), energy_budget, bmax)


def greedy_python_scan(g, gap, energy_budget, bmax):
    """ABLATION: the heap loop with the heap switched off.

    Identical Python-level loop and arithmetic as ``allocate_from_heap``, but
    the next increment is found by a linear search over a Python list
    (``min`` then ``list.index``, which returns the first minimum). Capped
    tones get cost ``inf``. O(N) per bit.
    """
    cost = (gap / np.asarray(g, dtype=float)).tolist()
    N = len(cost)
    bits = [0] * N
    remaining = float(energy_budget)
    inf = float("inf")
    if bmax <= 0:
        return np.zeros(N, dtype=int), 0.0

    while True:
        c = min(cost)
        if c > remaining:              # also stops when every tone is capped
            break
        i = cost.index(c)              # first index breaks ties
        remaining -= c
        bits[i] += 1
        cost[i] = c * 2.0 if bits[i] < bmax else inf

    return np.array(bits, dtype=int), float(energy_budget) - remaining
