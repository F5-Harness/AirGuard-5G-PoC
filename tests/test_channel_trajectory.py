import numpy as np
import pytest
from scipy.constants import c

from airguard.channel.trajectory import scenario_trajectory, trajectory
from airguard.io.config import load_scenario

START = (160, 50, 120)
VELOCITY = (3, -4, 0.5)


def test_trajectory_at_zero_returns_start_and_velocity():
    position, velocity = trajectory(0, START, VELOCITY)

    np.testing.assert_allclose(position, START, rtol=1e-12)
    np.testing.assert_allclose(velocity, VELOCITY, rtol=1e-12)


def test_trajectory_at_end_matches_hand_calculation():
    position, _ = trajectory(10, START, VELOCITY)

    np.testing.assert_allclose(position, (190, 10, 125), rtol=1e-12)


def test_trajectory_many_times_returns_one_row_per_time():
    position, velocity = trajectory([0, 2, 10], START, VELOCITY)

    np.testing.assert_allclose(position, [(160, 50, 120), (166, 42, 121), (190, 10, 125)])
    np.testing.assert_allclose(velocity, [VELOCITY, VELOCITY, VELOCITY])


@pytest.mark.parametrize(
    ("name", "start", "end"),
    [
        ("S1", (400, 680, 120), (280, 278, 120)),
        ("S2", (1250, 1250, 100), (830, 1250, 100)),
        ("S3", (430, 540, 60), (274, 450, 60)),
        ("S4", (780, 110, 100), (420, -10, 100)),
    ],
)
def test_scenario_start_and_end_match_config(config_dir, name, start, end):
    cfg = load_scenario(name, config_dir)

    position, _ = scenario_trajectory(cfg, [0, cfg["scenario"]["duration_s"]])

    np.testing.assert_allclose(position, [start, end], rtol=1e-12)


@pytest.mark.parametrize("name", ["S1", "S2", "S3", "S4"])
def test_scenario_speed_is_within_unambiguous_doppler_limit(config_dir, name):
    cfg = load_scenario(name, config_dir)
    ch = cfg["channel"]
    wavelength = c / ch["carrier_hz"]
    # Biên vận tốc hai trạm không chồng phổ: |rdot_bi| < lambda / (2 * T_SRS) ~ 15.99 m/s.
    # Vì |rdot_bi| <= 2 * ||v||, điều kiện đủ trên tốc độ UAV là ||v|| < lambda / (4 * T_SRS).
    max_unambiguous_rdot_bi = wavelength / (2.0 * ch["srs_period_s"])

    t = np.linspace(0.0, cfg["scenario"]["duration_s"], 121)
    positions, velocities = scenario_trajectory(cfg, t)
    speed = float(np.linalg.norm(velocities[0]))
    assert 0.0 < speed < max_unambiguous_rdot_bi / 2.0

    gnb = np.asarray(ch["gnb_m"], dtype=float)
    for ue in np.asarray(ch["ues_m"], dtype=float):
        u_ue = (positions - ue) / np.linalg.norm(positions - ue, axis=-1, keepdims=True)
        u_gnb = (positions - gnb) / np.linalg.norm(positions - gnb, axis=-1, keepdims=True)
        rdot_bi = np.sum(velocities * (u_ue + u_gnb), axis=-1)
        assert float(np.max(np.abs(rdot_bi))) < 0.9 * max_unambiguous_rdot_bi
