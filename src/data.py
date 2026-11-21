"""Synthetic multipath channels for discrete bit loading (Track D).

All observations here are SYNTHETIC. The generator follows the track guide
(page 3): an exponentially decaying multipath channel is drawn in the delay
domain, transformed to N tones with an FFT, and then

* ``g_true`` = |h|^2 / sigma^2 is the ideal channel-to-noise ratio per unit
  energy (oracle information), and
* ``g_hat``  is the calibrated estimate from noisy unit pilots and separate
  noise-only observations (realistic information).
"""
import numpy as np


def make_loading_case(seed, tones=64, taps=8, noise_var=0.1, pilots=20):
    """Draw one random channel realisation.

    Parameters
    ----------
    seed : int
        Seed for ``numpy.random.default_rng``; makes the case reproducible.
    tones : int
        Number of DMT tones N.
    taps : int
        Number of delay-domain channel taps (multipath length).
    noise_var : float
        True per-tone noise variance sigma^2 (> 0).
    pilots : int
        Number of pilot and noise-only observations per tone used for
        calibration.

    Returns
    -------
    g_true : ndarray, shape (tones,), float, > 0
        True channel-to-noise ratio |h_i|^2 / sigma^2.
    g_hat : ndarray, shape (tones,), float, >= 1e-12
        Estimated channel-to-noise ratio from pilots.
    """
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


def make_flat_case(tones, value=10.0):
    """Stress case: every tone has the same g, so every choice is a tie.

    Returns
    -------
    g : ndarray, shape (tones,), all equal to ``value``.
    """
    return np.full(tones, float(value))
