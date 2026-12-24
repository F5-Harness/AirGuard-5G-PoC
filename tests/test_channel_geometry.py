import numpy as np

from airguard.channel.geometry import bistatic_geometry

UE = (0, 0, 2)
GNB = (240, 0, 25)
UAV = (160, 50, 120)


def test_bistatic_geometry_matches_hand_calculation():
    g = bistatic_geometry(UE, GNB, UAV)

    r_tx = np.sqrt(160**2 + 50**2 + 118**2)
    r_rx = np.sqrt(80**2 + 50**2 + 95**2)
    baseline = np.sqrt(240**2 + 23**2)

    np.testing.assert_allclose(g.r_tx, r_tx, rtol=1e-12)
    np.testing.assert_allclose(g.r_rx, r_rx, rtol=1e-12)
    np.testing.assert_allclose(g.baseline, baseline, rtol=1e-12)
    np.testing.assert_allclose(g.r_bi, r_tx + r_rx, rtol=1e-12)
    np.testing.assert_allclose(g.excess, r_tx + r_rx - baseline, rtol=1e-12)
    np.testing.assert_allclose(g.tau, (r_tx + r_rx) / 299_792_458, rtol=1e-12)


def test_bistatic_geometry_uav_on_baseline_has_zero_excess():
    midpoint = (np.array(UE) + np.array(GNB)) / 2

    g = bistatic_geometry(UE, GNB, midpoint)

    np.testing.assert_allclose(g.excess, 0, atol=1e-9)


def test_bistatic_geometry_trajectory_returns_one_value_per_position():
    trajectory = np.linspace(UAV, (100, 20, 80), 128)

    g = bistatic_geometry(UE, GNB, trajectory)

    assert g.tau.shape == (128,)
    np.testing.assert_allclose(g.tau[0], bistatic_geometry(UE, GNB, UAV).tau, rtol=1e-12)
