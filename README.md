# Bit loading: linear scan vs heap

EEP55C36 final project, **Track D** (data transmission).
Paper: J. Campello, "Practical Bit Loading for DMT", IEEE ICC 1999, doi:10.1109/ICC.1999.765384.

## What this project does

A DSL-style link is split into N tones. Each tone has a quality g_i. We have an energy budget
E_max and want to give out as many bits as possible. One more bit on tone i costs
`gap / g_i * 2^b_i` energy, so each extra bit on the same tone costs twice as much as the last.

**Baseline** ([src/baseline.py](src/baseline.py)): the greedy method from the track guide. Start
with 0 bits, then keep buying the cheapest next bit until the budget runs out. To find the cheapest
bit it scans **all N tones** every time.

**My change** ([src/modified.py](src/modified.py)): keep the costs in a **heap** (Python `heapq`).
The cheapest bit is then always on top, so each step costs O(log N) instead of O(N). Nothing else
changes, so the result should be exactly the same, only faster.

**Ablation** (`greedy_python_scan` in [src/modified.py](src/modified.py)): the same Python loop as
the heap version, but with the heap switched off. It shows how much of the speed-up comes from the
heap itself, and how much comes from Python vs NumPy.

## Files

| File | What it is |
|---|---|
| [src/data.py](src/data.py) | Makes random channels (copied from the track guide) |
| [src/baseline.py](src/baseline.py) | Baseline: scan |
| [src/modified.py](src/modified.py) | Modified: heap, plus the ablation |
| [src/metrics.py](src/metrics.py) | Energy of an allocation, brute force, 95% confidence interval |
| [tests/test_allocation.py](tests/test_allocation.py) | Checks |
| [run_experiments.py](run_experiments.py) | Runs everything and makes tables and figures |
| [configs/](configs/) | `smoke.json` (quick) and `final.json` (full) settings |
| [results/final/](results/final/) | Saved results and figures |
| [report/](report/) | Report |
| [slides/presentation.pptx](slides/presentation.pptx) | Slides for the video presentation (voice-over script in the speaker notes) |
| [docs/progress.md](docs/progress.md) | My progress notes |

## How to run

Tested on macOS 26.4 (Apple M5 Pro) with Python 3.12.14. Package versions are in
[requirements.txt](requirements.txt).

```bash
git clone https://github.com/asdsd111/EEP55C36Project.git
cd EEP55C36Project
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

python -m pytest -q                                        # checks: "91 passed", ~1 s
python run_experiments.py --config configs/smoke.json      # quick run, ~1 s
python run_experiments.py --config configs/final.json      # full run, ~1.5 min
```

**Using conda instead of venv** (same commands afterwards):

```bash
conda create -n bitload python=3.12 -y
conda activate bitload
pip install -r requirements.txt

python -m pytest -q                                        # checks: "91 passed", ~1 s
python run_experiments.py --config configs/smoke.json      # quick run, ~1 s
python run_experiments.py --config configs/final.json      # full run, ~1.5 min
```

Each run saves `cases.csv` (one row per channel and method), `summary.csv` and three figures into
the `outdir` folder named in the config. The folder is created automatically.

## What the checks test

- A hand-worked example. Note: the track guide's example (budget 3 → [2,1]) is wrong, because
  [2,1] needs energy 4. The correct answer, [1,1], is tested.
- Edge cases: zero budget, cap 0, and a huge budget (every tone fills up).
- The greedy answer is the best possible, checked against trying every allocation on 20 tiny
  problems.
- Heap and ablation give exactly the same bits as the baseline, including when every tone is equal
  (all ties).
- Allocations stay within the budget, and the input is not changed.

## Experiment setup

- Channels come from the guide's generator. For each channel we have `g_true` (exact) and `g_hat`
  (estimated from noisy pilots).
- N = 64, 256, 1024 and 4096 tones, with 20 random channels each. N = 4096 is the large stress
  case.
- Seeds: 0–199 were used while developing; 1000–1319 are used only for the final results.
- Settings were fixed before the final run: gap 9.8 dB, E_max = 10·N, max 12 bits per tone.
- Timing: one warm-up run, then the median of 5 runs, all on the same machine.
- Speed-up for each channel = baseline time / heap time. I report the mean over the 20 channels
  with a 95% confidence interval.

## Results

| N | Same bits as baseline? | Heap vs baseline | Heap vs ablation |
|---|---|---|---|
| 64 | yes (all 40) | 8.3× [8.1–8.6] | 2.4× |
| 256 | yes | 8.4× [8.1–8.8] | 6.8× |
| 1024 | yes | 10.5× [10.3–10.8] | 21.8× |
| 4096 | yes | 19.9× [19.6–20.1] | 78.6× |

(Rows use true g. Estimated g gives almost the same numbers; see `summary.csv`.)

- The heap is always faster, and it always gives exactly the same allocation.
- For small N, most of the gain comes from avoiding NumPy overhead, not from the heap: the plain
  Python scan is already faster than NumPy at N = 64. For large N, the heap itself matters a lot.
- **Stress / failure case:** an allocation computed with estimated g needs **more** energy than the
  budget once it is checked with the true g. This happened in all 80 cases, by 0.2–19%. The pilot
  estimate is biased upwards, so the plan is too optimistic. A faster algorithm cannot fix bad input
  information. See `fig3_stress.png`.

## Limitations

- Only the greedy core of the paper is reproduced, not its other steps.
- The gap formula is a model. Real modems are not tested.
- Times are Python timings on one laptop.

## AI assistance declaration

I used Claude (Anthropic, via Claude Code) as a coding and writing assistant.

- **Code:** about 80% of the code (baseline, heap version, ablation, tests and experiment script)
  was generated by Claude.
- **My part:** I chose Track D and the change to make: priority-queue (heap) selection, which is
  the option suggested in the track description, applied here to make the allocation faster
  without changing its result. I worked through the code to understand each part and how it
  matches the equations, ran the checks and experiments, and analysed the results.
- **Writing:** Claude also helped draft this README, the report, the slides and the presentation
  script, which I reviewed.

I take responsibility for all submitted work.

## Submitted version

The assessed version is the tag `v1.0-submission`. Its full commit hash is shown by
`git rev-parse v1.0-submission` (a file cannot contain the hash of the commit it is in).

```bash
git checkout v1.0-submission
```
