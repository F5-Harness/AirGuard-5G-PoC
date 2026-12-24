"""Bộ sinh đáp ứng tần số kênh 5G UL-SRS đa UE, mảng ULA và nhiễu phản xạ tĩnh."""

from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.constants import c

from airguard.channel.geometry import bistatic_geometry
from airguard.channel.trajectory import scenario_trajectory


def simulate(
    cfg: dict[str, Any], rng: np.random.Generator, t_start: float = 0.0
) -> NDArray[np.complex128]:
    """Sinh tensor đáp ứng kênh ``H[u, n, k, m]`` cho 2 UE phát và mảng ULA gNB thu.

    Mô hình gồm: đường truyền thẳng UE -> gNB, các điểm phản xạ tĩnh (clutter), echo từ UAV
    chuyển động (tán xạ Swerling-1 độc lập theo UE) và nhiễu ``CN(0, 1)``. Công thức bám
    Sturm & Wiesbeck (2011), ``doi:10.1109/JPROC.2011.2131110``, Eq. (5), và Gurung et al.
    (2026), ``arXiv:2608.05826``, Sec. III-B.

    Args:
        cfg: Cấu hình kịch bản đã gộp từ :func:`airguard.io.config.load_scenario`.
        rng: Bộ sinh số ngẫu nhiên NumPy cho pha tán xạ echo và nhiễu AWGN.
        t_start: Thời điểm bắt đầu CPI tính bằng giây.

    Returns:
        Mảng phức hình dạng ``(num_ues, gnb_antennas, num_tones, srs_per_cpi)``.
    """
    ch = cfg["channel"]
    t = t_start + np.arange(ch["srs_per_cpi"]) * ch["srs_period_s"]
    wavelength = c / ch["carrier_hz"]

    ues = np.asarray(ch["ues_m"], dtype=float)
    reflectors = np.reshape([r["position_m"] for r in ch["reflectors"]], (-1, 3))
    uav, _ = scenario_trajectory(cfg, t)

    direct = bistatic_geometry(ues, ch["gnb_m"], ues)
    clutter = bistatic_geometry(ues[:, np.newaxis], ch["gnb_m"], reflectors)
    echo = bistatic_geometry(ues[:, np.newaxis], ch["gnb_m"], uav)

    echo_amplitude = 10 ** (ch["snr_db"] / 20)
    direct_amplitude = echo_amplitude * 10 ** (ch["direct_to_echo_db"] / 20)
    clutter_db = np.array([r["to_echo_db"] for r in ch["reflectors"]])
    clutter_amplitude = echo_amplitude * 10 ** (clutter_db / 20)

    alpha_direct = direct_amplitude * np.exp(-2j * np.pi * direct.r_bi / wavelength)
    alpha_clutter = clutter_amplitude * np.exp(-2j * np.pi * clutter.r_bi / wavelength)
    beta = echo_amplitude * complex_normal(rng, (len(ues), 1))
    doppler = np.exp(-2j * np.pi * (echo.r_bi - echo.r_bi[:, :1]) / wavelength)

    h_direct = np.einsum(
        "u,un,uk->unk", alpha_direct, steering_vector(ch, ues), tone_phase(ch, direct.tau)
    )
    h_clutter = np.einsum(
        "ul,ln,ulk->unk",
        alpha_clutter,
        steering_vector(ch, reflectors),
        tone_phase(ch, clutter.tau),
    )
    h_echo = np.einsum(
        "um,mn,umk->unkm", beta * doppler, steering_vector(ch, uav), tone_phase(ch, echo.tau)
    )

    h_static = (h_direct + h_clutter)[..., np.newaxis]
    return h_static + h_echo + complex_normal(rng, h_echo.shape)


def steering_vector(ch: dict[str, Any], source: ArrayLike) -> NDArray[np.complex128]:
    """Tính vectơ lái mảng ULA 1D ``a_n(theta) = exp(+j * 2 * pi * (d/lambda) * n * sin(theta))``.

    Trong không gian 3D, ``sin(theta) = ((source - gnb) . e_axis) / ||source - gnb||`` là sin
    của góc nón 3D so với trục mảng ``antenna_axis`` (Gurung et al. 2026, Sec. III-A).

    Args:
        ch: Khối ``channel`` trong cấu hình, chứa ``gnb_m``, ``antenna_axis``, ``gnb_antennas``,
            ``antenna_spacing_wavelengths``.
        source: Tọa độ ENU của nguồn sóng tới (m), hình dạng ``(..., 3)``.

    Returns:
        Mảng phức hình dạng ``(..., gnb_antennas)`` có mô-đun đơn vị.

    Raises:
        ValueError: Nếu ``antenna_axis`` là vectơ 0 hoặc bất kỳ nguồn nào trùng vị trí ``gnb_m``.
    """
    axis = np.asarray(ch["antenna_axis"], dtype=float)
    axis_norm = float(np.linalg.norm(axis))
    if axis_norm == 0.0:
        raise ValueError("antenna_axis must be a non-zero 3D vector")

    offset = np.asarray(source, dtype=float) - ch["gnb_m"]
    distance = np.linalg.norm(offset, axis=-1)
    if np.any(distance == 0.0):
        raise ValueError("source position must not coincide with gnb_m")

    sin_theta = np.clip((offset @ axis) / (distance * axis_norm), -1.0, 1.0)
    n = np.arange(ch["gnb_antennas"])
    spacing = ch["antenna_spacing_wavelengths"]
    return np.exp(2j * np.pi * spacing * n * sin_theta[..., np.newaxis])


def tone_phase(ch: dict[str, Any], tau: NDArray[np.float64]) -> NDArray[np.complex128]:
    """Tính thừa số pha miền tần số ``exp(-j * 2 * pi * k * delta_f_SRS * tau)`` (mỗi tone ``k``)."""
    k = np.arange(ch["num_tones"])
    return np.exp(-2j * np.pi * k * ch["tone_spacing_hz"] * tau[..., np.newaxis])


def complex_normal(rng: np.random.Generator, shape: tuple[int, ...]) -> NDArray[np.complex128]:
    """Sinh mảng nhiễu chuẩn phức đối xứng tròn ``CN(0, 1)`` có hình dạng ``shape``."""
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / np.sqrt(2)
