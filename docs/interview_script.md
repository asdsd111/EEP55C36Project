# Interview video script (about 5 minutes)

Stage directions in [brackets] say what to show on screen. They are not read aloud.
Speaking speed: about 130 words per minute. Practise once or twice with a timer.

---

## Part 1 — Problem, method, change, main result (about 2 minutes)

[Show README.md at the top]

Hello. My project is Track D, discrete bit loading, based on Campello's 1999 paper
"Practical Bit Loading for DMT".

In DMT, which is the wired version of OFDM used in DSL, the line is split into many narrow
sub-channels called tones. Some tones are good and some are bad. Each tone has a quality,
g_i, which is the channel gain squared divided by the noise. We have a fixed energy budget,
and the goal is to send as many bits as possible without going over it.

[Open src/baseline.py]

The cost of one more bit on a tone is gap over g_i, times two to the power of the current
bits. So every extra bit on the same tone costs twice as much as the one before. The baseline
is a greedy method. We start with zero bits everywhere, and we keep buying the cheapest next
bit until the cheapest one no longer fits in the budget. Because costs only go up on each
tone, this gives the maximum number of bits. To find the cheapest bit, the baseline scans all
N tones every step, so each bit costs order N.

[Open src/modified.py, point at greedy_heap]

My change is to keep the costs in a heap, a priority queue, so the cheapest bit is always on
top. Each step then costs order log N instead of order N. Nothing else changes, so the result
should be exactly the same. Ties are also handled the same way, because Python compares the
pair (cost, tone index) by cost first and index second.

[Open results/final/fig2_runtime.png]

The main result: on 20 random channels for each size, the heap gave exactly the same bits as
the baseline in every case. It was about 8 times faster at 64 tones and about 20 times faster
at 4096 tones. The green line is my ablation: the same Python loop with the heap switched off.
It shows that at small N, most of the speed-up comes from avoiding NumPy overhead. At large N,
the heap itself is what matters.

---

## Part 2 — Demonstration (about 1 minute)

[Open a terminal in the project folder, with the virtual environment active]

To check the code, I run:

`python -m pytest -q`

[Wait for "91 passed"]

All 91 checks pass. They include a hand-worked example, edge cases like a zero budget, and a
comparison with brute force on small problems, where every possible allocation is tried.

Now a quick run of the experiment:

`python run_experiments.py --config configs/smoke.json`

[Point at the printed table]

This uses seeds 0 to 2 and 100 to 102. The settings are in configs/smoke.json. The table
shows that the heap gives the same bits as the baseline and is faster. The outputs, a CSV
file and three figures, are saved in results/smoke. The full results come from
configs/final.json and are in results/final.

---

## Part 3 — Weak points and failure case (about 1 minute; use this if there are no live questions)

[Open results/final/fig3_stress.png]

This is my stress case. The receiver does not know the real g. It estimates g from noisy
pilot measurements. When I compute the plan with the estimated g, and then check it with the
true g, every plan needs more energy than the budget, by up to 19 percent. This is because
the pilot estimate is too high on average. Both methods give the same plan, so a faster
algorithm cannot fix bad input information.

My least convincing result is the small-N speed-up. The ablation shows it is mostly an
implementation effect, not the heap itself. I also found that the example in the track guide
is wrong: with a budget of 3, the answer is [1, 1], not [2, 1], because [2, 1] needs
energy 4. I test the correct value.

Thank you.

---

## Backup: short answers to likely questions

**What does the method optimise?**
Maximise the total bits, subject to total energy ≤ budget and 0 ≤ bits ≤ bmax on each tone.
Gap = how far real modulation is from the Shannon limit. bmax = the hardware limit per tone.

**How did you know the baseline is correct?**
A hand example, edge cases, and brute force: on 20 tiny problems I tried every allocation, and
greedy always matched the best one.

**Why is greedy optimal?**
Costs on each tone only increase, so you never buy a later bit before its cheaper ones. Picking
the cheapest bit every time therefore gives the cheapest set for any number of bits.

**What extra cost does the heap add?**
Building the heap at the start, which is order N and small: about 0.04 ms at N = 1024. It also
needs memory for N (cost, index) pairs.

**How did you prevent unfair comparisons?**
Both methods get exactly the same g, budget, gap and cap. Settings were fixed before the final
run, and the final seeds (1000 and up) were never used during development.

**What if N or the budget gets bigger?**
More bits means more steps, and the heap's advantage grows with N.

**Link to wireless communications.**
This is a discrete, integer version of water-filling: better sub-carriers get more bits, like
adaptive modulation in OFDM.
