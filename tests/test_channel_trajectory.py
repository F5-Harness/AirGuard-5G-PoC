import numpy as np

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


def test_scenario_s1_start_and_end_match_config(config_dir):
    cfg = load_scenario("S1", config_dir)

    position, _ = scenario_trajectory(cfg, [0, cfg["scenario"]["duration_s"]])

    np.testing.assert_allclose(position, [(800, 0, 120), (320, 0, 120)], rtol=1e-12)


def test_scenario_s1_speed_is_within_limit(config_dir):
    cfg = load_scenario("S1", config_dir)

    _, velocity = scenario_trajectory(cfg, 0)

    assert 0 < np.linalg.norm(velocity) <= 16
