"""Physical consistency checks for shared parameters in ``config/base.yaml`` (#11)."""

from __future__ import annotations

import numpy as np
import pytest
from scipy.constants import c

from airguard.io.config import load_scenario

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
