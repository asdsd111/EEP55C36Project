"""Checks for all three methods.  Run from the repo folder:  python -m pytest -q"""
import numpy as np
import pytest

from src.baseline import greedy_scan
from src.data import make_loading_case
from src.metrics import allocation_energy, brute_force
from src.modified import greedy_heap, greedy_python_scan

ALL_METHODS = [greedy_scan, greedy_heap, greedy_python_scan]


@pytest.mark.parametrize("method", ALL_METHODS)
def test_hand_example(method):
    # g=[1,1], gap=1: each tone's bits cost 1, 2, 4, ...
    # Budget 4: buy tone0 (1), tone1 (1), tone0 (2) -> [2,1], energy 4.
    bits, energy = method([1.0, 1.0], 1.0, 4.0, bmax=2)
    assert bits.tolist() == [2, 1] and energy == 4.0
    # Budget 3: after [1,1] (energy 2) the next bit costs 2 > 1 left -> stop.
    # (The track guide says [2,1] here, but [2,1] needs energy 4 > 3.)
    bits, energy = method([1.0, 1.0], 1.0, 3.0, bmax=2)
    assert bits.tolist() == [1, 1] and energy == 2.0


@pytest.mark.parametrize("method", ALL_METHODS)
def test_edge_cases(method):
    g, _ = make_loading_case(0, tones=16)
    assert method(g, 2.0, 0.0, 8)[0].sum() == 0        # no budget -> no bits
    assert method(g, 2.0, 1e3, 0)[0].sum() == 0        # cap 0 -> no bits
    assert np.all(method(g, 1.0, 1e30, 5)[0] == 5)     # huge budget -> all full


@pytest.mark.parametrize("method", ALL_METHODS)
@pytest.mark.parametrize("seed", range(20))
def test_optimal_vs_brute_force(method, seed):
    # Tiny random problems: compare with trying every allocation.
    rng = np.random.default_rng(seed)
    g = rng.uniform(0.2, 5.0, size=4)
    budget = rng.uniform(0.0, 40.0)
    bits, energy = method(g, 1.5, budget, 4)
    best_bits, min_energy = brute_force(g, 1.5, budget, 4)
    assert bits.sum() == best_bits
    assert energy == pytest.approx(min_energy)


@pytest.mark.parametrize("method", [greedy_heap, greedy_python_scan])
@pytest.mark.parametrize("seed", range(10))
def test_same_answer_as_baseline(method, seed):
    g_true, g_hat = make_loading_case(seed, tones=256)
    for g in (g_true, g_hat):
        assert np.array_equal(method(g, 4.0, 1280.0, 10)[0],
                              greedy_scan(g, 4.0, 1280.0, 10)[0])


@pytest.mark.parametrize("method", [greedy_heap, greedy_python_scan])
def test_ties_same_as_baseline(method):
    g = np.full(37, 3.0)                 # all tones equal: every choice is a tie
    assert np.array_equal(method(g, 1.0, 123.4, 6)[0],
                          greedy_scan(g, 1.0, 123.4, 6)[0])


@pytest.mark.parametrize("method", ALL_METHODS)
def test_within_budget_and_input_unchanged(method):
    g, _ = make_loading_case(2, tones=128)
    g_copy = g.copy()
    bits, energy = method(g, 4.0, 640.0, 12)
    assert np.all((bits >= 0) & (bits <= 12))
    assert allocation_energy(bits, g, 4.0) <= 640.0 * (1 + 1e-9)
    assert np.array_equal(g, g_copy)
