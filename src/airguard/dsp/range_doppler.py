"""Tính bản đồ Range-Doppler hai chiều (IFFT theo tone, FFT theo thời gian chậm) (#25).

Quy ước đồng nhất với ``docs/math/channel.md`` và ``airguard.types``:

* Tín hiệu đầu vào ``h`` có hai trục cuối là ``(K, M)``: ``K`` tone SRS cách nhau
  ``channel.tone_spacing_hz`` (Hz) và ``M`` lần phát SRS cách nhau
  ``channel.srs_period_s`` (s). Các trục dẫn đầu tùy ý, ví dụ ``(N, K, M)``
  (anten) hoặc ``(U, N, K, M)`` (UE, anten).
* Biến đổi periodogram 2D (IFFT theo trục tone ``k``, FFT theo trục chậm ``m``)
  là bộ ước lượng hợp lý cực đại (MLE) cho ``(τ, f_D)`` của mục tiêu điểm trong
  nhiễu trắng (Sturm & Wiesbeck 2011, doi:10.1109/JPROC.2011.2131110, Eq. (23)–(26);
  Braun 2014, doi:10.5445/IR/1000038892, Eq. (3.30)–(3.33), (3.48)–(3.52);
  Gurung et al. 2026, 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS,
  arXiv:2608.05826, Eq. (10)).
* Dùng chuẩn hóa trực chuẩn ``norm="ortho"`` ở cả hai biến đổi nên bảo toàn năng lượng
  Parseval (``sum(|X|^2) == sum(|w ⊙ H|^2)``) với mọi kích thước đệm 0.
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
    """Phổ phức Range-Doppler kèm hai trục vật lý.

    Attributes:
        spectrum: phổ phức sau IFFT theo tone và FFT + fftshift theo thời gian chậm,
            shape ``(..., n_range, n_doppler)``.
        range_m: trục quãng đường hai trạm ``R_bi`` (m), shape ``(n_range,)``,
            tăng dần trong ``[0, c / tone_spacing_hz)``.
        doppler_hz: trục dịch tần Doppler ``f_D`` (Hz), shape ``(n_doppler,)``,
            tăng dần trong ``[-prf / 2, prf / 2)`` với ``prf = 1 / srs_period_s``.
    """

    spectrum: NDArray[np.complex128]
    range_m: NDArray[np.float64]
    doppler_hz: NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class RangeDopplerMap:
    """Bản đồ công suất Range-Doppler kèm hai trục vật lý.

    Attributes:
        power: công suất tuyến tính (``|X|^2``, hoặc tổng qua anten khi
            ``combine_antennas=True``), shape ``(..., n_range, n_doppler)``.
        range_m: trục quãng đường hai trạm ``R_bi`` (m), shape ``(n_range,)``.
        doppler_hz: trục dịch tần Doppler ``f_D`` (Hz), shape ``(n_doppler,)``.
    """

    power: NDArray[np.float64]
    range_m: NDArray[np.float64]
    doppler_hz: NDArray[np.float64]


def _positive_int(name: str, value: object, *, minimum: int = 1) -> int:
    if isinstance(value, bool):
        raise TypeError(f"{name} phải là số nguyên, nhận bool {value!r}")
    try:
        result = operator.index(value)
    except TypeError:
        raise TypeError(
            f"{name} phải là số nguyên, nhận {type(value).__name__} {value!r}"
        ) from None
    if result < minimum:
        raise ValueError(f"{name} phải ≥ {minimum}, nhận {result!r}")
    return result


def _positive_float(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise TypeError(f"{name} phải là số thực, nhận {type(value).__name__} {value!r}")
    result = float(value)
    if not math.isfinite(result) or result <= 0.0:
        raise ValueError(f"{name} phải là số hữu hạn > 0, nhận {value!r}")
    return result


def _make_window(name: str, length: int) -> NDArray[np.float64]:
    if name == "rect":
        return np.ones(length, dtype=np.float64)
    if name == "hann":
        if length < 3:
            raise ValueError(
                f"Cửa sổ 'hann' cần chiều dài ≥ 3 để không triệt tiêu toàn bộ mẫu, nhận {length}"
            )
        return np.hanning(length).astype(np.float64)
    raise ValueError(f"Cửa sổ không hỗ trợ: {name!r} (chọn một trong {SUPPORTED_WINDOWS})")


def range_doppler_axes(
    n_range: int,
    n_doppler: int,
    tone_spacing_hz: float,
    srs_period_s: float,
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Tính trục quãng đường hai trạm (m) và trục Doppler (Hz).

    Args:
        n_range: số điểm IFFT theo trục tần số (≥ 1).
        n_doppler: số điểm FFT theo trục thời gian chậm (≥ 1).
        tone_spacing_hz: khoảng cách giữa hai tone SRS kề nhau ``Δf_SRS`` (Hz, > 0).
        srs_period_s: chu kỳ phát SRS ``T_SRS`` (s, > 0).

    Returns:
        ``(range_m, doppler_hz)`` với ``range_m`` shape ``(n_range,)`` tính bằng m
        và ``doppler_hz`` shape ``(n_doppler,)`` tính bằng Hz, đã ``fftshift`` về
        ``[-prf / 2, prf / 2)``.
    """
    nr = _positive_int("n_range", n_range)
    nd = _positive_int("n_doppler", n_doppler)
    df = _positive_float("tone_spacing_hz", tone_spacing_hz)
    t_srs = _positive_float("srs_period_s", srs_period_s)

    # Lưới trễ lượng tử τ(n) = n / (N_r · Δf_SRS) → R_bi(n) = c · τ(n) = n · c / (N_r · Δf_SRS)
    # (không chia 2 vì R_bi = R1 + R2 là tổng quãng đường hai trạm).
    # Nguồn: Braun (2014), doi:10.5445/IR/1000038892, Eq. (3.50);
    #        Gurung et al. (2026), 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS (arXiv:2608.05826), Sec. III-C, Eq. (4) & (11).
    range_step_m = c / (nr * df)
    range_m = np.arange(nr, dtype=np.float64) * range_step_m

    # Lưới Doppler lượng tử f_D(m) = m / (N_d · T_SRS), dịch tâm về [-1/(2·T_SRS), +1/(2·T_SRS)).
    # Nguồn: Braun (2014), doi:10.5445/IR/1000038892, Eq. (3.33) & (3.51);
    #        Sturm & Wiesbeck (2011), doi:10.1109/JPROC.2011.2131110, Sec. IV-C (p. 1249).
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
    """Tính phổ phức Range-Doppler hai chiều trên ``h[..., k, m]``.

    Đọc ``channel.tone_spacing_hz``, ``channel.srs_period_s`` và tùy chọn
    ``dsp.range_doppler.{window, range_fft_size, doppler_fft_size}`` từ ``cfg``.
    Các tham số truyền tường minh (khác ``None``) ghi đè giá trị trong ``cfg``.

    Args:
        h: mảng kênh phức shape ``(..., K, M)`` với ``K`` là số tone SRS, ``M`` là số
            lần phát SRS trong một CPI.
        cfg: cấu hình kịch bản từ ``airguard.io.config.load_scenario``.
        n_range: số điểm IFFT đệm 0 theo trục tone (mặc định đọc từ
            ``dsp.range_doppler.range_fft_size``, hoặc bằng ``K`` nếu không khai báo).
        n_doppler: số điểm FFT theo trục thời gian chậm (mặc định đọc từ
            ``dsp.range_doppler.doppler_fft_size``, hoặc bằng ``M`` nếu không khai báo).
        window: loại cửa sổ ``"hann"`` hoặc ``"rect"`` (mặc định đọc từ
            ``dsp.range_doppler.window``, hoặc ``"hann"``).

    Returns:
        ``RangeDopplerSpectrum`` gồm phổ phức ``(..., n_range, n_doppler)``, trục
        ``range_m`` (m) và ``doppler_hz`` (Hz).

    Raises:
        KeyError: thiếu khóa bắt buộc trong ``cfg["channel"]``.
        TypeError: kiểu tham số không hợp lệ.
        ValueError: shape ``h`` < 2 chiều, chứa ``NaN``/``Inf``, kích thước FFT nhỏ
            hơn kích thước đầu vào, hoặc cửa sổ không hỗ trợ.
    """
    h_arr = np.asarray(h, dtype=np.complex128)
    if h_arr.ndim < 2:
        raise ValueError(f"h phải có ít nhất 2 chiều (..., K, M), nhận shape {h_arr.shape}")
    num_tones, num_srs = h_arr.shape[-2], h_arr.shape[-1]
    if num_tones == 0 or num_srs == 0:
        raise ValueError(f"Hai trục cuối (K, M) của h phải khác 0, nhận shape {h_arr.shape}")
    if not np.all(np.isfinite(h_arr)):
        raise ValueError("h không được chứa NaN hoặc Inf")

    ch = cfg["channel"]
    tone_spacing_hz = _positive_float("channel.tone_spacing_hz", ch["tone_spacing_hz"])
    srs_period_s = _positive_float("channel.srs_period_s", ch["srs_period_s"])

    rd_cfg = cfg.get("dsp", {}).get("range_doppler", {})
    win_name = rd_cfg.get("window", "hann") if window is None else window
    if not isinstance(win_name, str):
        raise TypeError(f"window phải là chuỗi, nhận {type(win_name).__name__} {win_name!r}")

    nr_raw = rd_cfg.get("range_fft_size", num_tones) if n_range is None else n_range
    nd_raw = rd_cfg.get("doppler_fft_size", num_srs) if n_doppler is None else n_doppler
    nr = _positive_int("range_fft_size", nr_raw, minimum=num_tones)
    nd = _positive_int("doppler_fft_size", nd_raw, minimum=num_srs)

    # Nhân cửa sổ 2D tách biến w_k ⊗ w_m trước biến đổi Fourier để giảm búp phụ (sidelobes).
    # Nguồn: Sturm & Wiesbeck (2011), doi:10.1109/JPROC.2011.2131110, Sec. IV-B (p. 1248).
    w_tone = _make_window(win_name, num_tones)
    w_srs = _make_window(win_name, num_srs)
    h_windowed = h_arr * (w_tone[:, np.newaxis] * w_srs[np.newaxis, :])

    # Periodogram phức 2D: FFT đệm 0 theo trục thời gian chậm m trước (giảm số biến đổi
    # trên 1632 hàng thay vì 4096 hàng), rồi IFFT đệm 0 theo trục tần số k và dịch tâm Doppler về 0 Hz.
    # Nguồn: Sturm & Wiesbeck (2011), doi:10.1109/JPROC.2011.2131110, Eq. (23) & (25);
    #        Braun (2014), doi:10.5445/IR/1000038892, Eq. (3.30)–(3.33), Fig. 3.7 & Eq. (3.48)–(3.52);
    #        Gurung et al. (2026), 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS (arXiv:2608.05826), Eq. (10).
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
    """Tính bản đồ công suất Range-Doppler từ ma trận kênh ``h[..., k, m]``.

    Args:
        h: mảng kênh phức shape ``(K, M)``, ``(N, K, M)`` hoặc ``(U, N, K, M)``.
        cfg: cấu hình kịch bản từ ``airguard.io.config.load_scenario``.
        n_range: số điểm IFFT đệm 0 theo trục tone (xem ``range_doppler_spectrum``).
        n_doppler: số điểm FFT theo trục thời gian chậm.
        window: ``"hann"`` hoặc ``"rect"``.
        combine_antennas: khi ``True``, cộng công suất không kết hợp qua trục anten
            ``axis=-3`` (ví dụ ``(N, K, M) -> (n_range, n_doppler)`` hoặc
            ``(U, N, K, M) -> (U, n_range, n_doppler)``).

    Returns:
        ``RangeDopplerMap`` gồm ma trận công suất tuyến tính ``power``, trục
        ``range_m`` (m) và trục ``doppler_hz`` (Hz).

    Raises:
        ValueError: bật ``combine_antennas=True`` khi ``h`` có ít hơn 3 chiều, hoặc
            đầu vào/cấu hình không hợp lệ.
    """
    result = range_doppler_spectrum(
        h,
        cfg,
        n_range=n_range,
        n_doppler=n_doppler,
        window=window,
    )
    spec = result.spectrum
    # Phổ công suất periodogram |CPer(r, d)|^2 (Braun 2014, doi:10.5445/IR/1000038892, Eq. (3.30)–(3.31)).
    power = spec.real * spec.real + spec.imag * spec.imag

    if combine_antennas:
        if power.ndim < 3:
            raise ValueError(
                "combine_antennas=True yêu cầu h có ít nhất 3 chiều (..., N, K, M), "
                f"nhận shape {power.shape}"
            )
        # Cộng công suất không kết hợp qua N_rx anten thu: X_comb[r, d] = sum_n |X_n[r, d]|^2.
        # Nguồn: Gurung et al. (2026), 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS (arXiv:2608.05826), Eq. (23).
        power = power.sum(axis=-3)

    return RangeDopplerMap(
        power=power,
        range_m=result.range_m,
        doppler_hz=result.doppler_hz,
    )
