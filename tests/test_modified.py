"""Checks for the heap modification and the ablation. Run: python -m pytest -q"""
import numpy as np
import pytest

from src.baseline import greedy_scan
from src.data import make_flat_case, make_loading_case
from src.metrics import brute_force
from src.modified import build_heap, greedy_heap, greedy_python_scan

METHODS = [greedy_heap, greedy_python_scan]


@pytest.mark.parametrize("method", METHODS)
def test_hand_computed_example(method):
    bits, energy = method([1.0, 1.0], gap=1.0, energy_budget=4.0, bmax=2)
    assert bits.tolist() == [2, 1] and energy == pytest.approx(4.0)
    bits, energy = method([1.0, 1.0], gap=1.0, energy_budget=3.0, bmax=2)
    assert bits.tolist() == [1, 1] and energy == pytest.approx(2.0)


@pytest.mark.parametrize("method", METHODS)
def test_edge_cases(method):
    g, _ = make_loading_case(0, tones=16)
    bits, energy = method(g, 2.0, 0.0, 8)
    assert np.all(bits == 0) and energy == 0.0
    bits, energy = method(g, 2.0, 1e3, 0)
    assert np.all(bits == 0) and energy == 0.0
    bits, _ = method(g, 1.0, 1e30, 5)
    assert np.all(bits == 5)


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("seed", range(25))
def test_matches_brute_force(method, seed):
    rng = np.random.default_rng(10_000 + seed)
    g = rng.uniform(0.2, 5.0, size=4)
    budget = rng.uniform(0.0, 40.0)
    bits, energy = method(g, 1.5, budget, 4)
    best_bits, min_energy = brute_force(g, 1.5, budget, 4)
    assert bits.sum() == best_bits
    assert energy == pytest.approx(min_energy, rel=1e-12)


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize("tones", [64, 256])
def test_identical_to_baseline(method, seed, tones):
    # Exact agreement (bit for bit, and bit-identical energy) under the tie rule.
    g_true, g_hat = make_loading_case(seed, tones=tones)
    for g in (g_true, g_hat):
        ref_bits, ref_e = greedy_scan(g, 4.0, 5.0 * tones, 10)
        bits, e = method(g, 4.0, 5.0 * tones, 10)
        assert np.array_equal(bits, ref_bits)
        assert e == ref_e


@pytest.mark.parametrize("method", METHODS)
def test_tie_rule_on_flat_channel(method):
    # Stress: every increment is a tie; first-index rule must be reproduced.
    g = make_flat_case(37, value=3.0)
    ref_bits, _ = greedy_scan(g, 1.0, 123.4, 6)
    bits, _ = method(g, 1.0, 123.4, 6)
    assert np.array_equal(bits, ref_bits)


@pytest.mark.parametrize("method", METHODS)
def test_input_not_mutated(method):
    g, _ = make_loading_case(3, tones=64)
    g_copy = g.copy()
    method(g, 2.0, 500.0, 10)
    assert np.array_equal(g, g_copy)


def test_build_heap_is_valid_heap():
    g, _ = make_loading_case(4, tones=100)
    heap = build_heap(g, 2.0)
    assert len(heap) == 100
    for k in range(len(heap)):
        for child in (2 * k + 1, 2 * k + 2):
            if child < len(heap):
                assert heap[k] <= heap[child]
