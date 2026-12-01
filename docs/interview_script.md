# Video presentation script (about 5 minutes)

Recorded in PowerPoint with [slides/presentation.pptx](../slides/presentation.pptx).
The English text is also in each slide's speaker notes.

## Slide 1: Title

Hello, my name is Weiye Dong. My project is Track D, bit loading. It is based on a paper by Campello from 1999. I built the basic method, made one change to make it faster, and compared the two.

## Slide 2: The problem

In DSL, the line is split into many small channels. We call them tones. g i is the quality of tone i. We have a fixed energy budget, E max, and each tone can carry at most b max bits. The goal is simple: send as many bits as possible, but stay inside the budget. On the right is one example. Good tones get more bits. The very bad tone near number 31 gets zero bits.

## Slide 3: Baseline

The baseline is a greedy method. It has four steps. Start with zero bits. Find the cheapest next bit. If it fits in the budget, buy it. Then repeat. To find the cheapest bit, the baseline looks at all N tones every time. That is slow when N is large. To check the code, I have 91 tests. They include a small example by hand, some edge cases, and a check that tries every possible answer. I also found a mistake in the example in the track guide.

## Slide 4: My change

My change is to use a heap. A heap is a data structure that always keeps the smallest item on top. So the cheapest bit is always ready, and we do not need to look at all the tones. Each step goes from order N to order log N. Only this one step changes, so the answer should be exactly the same. I expect the heap to be faster, and much faster when N is large. I also made an ablation. It is the same code with the heap turned off.

## Slide 5: Experiment setup

To make the test fair, both methods get exactly the same input. I tested four sizes, from 64 to 4096 tones, with 20 random channels for each size. The final tests use new seeds that I did not use during development. My main measure is running time. Smaller is better. I ran each test five times and took the middle value.

## Slide 6: Main result

Here is the main result. In all 160 cases, the heap gave exactly the same bits as the baseline. And it was much faster: about 8 times faster with 64 tones, and about 20 times faster with 4096 tones. The orange line, the heap, is always the lowest.

## Slide 7: Ablation

Where does the speed-up come from? The ablation answers this. With 64 tones, the heap is only 2.4 times faster than the same code without the heap. So for small N, most of the gain is not from the heap. With 4096 tones, the heap is about 79 times faster. So for large N, the heap really matters.

## Slide 8: Stress case

This is my stress case, where things go wrong. In real life, the receiver does not know g exactly. It only has a noisy estimate. I made the plan with the estimate, and then checked it with the true g. Every plan used more energy than the budget, up to 19 percent more. This is because the estimate is too high on average. Both methods give the same plan, so a faster method cannot fix bad input.

## Slide 9: Reproduce it

Anyone can run this. First, python dash m pytest runs the tests. All 91 pass. Then run experiments with the smoke config does a quick run. It saves the results in the results slash smoke folder. The full results come from the final config.

## Slide 10: Summary

To sum up. The heap gives exactly the same answer as the baseline, and it is 8 to 20 times faster. The main limit is that plans made from estimated channels go over the budget. I used Claude as a coding and writing assistant. The details are in the README and the report. Thank you for watching.

