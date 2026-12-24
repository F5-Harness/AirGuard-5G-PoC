"""Analytical, invariant, and performance tests for ``airguard.dsp.range_doppler`` (#25)."""

from __future__ import annotations

import time

import numpy as np
import pytest
from scipy.constants import c

from airguard.dsp import (
    RangeDopplerMap,
    range_doppler,
    range_doppler_axes,
    range_doppler_spectrum,
)


def _make_cfg(
    *,
    num_tones: int = 256,
    srs_per_cpi: int = 64,
    tone_spacing_hz: float = 60.0e3,
    srs_period_s: float = 2.5e-3,
    carrier_hz: float = 3.75e9,
    window: str = "hann",
    range_fft_size: int = 512,
    doppler_fft_size: int = 64,
) -> dict:
    return {
        "run": {"seed": 7, "cpi_ms": round(srs_per_cpi * srs_period_s * 1000.0)},
        "channel": {
            "carrier_hz": carrier_hz,
            "tone_spacing_hz": tone_spacing_hz,
            "num_tones": num_tones,
            "srs_period_s": srs_period_s,
            "srs_per_cpi": srs_per_cpi,
        },
        "dsp": {
            "range_doppler": {
                "window": window,
                "range_fft_size": range_fft_size,
                "doppler_fft_size": doppler_fft_size,
            }
        },
    }


def _synthetic_echo(
    num_tones: int,
    num_srs: int,
    *,
    range_m: float,
    doppler_hz: float,
    tone_spacing_hz: float,
    srs_period_s: float,
    amplitude: complex = 1.0 + 0.0j,
) -> np.ndarray:
    """Generate synthetic OFDM channel echo ``A * exp(-j2pi k Delta_f (R/c)) * exp(+j2pi f_D m T_SRS)``."""
    k = np.arange(num_tones, dtype=np.float64)[:, np.newaxis]
    m = np.arange(num_srs, dtype=np.float64)[np.newaxis, :]
    # Frequency-domain OFDM channel model: H[k, m] = A * exp(-j2pi k Delta_f tau) * exp(+j2pi f_D m T_SRS).
    # Ref: Sturm & Wiesbeck (2011), doi:10.1109/JPROC.2011.2131110, Eq. (17)-(22);
    #      Zhang et al. (2021), doi:10.1109/JSTSP.2021.3113120, Eq. (2).
    tau_s = range_m / c
    return (
        amplitude
        * np.exp(-2j * np.pi * k * tone_spacing_hz * tau_s)
        * np.exp(2j * np.pi * doppler_hz * m * srs_period_s)
    )


def test_axes_properties_match_theory():
    n_range, n_doppler = 4096, 128
    tone_spacing_hz = 60.0e3
    srs_period_s = 2.5e-3
    prf_hz = 1.0 / srs_period_s

    range_m, doppler_hz = range_doppler_axes(n_range, n_doppler, tone_spacing_hz, srs_period_s)

    assert range_m.shape == (n_range,)
    assert doppler_hz.shape == (n_doppler,)
    assert range_m[0] == 0.0
    assert np.all(np.diff(range_m) > 0)
    # Range bin spacing equals c / (N_range * Delta_f_SRS) up to floating-point roundoff
    np.testing.assert_allclose(
        np.diff(range_m), c / (n_range * tone_spacing_hz), rtol=1e-12, atol=0.0
    )
    assert range_m[-1] < c / tone_spacing_hz

    assert np.all(np.diff(doppler_hz) > 0)
    np.testing.assert_allclose(doppler_hz[0], -prf_hz / 2.0, rtol=0.0, atol=1e-12)
    np.testing.assert_allclose(doppler_hz[n_doppler // 2], 0.0, rtol=0.0, atol=1e-12)
    assert doppler_hz[-1] < prf_hz / 2.0
    np.testing.assert_allclose(np.diff(doppler_hz), prf_hz / n_doppler, rtol=1e-12, atol=0.0)


@pytest.mark.parametrize("window", ["rect", "hann"])
@pytest.mark.parametrize(
    ("range_m_true", "doppler_hz_true"),
    [
        (450.0, 75.0),
        (1234.5, -112.5),
        (240.0, 0.0),
        (3100.0, 156.25),
    ],
)
def test_range_doppler_peak_matches_synthetic_target(window, range_m_true, doppler_hz_true):
    cfg = _make_cfg(
        num_tones=512,
        srs_per_cpi=128,
        window=window,
        range_fft_size=2048,
        doppler_fft_size=128,
    )
    ch = cfg["channel"]
    h = _synthetic_echo(
        ch["num_tones"],
        ch["srs_per_cpi"],
        range_m=range_m_true,
        doppler_hz=doppler_hz_true,
        tone_spacing_hz=ch["tone_spacing_hz"],
        srs_period_s=ch["srs_period_s"],
    )

    rd = range_doppler(h, cfg)

    assert isinstance(rd, RangeDopplerMap)
    assert rd.power.shape == (2048, 128)
    r_idx, d_idx = np.unravel_index(np.argmax(rd.power), rd.power.shape)
    range_bin_m = rd.range_m[1] - rd.range_m[0]
    doppler_bin_hz = rd.doppler_hz[1] - rd.doppler_hz[0]

    # Peak localization error bounded by 1 FFT grid bin
    assert abs(rd.range_m[r_idx] - range_m_true) <= range_bin_m
    assert abs(rd.doppler_hz[d_idx] - doppler_hz_true) <= doppler_bin_hz


def test_range_doppler_on_grid_peak_is_exact():
    cfg = _make_cfg(
        num_tones=256, srs_per_cpi=64, window="rect", range_fft_size=512, doppler_fft_size=64
    )
    ch = cfg["channel"]
    r_axis, d_axis = range_doppler_axes(512, 64, ch["tone_spacing_hz"], ch["srs_period_s"])
    r_bin, d_bin = 73, 45
    h = _synthetic_echo(
        ch["num_tones"],
        ch["srs_per_cpi"],
        range_m=float(r_axis[r_bin]),
        doppler_hz=float(d_axis[d_bin]),
        tone_spacing_hz=ch["tone_spacing_hz"],
        srs_period_s=ch["srs_period_s"],
    )

    rd = range_doppler(h, cfg)
    r_hat, d_hat = np.unravel_index(np.argmax(rd.power), rd.power.shape)

    assert (r_hat, d_hat) == (r_bin, d_bin)


def test_range_doppler_sign_matches_closing_and_receding_uav():
    """Closing target (rdot_bi < 0) yields positive Doppler; receding (rdot_bi > 0) yields negative."""
    cfg = _make_cfg(
        num_tones=512, srs_per_cpi=128, window="hann", range_fft_size=2048, doppler_fft_size=128
    )
    ch = cfg["channel"]
    wavelength_m = c / ch["carrier_hz"]
    k = np.arange(ch["num_tones"], dtype=np.float64)[:, np.newaxis]
    m = np.arange(ch["srs_per_cpi"], dtype=np.float64)[np.newaxis, :]
    t_s = m * ch["srs_period_s"]

    for rdot_bi_mps in (-10.0, 10.0):
        r_t_m = 1000.0 + rdot_bi_mps * t_s
        # Exact carrier + tone phase matching channel.simulate: exp(-j2pi (f_c + k Delta_f) R(t) / c)
        h = np.exp(-2j * np.pi * (r_t_m - r_t_m[0, 0]) / wavelength_m) * np.exp(
            -2j * np.pi * k * ch["tone_spacing_hz"] * (r_t_m / c)
        )
        rd = range_doppler(h, cfg)
        r_idx, d_idx = np.unravel_index(np.argmax(rd.power), rd.power.shape)
        expected_doppler_hz = -rdot_bi_mps / wavelength_m
        expected_range_mid_m = 1000.0 + rdot_bi_mps * (ch["srs_per_cpi"] * ch["srs_period_s"] / 2)

        assert np.sign(rd.doppler_hz[d_idx]) == np.sign(expected_doppler_hz)
        # Quantization error bounded by 1 Doppler bin and 1 range bin
        assert abs(rd.doppler_hz[d_idx] - expected_doppler_hz) <= (
            rd.doppler_hz[1] - rd.doppler_hz[0]
        )
        assert abs(rd.range_m[r_idx] - expected_range_mid_m) <= (rd.range_m[1] - rd.range_m[0])


def test_range_doppler_resolves_two_targets():
    cfg = _make_cfg(
        num_tones=512, srs_per_cpi=128, window="hann", range_fft_size=2048, doppler_fft_size=128
    )
    ch = cfg["channel"]
    h1 = _synthetic_echo(
        ch["num_tones"],
        ch["srs_per_cpi"],
        range_m=600.0,
        doppler_hz=60.0,
        tone_spacing_hz=ch["tone_spacing_hz"],
        srs_period_s=ch["srs_period_s"],
        amplitude=1.0,
    )
    h2 = _synthetic_echo(
        ch["num_tones"],
        ch["srs_per_cpi"],
        range_m=1500.0,
        doppler_hz=-80.0,
        tone_spacing_hz=ch["tone_spacing_hz"],
        srs_period_s=ch["srs_period_s"],
        amplitude=0.8,
    )

    rd = range_doppler(h1 + h2, cfg)
    r_bin_m = rd.range_m[1] - rd.range_m[0]
    d_bin_hz = rd.doppler_hz[1] - rd.doppler_hz[0]

    # Locate peaks separately in positive and negative Doppler half-planes
    pos_mask = rd.doppler_hz > 0
    neg_mask = rd.doppler_hz < 0
    p1 = np.where(pos_mask[np.newaxis, :], rd.power, -1.0)
    p2 = np.where(neg_mask[np.newaxis, :], rd.power, -1.0)
    r1, d1 = np.unravel_index(np.argmax(p1), p1.shape)
    r2, d2 = np.unravel_index(np.argmax(p2), p2.shape)

    assert abs(rd.range_m[r1] - 600.0) <= r_bin_m
    assert abs(rd.doppler_hz[d1] - 60.0) <= d_bin_hz
    assert abs(rd.range_m[r2] - 1500.0) <= r_bin_m
    assert abs(rd.doppler_hz[d2] - (-80.0)) <= d_bin_hz


@pytest.mark.parametrize("window", ["rect", "hann"])
@pytest.mark.parametrize("n_range", [256, 1024])
def test_range_doppler_preserves_parseval_energy(window, n_range):
    rng = np.random.default_rng(7)
    num_tones, num_srs = 256, 64
    cfg = _make_cfg(
        num_tones=num_tones,
        srs_per_cpi=num_srs,
        window=window,
        range_fft_size=n_range,
        doppler_fft_size=128,
    )
    h = (
        rng.standard_normal((num_tones, num_srs)) + 1j * rng.standard_normal((num_tones, num_srs))
    ) / np.sqrt(2)

    rd = range_doppler(h, cfg)
    w_k = np.ones(num_tones) if window == "rect" else np.hanning(num_tones)
    w_m = np.ones(num_srs) if window == "rect" else np.hanning(num_srs)
    expected_energy = float(np.sum(np.abs(h * w_k[:, None] * w_m[None, :]) ** 2))

    # Unitary FFT preserves total energy up to double-precision roundoff
    np.testing.assert_allclose(np.sum(rd.power), expected_energy, rtol=1e-12, atol=0.0)


def test_range_doppler_processing_gain_matches_braun_formula():
    """With a rectangular window and an on-grid tone, peak SNR increases by K * M."""
    rng = np.random.default_rng(7)
    num_tones, num_srs = 256, 64
    cfg = _make_cfg(
        num_tones=num_tones,
        srs_per_cpi=num_srs,
        window="rect",
        range_fft_size=256,
        doppler_fft_size=64,
    )
    ch = cfg["channel"]
    r_axis, d_axis = range_doppler_axes(256, 64, ch["tone_spacing_hz"], ch["srs_period_s"])
    snr_in_db = -10.0
    amp = 10.0 ** (snr_in_db / 20.0)
    signal = _synthetic_echo(
        num_tones,
        num_srs,
        range_m=float(r_axis[40]),
        doppler_hz=float(d_axis[42]),
        tone_spacing_hz=ch["tone_spacing_hz"],
        srs_period_s=ch["srs_period_s"],
        amplitude=amp,
    )
    noise = (
        rng.standard_normal((num_tones, num_srs)) + 1j * rng.standard_normal((num_tones, num_srs))
    ) / np.sqrt(2)

    rd_sig = range_doppler(signal, cfg)
    rd_noise = range_doppler(noise, cfg)
    snr_out_db = 10.0 * np.log10(rd_sig.power[40, 42] / float(np.mean(rd_noise.power)))
    # Periodogram processing gain G_P = K * M -> SNR_out(dB) = SNR_in(dB) + 10*log10(K * M).
    # Ref: Sturm & Wiesbeck (2011), doi:10.1109/JPROC.2011.2131110, Eq. (27);
    #      Braun (2014), doi:10.5445/IR/1000038892, Eq. (3.37) & (3.41).
    expected_snr_out_db = snr_in_db + 10.0 * np.log10(num_tones * num_srs)

    # Finite-sample estimation error of mean noise power across 256 * 64 = 16384 cells (< 0.2 dB)
    np.testing.assert_allclose(snr_out_db, expected_snr_out_db, atol=0.2)


def test_range_doppler_combines_antennas_and_preserves_ue_axis():
    cfg = _make_cfg(
        num_tones=128, srs_per_cpi=32, window="hann", range_fft_size=256, doppler_fft_size=32
    )
    ch = cfg["channel"]
    base_ue0 = _synthetic_echo(
        128,
        32,
        range_m=500.0,
        doppler_hz=50.0,
        tone_spacing_hz=ch["tone_spacing_hz"],
        srs_period_s=ch["srs_period_s"],
    )
    base_ue1 = _synthetic_echo(
        128,
        32,
        range_m=900.0,
        doppler_hz=-75.0,
        tone_spacing_hz=ch["tone_spacing_hz"],
        srs_period_s=ch["srs_period_s"],
    )
    n_ant = 4
    steering = np.exp(1j * np.pi * np.arange(n_ant) * 0.35)[:, np.newaxis, np.newaxis]
    h_4d = np.stack([steering * base_ue0, steering * base_ue1], axis=0)  # (2, 4, 128, 32)

    rd_combined = range_doppler(h_4d, cfg, combine_antennas=True)
    rd_per_ant = range_doppler(h_4d, cfg, combine_antennas=False)
    spec_res = range_doppler_spectrum(h_4d, cfg)

    assert rd_combined.power.shape == (2, 256, 32)
    assert rd_per_ant.power.shape == (2, 4, 256, 32)
    assert spec_res.spectrum.shape == (2, 4, 256, 32)

    # Non-coherent sum across 4 antennas equals 4x single-antenna power
    # (peak-scaled atol prevents false failures on ~1e-33 floating-point roundoff at zero bins)
    rd_single = range_doppler(base_ue0, cfg)
    zero_bin_atol = 1e-12 * float(np.max(rd_single.power))
    np.testing.assert_allclose(
        rd_combined.power[0], n_ant * rd_single.power, rtol=1e-12, atol=zero_bin_atol
    )
    np.testing.assert_allclose(
        rd_combined.power, rd_per_ant.power.sum(axis=1), rtol=1e-12, atol=zero_bin_atol
    )

    # Inter-antenna phase ramp is preserved in the complex spectrum (for Sprint 2 AoA estimation)
    r_idx, d_idx = np.unravel_index(np.argmax(rd_combined.power[0]), rd_combined.power[0].shape)
    ant_vec = spec_res.spectrum[0, :, r_idx, d_idx]
    phase_diff = np.angle(ant_vec[1:] * np.conj(ant_vec[:-1]))
    np.testing.assert_allclose(phase_diff, np.pi * 0.35, atol=1e-12)


def test_range_doppler_defaults_work_without_dsp_section():
    cfg = {
        "channel": {
            "tone_spacing_hz": 60.0e3,
            "srs_period_s": 2.5e-3,
        }
    }
    h = _synthetic_echo(
        64, 32, range_m=400.0, doppler_hz=25.0, tone_spacing_hz=60.0e3, srs_period_s=2.5e-3
    )

    rd = range_doppler(h, cfg)

    assert rd.power.shape == (64, 32)


@pytest.mark.parametrize(
    ("kwargs", "exc", "match"),
    [
        ({"h": np.zeros(16, dtype=np.complex128)}, ValueError, "at least 2 dimensions"),
        ({"h": np.zeros((0, 16), dtype=np.complex128)}, ValueError, "non-empty"),
        ({"h": np.full((8, 8), np.nan + 0j)}, ValueError, "finite"),
        ({"n_range": 4}, ValueError, "range_fft_size"),
        ({"n_doppler": 4}, ValueError, "doppler_fft_size"),
        ({"n_range": True}, TypeError, "integer"),
        ({"window": "hamming"}, ValueError, "Unsupported window"),
        ({"combine_antennas": True}, ValueError, "at least 3 dimensions"),
    ],
)
def test_range_doppler_rejects_invalid_inputs(kwargs, exc, match):
    cfg = _make_cfg(num_tones=8, srs_per_cpi=8, range_fft_size=16, doppler_fft_size=8)
    h = kwargs.pop("h", np.ones((8, 8), dtype=np.complex128))
    with pytest.raises(exc, match=match):
        range_doppler(h, cfg, **kwargs)


def test_range_doppler_rejects_too_short_hann_window():
    cfg = _make_cfg(num_tones=2, srs_per_cpi=8, range_fft_size=8, doppler_fft_size=8, window="hann")
    with pytest.raises(ValueError, match="hann"):
        range_doppler(np.ones((2, 8), dtype=np.complex128), cfg)


@pytest.mark.perf
def test_range_doppler_full_cpi_under_320ms():
    """Benchmark full CPI (2 UEs, 4 antennas, 1632 tones, 128 SRS) with N_r=4096."""
    rng = np.random.default_rng(7)
    cfg = _make_cfg(
        num_tones=1632,
        srs_per_cpi=128,
        window="hann",
        range_fft_size=4096,
        doppler_fft_size=128,
    )
    h = (
        rng.standard_normal((2, 4, 1632, 128)) + 1j * rng.standard_normal((2, 4, 1632, 128))
    ) / np.sqrt(2)

    # Warm up once, then take median of 5 runs
    range_doppler(h, cfg, combine_antennas=True)
    times_ms = []
    for _ in range(5):
        t0 = time.perf_counter()
        rd = range_doppler(h, cfg, combine_antennas=True)
        times_ms.append((time.perf_counter() - t0) * 1000.0)

    median_ms = float(np.median(times_ms))
    assert rd.power.shape == (2, 4096, 128)
    # Full pipeline budget is 320 ms/CPI; Range-Doppler alone must stay well below it
    assert median_ms < 320.0, f"Median range_doppler = {median_ms:.1f} ms >= 320 ms"
