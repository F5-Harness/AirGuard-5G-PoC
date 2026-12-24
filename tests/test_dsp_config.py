"""Physical consistency checks for shared parameters in ``config/base.yaml`` (#11)."""

from __future__ import annotations

import shutil

import numpy as np
import pytest
from scipy.constants import c

from airguard.io.config import cpi_duration_s, deep_merge, load_scenario, load_yaml, num_cpis

SCENARIOS = ["S1", "S2", "S3", "S4"]


def _is_power_of_two(n: int) -> bool:
    return n > 0 and (n & (n - 1)) == 0


@pytest.mark.parametrize("name", SCENARIOS)
def test_base_channel_radio_parameters_are_physically_consistent(config_dir, name):
    cfg = load_scenario(name, config_dir)
    ch = cfg["channel"]

    # Carrier frequency and channel bandwidth for the VN 100 MHz profile (band n78)
    np.testing.assert_allclose(ch["carrier_hz"], 3.75e9, rtol=0.0, atol=0.0)
    np.testing.assert_allclose(ch["bandwidth_hz"], 100.0e6, rtol=0.0, atol=0.0)
    np.testing.assert_allclose(ch["subcarrier_spacing_hz"], 30.0e3, rtol=0.0, atol=0.0)

    # SRS comb-2: Delta_f_SRS = K_TC * SCS, occupied SRS span <= channel bandwidth.
    # Ref: ETSI TS 138 211 V18.6.0 (2025-04), Clause 6.4.1.4.3 & Table 6.4.1.4.3-1 (C_SRS=60->1584, 61..63->1632);
    #      3GPP TS 38.101-1 Table 5.3.2-1 (100 MHz, 30 kHz SCS -> 273 PRBs).
    assert ch["srs_comb"] == 2
    np.testing.assert_allclose(
        ch["tone_spacing_hz"], ch["srs_comb"] * ch["subcarrier_spacing_hz"], rtol=0.0, atol=0.0
    )
    assert ch["num_tones"] in (1584, 1632)
    occupied_bw_hz = ch["num_tones"] * ch["tone_spacing_hz"]
    assert occupied_bw_hz <= ch["bandwidth_hz"]

    # CPI duration: T_CPI = M * T_SRS, matching run.cpi_ms within floating-point precision (< 1e-12 s).
    # Ref: Gurung et al. (2026), 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS (arXiv:2608.05826), Sec. III-C, Eq. (12).
    cpi_s = ch["srs_per_cpi"] * ch["srs_period_s"]
    np.testing.assert_allclose(cpi_s, cfg["run"]["cpi_ms"] / 1000.0, rtol=0.0, atol=1e-12)
    assert _is_power_of_two(ch["srs_per_cpi"])

    # Bistatic range resolution Delta_R_bi = c / B_SRS with B_SRS = (K - 1) * Delta_f_SRS (total path, no factor of 2).
    # Ref: Gurung et al. (2026), 5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS (arXiv:2608.05826), Eq. (11).
    # Unambiguous bistatic range R_max = c / Delta_f_SRS (from tau * Delta_f_SRS < 1).
    # Ref: Braun (2014), doi:10.5445/IR/1000038892, Sec. 3.2.2, Eq. (3.25) (expressed in total bistatic path length).
    range_res_m = c / ((ch["num_tones"] - 1) * ch["tone_spacing_hz"])
    unambiguous_range_m = c / ch["tone_spacing_hz"]
    assert 3.0 < range_res_m < 3.2
    assert 4990.0 < unambiguous_range_m < 5000.0


def test_base_channel_geometry_and_snr_range(config_dir):
    cfg = load_scenario("S1", config_dir)
    ch = cfg["channel"]

    # 4-element half-wavelength ULA
    assert ch["gnb_antennas"] == 4
    np.testing.assert_allclose(ch["antenna_spacing_wavelengths"], 0.5, rtol=0.0, atol=0.0)
    assert np.shape(ch["antenna_axis"]) == (3,)
    assert np.linalg.norm(ch["antenna_axis"]) > 0

    # 1 gNB and 2 fixed UEs in local ENU coordinates
    assert np.shape(ch["gnb_m"]) == (3,)
    assert np.shape(ch["ues_m"]) == (2, 3)

    # ENU origin lies within the Tan Son Nhat International Airport area (Ho Chi Minh City)
    origin = ch["origin_wgs84"]
    assert 10.80 <= origin["lat_deg"] <= 10.84
    assert 106.63 <= origin["lon_deg"] <= 106.68
    assert -10.0 <= origin["alt_m"] <= 100.0

    # Echo SNR sweep range [-30, 0] dB with default inside range
    snr_low, snr_high = ch["snr_db_range"]
    np.testing.assert_allclose([snr_low, snr_high], [-30.0, 0.0], rtol=0.0, atol=0.0)
    assert snr_low <= ch["snr_db"] <= snr_high


def test_base_dsp_range_doppler_config_is_valid(config_dir):
    cfg = load_scenario("S1", config_dir)
    ch = cfg["channel"]
    rd = cfg["dsp"]["range_doppler"]

    assert rd["window"] in ("hann", "rect")
    assert rd["range_fft_size"] >= ch["num_tones"]
    assert rd["doppler_fft_size"] >= ch["srs_per_cpi"]
    assert _is_power_of_two(rd["range_fft_size"])
    assert _is_power_of_two(rd["doppler_fft_size"])


@pytest.mark.parametrize("name", SCENARIOS)
def test_all_scenarios_have_valid_non_degenerate_geometry_and_snr(config_dir, name):
    cfg = load_scenario(name, config_dir)
    ch = cfg["channel"]

    # 4-element half-wavelength ULA with unit-norm 3D axis
    assert ch["gnb_antennas"] == 4
    np.testing.assert_allclose(ch["antenna_spacing_wavelengths"], 0.5, rtol=0.0, atol=0.0)
    axis = np.asarray(ch["antenna_axis"], dtype=np.float64)
    assert axis.shape == (3,)
    assert np.all(np.isfinite(axis))
    # Axis in base.yaml is an exact unit vector along +y (North)
    np.testing.assert_allclose(np.linalg.norm(axis), 1.0, rtol=0.0, atol=1e-12)

    gnb_m = np.asarray(ch["gnb_m"], dtype=np.float64)
    ues_m = np.asarray(ch["ues_m"], dtype=np.float64)
    assert gnb_m.shape == (3,) and np.all(np.isfinite(gnb_m))
    assert ues_m.shape == (2, 3) and np.all(np.isfinite(ues_m))
    assert gnb_m[2] > 0.0
    assert np.all(ues_m[:, 2] >= 0.0)

    # Every UE must have non-zero baseline to gNB and be distinct from other UEs
    baselines_m = np.linalg.norm(ues_m - gnb_m, axis=-1)
    assert np.all(baselines_m > 0.0)
    assert np.linalg.norm(ues_m[0] - ues_m[1]) > 0.0

    # Non-collinearity of (gNB, UE0, UE1) in horizontal plane ensures non-degenerate bistatic geometry
    v0 = ues_m[0, :2] - gnb_m[:2]
    v1 = ues_m[1, :2] - gnb_m[:2]
    cross_z = float(v0[0] * v1[1] - v0[1] * v1[0])
    assert abs(cross_z) > 1.0

    # Valid WGS84 ENU origin near Tan Son Nhat International Airport
    origin = ch["origin_wgs84"]
    for key in ("lat_deg", "lon_deg", "alt_m"):
        assert not isinstance(origin[key], bool)
        assert np.isfinite(origin[key])
    assert 10.80 <= origin["lat_deg"] <= 10.84
    assert 106.63 <= origin["lon_deg"] <= 106.68
    assert -10.0 <= origin["alt_m"] <= 100.0

    # Valid SNR sweep range, default SNR inside bounds, and positive direct-to-echo ratio
    snr_low, snr_high = ch["snr_db_range"]
    assert snr_low < snr_high
    np.testing.assert_allclose([snr_low, snr_high], [-30.0, 0.0], rtol=0.0, atol=0.0)
    assert snr_low <= ch["snr_db"] <= snr_high
    assert np.isfinite(ch["direct_to_echo_db"]) and ch["direct_to_echo_db"] > 0.0


@pytest.mark.parametrize("name", SCENARIOS)
def test_all_scenarios_have_valid_reflectors_run_and_dsp_grid(config_dir, name):
    cfg = load_scenario(name, config_dir)
    ch = cfg["channel"]
    rd = cfg["dsp"]["range_doppler"]
    run = cfg["run"]

    # Run section invariants and exact consistency with io.config.cpi_duration_s
    assert isinstance(run["seed"], int) and not isinstance(run["seed"], bool)
    assert run["seed"] >= 0
    assert run["cpi_ms"] > 0
    assert isinstance(run["output_dir"], str) and len(run["output_dir"].strip()) > 0
    np.testing.assert_allclose(cpi_duration_s(cfg), run["cpi_ms"] / 1000.0, rtol=0.0, atol=1e-12)

    # Static clutter reflectors: non-empty, finite 3D positions distinct from gNB and all UEs
    gnb_m = np.asarray(ch["gnb_m"], dtype=np.float64)
    ues_m = np.asarray(ch["ues_m"], dtype=np.float64)
    reflectors = ch["reflectors"]
    assert isinstance(reflectors, list) and len(reflectors) >= 1
    for ref in reflectors:
        pos_m = np.asarray(ref["position_m"], dtype=np.float64)
        assert pos_m.shape == (3,) and np.all(np.isfinite(pos_m))
        assert np.linalg.norm(pos_m - gnb_m) > 0.0
        assert np.all(np.linalg.norm(ues_m - pos_m, axis=-1) > 0.0)
        assert np.isfinite(ref["to_echo_db"])

    # DSP Range-Doppler grid parameters across all scenarios
    assert rd["window"] in ("hann", "rect")
    assert rd["range_fft_size"] >= ch["num_tones"]
    assert rd["doppler_fft_size"] >= ch["srs_per_cpi"]
    assert _is_power_of_two(rd["range_fft_size"])
    assert _is_power_of_two(rd["doppler_fft_size"])

    # Zero-padded range bin spacing is strictly finer than raw bistatic range resolution
    range_res_m = c / ((ch["num_tones"] - 1) * ch["tone_spacing_hz"])
    range_bin_m = c / (rd["range_fft_size"] * ch["tone_spacing_hz"])
    assert range_bin_m < range_res_m

    # Doppler bin spacing matches 1 / (N_d * T_SRS) = 3.125 Hz up to float64 roundoff
    doppler_bin_hz = 1.0 / (rd["doppler_fft_size"] * ch["srs_period_s"])
    np.testing.assert_allclose(doppler_bin_hz, 3.125, rtol=0.0, atol=1e-12)


def test_base_yaml_has_all_module_sections_and_no_null_radio_values(config_dir):
    base = load_yaml(config_dir / "base.yaml")

    assert {"run", "channel", "dsp", "tracker", "geofence", "eval"} <= set(base)
    for section in ("run", "channel"):
        assert all(v is not None for v in base[section].values())
    assert all(v is not None for v in base["dsp"]["range_doppler"].values())


def test_s1_cpi_count_and_doppler_nyquist_margin(config_dir):
    cfg = load_scenario("S1", config_dir)
    ch = cfg["channel"]

    # 60.0 s / 0.32 s = 187.5 -> 187 complete CPIs
    assert num_cpis(cfg) == 187

    # Worst-case bistatic Doppler |f_D| <= 2 * ||v|| / lambda must stay strictly below PRF/2 (200 Hz)
    wavelength_m = c / ch["carrier_hz"]
    nyquist_hz = 1.0 / (2.0 * ch["srs_period_s"])
    speed_mps = float(np.linalg.norm(cfg["scenario"]["uav"]["velocity_mps"]))
    max_bistatic_doppler_hz = 2.0 * speed_mps / wavelength_m
    assert 0.0 < max_bistatic_doppler_hz < nyquist_hz


def test_scenario_override_preserves_base_keys_without_mutating_base(config_dir):
    base_cfg = load_scenario("S1", config_dir)
    original_tones = base_cfg["channel"]["num_tones"]
    original_window = base_cfg["dsp"]["range_doppler"]["window"]

    # ADR 0001 commercial fallback (1584 tones) + rectangular window override
    overridden = deep_merge(
        base_cfg,
        {
            "channel": {"num_tones": 1584},
            "dsp": {"range_doppler": {"window": "rect"}},
        },
    )

    assert overridden["channel"]["num_tones"] == 1584
    assert overridden["dsp"]["range_doppler"]["window"] == "rect"
    # Non-overridden sibling keys stay intact and physically valid
    assert overridden["channel"]["srs_comb"] == 2
    assert overridden["channel"]["origin_wgs84"] == base_cfg["channel"]["origin_wgs84"]
    assert overridden["dsp"]["range_doppler"]["range_fft_size"] >= 1584
    assert (
        overridden["channel"]["num_tones"] * overridden["channel"]["tone_spacing_hz"]
        <= overridden["channel"]["bandwidth_hz"]
    )
    # Original config dict must remain unchanged
    assert base_cfg["channel"]["num_tones"] == original_tones
    assert base_cfg["dsp"]["range_doppler"]["window"] == original_window


@pytest.mark.parametrize(
    "override",
    [
        {"channel": {"srs_period_s": 5.0e-3}},
        {"channel": {"srs_per_cpi": 64}},
        {"run": {"cpi_ms": 500}},
    ],
)
def test_mismatched_cpi_override_raises_value_error(config_dir, override):
    cfg = deep_merge(load_scenario("S1", config_dir), override)
    with pytest.raises(ValueError, match="cpi_ms"):
        cpi_duration_s(cfg)


def test_load_scenario_rejects_unknown_scenario_name(config_dir):
    with pytest.raises(FileNotFoundError):
        load_scenario("S99", config_dir)


def test_minimal_scenario_inherits_all_base_parameters(config_dir, tmp_path):
    scenarios_dir = tmp_path / "scenarios"
    scenarios_dir.mkdir()
    shutil.copy2(config_dir / "base.yaml", tmp_path / "base.yaml")
    (scenarios_dir / "MIN.yaml").write_text('scenario:\n  name: "Minimal"\n', encoding="utf-8")

    cfg = load_scenario("MIN", tmp_path)

    assert cfg["scenario"]["id"] == "MIN"
    assert cfg["channel"]["num_tones"] == 1632
    assert cfg["dsp"]["range_doppler"]["range_fft_size"] == 4096
    np.testing.assert_allclose(cpi_duration_s(cfg), 0.32, rtol=0.0, atol=1e-12)
