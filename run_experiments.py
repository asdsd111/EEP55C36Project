"""Compare baseline (scan), modified (heap) and ablation (Python scan).

    python run_experiments.py --config configs/smoke.json   # quick check
    python run_experiments.py --config configs/final.json   # full results

Steps: make channels -> run the 3 methods on the SAME channel -> save one
row per (case, method) to cases.csv -> print/save a summary -> make figures.
"""
import argparse
import csv
import json
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.baseline import greedy_scan
from src.data import make_loading_case
from src.metrics import allocation_energy, mean_ci
from src.modified import greedy_heap, greedy_python_scan, make_heap

METHODS = {"scan": greedy_scan, "heap": greedy_heap, "pyscan": greedy_python_scan}
COLORS = {"scan": "#2a78d6", "heap": "#eb6834", "pyscan": "#1baf7a"}
LABELS = {"scan": "Baseline (NumPy scan)", "heap": "Modified (heap)",
          "pyscan": "Ablation (Python scan, heap off)"}


def median_time_ms(func, repeats):
    """Run func once to warm up, then `repeats` times; return median time in ms."""
    func()
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        func()
        times.append(time.perf_counter() - t0)
    return 1000 * statistics.median(times)


def run(cfg):
    """Run every method on every channel in the config.

    Returns a list of dicts, one per (N, seed, info, method), with bits, energy,
    agreement with the baseline and runtime in ms.
    """
    gap = 10 ** (cfg["gap_db"] / 10)              # dB -> linear
    bmax = cfg["bmax"]
    rows = []
    for tones in cfg["tone_counts"]:
        budget = cfg["rho"] * tones               # E_max = rho * N
        first_seed = cfg["first_seed"][str(tones)]
        print(f"N={tones}: seeds {first_seed}..{first_seed + cfg['n_cases'] - 1}")
        for seed in range(first_seed, first_seed + cfg["n_cases"]):
            g_true, g_hat = make_loading_case(seed, tones=tones)
            for info, g in [("true", g_true), ("hat", g_hat)]:
                scan_bits, _ = greedy_scan(g, gap, budget, bmax)
                setup_ms = median_time_ms(lambda: make_heap(g, gap), cfg["repeats"])
                for name, method in METHODS.items():
                    bits, energy = method(g, gap, budget, bmax)
                    rows.append({
                        "tones": tones, "seed": seed, "info": info, "method": name,
                        "total_bits": int(bits.sum()), "energy": energy,
                        "budget": budget,
                        # energy the plan REALLY needs (matters when info = hat)
                        "true_energy": allocation_energy(bits, g_true, gap),
                        "same_as_scan": int(np.array_equal(bits, scan_bits)),
                        "time_ms": median_time_ms(
                            lambda: method(g, gap, budget, bmax), cfg["repeats"]),
                        "heap_setup_ms": setup_ms if name == "heap" else 0.0,
                    })
    return rows


def summarise(rows):
    """One summary line per (N, info). Speed-up = scan time / heap time per case."""
    summary = []
    for tones in sorted({r["tones"] for r in rows}):
        for info in ["true", "hat"]:
            case = [r for r in rows if r["tones"] == tones and r["info"] == info]
            t = {m: np.array([r["time_ms"] for r in case if r["method"] == m])
                 for m in METHODS}
            heap_rows = [r for r in case if r["method"] == "heap"]
            s_scan = mean_ci(t["scan"] / t["heap"])
            s_ablation = mean_ci(t["pyscan"] / t["heap"])
            summary.append({
                "tones": tones, "info": info, "cases": len(heap_rows),
                "all_same_as_scan": all(r["same_as_scan"] for r in case),
                "mean_bits": np.mean([r["total_bits"] for r in heap_rows]),
                "median_scan_ms": np.median(t["scan"]),
                "median_heap_ms": np.median(t["heap"]),
                "median_pyscan_ms": np.median(t["pyscan"]),
                "median_heap_setup_ms": np.median([r["heap_setup_ms"] for r in heap_rows]),
                "speedup_vs_scan": s_scan[0],
                "speedup_vs_scan_ci": f"{s_scan[1]:.2f}-{s_scan[2]:.2f}",
                "speedup_vs_ablation": s_ablation[0],
                "speedup_vs_ablation_ci": f"{s_ablation[1]:.2f}-{s_ablation[2]:.2f}",
                "frac_over_true_budget": np.mean(
                    [r["true_energy"] > r["budget"] * (1 + 1e-9) for r in heap_rows]),
            })
    return summary


def make_figures(rows, cfg, out):
    """Save the three figures (example, runtime, stress) into folder `out`, using only `rows`."""
    gap = 10 ** (cfg["gap_db"] / 10)
    tones_list = sorted({r["tones"] for r in rows})

    # Figure 1: one example allocation (smallest N, first seed, true g).
    N = tones_list[0]
    seed = cfg["first_seed"][str(N)]
    g, _ = make_loading_case(seed, tones=N)
    b_scan, _ = greedy_scan(g, gap, cfg["rho"] * N, cfg["bmax"])
    b_heap, _ = greedy_heap(g, gap, cfg["rho"] * N, cfg["bmax"])
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6, 4.2), sharex=True)
    ax1.plot(10 * np.log10(g), color="gray")
    ax1.set_ylabel("g_i (dB)")
    ax1.set_title(f"Example: N={N}, seed {seed}. Good tones get more bits.")
    ax2.bar(range(N), b_scan, color=COLORS["scan"], label=f"baseline ({b_scan.sum()} bits)")
    ax2.plot(range(N), b_heap, "s", ms=3, color=COLORS["heap"],
             label=f"heap ({b_heap.sum()} bits)")
    ax2.set_ylim(0, b_scan.max() * 1.5)
    ax2.set_xlabel("tone index i")
    ax2.set_ylabel("bits b_i")
    ax2.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "fig1_example.png", dpi=150)
    plt.close(fig)

    # Figure 2: runtime vs number of tones (true g), median over cases.
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    for m in METHODS:
        med = [np.median([r["time_ms"] for r in rows if r["tones"] == N
                          and r["info"] == "true" and r["method"] == m])
               for N in tones_list]
        ax.plot(tones_list, med, "o-", color=COLORS[m], label=LABELS[m])
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks(tones_list, [str(n) for n in tones_list])
    ax.set_xlabel("number of tones N")
    ax.set_ylabel("runtime per allocation (ms, log scale)")
    ax.set_title("Runtime vs problem size (median of cases)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "fig2_runtime.png", dpi=150)
    plt.close(fig)

    # Figure 3 (stress / failure): plans made with estimated g, checked with true g.
    fig, ax = plt.subplots(figsize=(5.5, 3.6))
    for k, N in enumerate(tones_list):
        ratio = [r["true_energy"] / r["budget"] for r in rows if r["tones"] == N
                 and r["info"] == "hat" and r["method"] == "heap"]
        ax.plot(np.full(len(ratio), k), ratio, "o", color=COLORS["scan"], alpha=0.6)
    ax.axhline(1.0, color="red", ls="--", label="budget")
    ax.set_xticks(range(len(tones_list)), [f"N={n}" for n in tones_list])
    ax.set_ylabel("true energy needed / budget")
    ax.set_title("Stress: plans from estimated g go over budget")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "fig3_stress.png", dpi=150)
    plt.close(fig)


def save_csv(path, rows):
    """Write a list of dicts (all with the same keys) to a CSV file."""
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    """Read --config, run the experiment, print the summary table and save CSVs and figures."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    cfg = json.loads(Path(parser.parse_args().config).read_text())
    out = Path(cfg["outdir"])
    out.mkdir(parents=True, exist_ok=True)

    rows = run(cfg)
    summary = summarise(rows)
    save_csv(out / "cases.csv", rows)
    save_csv(out / "summary.csv", summary)
    make_figures(rows, cfg, out)

    print(f"\nSaved to {out}/")
    print("   N info same?  bits  scan_ms heap_ms  heap speed-up vs scan [95% CI]  vs ablation")
    for s in summary:
        print(f"{s['tones']:4d} {s['info']:4s} {str(s['all_same_as_scan']):5s} "
              f"{s['mean_bits']:6.0f} {s['median_scan_ms']:8.3f} {s['median_heap_ms']:7.3f}"
              f"  {s['speedup_vs_scan']:6.2f}x [{s['speedup_vs_scan_ci']}]"
              f"     {s['speedup_vs_ablation']:6.2f}x")


if __name__ == "__main__":
    main()
