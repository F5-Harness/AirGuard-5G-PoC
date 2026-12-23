from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.constants import c

from airguard.channel.geometry import bistatic_geometry
from airguard.channel.trajectory import scenario_trajectory


def simulate(
    cfg: dict[str, Any], rng: np.random.Generator, t_start: float = 0.0
) -> NDArray[np.complex128]:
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
    offset = np.asarray(source, dtype=float) - ch["gnb_m"]
    axis = np.asarray(ch["antenna_axis"], dtype=float)
    distance = np.linalg.norm(offset, axis=-1)
    sin_theta = offset @ axis / (distance * np.linalg.norm(axis))
    n = np.arange(ch["gnb_antennas"])
    spacing = ch["antenna_spacing_wavelengths"]
    return np.exp(2j * np.pi * spacing * n * sin_theta[..., np.newaxis])


def tone_phase(ch: dict[str, Any], tau: NDArray[np.float64]) -> NDArray[np.complex128]:
    k = np.arange(ch["num_tones"])
    return np.exp(-2j * np.pi * k * ch["tone_spacing_hz"] * tau[..., np.newaxis])


def complex_normal(rng: np.random.Generator, shape: tuple[int, ...]) -> NDArray[np.complex128]:
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / np.sqrt(2)
