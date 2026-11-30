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

## 2026-11-21 — Heap modification

- `src/modified.py`: `build_heap` (setup, O(N)), `allocate_from_heap` (O(log N) per bit),
  `greedy_heap` (both), and the ablation `greedy_python_scan` (same Python loop, heap off).
- Ties: `(cost, index)` tuples reproduce the first-index rule. Costs are computed with the same
  float64 operations as the baseline (gap/g, ×2.0, remaining −= cost), so agreement is expected
  to be bit-exact, not approximate. Tested: 132 checks pass.
- Capped tones are not pushed back, so the heap shrinks; empty heap = everyone capped.

**Development timing (seed 1, Γ=4, ρ=10, cap 12; not the final test).**
Heap ≈ 8.6×, 9×, 11×, 21× faster than the NumPy scan at N = 64, 256, 1024, 4096.
Python-scan ablation is *faster* than the NumPy scan at N=64 (per-call NumPy overhead) but
much slower at N=4096 — so part of the small-N gain is interpreter/overhead, not the heap.
Decision: report heap vs baseline (the assessed change) *and* heap vs ablation (data-structure
effect alone).

**Frozen benchmark choices (before final timing).** N ∈ {64, 256, 1024}, Γ = 9.8 dB
(uncoded QAM, symbol-error rate ≈ 1e-7 — an assumption, not a guarantee), E_max = ρN with
ρ = 10, b_max = 12, 20 independent test channels per N, both g_true and g_hat,
7 timed repeats after 1 warm-up, median per case. Stress: N = 4096, all-ties flat channel,
cap-saturating budget, and g_hat allocations re-evaluated under g_true.

## 2026-11-21 — Experiments

- `run_experiments.py` + `configs/{smoke,final}.json`. Outputs: `cases.csv` (one row per
  case × method), `summary.csv` (paired speed-ups, 95% t-CI on log ratios over channel draws),
  `environment.json`, four figures generated from the CSV only.
- Final run: 66 s on Apple M5 Pro. 100% exact allocation agreement in every setting, zero
  budget violation under the information each method was given.
- Heap vs NumPy scan: ≈9× (N=64, 256), ≈11× (N=1024), ≈21× (N=4096). Ablation: heap vs
  Python scan ≈2.5×, 7×, 22×, 80× — the data-structure effect grows with N as predicted;
  at N=64 most of the 9× comes from avoiding per-iteration NumPy call overhead, not from
  O(log N) vs O(N). Heap setup is < 2% of heap total.
- **Failure / stress finding (model, not algorithm):** every plan computed from g_hat needed
  2–19% *more* true energy than the budget (median ≈ 7–10%). Cause: E|ĥ|² = |h|² + σ²/P, so
  the pilot-averaged estimate is biased upward and the plan is optimistic. Both methods are
  equally affected, because they produce identical allocations.
- Fixed figure bugs: runtime line drawn out of N order; legend over bars.

## 2026-11-21 — Simplified the project

The first version had too much in it for me to explain in the interview, so I cut it down.
- Merged the two test files into `tests/test_allocation.py`.
- Heap code is now two short functions (`make_heap`, `greedy_heap`) plus the ablation.
- Dropped the flat and saturate stress settings from the experiments (the all-ties check is
  still a test). N=4096 is now just part of the main loop as the "large" stress case.
- Speed-up CI is now the plain mean of per-channel speed-ups (was log-based).
- `run_experiments.py` went from ~450 to ~170 lines; three figures instead of four.
Re-ran everything: same conclusions (identical allocations, ~8–20× faster, g_hat plans over budget).

## 2026-11-30 — Report, slides and submission prep

The interview was replaced by a recorded PowerPoint presentation (deadline 2 Dec).
- Report compiled on Overleaf (`report/report.pdf`, 3 pages including references).
- Slides in `slides/presentation.pptx`; the voice-over is in the speaker notes and in
  `docs/interview_script.md` (kept short and simple, about 5 minutes).
- Added an AI assistance declaration to the README and report, a conda setup option in the
  README, and the missing docstrings in `run_experiments.py`.
- Next: record the video, tag `v1.0-submission`, make the repository public, submit.
