"""Synthetic channels (generator copied from the track guide, page 3).

Returns g_true (the real channel-to-noise ratio) and g_hat (an estimate
from noisy pilot measurements, like a real receiver would have).
"""
import numpy as np


def make_loading_case(seed, tones=64, taps=8, noise_var=0.1, pilots=20):
    """Random channel with `tones` tones. Returns (g_true, g_hat), each length `tones`."""
    rng = np.random.default_rng(seed)
    power = np.exp(-np.arange(taps) / 2.0)
    power /= power.sum()

    channel_taps = np.sqrt(power / 2) * (
        rng.normal(size=taps) + 1j * rng.normal(size=taps))
    h = np.fft.fft(channel_taps, n=tones)

    # Noisy unit-pilot observations: y = h + noise.
    noise = np.sqrt(noise_var / 2) * (
        rng.normal(size=(pilots, tones))
        + 1j * rng.normal(size=(pilots, tones)))
    h_hat = (h[None, :] + noise).mean(axis=0)

    # Independent noise-only calibration observations.
    noise_only = np.sqrt(noise_var / 2) * (
        rng.normal(size=(pilots, tones))
        + 1j * rng.normal(size=(pilots, tones)))
    variance_hat = np.mean(np.abs(noise_only) ** 2, axis=0)

    g_true = np.abs(h) ** 2 / noise_var
    g_hat = np.abs(h_hat) ** 2 / np.maximum(variance_hat, 1e-12)
    return g_true, np.maximum(g_hat, 1e-12)
