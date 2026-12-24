"""Bộ sinh đáp ứng tần số kênh hai trạm 5G UL-SRS phiên bản v0 (1 UE, 1 anten)."""

from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.constants import c

from airguard.channel.geometry import bistatic_geometry
from airguard.channel.trajectory import scenario_trajectory


def simulate(
    cfg: dict[str, Any], rng: np.random.Generator, t_start: float = 0.0
) -> NDArray[np.complex128]:
    """Sinh ma trận đáp ứng kênh ``H[k, m]`` gồm đường truyền thẳng, echo UAV và nhiễu AWGN.

    Pha băng tần con theo ``exp(-j * 2 * pi * k * delta_f * tau)`` và pha Doppler hai trạm theo
    ``exp(-j * 2 * pi * (R_bi(t_m) - R_bi(t_0)) / lambda)`` (Sturm & Wiesbeck 2011,
    doi:10.1109/JPROC.2011.2131110, Eq. (5); Gurung et al. 2026, arXiv:2608.05826, Sec. III-B).

    Args:
        cfg: Cấu hình kịch bản đã gộp từ :func:`airguard.io.config.load_scenario`.
        rng: Bộ sinh số ngẫu nhiên NumPy cho pha tán xạ Swerling-1 và nhiễu ``CN(0, 1)``.
        t_start: Thời điểm bắt đầu CPI tính bằng giây.

    Returns:
        Mảng phức ``H`` hình dạng ``(num_tones, srs_per_cpi)`` với công suất nhiễu đơn vị.
    """
    ch = cfg["channel"]
    k = np.arange(ch["num_tones"])[:, np.newaxis]
    t = t_start + np.arange(ch["srs_per_cpi"]) * ch["srs_period_s"]
    wavelength = c / ch["carrier_hz"]

    uav, _ = scenario_trajectory(cfg, t)
    g = bistatic_geometry(ch["ues_m"][0], ch["gnb_m"], uav)

    echo_power = 10 ** (ch["snr_db"] / 10)
    direct_power = echo_power * 10 ** (ch["direct_to_echo_db"] / 10)

    alpha = np.sqrt(direct_power)
    beta = np.sqrt(echo_power) * complex_normal(rng, ())

    delay_step = -2j * np.pi * k * ch["tone_spacing_hz"]
    direct = alpha * np.exp(delay_step * g.baseline / c)
    doppler = np.exp(-2j * np.pi * (g.r_bi - g.r_bi[0]) / wavelength)
    echo = beta * np.exp(delay_step * g.tau) * doppler

    return direct + echo + complex_normal(rng, echo.shape)


def complex_normal(rng: np.random.Generator, shape: tuple[int, ...]) -> NDArray[np.complex128]:
    """Sinh mảng nhiễu chuẩn phức đối xứng tròn ``CN(0, 1)`` có hình dạng ``shape``."""
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / np.sqrt(2)
