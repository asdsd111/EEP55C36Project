# Video presentation script (about 5 minutes)

Recorded in PowerPoint with [slides/presentation.pptx](../slides/presentation.pptx).
The English text is also in each slide's speaker notes. The Chinese line under it is only for my own understanding; it is not read aloud.

How to say the symbols: g_i = "g i", E_max = "E max", b_max = "b max", O(N) = "order N", O(log N) = "order log N".

## Slide 1: Title

Hello, my name is Weiye Dong. My project is Track D, bit loading. It is based on a paper by Campello from 1999. I built the basic method, made one change to make it faster, and compared the two.

> 大家好，我叫 Weiye Dong。我的项目是 Track D，比特分配，基于 Campello 1999 年的论文。我实现了基础方法，做了一个让它更快的改动，并比较了两者。

## Slide 2: The problem

In DSL, the line is split into many small channels. We call them tones. g i is the quality of tone i. We have a fixed energy budget, E max, and each tone can carry at most b max bits. The goal is simple: send as many bits as possible, but stay inside the budget. On the right is one example. Good tones get more bits. The very bad tone near number 31 gets zero bits.

> DSL 线路被分成很多小信道，叫 tone。g_i 是第 i 个 tone 的质量。能量预算固定为 E_max，每个 tone 最多 b_max 比特。目标：在预算内发尽量多的比特。右图例子：好的 tone 分到更多比特，31 号附近很差的 tone 分到 0。

## Slide 3: Baseline

The baseline is a greedy method. It has four steps. Start with zero bits. Find the cheapest next bit. If it fits in the budget, buy it. Then repeat. To find the cheapest bit, the baseline looks at all N tones every time. That is slow when N is large. To check the code, I have 91 tests. They include a small example by hand, some edge cases, and a check that tries every possible answer. I also found a mistake in the example in the track guide.

> baseline 是贪心法，四步：从 0 比特开始，找最便宜的下一个比特，放得进预算就买，重复。找最便宜的比特时要看全部 N 个 tone，N 大时很慢。有 91 个测试：手算例子、边界情况、把所有可能答案都试一遍的检查。还发现 track guide 的例子有错。

## Slide 4: My change

My change is to use a heap. A heap is a data structure that always keeps the smallest item on top. So the cheapest bit is always ready, and we do not need to look at all the tones. Each step goes from order N to order log N. Only this one step changes, so the answer should be exactly the same. I expect the heap to be faster, and much faster when N is large. I also made an ablation. It is the same code with the heap turned off.

> 改动：用堆（heap）。堆总是把最小的放在最上面，所以最便宜的比特随时可取，不用看全部 tone。每步从 O(N) 变成 O(log N)。只改了这一步，所以结果应该完全一样。预期更快，N 越大越明显。还做了 ablation：同样的代码，关掉堆。

## Slide 5: Experiment setup

To make the test fair, both methods get exactly the same input. I tested four sizes, from 64 to 4096 tones, with 20 random channels for each size. The final tests use new seeds that I did not use during development. My main measure is running time. Smaller is better. I ran each test five times and took the middle value.

> 公平起见，两种方法输入完全相同。测了 4 种规模（64 到 4096 个 tone），每种 20 个随机信道。最终测试用开发时没用过的新 seed。主要指标是运行时间，越小越好。每个测 5 次取中间值。

## Slide 6: Main result

Here is the main result. In all 160 cases, the heap gave exactly the same bits as the baseline. And it was much faster: about 8 times faster with 64 tones, and about 20 times faster with 4096 tones. The orange line, the heap, is always the lowest.

> 主要结果：160 个 case 里，堆的结果和 baseline 完全一样。而且快很多：64 个 tone 时快约 8 倍，4096 时快约 20 倍。橙线（堆）一直最低。

## Slide 7: Ablation

Where does the speed-up come from? The ablation answers this. With 64 tones, the heap is only 2.4 times faster than the same code without the heap. So for small N, most of the gain is not from the heap. With 4096 tones, the heap is about 79 times faster. So for large N, the heap really matters.

> 提速来自哪里？看 ablation。64 个 tone 时，堆只比关掉堆的同样代码快 2.4 倍，所以 N 小时提速大多不是堆带来的。4096 时快约 79 倍，所以 N 大时堆真正起作用。

## Slide 8: Stress case

This is my stress case, where things go wrong. In real life, the receiver does not know g exactly. It only has a noisy estimate. I made the plan with the estimate, and then checked it with the true g. Every plan used more energy than the budget, up to 19 percent more. This is because the estimate is too high on average. Both methods give the same plan, so a faster method cannot fix bad input.

> 压力测试：出问题的情况。现实中接收端不知道真实的 g，只有带噪声的估计。用估计值做分配，再用真实 g 检查，每个方案都超出预算，最多超 19%。原因是估计值平均偏高。两种方法给出的方案一样，所以更快的方法也救不了错误的输入。

## Slide 9: Reproduce it

Anyone can run this. First, python dash m pytest runs the tests. All 91 pass. Then run experiments with the smoke config does a quick run. It saves the results in the results slash smoke folder. The full results come from the final config.

> 任何人都能复现。先运行 python -m pytest，91 个全过。再用 smoke 配置跑一次快速实验，结果存在 results/smoke。完整结果来自 final 配置。

## Slide 10: Summary

To sum up. The heap gives exactly the same answer as the baseline, and it is 8 to 20 times faster. The main limit is that plans made from estimated channels go over the budget. I used Claude as a coding and writing assistant. The details are in the README and the report. Thank you for watching.

> 总结：堆的结果和 baseline 完全一样，快 8–20 倍。主要局限：用估计信道做的分配会超预算。我用 Claude 作为编程和写作助手，细节见 README 和报告。谢谢观看。
