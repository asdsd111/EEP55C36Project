"""Run the Track D comparison: baseline scan vs heap (vs ablation).

Usage
-----
    python run_experiments.py --config configs/smoke.json     # ~10 s check
    python run_experiments.py --config configs/final.json     # full run
    python run_experiments.py --config configs/final.json --plots-only

Pipeline: synthetic channels (src/data.py) -> three allocators on identical
inputs -> per-case metrics and timings (cases.csv) -> paired summaries with
95% confidence intervals (summary.csv) -> figures generated from the saved
CSV files. Everything is written to the config's ``outdir`` (created
automatically).

Methods
-------
scan     : src.baseline.greedy_scan        (baseline, NumPy linear scan)
heap     : src.modified.build_heap + allocate_from_heap   (the change)
pyscan   : src.modified.greedy_python_scan (ablation: heap switched off)

Settings
--------
main      : guide channels, N in tone_counts, E_max = rho * N
large     : stress, larger N (scaling)
flat      : stress, every g equal -> every selection is a tie
saturate  : stress, budget so large every tone hits the cap (max work)
"""
import argparse
import csv
import json
import os
import pathlib
import platform
import statistics
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src.baseline import greedy_scan                       # noqa: E402
from src.data import make_flat_case, make_loading_case     # noqa: E402
from src.metrics import (allocation_energy, budget_violation,  # noqa: E402
                         mean_ci)
from src.modified import (allocate_from_heap, build_heap,   # noqa: E402
                          greedy_python_scan)

METHODS = ["scan", "heap", "pyscan"]
FIELDS = ["setting", "tones", "seed", "info", "method", "total_bits",
          "energy", "budget", "violation", "true_energy", "true_violation",
          "agree_with_scan", "t_setup_s", "t_alloc_s", "t_total_s"]


# --------------------------------------------------------------------------
# Timing
# --------------------------------------------------------------------------
def run_once(method, g, gap, budget, bmax):
    """Run one allocator once. Returns (bits, energy, t_setup, t_alloc)."""
    pc = time.perf_counter
    if method == "scan":
        t0 = pc()
        bits, energy = greedy_scan(g, gap, budget, bmax)
        return bits, energy, 0.0, pc() - t0
    if method == "heap":
        t0 = pc()
        heap = build_heap(g, gap)
        t1 = pc()
        bits, energy = allocate_from_heap(heap, len(g), budget, bmax)
        return bits, energy, t1 - t0, pc() - t1
    if method == "pyscan":
        t0 = pc()
        bits, energy = greedy_python_scan(g, gap, budget, bmax)
        return bits, energy, 0.0, pc() - t0
    raise ValueError(method)


def time_case(g, gap, budget, bmax, warmup, repeats):
    """Warm up, then time every method ``repeats`` times in rotating order.

    Returns {method: (bits, energy, median_setup, median_alloc, median_total)}.
    Rotating the order spreads any drift (caches, CPU frequency) evenly.
    """
    for m in METHODS:
        for _ in range(warmup):
            run_once(m, g, gap, budget, bmax)
    times = {m: [] for m in METHODS}
    outputs = {}
    for r in range(repeats):
        order = METHODS[r % 3:] + METHODS[:r % 3]
        for m in order:
            bits, energy, ts, ta = run_once(m, g, gap, budget, bmax)
            times[m].append((ts, ta, ts + ta))
            outputs[m] = (bits, energy)
    result = {}
    for m in METHODS:
        med = [statistics.median(t[k] for t in times[m]) for k in range(3)]
        result[m] = (*outputs[m], *med)
    return result


# --------------------------------------------------------------------------
# Experiment
# --------------------------------------------------------------------------
def case_rows(setting, tones, seed, info, g, g_true, gap, budget, bmax, cfg):
    res = time_case(g, gap, budget, bmax, cfg["warmup"], cfg["repeats"])
    ref_bits = res["scan"][0]
    rows = []
    for m in METHODS:
        bits, energy, ts, ta, tt = res[m]
        true_e = allocation_energy(bits, g_true, gap)
        rows.append({
            "setting": setting, "tones": tones, "seed": seed, "info": info,
            "method": m, "total_bits": int(bits.sum()), "energy": energy,
            "budget": budget,
            "violation": budget_violation(bits, g, gap, budget),
            "true_energy": true_e,
            "true_violation": max(0.0, true_e - budget) / budget,
            "agree_with_scan": int(np.array_equal(bits, ref_bits)),
            "t_setup_s": ts, "t_alloc_s": ta, "t_total_s": tt})
    return rows


def run(cfg):
    gap = 10 ** (cfg["gap_db"] / 10)
    bmax, rho = cfg["bmax"], cfg["rho"]
    gen = dict(taps=cfg["taps"], noise_var=cfg["noise_var"],
               pilots=cfg["pilots"])
    rows = []

    def log(msg):
        print(msg, flush=True)

    # Main comparison: guide channels, oracle and calibrated information.
    for N in cfg["tone_counts"]:
        start = cfg["seed_start"][str(N)]
        log(f"[main] N={N}, seeds {start}-{start + cfg['n_cases'] - 1}")
        for seed in range(start, start + cfg["n_cases"]):
            g_true, g_hat = make_loading_case(seed, tones=N, **gen)
            for info in cfg["info"]:
                g = g_true if info == "true" else g_hat
                rows += case_rows("main", N, seed, info, g, g_true, gap,
                                  rho * N, bmax, cfg)

    s = cfg["stress"]
    n = s["n_cases"]
    # Stress 1: larger problem size.
    N = s["large_tones"]
    log(f"[stress large] N={N}")
    for seed in range(s["large_seed_start"], s["large_seed_start"] + n):
        g_true, _ = make_loading_case(seed, tones=N, **gen)
        rows += case_rows("large", N, seed, "true", g_true, g_true, gap,
                          rho * N, bmax, cfg)
    # Stress 2: flat channel, every comparison is a tie. Case j scales g.
    N = s["flat_tones"]
    log(f"[stress flat] N={N}")
    for j in range(n):
        g = make_flat_case(N, s["flat_value"] * (1 + 0.05 * j))
        rows += case_rows("flat", N, j, "true", g, g, gap, rho * N, bmax, cfg)
    # Stress 3: budget so large every tone saturates at bmax.
    N = s["saturate_tones"]
    log(f"[stress saturate] N={N}")
    for seed in range(s["saturate_seed_start"], s["saturate_seed_start"] + n):
        g_true, _ = make_loading_case(seed, tones=N, **gen)
        rows += case_rows("saturate", N, seed, "true", g_true, g_true, gap,
                          s["saturate_rho"] * N, bmax, cfg)
    return rows


# --------------------------------------------------------------------------
# Saving and summarising
# --------------------------------------------------------------------------
def write_csv(path, rows, fields):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def read_cases(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("tones", "seed", "total_bits", "agree_with_scan"):
            r[k] = int(r[k])
        for k in ("energy", "budget", "violation", "true_energy",
                  "true_violation", "t_setup_s", "t_alloc_s", "t_total_s"):
            r[k] = float(r[k])
    return rows


def group(rows):
    """{(setting, tones, info): {method: {seed: row}}}"""
    out = {}
    for r in rows:
        key = (r["setting"], r["tones"], r["info"])
        out.setdefault(key, {}).setdefault(r["method"], {})[r["seed"]] = r
    return out


def summarise(rows):
    """Paired per-case comparisons with 95% t confidence intervals.

    Speed-up of A over B in case q is t_B / t_A. Its logarithm is averaged
    over the independent channel draws (never over tones) and the CI is
    transformed back, giving a geometric-mean speed-up and its 95% CI.
    """
    summary = []
    pairs = [("heap", "scan"), ("heap", "pyscan"), ("pyscan", "scan")]
    rank = {"main": 0, "large": 1, "flat": 2, "saturate": 3}
    items = sorted(group(rows).items(),
                   key=lambda kv: (rank.get(kv[0][0], 9), kv[0][1], kv[0][2]))
    for (setting, tones, info), by_m in items:
        seeds = sorted(by_m["scan"])
        base = {
            "setting": setting, "tones": tones, "info": info,
            "n_cases": len(seeds),
            "mean_bits": np.mean([by_m["scan"][s]["total_bits"] for s in seeds]),
            "all_agree": int(all(by_m[m][s]["agree_with_scan"]
                                 for m in METHODS for s in seeds)),
            "max_violation": max(by_m[m][s]["violation"]
                                 for m in METHODS for s in seeds),
            "max_true_violation": max(by_m["scan"][s]["true_violation"]
                                      for s in seeds),
            "frac_true_over_budget": np.mean(
                [by_m["scan"][s]["true_violation"] > 1e-12 for s in seeds]),
        }
        for m in METHODS:
            base[f"median_t_{m}_ms"] = 1e3 * np.median(
                [by_m[m][s]["t_total_s"] for s in seeds])
        base["median_heap_setup_ms"] = 1e3 * np.median(
            [by_m["heap"][s]["t_setup_s"] for s in seeds])
        for a, b in pairs:
            logs = [np.log(by_m[b][s]["t_total_s"] / by_m[a][s]["t_total_s"])
                    for s in seeds]
            m_, lo, hi = mean_ci(logs)
            base[f"speedup_{a}_vs_{b}"] = np.exp(m_)
            base[f"speedup_{a}_vs_{b}_ci_low"] = np.exp(lo)
            base[f"speedup_{a}_vs_{b}_ci_high"] = np.exp(hi)
        summary.append(base)
    return summary


def environment():
    import matplotlib
    import scipy
    cpu = platform.processor()
    try:
        import subprocess
        if sys.platform == "darwin":
            cpu = subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    except Exception:
        pass
    return {"python": platform.python_version(),
            "platform": platform.platform(), "cpu": cpu,
            "numpy": np.__version__, "scipy": scipy.__version__,
            "matplotlib": matplotlib.__version__,
            "timer": "time.perf_counter, median of repeats after warm-up"}


# --------------------------------------------------------------------------
# Figures (generated only from the saved CSV files)
# --------------------------------------------------------------------------
COLORS = {"scan": "#2a78d6", "heap": "#eb6834", "pyscan": "#1baf7a"}
MARKERS = {"scan": "o", "heap": "s", "pyscan": "^"}
LABELS = {"scan": "Baseline: NumPy scan",
          "heap": "Modified: heap",
          "pyscan": "Ablation: Python scan (heap off)"}


def _style(plt):
    plt.rcParams.update({
        "figure.dpi": 130, "savefig.dpi": 160, "font.size": 9,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#52514e", "axes.labelcolor": "#0b0b0b",
        "xtick.color": "#52514e", "ytick.color": "#52514e",
        "axes.grid": True, "grid.color": "#e4e3df", "grid.linewidth": 0.6,
        "lines.linewidth": 2, "legend.frameon": False})


def make_figures(outdir, cfg):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    _style(plt)
    outdir = pathlib.Path(outdir)
    rows = read_cases(outdir / "cases.csv")
    groups = group(rows)

    # 1. Runtime vs number of tones (oracle info, main + large stress).
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    keys = sorted((k for k in groups if k[0] in ("main", "large")
                   and k[2] == "true"), key=lambda k: k[1])
    for m in METHODS:
        xs, meds = [], []
        for k in keys:
            t = [r["t_total_s"] * 1e3 for r in groups[k][m].values()]
            ax.scatter(np.full(len(t), k[1]) * (1 + 0.04 * (METHODS.index(m) - 1)),
                       t, s=9, color=COLORS[m], alpha=0.35, linewidths=0)
            xs.append(k[1])
            meds.append(np.median(t))
        ax.plot(xs, meds, marker=MARKERS[m], ms=6, color=COLORS[m],
                label=LABELS[m])
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xticks([k[1] for k in keys], [str(k[1]) for k in keys])
    ax.set_xlabel("Number of tones N (E_max = ρN)")
    ax.set_ylabel("Allocation runtime per case (ms, log)")
    ax.set_title("Runtime vs problem size (dots: cases, line: median)",
                 fontsize=9, loc="left")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(outdir / "fig_runtime_vs_tones.png")
    plt.close(fig)

    # 2. Paired speed-up with 95% CI per setting.
    summ = summarise(rows)
    order = [s for s in summ if s["info"] == "true"]
    labels = [f"{s['setting']}\nN={s['tones']}" for s in order]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    x = np.arange(len(order))
    for j, (a, b, col, mk, lab) in enumerate([
            ("heap", "scan", COLORS["heap"], "s", "heap vs baseline scan (assessed change)"),
            ("heap", "pyscan", COLORS["pyscan"], "^", "heap vs ablation (data-structure effect only)")]):
        y = np.array([s[f"speedup_{a}_vs_{b}"] for s in order])
        lo = np.array([s[f"speedup_{a}_vs_{b}_ci_low"] for s in order])
        hi = np.array([s[f"speedup_{a}_vs_{b}_ci_high"] for s in order])
        ax.errorbar(x + (j - 0.5) * 0.22, y, yerr=[y - lo, hi - y], fmt=mk,
                    color=col, ms=6, capsize=3, lw=1.5, label=lab)
    ax.axhline(1.0, color="#52514e", lw=1, ls="--")
    ax.text(len(order) - 0.5, 1.05, "no speed-up", fontsize=7,
            color="#52514e", ha="right", va="bottom")
    ax.set_yscale("log")
    ax.set_xticks(x, labels, fontsize=8)
    ax.set_ylabel("Speed-up factor (×, log)")
    ax.set_title("Paired speed-up: geometric mean and 95% CI over channel draws",
                 fontsize=9, loc="left")
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(outdir / "fig_speedup_ci.png")
    plt.close(fig)

    # 3. Representative example: first main case at the smallest N.
    N = min(cfg["tone_counts"])
    seed = cfg["seed_start"][str(N)]
    g_true, _ = make_loading_case(seed, tones=N, taps=cfg["taps"],
                                  noise_var=cfg["noise_var"],
                                  pilots=cfg["pilots"])
    gap = 10 ** (cfg["gap_db"] / 10)
    b_scan, _ = greedy_scan(g_true, gap, cfg["rho"] * N, cfg["bmax"])
    heap = build_heap(g_true, gap)
    b_heap, _ = allocate_from_heap(heap, N, cfg["rho"] * N, cfg["bmax"])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(5.6, 4.0), sharex=True)
    tones = np.arange(N)
    a1.plot(tones, 10 * np.log10(g_true), color="#52514e", lw=1.5)
    a1.set_ylabel("g_i (dB)")
    a1.set_title(f"Example: N={N}, seed {seed}, Γ={cfg['gap_db']} dB, "
                 f"E_max={cfg['rho']:g}N, cap {cfg['bmax']}", fontsize=9,
                 loc="left")
    a2.bar(tones, b_scan, width=0.8, color=COLORS["scan"],
           label=f"{LABELS['scan']} ({b_scan.sum()} bits)")
    a2.plot(tones, b_heap, ls="none", marker=MARKERS["heap"], ms=3.5,
            color=COLORS["heap"],
            label=f"{LABELS['heap']} ({b_heap.sum()} bits)")
    a2.set_ylabel("Bits b_i")
    a2.set_xlabel("Tone index i")
    a2.set_ylim(0, max(b_scan.max(), 1) * 1.45)
    a2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(outdir / "fig_example_allocation.png")
    plt.close(fig)

    # 4. Stress / failure case: allocations made from g_hat, re-costed with
    #    g_true. Ratio > 1 means the "feasible" plan is actually over budget.
    keys = sorted(k for k in groups if k[0] == "main" and k[2] == "hat")
    if keys:
        fig, ax = plt.subplots(figsize=(5.2, 3.4))
        data = [[r["true_energy"] / r["budget"]
                 for r in groups[k]["scan"].values()] for k in keys]
        rng = np.random.default_rng(0)                 # jitter only
        for j, d in enumerate(data):
            ax.scatter(j + rng.uniform(-0.12, 0.12, len(d)), d, s=14,
                       color=COLORS["scan"], alpha=0.8, linewidths=0)
            ax.hlines(np.median(d), j - 0.25, j + 0.25, color="#0b0b0b", lw=2)
        ax.axhline(1.0, color="#d03b3b", lw=1.2, ls="--")
        ax.text(len(keys) - 0.6, 1.0, " budget", color="#d03b3b",
                fontsize=8, va="bottom")
        ax.set_xticks(range(len(keys)), [f"N={k[1]}" for k in keys])
        ax.set_ylabel("True energy needed / budget")
        ax.set_title("Stress: plans from estimated g, re-costed with true g\n"
                     "(dots: channel draws, bar: median; same for all methods)",
                     fontsize=9, loc="left")
        fig.tight_layout()
        fig.savefig(outdir / "fig_calibration_stress.png")
        plt.close(fig)


# --------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--config", required=True, help="path to a JSON config")
    p.add_argument("--plots-only", action="store_true",
                   help="regenerate summary and figures from saved cases.csv")
    args = p.parse_args()
    with open(ROOT / args.config if not os.path.isabs(args.config)
              else args.config) as f:
        cfg = json.load(f)
    outdir = ROOT / cfg["outdir"]
    outdir.mkdir(parents=True, exist_ok=True)

    if not args.plots_only:
        t0 = time.perf_counter()
        rows = run(cfg)
        write_csv(outdir / "cases.csv", rows, FIELDS)
        with open(outdir / "environment.json", "w") as f:
            json.dump({**environment(), "config": cfg,
                       "wall_time_s": round(time.perf_counter() - t0, 1)},
                      f, indent=2)

    rows = read_cases(outdir / "cases.csv")
    summ = summarise(rows)
    write_csv(outdir / "summary.csv", summ, list(summ[0].keys()))
    make_figures(outdir, cfg)

    print(f"\nOutputs in {outdir.relative_to(ROOT)}/")
    print(f"{'setting':9s} {'N':>5s} {'info':4s} {'agree':>5s} {'bits':>8s} "
          f"{'scan ms':>8s} {'heap ms':>8s} {'heap/scan speed-up [95% CI]':>30s}")
    for s in summ:
        print(f"{s['setting']:9s} {s['tones']:5d} {s['info']:4s} "
              f"{'yes' if s['all_agree'] else 'NO':>5s} {s['mean_bits']:8.1f} "
              f"{s['median_t_scan_ms']:8.3f} {s['median_t_heap_ms']:8.3f} "
              f"{s['speedup_heap_vs_scan']:9.2f}× "
              f"[{s['speedup_heap_vs_scan_ci_low']:.2f}, "
              f"{s['speedup_heap_vs_scan_ci_high']:.2f}]")


if __name__ == "__main__":
    main()
