from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.constants import c

from airguard.channel.geometry import bistatic_geometry
from airguard.channel.trajectory import scenario_trajectory


def simulate(
    cfg: dict[str, Any], rng: np.random.Generator, t_start: float = 0.0
) -> NDArray[np.complex128]:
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
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / np.sqrt(2)
