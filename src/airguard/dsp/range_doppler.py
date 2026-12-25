"""2D Range-Doppler map computation (IFFT across tones, FFT across slow-time) (#25).

Conventions aligned with ``docs/math/channel.md`` and ``airguard.types``:

* Input channel tensor ``h`` has trailing axes ``(K, M)``: ``K`` SRS tones spaced by
  ``channel.tone_spacing_hz`` (Hz) and ``M`` SRS occasions spaced by
  ``channel.srs_period_s`` (s). Arbitrary leading axes are supported, e.g.
  ``(N, K, M)`` (antennas) or ``(U, N, K, M)`` (UEs, antennas).
* The 2D periodogram (IFFT along tone axis ``k``, FFT along slow-time axis ``m``)
  is the maximum-likelihood estimator (MLE) for ``(tau, f_D)`` of a point target in
  AWGN (Sturm & Wiesbeck 2011, doi:10.1109/JPROC.2011.2131110, Eq. (23)-(26);
  Braun 2014, doi:10.5445/IR/1000038892, Eq. (3.30)-(3.33), (3.48)-(3.52);
  Gurung et al. 2026, 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS,
  arXiv:2608.05826, Eq. (10)).
* Unitary normalization (``norm="ortho"``) is used on both transforms so Parseval's
  energy identity (``sum(|X|^2) == sum(|w * H|^2)``) holds for any zero-padding size.
"""

from __future__ import annotations

import math
import numbers
import operator
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy import fft as sp_fft
from scipy.constants import c

SUPPORTED_WINDOWS = ("hann", "rect")


@dataclass(frozen=True, slots=True)
class RangeDopplerSpectrum:
    """Complex 2D Range-Doppler spectrum with physical axes.

    Attributes:
        spectrum: Complex spectrum after slow-time FFT (fftshifted) and range IFFT,
            shape ``(..., n_range, n_doppler)``.
        range_m: Bistatic total-path range axis ``R_bi`` (m), shape ``(n_range,)``,
            monotonically increasing over ``[0, c / tone_spacing_hz)``.
        doppler_hz: Doppler shift axis ``f_D`` (Hz), shape ``(n_doppler,)``,
            monotonically increasing over ``[-prf / 2, prf / 2)`` where
            ``prf = 1 / srs_period_s``.
    """

    spectrum: NDArray[np.complex128]
    range_m: NDArray[np.float64]
    doppler_hz: NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class RangeDopplerMap:
    """Linear-power 2D Range-Doppler map with physical axes.

    Attributes:
        power: Linear power (``|X|^2``, or summed non-coherently over antennas when
            ``combine_antennas=True``), shape ``(..., n_range, n_doppler)``.
        range_m: Bistatic total-path range axis ``R_bi`` (m), shape ``(n_range,)``.
        doppler_hz: Doppler shift axis ``f_D`` (Hz), shape ``(n_doppler,)``.
    """

    power: NDArray[np.float64]
    range_m: NDArray[np.float64]
    doppler_hz: NDArray[np.float64]


def _positive_int(name: str, value: object, *, minimum: int = 1) -> int:
    if isinstance(value, bool):
        raise TypeError(f"{name} must be an integer, got bool {value!r}")
    try:
        result = operator.index(value)
    except TypeError:
        raise TypeError(
            f"{name} must be an integer, got {type(value).__name__} {value!r}"
        ) from None
    if result < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {result!r}")
    return result


def _positive_float(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise TypeError(f"{name} must be a real number, got {type(value).__name__} {value!r}")
    result = float(value)
    if not math.isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} must be finite and > 0, got {value!r}")
    return result


def _make_window(name: str, length: int) -> NDArray[np.float64]:
    if name == "rect":
        return np.ones(length, dtype=np.float64)
    if name == "hann":
        if length < 3:
            raise ValueError(
                f"'hann' window requires length >= 3 to avoid zeroing all samples, got {length}"
            )
        return np.hanning(length).astype(np.float64)
    raise ValueError(f"Unsupported window: {name!r} (expected one of {SUPPORTED_WINDOWS})")


def range_doppler_axes(
    n_range: int,
    n_doppler: int,
    tone_spacing_hz: float,
    srs_period_s: float,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Compute bistatic range axis (m) and fftshifted Doppler axis (Hz).

    Args:
        n_range: Range IFFT length (>= 1).
        n_doppler: Slow-time Doppler FFT length (>= 1).
        tone_spacing_hz: SRS subcarrier spacing ``Delta_f_SRS`` (Hz, > 0).
        srs_period_s: SRS repetition period ``T_SRS`` (s, > 0).

    Returns:
        ``(range_m, doppler_hz)`` with ``range_m`` of shape ``(n_range,)`` in meters
        and ``doppler_hz`` of shape ``(n_doppler,)`` in Hz over ``[-prf / 2, prf / 2)``.
    """
    nr = _positive_int("n_range", n_range)
    nd = _positive_int("n_doppler", n_doppler)
    df = _positive_float("tone_spacing_hz", tone_spacing_hz)
    t_srs = _positive_float("srs_period_s", srs_period_s)

    # Quantized delay grid tau(n) = n / (N_r * Delta_f_SRS) -> R_bi(n) = c * tau(n) = n * c / (N_r * Delta_f_SRS)
    # (no factor of 1/2 because R_bi = R1 + R2 is total bistatic path length).
    # Ref: Braun (2014), doi:10.5445/IR/1000038892, Eq. (3.50);
    #      Gurung et al. (2026), 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS (arXiv:2608.05826), Sec. III-C, Eq. (4) & (11).
    range_step_m = c / (nr * df)
    range_m = np.arange(nr, dtype=np.float64) * range_step_m

    # Quantized Doppler grid f_D(m) = m / (N_d * T_SRS), shifted to [-1/(2*T_SRS), +1/(2*T_SRS)).
    # Ref: Braun (2014), doi:10.5445/IR/1000038892, Eq. (3.33) & (3.51);
    #      Sturm & Wiesbeck (2011), doi:10.1109/JPROC.2011.2131110, Sec. IV-C (p. 1249).
    doppler_hz = np.fft.fftshift(np.fft.fftfreq(nd, d=t_srs)).astype(np.float64)
    return range_m, doppler_hz


def range_doppler_spectrum(
    h: ArrayLike,
    cfg: Mapping[str, Any],
    *,
    n_range: int | None = None,
    n_doppler: int | None = None,
    window: str | None = None,
) -> RangeDopplerSpectrum:
    """Compute the complex 2D Range-Doppler spectrum of ``h[..., k, m]``.

    Reads ``channel.tone_spacing_hz``, ``channel.srs_period_s``, and optional
    ``dsp.range_doppler.{window, range_fft_size, doppler_fft_size}`` from ``cfg``.
    Explicit keyword arguments override config values when not ``None``.

    Args:
        h: Complex channel array of shape ``(..., K, M)`` where ``K`` is the number
            of SRS tones and ``M`` is the number of SRS occasions per CPI.
        cfg: Scenario configuration mapping from ``airguard.io.config.load_scenario``.
        n_range: Zero-padded range IFFT size (defaults to
            ``dsp.range_doppler.range_fft_size`` or ``K`` if unset).
        n_doppler: Slow-time Doppler FFT size (defaults to
            ``dsp.range_doppler.doppler_fft_size`` or ``M`` if unset).
        window: Window type ``"hann"`` or ``"rect"`` (defaults to
            ``dsp.range_doppler.window`` or ``"hann"``).

    Returns:
        ``RangeDopplerSpectrum`` containing complex spectrum ``(..., n_range, n_doppler)``,
        ``range_m`` (m), and ``doppler_hz`` (Hz).

    Raises:
        KeyError: Missing required key in ``cfg["channel"]``.
        TypeError: Invalid parameter type.
        ValueError: ``h.ndim < 2``, non-finite entries, FFT size smaller than input
            dimension, or unsupported window name.
    """
    h_arr = np.asarray(h, dtype=np.complex128)
    if h_arr.ndim < 2:
        raise ValueError(f"h must have at least 2 dimensions (..., K, M), got shape {h_arr.shape}")
    num_tones, num_srs = h_arr.shape[-2], h_arr.shape[-1]
    if num_tones == 0 or num_srs == 0:
        raise ValueError(f"Trailing dimensions (K, M) of h must be non-empty, got {h_arr.shape}")
    if not np.all(np.isfinite(h_arr)):
        raise ValueError("h must contain only finite values (no NaN or Inf)")

    ch = cfg["channel"]
    tone_spacing_hz = _positive_float("channel.tone_spacing_hz", ch["tone_spacing_hz"])
    srs_period_s = _positive_float("channel.srs_period_s", ch["srs_period_s"])

    dsp_cfg = cfg.get("dsp")
    if dsp_cfg is None:
        dsp_cfg = {}
    elif not isinstance(dsp_cfg, Mapping):
        raise TypeError(f"cfg['dsp'] must be a mapping or None, got {type(dsp_cfg).__name__}")

    rd_cfg = dsp_cfg.get("range_doppler")
    if rd_cfg is None:
        rd_cfg = {}
    elif not isinstance(rd_cfg, Mapping):
        raise TypeError(
            f"cfg['dsp']['range_doppler'] must be a mapping or None, got {type(rd_cfg).__name__}"
        )
    win_name = rd_cfg.get("window", "hann") if window is None else window
    if not isinstance(win_name, str):
        raise TypeError(f"window must be a string, got {type(win_name).__name__} {win_name!r}")

    nr_raw = rd_cfg.get("range_fft_size", num_tones) if n_range is None else n_range
    nd_raw = rd_cfg.get("doppler_fft_size", num_srs) if n_doppler is None else n_doppler
    nr = _positive_int("range_fft_size", nr_raw, minimum=num_tones)
    nd = _positive_int("doppler_fft_size", nd_raw, minimum=num_srs)

    # Apply separable 2D window w_k (outer) w_m prior to Fourier transforms to suppress sidelobes.
    # Ref: Sturm & Wiesbeck (2011), doi:10.1109/JPROC.2011.2131110, Sec. IV-B (p. 1248).
    w_tone = _make_window(win_name, num_tones)
    w_srs = _make_window(win_name, num_srs)
    h_windowed = h_arr * (w_tone[:, np.newaxis] * w_srs[np.newaxis, :])

    # 2D complex periodogram: compute slow-time FFT along axis m first (over K rows rather than
    # N_r padded rows), then zero-padded range IFFT along tone axis k, and fftshift Doppler to 0 Hz.
    # Ref: Sturm & Wiesbeck (2011), doi:10.1109/JPROC.2011.2131110, Eq. (23) & (25);
    #      Braun (2014), doi:10.5445/IR/1000038892, Eq. (3.30)-(3.33), Fig. 3.7 & Eq. (3.48)-(3.52);
    #      Gurung et al. (2026), 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS (arXiv:2608.05826), Eq. (10).
    doppler_spec = sp_fft.fft(h_windowed, n=nd, axis=-1, norm="ortho")
    spec = sp_fft.fftshift(sp_fft.ifft(doppler_spec, n=nr, axis=-2, norm="ortho"), axes=-1)

    range_m, doppler_hz = range_doppler_axes(nr, nd, tone_spacing_hz, srs_period_s)
    return RangeDopplerSpectrum(spectrum=spec, range_m=range_m, doppler_hz=doppler_hz)


def range_doppler(
    h: ArrayLike,
    cfg: Mapping[str, Any],
    *,
    n_range: int | None = None,
    n_doppler: int | None = None,
    window: str | None = None,
    combine_antennas: bool = False,
) -> RangeDopplerMap:
    """Compute the linear-power 2D Range-Doppler map from channel matrix ``h[..., k, m]``.

    Args:
        h: Complex channel array of shape ``(K, M)``, ``(N, K, M)``, or ``(U, N, K, M)``.
        cfg: Scenario configuration mapping from ``airguard.io.config.load_scenario``.
        n_range: Zero-padded range IFFT size (see ``range_doppler_spectrum``).
        n_doppler: Slow-time Doppler FFT size.
        window: ``"hann"`` or ``"rect"``.
        combine_antennas: When ``True``, sum power non-coherently across antenna
            ``axis=-3`` (e.g. ``(N, K, M) -> (n_range, n_doppler)`` or
            ``(U, N, K, M) -> (U, n_range, n_doppler)``).

    Returns:
        ``RangeDopplerMap`` with linear power matrix ``power``, ``range_m`` (m),
        and ``doppler_hz`` (Hz).

    Raises:
        ValueError: ``combine_antennas=True`` on an array with fewer than 3 dimensions,
            or invalid inputs/configuration.
    """
    result = range_doppler_spectrum(
        h,
        cfg,
        n_range=n_range,
        n_doppler=n_doppler,
        window=window,
    )
    spec = result.spectrum
    # Periodogram power spectrum |CPer(r, d)|^2 (Braun 2014, doi:10.5445/IR/1000038892, Eq. (3.30)-(3.31)).
    power = spec.real * spec.real + spec.imag * spec.imag

    if combine_antennas:
        if power.ndim < 3:
            raise ValueError(
                "combine_antennas=True requires at least 3 dimensions (..., N, K, M), "
                f"got shape {power.shape}"
            )
        # Non-coherent power combining across N_rx receive antennas: X_comb[r, d] = sum_n |X_n[r, d]|^2.
        # Ref: Gurung et al. (2026), 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS (arXiv:2608.05826), Eq. (23).
        power = power.sum(axis=-3)

    return RangeDopplerMap(
        power=power,
        range_m=result.range_m,
        doppler_hz=result.doppler_hz,
    )
