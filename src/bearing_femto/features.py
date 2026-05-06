from __future__ import annotations

import numpy as np


def _safe_skewness(centered: np.ndarray, std: float) -> float:
    if std <= 1e-12:
        return 0.0
    return float(np.mean((centered / std) ** 3))


def _safe_kurtosis(centered: np.ndarray, std: float) -> float:
    if std <= 1e-12:
        return 0.0
    return float(np.mean((centered / std) ** 4))


def extract_signal_features(signal: np.ndarray, sampling_rate: int = 25600) -> dict[str, float]:
    values = np.asarray(signal, dtype=float)
    values = values[np.isfinite(values)]
    if values.size == 0:
        raise ValueError("Signal is empty after removing non-finite values")

    mean = float(np.mean(values))
    centered = values - mean
    std = float(np.std(values))
    rms = float(np.sqrt(np.mean(values**2)))
    peak = float(np.max(np.abs(values)))
    abs_mean = float(np.mean(np.abs(values)))
    crest_factor = float(peak / (rms + 1e-12))
    impulse_factor = float(peak / (abs_mean + 1e-12))
    shape_factor = float(rms / (abs_mean + 1e-12))

    spectrum = np.abs(np.fft.rfft(values))
    freqs = np.fft.rfftfreq(values.size, d=1.0 / sampling_rate)
    power = spectrum**2
    power_sum = float(np.sum(power) + 1e-12)
    spectral_centroid = float(np.sum(freqs * power) / power_sum)
    spectral_bandwidth = float(np.sqrt(np.sum(((freqs - spectral_centroid) ** 2) * power) / power_sum))
    dominant_frequency = float(freqs[int(np.argmax(power))])

    def band_energy(low: float, high: float | None = None) -> float:
        if high is None:
            mask = freqs >= low
        else:
            mask = (freqs >= low) & (freqs < high)
        return float(np.sum(power[mask]) / power_sum)

    return {
        "mean": mean,
        "std": std,
        "rms": rms,
        "peak": peak,
        "skewness": _safe_skewness(centered, std),
        "kurtosis": _safe_kurtosis(centered, std),
        "crest_factor": crest_factor,
        "impulse_factor": impulse_factor,
        "shape_factor": shape_factor,
        "spectral_centroid": spectral_centroid,
        "spectral_bandwidth": spectral_bandwidth,
        "dominant_frequency": dominant_frequency,
        "band_energy_low": band_energy(0, 1000),
        "band_energy_mid": band_energy(1000, 5000),
        "band_energy_high": band_energy(5000, None),
    }

