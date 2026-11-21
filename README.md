# Discrete bit loading: linear scan vs priority queue

EEP55C36 Computational Methods and Algorithms, final project. **Track D (data transmission).**

The project reproduces the discrete marginal-energy ("greedy") bit-loading core associated with
J. Campello, "Practical Bit Loading for DMT", *IEEE ICC* 1999
([doi:10.1109/ICC.1999.765384](https://doi.org/10.1109/ICC.1999.765384)), then changes **one
algorithm step**. The baseline finds the next cheapest bit with a linear scan over all tones. The
modification uses a binary min-heap (priority queue) for that step. The two methods are then compared
on identical synthetic channels.

**Main finding.** The heap returns *exactly* the same allocation as the baseline in all 180 final test cases
(tie rule included). On the final test channels it is about 9× faster at N = 64 and 256 tones, 11× at
1024 and 21× at 4096 (geometric mean, 95% CIs within ±2%). The ablation shows that at small N most of
the gain comes from avoiding per-iteration NumPy overhead, not from O(log N) selection. The
data-structure effect alone grows from 2.5× (N = 64) to 80× (N = 4096).

| | |
|---|---|
| Baseline | [src/baseline.py](src/baseline.py) — `greedy_scan` |
| Modification | [src/modified.py](src/modified.py) — `build_heap`, `allocate_from_heap`, `greedy_heap` |
| Ablation | [src/modified.py](src/modified.py) — `greedy_python_scan` (same loop, heap off) |
| Data generator | [src/data.py](src/data.py) — `make_loading_case` (from the track guide), `make_flat_case` |
| Metrics | [src/metrics.py](src/metrics.py) — energy, budget violation, brute force, confidence interval |
| Checks | [tests/](tests/) |
| Experiment driver | [run_experiments.py](run_experiments.py) with [configs/](configs/) |
| Main results | [results/final/](results/final/) |
| Report | [report/report.tex](report/report.tex) (source), `report/report.pdf` |
| Development log | [docs/progress.md](docs/progress.md) |

## 1. Problem in brief

A DMT link splits the band into N tones. Tone *i* has channel-to-noise ratio
g<sub>i</sub> = |h<sub>i</sub>|²/σ<sub>i</sub>². Under the gap approximation, carrying b<sub>i</sub> bits
costs energy e<sub>i</sub>(b<sub>i</sub>) = (Γ/g<sub>i</sub>)(2<sup>b<sub>i</sub></sup> − 1). The aim is to
maximise Σ b<sub>i</sub> subject to Σ e<sub>i</sub> ≤ E<sub>max</sub> and integer
0 ≤ b<sub>i</sub> ≤ b<sub>max</sub>.

The next bit on tone *i* costs Δ<sub>i</sub> = (Γ/g<sub>i</sub>)·2<sup>b<sub>i</sub></sup>, and that cost doubles
each time. Greedy allocation starts from all zeros and repeatedly buys the globally cheapest affordable
increment. It stops when even the cheapest one does not fit. Because each tone's costs increase, this
is optimal for this separable model. Ties go to the lowest tone index.

| Method | Selection of next increment | Cost |
|---|---|---|
| Baseline | `np.argmin` over all N tones | O(N) per bit, O(BN) total |
| Modified | pop/push on a heap of `(cost, tone)` | O(N) setup + O(log N) per bit |

Here B is the number of bits allocated. Python orders tuples by cost first and index second, so the
heap reproduces the first-index tie rule. The arithmetic is the same float64 arithmetic as the
baseline, so the two allocations agree bit for bit.

## 2. Tested environment

- macOS 26.4, Apple M5 Pro, **Python 3.12.14**
- numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, pytest 9.2.0 (pinned in
  [requirements.txt](requirements.txt))

Any Python ≥ 3.10 with these packages should work. Linux and Windows have not been tested.

## 3. Install and run

```bash
git clone https://github.com/asdsd111/EEP55C36Project.git
cd EEP55C36Project
git checkout v1.0-submission
python3 -m venv .venv
source .venv/bin/activate              # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

| Command | Time (M5 Pro) | What you get |
|---|---|---|
| `python -m pytest -q` | 1–10 s (first run slower) | `132 passed` |
| `python run_experiments.py --config configs/smoke.json` | ~10 s | `results/smoke/` (git-ignored), table printed |
| `python run_experiments.py --config configs/final.json` | ~70 s | overwrites `results/final/` |
| `python run_experiments.py --config configs/final.json --plots-only` | ~3 s | rebuilds summary and figures from saved `cases.csv` |

Each run writes the following to its `outdir`, creating the folder if needed:

- `cases.csv`: one row per (setting, N, seed, information, method). Columns: bits, energy, budget,
  violation, re-costed true energy, agreement with the baseline, setup/allocation/total time.
- `summary.csv`: per-setting paired speed-ups with 95% CIs, agreement, violations, median times.
- `environment.json`: Python/library versions, CPU, full config and wall time.
- `fig_example_allocation.png`, `fig_runtime_vs_tones.png`, `fig_speedup_ci.png`,
  `fig_calibration_stress.png`.

Expected terminal output from the final run (timings will differ on other machines; bit counts and
agreement will not):

```
setting       N info agree     bits  scan ms  heap ms    heap/scan speed-up [95% CI]
main         64 hat    yes    197.6    0.269    0.030      8.93× [8.71, 9.14]
main         64 true   yes    194.8    0.259    0.028      8.99× [8.82, 9.16]
main        256 hat    yes    697.5    0.988    0.113      8.74× [8.62, 8.85]
main        256 true   yes    686.5    0.995    0.112      8.76× [8.65, 8.88]
main       1024 hat    yes   2754.8    5.978    0.550     10.69× [10.55, 10.83]
main       1024 true   yes   2711.8    5.855    0.523     11.00× [10.83, 11.19]
large      4096 true   yes  11427.0   51.027    2.497     20.57× [20.28, 20.87]
flat       1024 true   yes   4053.9    8.620    0.795     10.92× [10.85, 10.98]
saturate   1024 true   yes  12288.0   25.744    2.188     11.77× [11.71, 11.82]
```

## 4. What the checks cover

`python -m pytest -q` runs [tests/test_baseline.py](tests/test_baseline.py) and
[tests/test_modified.py](tests/test_modified.py). They cover:

- **Hand-computed case:** g = [1, 1], Γ = 1, E<sub>max</sub> = 4 → [2, 1], energy 4.
  *Note:* the track guide gives E<sub>max</sub> = 3 → [2, 1] with energy 3, which is inconsistent
  (e(2)+e(1) = 4). The correct result, [1, 1] with energy 2, is tested. See
  [docs/progress.md](docs/progress.md).
- **Edge cases:** zero budget, zero cap and huge budget (every tone reaches the cap).
- **Optimality property:** 25 random 4-tone problems are checked against brute-force enumeration of
  all 625 capped allocations. The greedy result must reach the maximum total bits with the minimum
  energy for that total.
- **Exact agreement:** heap and ablation must equal the baseline bit for bit, with identical energy,
  on 40 guide channels and an all-ties flat channel.
- **Other properties:** shapes, finiteness, budget feasibility, the input `g` is not mutated, the
  heap invariant holds and the generator is reproducible.

These checks establish that the code is correct for the stated *model*. They say nothing about whether
the gap model describes a real modem (see Limitations).

## 5. Experimental protocol

- **Data (synthetic only).** The guide's `make_loading_case`: an 8-tap exponentially decaying
  multipath channel with σ² = 0.1. *g*<sub>true</sub> is exact. *g*<sub>hat</sub> is estimated from 20
  noisy unit pilots and 20 noise-only samples per tone. Both methods always receive the same `g`.
- **Seeds.** Development seeds 0–19 (debugging and choosing sizes; smoke run). Final test seeds:
  1000–1019 (N=64), 1100–1119 (N=256), 1200–1219 (N=1024), 2000–2019 (N=4096 stress),
  2100–2119 (saturating stress). The flat stress uses 20 g values, 10·(1 + 0.05j).
- **Frozen settings** (chosen on development seeds before final timing): Γ = 9.8 dB (an assumed
  uncoded-QAM gap), E<sub>max</sub> = 10·N, b<sub>max</sub> = 12. No parameter is tuned on test cases.
  Neither method has anything to train.
- **Settings.** `main`: N ∈ {64, 256, 1024} × {true, estimated g}, 20 channels each. Stress:
  `large` (N=4096), `flat` (every selection is a tie), `saturate` (E<sub>max</sub> = 10⁶·N, so every
  tone hits the cap and B = 12N).
- **Primary metric (declared in advance).** Total runtime of one allocation; smaller is better.
  The heap's time includes setup, which is also reported separately.
- **Timing.** `time.perf_counter`, one warm-up, then 7 repeats with the method order rotated. The
  median per case is used.
- **Uncertainty.** For each channel draw, the speed-up is t<sub>scan</sub>/t<sub>heap</sub>. Its log is
  averaged over the 20 independent draws, and a Student-t 95% CI is mapped back. Tones are never
  treated as independent samples.
- **Ablation.** `greedy_python_scan` keeps the heap version's Python loop and swaps only the heap for
  a linear search. This separates the data-structure effect from NumPy-versus-interpreter effects.

## 6. Results ([results/final/](results/final/))

| Setting | N | heap vs scan | heap vs ablation | heap setup / total |
|---|---|---|---|---|
| main (true g) | 64 | 8.99× [8.82, 9.16] | 2.51× [2.44, 2.59] | 8% |
| main (true g) | 256 | 8.76× [8.65, 8.88] | 7.01× [6.75, 7.27] | 7% |
| main (true g) | 1024 | 11.00× [10.83, 11.19] | 22.6× [21.8, 23.4] | 7% |
| large | 4096 | 20.6× [20.3, 20.9] | 80.1× [77.8, 82.5] | 11% |
| flat (all ties) | 1024 | 10.9× [10.9, 11.0] | 22.8× [22.7, 22.9] | 5% |
| saturate | 1024 | 11.8× [11.7, 11.8] | 26.1× [26.0, 26.3] | 3% |

- **Allocation quality.** 100% exact agreement in every case. Total bits and energy are therefore
  identical, and no method exceeded its budget (maximum relative violation 0).
- **Where the change helps least.** At N = 64 the heap beats the ablation by only 2.5×. The
  ablation itself beats the NumPy baseline there (3.6×), because a NumPy call costs more than
  scanning 64 Python floats. Most of the small-N gain is therefore implementation overhead.
- **Stress / failure case (model, not algorithm).** [fig_calibration_stress.png](results/final/fig_calibration_stress.png)
  shows that every plan computed from the estimated *g* needs 0.2–19% *more* true energy than the
  budget (median 7–10%). The estimate is biased upward, since E|ĥ|² = |h|² + σ²/P. The plan is
  therefore optimistic, and the heap cannot fix that because it returns the same plan.

![Speed-up](results/final/fig_speedup_ci.png)

## 7. Limitations

- Only the greedy core is reproduced. Campello's efficientizing/tightening steps from a non-zero
  start, the paper's accelerations and its full DMT system are out of scope.
- The gap approximation with a fixed Γ is an engineering model. A bit allocation is a prediction,
  not a reliability guarantee. No modulation or error-rate simulation was run.
- Runtimes are wall-clock times in CPython on one machine. The ratios depend on interpreter and
  NumPy overheads and would differ in C.
- Channels are synthetic, independent across tones in the energy model and static in time.

## 8. References

1. J. Campello, "Practical Bit Loading for DMT," *Proc. IEEE ICC*, vol. 2, pp. 801–805, 1999.
   doi:10.1109/ICC.1999.765384.
2. J. W. J. Williams, "Algorithm 232: Heapsort," *Commun. ACM* 7(6), 347–348, 1964 (binary heap).
3. T. H. Cormen, C. E. Leiserson, R. L. Rivest, C. Stein, *Introduction to Algorithms*, 3rd ed.,
   MIT Press, 2009, ch. 6 (priority queues).
4. Python standard library `heapq` module (used, not modified). The data generator is adapted from the
   EEP55C36 Track D guide.

The paper PDF and course documents are deliberately **not** included in this repository.

## 9. Assistance declaration

> **TODO (author): review and edit to match your actual process and TCD's generative-AI policy.**
>
> This repository was developed with assistance from an AI coding assistant (Anthropic Claude, via
> Claude Code). It helped draft the code, tests, experiment script, documentation and report. I have
> reviewed, run and checked all code and results, and I can explain every part of the submission. No
> other external code was used, apart from the libraries listed in `requirements.txt` and the data
> generator supplied in the course track guide.

## 10. Submitted version

- Tag: `v1.0-submission`
- Commit hash: *(fill in after tagging: `git rev-parse v1.0-submission`)*
