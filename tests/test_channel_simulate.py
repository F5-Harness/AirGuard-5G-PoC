import numpy as np
import pytest
from scipy.constants import c

from airguard.channel.simulate import simulate, steering_vector
from airguard.io.config import load_scenario

OFF_AXIS_START = [600.0, 300.0, 120.0]
OFF_AXIS_VELOCITY = [-7.0, 0.0, 0.0]


@pytest.fixture
def cfg(config_dir):
    return load_scenario("S1", config_dir)


def range_doppler(h):
    num_tones, num_srs = h.shape[-2:]
    window = np.outer(np.hanning(num_tones), np.hanning(num_srs))
    return np.fft.fft(np.fft.ifft(h * window, axis=-2), axis=-1)


def range_cell(ch):
    return c / (ch["num_tones"] * ch["tone_spacing_hz"])


def echo_peak(spectrum):
    power = np.sum(np.abs(spectrum) ** 2, axis=0)
    num_srs = power.shape[-1]
    center = num_srs // 2
    shifted_power = np.fft.fftshift(power, axes=-1)
    shifted_power[:, center - 3 : center + 4] = 0
    range_bin, shifted_doppler_bin = np.unravel_index(shifted_power.argmax(), shifted_power.shape)
    return int(range_bin), int(shifted_doppler_bin) - center


def path_length(ue, point, gnb):
    return np.linalg.norm(np.subtract(point, ue)) + np.linalg.norm(np.subtract(point, gnb))


def uav_position(cfg, t):
    uav = cfg["scenario"]["uav"]
    return np.array(uav["start_m"]) + np.array(uav["velocity_mps"]) * t


def theory(cfg, t, ue_id):
    ch = cfg["channel"]
    ue, gnb = np.array(ch["ues_m"][ue_id]), np.array(ch["gnb_m"])
    velocity = np.array(cfg["scenario"]["uav"]["velocity_mps"])
    position = uav_position(cfg, t)
    from_ue, from_gnb = position - ue, position - gnb
    r1, r2 = np.linalg.norm(from_ue), np.linalg.norm(from_gnb)
    baseline = np.linalg.norm(gnb - ue)
    range_rate = velocity @ (from_ue / r1 + from_gnb / r2)
    center_hz = ch["carrier_hz"] + (ch["num_tones"] - 1) / 2 * ch["tone_spacing_hz"]
    return baseline, r1 + r2 - baseline, -range_rate * center_hz / c


def sin_theta(ch, point):
    offset = np.subtract(point, ch["gnb_m"])
    return offset[1] / np.linalg.norm(offset)


def assert_antenna_phase(values, expected_sin_theta, atol):
    step = values[1:] * np.conj(values[:-1])
    error = np.angle(step * np.exp(-1j * np.pi * expected_sin_theta))
    np.testing.assert_allclose(error, 0, atol=atol)


def test_simulate_shape_is_ue_antenna_tone_srs(cfg):
    assert simulate(cfg, np.random.default_rng(7)).shape == (2, 4, 1632, 128)


@pytest.mark.parametrize("ue_id", [0, 1])
@pytest.mark.parametrize("name", ["S1", "S2", "S3", "S4"])
@pytest.mark.parametrize("t_start", [0.0, 30.0, 59.0])
def test_simulate_echo_peak_matches_bistatic_range_and_doppler(config_dir, name, t_start, ue_id):
    cfg = load_scenario(name, config_dir)
    ch = cfg["channel"]
    num_srs, period = ch["srs_per_cpi"], ch["srs_period_s"]
    baseline, excess, doppler = theory(cfg, t_start + num_srs * period / 2, ue_id)

    h = simulate(cfg, np.random.default_rng(cfg["run"]["seed"]), t_start)
    range_bin, signed_doppler_bin = echo_peak(range_doppler(h[ue_id]))

    range_error = range_bin - (baseline + excess) / range_cell(ch)
    doppler_error = signed_doppler_bin - doppler * num_srs * period

    assert abs(range_error) <= 2
    assert abs(doppler_error) <= 1


@pytest.mark.parametrize("ue_id", [0, 1])
@pytest.mark.parametrize("t_start", [0.0, 30.0, 59.0])
def test_simulate_s1_doppler_stays_unaliased_and_positive_for_both_ues(cfg, ue_id, t_start):
    num_srs = cfg["channel"]["srs_per_cpi"]
    h = simulate(cfg, np.random.default_rng(cfg["run"]["seed"]), t_start)
    _, signed_doppler_bin = echo_peak(range_doppler(h[ue_id]))

    assert 0 < signed_doppler_bin <= num_srs // 2 - 5


def test_steering_vector_rejects_source_at_gnb_and_zero_axis(cfg):
    ch = cfg["channel"]
    with pytest.raises(ValueError, match="gnb_m"):
        steering_vector(ch, ch["gnb_m"])

    zero_axis_ch = {**ch, "antenna_axis": [0.0, 0.0, 0.0]}
    with pytest.raises(ValueError, match="antenna_axis"):
        steering_vector(zero_axis_ch, ch["ues_m"][0])

    # Nguồn thẳng hàng với antenna_axis không được sinh NaN do sai số dấu phẩy động.
    diag_ch = {**ch, "antenna_axis": [1.0, 1.0, 1.0]}
    gnb = np.asarray(ch["gnb_m"], dtype=float)
    for scale in (0.3, 0.7, 3.0, 7.0):
        vec = steering_vector(diag_ch, gnb + scale * np.array([1.0, 1.0, 1.0]))
        assert np.all(np.isfinite(vec))
        np.testing.assert_allclose(np.abs(vec), 1.0, rtol=1e-12)


@pytest.mark.parametrize("ue_id", [0, 1])
@pytest.mark.parametrize("side", [1, -1])
def test_simulate_echo_antenna_phase_matches_arrival_angle(cfg, ue_id, side):
    cfg["scenario"]["uav"]["start_m"] = np.multiply(OFF_AXIS_START, [1, side, 1]).tolist()
    cfg["scenario"]["uav"]["velocity_mps"] = OFF_AXIS_VELOCITY
    cfg["channel"]["snr_db"] = 30.0

    spectrum = range_doppler(simulate(cfg, np.random.default_rng(7))[ue_id])
    range_bin, doppler_bin = echo_peak(spectrum)

    expected = sin_theta(cfg["channel"], uav_position(cfg, 0.16))
    assert_antenna_phase(spectrum[:, range_bin, doppler_bin], expected, atol=0.01)


@pytest.mark.parametrize("ue_id", [0, 1])
def test_simulate_direct_path_peak_matches_baseline_and_ue_angle(cfg, ue_id):
    ch = cfg["channel"]
    ch["reflectors"] = []
    baseline, _, _ = theory(cfg, 0.0, ue_id)

    spectrum = range_doppler(simulate(cfg, np.random.default_rng(7))[ue_id])
    power = np.sum(np.abs(spectrum) ** 2, axis=0)
    range_bin, doppler_bin = np.unravel_index(power.argmax(), power.shape)

    assert abs(range_bin - baseline / range_cell(ch)) <= 1
    assert doppler_bin == 0
    assert_antenna_phase(spectrum[:, range_bin, 0], sin_theta(ch, ch["ues_m"][ue_id]), atol=0.01)


@pytest.mark.parametrize("ue_id", [0, 1])
@pytest.mark.parametrize("reflector_id", [0, 1, 2])
def test_simulate_reflector_is_static_at_its_range_and_angle(cfg, ue_id, reflector_id):
    ch = cfg["channel"]
    reflector = ch["reflectors"][reflector_id]
    ch.update(reflectors=[reflector], direct_to_echo_db=-300.0)

    spectrum = range_doppler(simulate(cfg, np.random.default_rng(7))[ue_id])
    power = np.sum(np.abs(spectrum) ** 2, axis=0)
    range_bin = power[:, 0].argmax()

    length = path_length(ch["ues_m"][ue_id], reflector["position_m"], ch["gnb_m"])
    assert abs(range_bin - length / range_cell(ch)) <= 1
    assert_antenna_phase(
        spectrum[:, range_bin, 0], sin_theta(ch, reflector["position_m"]), atol=0.01
    )


def test_simulate_static_power_matches_config(cfg):
    ch = cfg["channel"]
    ch.update(snr_db=40.0, direct_to_echo_db=-300.0)
    ch["reflectors"] = [{"position_m": [150.0, 200.0, 20.0], "to_echo_db": 30.0}]

    h = simulate(cfg, np.random.default_rng(7))

    np.testing.assert_allclose(np.mean(np.abs(h.mean(axis=-1)) ** 2), 1e7, rtol=0.02)


def test_simulate_noise_has_unit_power(cfg):
    cfg["channel"]["snr_db"] = -300.0

    h = simulate(cfg, np.random.default_rng(7))

    np.testing.assert_allclose(np.mean(np.abs(h) ** 2, axis=(-2, -1)), 1, rtol=0.02)


def test_simulate_mean_echo_power_matches_snr(cfg):
    cfg["channel"].update(
        num_tones=1, srs_per_cpi=1, snr_db=40.0, direct_to_echo_db=-300.0, reflectors=[]
    )
    rng = np.random.default_rng(7)

    power = [np.abs(simulate(cfg, rng)[:, 0, 0, 0]) ** 2 for _ in range(4000)]

    np.testing.assert_allclose(np.mean(power, axis=0), 1e4, rtol=0.1)


def test_simulate_same_seed_gives_same_result(cfg):
    first = simulate(cfg, np.random.default_rng(7))
    second = simulate(cfg, np.random.default_rng(7))
    other = simulate(cfg, np.random.default_rng(8))

    np.testing.assert_array_equal(first, second)
    assert not np.array_equal(first, other)
