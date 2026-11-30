# Video presentation script (about 5 minutes)

Recorded in PowerPoint with [slides/presentation.pptx](../slides/presentation.pptx).
The same text is in each slide's speaker notes. About 640 words, so about 4.5–5 minutes at a calm pace.

## Slide 1 — Title

Hello. My project is Track D, discrete bit loading, based on Campello's 1999 paper. I reproduce the basic greedy method, make one change to make it faster, and compare the two.

## Slide 2 — The problem

In DMT, which is the wired version of OFDM used in DSL, the line is split into N tones. Each tone has a quality g_i: the channel gain squared over the noise. We have an energy budget, E max, and at most b max bits per tone. The goal is to send as many bits as possible without going over the budget. In this example, good tones get more bits, and the very bad tone near index 31 gets none.

## Slide 3 — Baseline

The baseline is greedy. Start with zero bits, and keep buying the cheapest next bit until it no longer fits in the budget. One more bit on tone i costs gap over g_i times two to the power b_i, so each extra bit on the same tone costs twice as much. To find the cheapest bit, the baseline scans all N tones, so each step is order N. To check it, I have 91 tests, including a hand example, edge cases, and brute force on small problems. I also found that the example in the track guide is wrong.

## Slide 4 — My change

My change is to keep the costs in a heap, a priority queue, so the cheapest bit is always on top. Each step is then order log N instead of order N. Only this step changes, and ties are broken the same way, so the result should be exactly the same. I expect it to be faster, more so for large N. The extra cost is building the heap, which is very small. The ablation is the same Python loop with the heap switched off.

## Slide 5 — Experiment setup

For a fair test, both methods get exactly the same inputs. I used four sizes, 64 to 4096 tones, with 20 random channels each, and final seeds that I never used during development. Settings were fixed before the final run. The main metric is runtime, smaller is better. Each time is the median of five runs after a warm-up, and I report the mean speed-up with a 95 percent confidence interval.

## Slide 6 — Main result (fig2)

This is the main result. In all 160 cases the heap gave exactly the same bits as the baseline. It was about 8 times faster at 64 tones and about 20 times faster at 4096 tones, with narrow confidence intervals.

## Slide 7 — Ablation table

The ablation shows where the speed-up comes from. At 64 tones the heap is only 2.4 times faster than a plain Python scan, so most of the gain there comes from avoiding NumPy overhead. At 4096 tones it is almost 80 times faster, so at large N the heap itself is what matters. Building the heap takes under a quarter of a millisecond.

## Slide 8 — Stress case (fig3)

This is my stress case. In practice the receiver only has an estimate of g, from noisy pilots. If I plan with the estimate and then check with the true g, every plan goes over the budget, by up to 19 percent, because the estimate is too high on average. Both methods give the same plan, so a faster algorithm cannot fix bad input.

## Slide 9 — Reproduce it

To reproduce it: python -m pytest -q runs the checks, and all 91 pass. Then run_experiments.py with configs/smoke.json does a quick run with seeds 0 to 2 and 100 to 102. It saves a CSV and three figures in results/smoke. The full results come from configs/final.json.

## Slide 10 — Summary

To summarise: the heap gives exactly the same allocation and is 8 to 20 times faster. The limits are that I only reproduce the greedy core, the timings are Python on one laptop, and plans from estimated channels go over budget. I used Claude as a coding and writing assistant, as described in the README and the report. Thank you.
