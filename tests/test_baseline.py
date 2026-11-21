"""Checks for the baseline scan allocator. Run with:  python -m pytest -q"""
import numpy as np
import pytest

from src.baseline import greedy_scan
from src.data import make_loading_case
from src.metrics import allocation_energy, brute_force


def test_hand_computed_example():
    # g=[1,1], Gamma=1. Marginal costs are 1, 2, 4, ... on each tone.
    # Emax=4: buy tone0 (1, tie -> index 0), tone1 (1), tone0 (2) -> [2,1], energy 4.
    bits, energy = greedy_scan([1.0, 1.0], gap=1.0, energy_budget=4.0, bmax=2)
    assert bits.tolist() == [2, 1]
    assert energy == pytest.approx(4.0)


def test_guide_example_corrected():
    # The guide states Emax=3 gives [2,1] with energy 3, but e(2)+e(1)=3+1=4>3.
    # The correct greedy result is [1,1] with energy 2 (the third bit costs 2 > 1).
    bits, energy = greedy_scan([1.0, 1.0], gap=1.0, energy_budget=3.0, bmax=2)
    assert bits.tolist() == [1, 1]
    assert energy == pytest.approx(2.0)
    assert allocation_energy([2, 1], [1.0, 1.0], 1.0) == pytest.approx(4.0)


def test_zero_budget_gives_zero_bits():
    g, _ = make_loading_case(0, tones=16)
    bits, energy = greedy_scan(g, gap=2.0, energy_budget=0.0, bmax=8)
    assert np.all(bits == 0) and energy == 0.0


def test_cap_respected_with_huge_budget():
    g, _ = make_loading_case(1, tones=32)
    bits, _ = greedy_scan(g, gap=1.0, energy_budget=1e30, bmax=5)
    assert np.all(bits == 5)


def test_zero_cap_gives_zero_bits():
    bits, energy = greedy_scan([1.0, 2.0, 3.0], gap=1.0, energy_budget=100.0, bmax=0)
    assert np.all(bits == 0) and energy == 0.0


@pytest.mark.parametrize("seed", range(25))
def test_matches_brute_force(seed):
    # Optimality property: greedy reaches the maximum feasible total bits and,
    # for that total, the minimum energy. Checked by enumerating 5**4 = 625
    # capped allocations.
    rng = np.random.default_rng(10_000 + seed)
    g = rng.uniform(0.2, 5.0, size=4)
    budget = rng.uniform(0.0, 40.0)
    bits, energy = greedy_scan(g, gap=1.5, energy_budget=budget, bmax=4)
    best_bits, min_energy = brute_force(g, 1.5, budget, 4)
    assert bits.sum() == best_bits
    assert energy == pytest.approx(min_energy, rel=1e-12)


def test_feasible_shapes_and_finite():
    g, _ = make_loading_case(2, tones=256)
    budget = 10.0 * 256
    bits, energy = greedy_scan(g, gap=4.0, energy_budget=budget, bmax=12)
    assert bits.shape == (256,) and bits.dtype.kind == "i"
    assert np.all((bits >= 0) & (bits <= 12))
    assert np.isfinite(energy) and energy <= budget
    assert allocation_energy(bits, g, 4.0) == pytest.approx(energy, rel=1e-9)


def test_input_not_mutated():
    g, _ = make_loading_case(3, tones=64)
    g_copy = g.copy()
    greedy_scan(g, gap=2.0, energy_budget=500.0, bmax=10)
    assert np.array_equal(g, g_copy)


def test_generator_reproducible_and_positive():
    a_true, a_hat = make_loading_case(7, tones=64)
    b_true, b_hat = make_loading_case(7, tones=64)
    assert np.array_equal(a_true, b_true) and np.array_equal(a_hat, b_hat)
    assert a_true.shape == a_hat.shape == (64,)
    assert np.all(a_true > 0) and np.all(a_hat > 0)
