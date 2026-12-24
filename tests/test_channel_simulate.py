import numpy as np
import pytest
from scipy.constants import c

from airguard.channel.simulate import simulate
from airguard.io.config import load_scenario


@pytest.fixture
def cfg(config_dir):
    return load_scenario("S1", config_dir)


def range_doppler_power(h):
    num_tones, num_srs = h.shape
    window = np.outer(np.hanning(num_tones), np.hanning(num_srs))
    return np.abs(np.fft.fft(np.fft.ifft(h * window, axis=0), axis=1)) ** 2


def range_cell(ch):
    return c / (ch["num_tones"] * ch["tone_spacing_hz"])


def theory(cfg, t):
    ch, uav = cfg["channel"], cfg["scenario"]["uav"]
    ue, gnb = np.array(ch["ues_m"][0]), np.array(ch["gnb_m"])
    velocity = np.array(uav["velocity_mps"])
    position = np.array(uav["start_m"]) + velocity * t
    from_ue, from_gnb = position - ue, position - gnb
    r1, r2 = np.linalg.norm(from_ue), np.linalg.norm(from_gnb)
    baseline = np.linalg.norm(gnb - ue)
    range_rate = velocity @ (from_ue / r1 + from_gnb / r2)
    return baseline, r1 + r2 - baseline, -range_rate * ch["carrier_hz"] / c


@pytest.mark.parametrize("name", ["S1"])
@pytest.mark.parametrize("t_start", [0.0, 30.0, 59.0])
def test_simulate_echo_peak_matches_bistatic_range_and_doppler(config_dir, name, t_start):
    cfg = load_scenario(name, config_dir)
    ch = cfg["channel"]
    num_srs, period = ch["srs_per_cpi"], ch["srs_period_s"]
    baseline, excess, doppler = theory(cfg, t_start + num_srs * period / 2)

    power = range_doppler_power(simulate(cfg, np.random.default_rng(cfg["run"]["seed"]), t_start))
    shifted_power = np.fft.fftshift(power, axes=1)
    center = num_srs // 2
    shifted_power[:, center - 3 : center + 4] = 0
    range_bin, shifted_doppler_bin = np.unravel_index(shifted_power.argmax(), shifted_power.shape)
    signed_doppler_bin = int(shifted_doppler_bin) - center

    range_error = range_bin - (baseline + excess) / range_cell(ch)
    doppler_error = signed_doppler_bin - doppler * num_srs * period

    assert abs(range_error) <= 2
    assert abs(doppler_error) <= 1


def test_simulate_direct_path_peak_is_at_baseline_and_zero_doppler(cfg):
    ch = cfg["channel"]
    baseline, _, _ = theory(cfg, 0.0)

    power = range_doppler_power(simulate(cfg, np.random.default_rng(7)))
    range_bin, doppler_bin = np.unravel_index(power.argmax(), power.shape)

    assert abs(range_bin - baseline / range_cell(ch)) <= 1
    assert doppler_bin == 0


def test_simulate_noise_has_unit_power(cfg):
    cfg["channel"]["snr_db"] = -300.0

    h = simulate(cfg, np.random.default_rng(7))

    np.testing.assert_allclose(np.mean(np.abs(h) ** 2), 1, rtol=0.02)


def test_simulate_mean_echo_power_matches_snr(cfg):
    cfg["channel"].update(num_tones=1, srs_per_cpi=1, snr_db=40.0, direct_to_echo_db=-300.0)
    rng = np.random.default_rng(7)

    power = [np.abs(simulate(cfg, rng)[0, 0]) ** 2 for _ in range(4000)]

    np.testing.assert_allclose(np.mean(power), 1e4, rtol=0.1)


def test_simulate_same_seed_gives_same_result(cfg):
    first = simulate(cfg, np.random.default_rng(7))
    second = simulate(cfg, np.random.default_rng(7))
    other = simulate(cfg, np.random.default_rng(8))

    assert first.shape == (cfg["channel"]["num_tones"], cfg["channel"]["srs_per_cpi"])
    np.testing.assert_array_equal(first, second)
    assert not np.array_equal(first, other)
