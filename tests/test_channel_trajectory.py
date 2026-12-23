import numpy as np
import pytest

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


@pytest.mark.parametrize(("name", "end"), [("S1", (320, 0, 120)), ("S1.1", (380, 0, 120))])
def test_scenario_start_and_end_match_config(config_dir, name, end):
    cfg = load_scenario(name, config_dir)

    position, _ = scenario_trajectory(cfg, [0, cfg["scenario"]["duration_s"]])

    np.testing.assert_allclose(position, [(800, 0, 120), end], rtol=1e-12)


@pytest.mark.parametrize("name", ["S1", "S1.1"])
def test_scenario_speed_is_within_limit(config_dir, name):
    cfg = load_scenario(name, config_dir)

    _, velocity = scenario_trajectory(cfg, 0)

    assert 0 < np.linalg.norm(velocity) <= 16
