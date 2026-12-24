import numpy as np

from airguard.io.config import load_scenario


def test_channel_config_is_consistent(config_dir):
    cfg = load_scenario("S1", config_dir)
    ch = cfg["channel"]

    np.testing.assert_allclose(ch["srs_per_cpi"] * ch["srs_period_s"], cfg["run"]["cpi_ms"] / 1000)
    np.testing.assert_allclose(ch["tone_spacing_hz"], 2 * ch["subcarrier_spacing_hz"])
    assert ch["num_tones"] * ch["tone_spacing_hz"] <= ch["bandwidth_hz"]


def test_channel_config_geometry_has_xyz(config_dir):
    ch = load_scenario("S1", config_dir)["channel"]

    assert np.shape(ch["gnb_m"]) == (3,)
    assert np.shape(ch["ues_m"]) == (2, 3)
