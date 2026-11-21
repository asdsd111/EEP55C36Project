# Progress log

Short record of decisions, problems and next steps. Newest entries at the bottom.

## 2026-11-21 — Plan

**Track chosen:** D — discrete bit loading (Campello, 1999).

**Scope.** Reproduce only the discrete marginal-energy (greedy) allocation core from the
track guide: start at zero bits and repeatedly buy the cheapest affordable one-bit
increment. The paper's initialisation from a non-zero allocation, its "efficientize" /
"E-tighten" refinements and its acceleration tricks are out of scope.

**Baseline.** Linear scan (`np.argmin` over all tones) to find the next cheapest increment,
exactly as in the guide. Cost per bit: O(N); total O(B·N) for B allocated bits.

**Planned change.** Keep the candidate increments in a binary min-heap (priority queue)
keyed by `(marginal cost, tone index)`. Cost per bit: O(log N); total O(N + B log N).
Tuple ordering reproduces the guide's first-index tie rule, so the allocation should be
*identical*, not just equally good.

**Hypothesis.** The heap is faster for large N (many tones, many bits), but may be slower
for small N because the baseline's scan is vectorised C code (NumPy) while the heap loop
runs in the Python interpreter. To separate "data structure" from "language/vectorisation"
effects, an ablation runs the *same* Python loop with the heap replaced by a plain linear
scan.

**Metrics (declared before experiments).**
- Primary: runtime of the full allocation (smaller is better), compared per case as the
  paired log speed-up `log(t_scan / t_heap)`.
- Secondary: exact allocation agreement, total bits, energy used, budget violation,
  heap setup time separately.

**Next steps.** Data generator → baseline + checks → heap modification → experiments →
README / report.

## 2026-11-21 — Baseline and verification

- `src/data.py`: guide generator (`make_loading_case`) plus an all-ties stress case.
- `src/baseline.py`: `greedy_scan`, the guide's NumPy scan, unchanged.
- `src/metrics.py`: allocation energy, budget violation, brute-force enumeration, t-based CI.
- `tests/test_baseline.py`: hand example, zero budget, zero cap, cap saturation,
  25 random brute-force optimality checks (4 tones, cap 4), shapes/finite, no input mutation,
  generator reproducibility.

**Problem found.** The guide's sanity check says g=[1,1], Γ=1, E_max=3 gives [2,1] using
energy 3. That is inconsistent: e(2)+e(1) = 3+1 = 4 > 3. The greedy result for E_max=3 is
[1,1] (energy 2; the third increment costs 2 > remaining 1). [2,1] is produced with
E_max=4. Both the corrected case and the E_max=4 case are now tests.

**Next.** Heap modification behind its own module; agreement tests against the baseline.
