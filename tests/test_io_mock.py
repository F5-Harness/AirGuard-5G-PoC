"""Mock run cho giao diện (airguard.io.mock): schema khớp types.py, số liệu khớp hình học."""

import dataclasses
import json

import numpy as np
import pytest
from scipy.constants import c

from airguard.io.config import cpi_duration_s, deep_merge
from airguard.io.mock import (
    SCHEMA_VERSION,
    TABLES,
    bistatic_measurements,
    build_mock_run,
    load_mock_config,
    main,
    wrap_doppler_hz,
    zone_distance_m,
)
from airguard.types import ALERT_LEVELS, Alert, Detection, Track

SEED = 7


@pytest.fixture(scope="module")
def mock_cfg(request):
    return load_mock_config(request.config.rootpath / "config")


@pytest.fixture(scope="module")
def mock_run(mock_cfg):
    return build_mock_run(mock_cfg, SEED)


def _true_r_bi(cfg, target_id, t_s, ue_id):
    """Quãng đường hai trạm (m) tính độc lập từ cấu hình: |p − UE| + |p − gNB|."""
    tg = cfg["scenario"]["targets"][target_id]
    p = np.asarray(tg["start_m"]) + t_s * np.asarray(tg["velocity_mps"])
    ue = np.asarray(cfg["channel"]["ues_m"][ue_id])
    gnb = np.asarray(cfg["channel"]["gnb_m"])
    return np.linalg.norm(p - ue) + np.linalg.norm(p - gnb)


def test_mock_config_cpi_matches_base_run_cpi_ms(mock_cfg):
    # 128 × 2,5 ms; cpi_duration_s báo lỗi nếu lệch run.cpi_ms của base.yaml.
    np.testing.assert_allclose(cpi_duration_s(mock_cfg), 0.32, atol=1e-12)


@pytest.mark.parametrize(
    ("table", "cls"), [("detections", Detection), ("tracks", Track), ("alerts", Alert)]
)
def test_rows_have_contract_fields_and_rebuild_as_types(mock_run, table, cls):
    fields = [f.name for f in dataclasses.fields(cls)]
    rows = mock_run[table]
    assert rows
    assert all(list(row) == fields for row in rows)
    for row in rows:
        cls(**row)  # báo ValueError nếu giá trị sai hợp đồng


def test_truth_is_straight_line_sampled_at_cpi_end(mock_cfg, mock_run):
    tg = mock_cfg["scenario"]["targets"][0]
    rows = [r for r in mock_run["truth"] if r["target_id"] == 0]
    t = np.array([r["t"] for r in rows])
    xyz = np.array([[r["x"], r["y"], r["z"]] for r in rows])
    np.testing.assert_allclose(t, (np.arange(len(rows)) + 1) * 0.32, atol=1e-4)
    # Dữ liệu làm tròn 4 chữ số thập phân: sai lệch ≤ 5e-5 m.
    np.testing.assert_allclose(
        xyz, np.asarray(tg["start_m"]) + t[:, None] * np.asarray(tg["velocity_mps"]), atol=1e-4
    )


def test_alerts_cover_all_levels_and_far_target_stays_theo_doi(mock_run):
    assert {a["level"] for a in mock_run["alerts"]} == set(ALERT_LEVELS)
    assert {a["level"] for a in mock_run["alerts"] if a["track_id"] == 1} == {"theo_doi"}


def test_first_khan_alert_near_theoretical_zone_entry(mock_cfg, mock_run):
    tg = mock_cfg["scenario"]["targets"][0]
    east_max = mock_cfg["mock"]["zone"]["east_m"][1]
    entry_s = (tg["start_m"][0] - east_max) / -tg["velocity_mps"][0]  # (600 − 300) / 7 ≈ 42,86 s
    first_khan = min(
        a["t"] for a in mock_run["alerts"] if a["track_id"] == 0 and a["level"] == "khan"
    )
    # Nhiễu vị trí 5 m ở 7 m/s ≈ 0,7 s; cửa sổ ±3 s ≈ 4 lần độ lệch chuẩn.
    assert abs(first_khan - entry_s) <= 3.0


def _expected_detection(cfg, target_id, t_s, ue_id, dt=1e-3):
    """``(r_bi, rdot_bi, theta)`` đúng, tính độc lập với mock.py.

    ``rdot_bi`` lấy bằng sai phân trung tâm của ``r_bi``; ``theta`` theo quy ước của
    ``Detection``: sin θ = (p − gNB)·trục / (|p − gNB|·|trục|).
    """
    r = _true_r_bi(cfg, target_id, t_s, ue_id)
    r_next = _true_r_bi(cfg, target_id, t_s + dt, ue_id)
    r_prev = _true_r_bi(cfg, target_id, t_s - dt, ue_id)
    tg = cfg["scenario"]["targets"][target_id]
    offset = (
        np.asarray(tg["start_m"]) + t_s * np.asarray(tg["velocity_mps"]) - cfg["channel"]["gnb_m"]
    )
    axis = np.asarray(cfg["channel"]["antenna_axis"])
    theta = np.arcsin(offset @ axis / (np.linalg.norm(offset) * np.linalg.norm(axis)))
    return r, (r_next - r_prev) / (2 * dt), theta


def test_detections_match_independent_geometry_at_mid_cpi(mock_cfg, mock_run):
    n_targets = len(mock_cfg["scenario"]["targets"])
    errors = {}
    for d in mock_run["detections"]:
        t_mid = (d["cpi"] + 0.5) * 0.32
        candidates = [
            (p, *_expected_detection(mock_cfg, p, t_mid, d["ue_id"])) for p in range(n_targets)
        ]
        # Ghép với mục tiêu có r_bi gần nhất: hai mục tiêu luôn cách nhau > 180 m, nhiễu chỉ 3 m.
        p, r, rdot, theta = min(candidates, key=lambda e: abs(e[1] - d["r_bi"]))
        errors.setdefault((p, d["ue_id"]), []).append(
            (d["r_bi"] - r, d["rdot_bi"] - rdot, d["theta"] - theta)
        )
    sigma = np.array([3.0, 0.3, 0.01])  # mock.noise: r_bi (m), rdot_bi (m/s), theta (rad)
    assert len(errors) == n_targets * len(mock_cfg["channel"]["ues_m"])
    for err in map(np.array, errors.values()):
        # Từng phát hiện: trong 5 lần độ lệch chuẩn.
        np.testing.assert_array_less(np.abs(err).max(axis=0), 5 * sigma)
        # Trung bình mỗi cặp (mục tiêu, UE): trong 5σ/√n. Bắt lệch thời điểm tham chiếu:
        # đo ở cuối CPI thay vì giữa CPI làm r_bi của mục tiêu 0 lệch khoảng −2,4 m, ngưỡng 1,1 m.
        np.testing.assert_array_less(np.abs(err.mean(axis=0)), 5 * sigma / np.sqrt(len(err)))


def test_detection_power_is_target_power_plus_noise(mock_cfg, mock_run):
    power = np.array([d["power_db"] for d in mock_run["detections"]])
    # Nhiễu power_db 1 dB: ±5 dB = 5 lần độ lệch chuẩn.
    np.testing.assert_allclose(power, mock_cfg["mock"]["target_power_db"], atol=5.0)


def test_tracks_follow_truth_within_noise(mock_run):
    truth = {(r["cpi"], r["target_id"]): r for r in mock_run["truth"]}
    pos_err, vel_err = [], []
    for tr in mock_run["tracks"]:
        ref = truth[(tr["cpi"], tr["track_id"])]
        pos_err.append([tr[k] - ref[k] for k in ("x", "y", "z")])
        vel_err.append([tr[k] - ref[k] for k in ("vx", "vy", "vz")])
    # 5 lần độ lệch chuẩn: vị trí 5 m → 25 m; vận tốc 0,5 m/s → 2,5 m/s.
    assert np.abs(pos_err).max() <= 25.0
    assert np.abs(vel_err).max() <= 2.5


def test_alerts_equal_levels_recomputed_from_tracks_json_and_meta(mock_run):
    meta = mock_run["meta"]
    # Vùng mock là chữ nhật song song trục ENU: biên lấy từ min/max của đa giác.
    (e0, n0), (e1, n1) = (
        np.min(meta["zones"][0]["polygon_m"], 0),
        np.max(meta["zones"][0]["polygon_m"], 0),
    )
    expected = {}
    for tr in mock_run["tracks"]:
        dx = max(e0 - tr["x"], tr["x"] - e1, 0.0)
        dy = max(n0 - tr["y"], tr["y"] - n1, 0.0)
        d = float(np.hypot(dx, dy))
        level = "khan" if d == 0.0 else "canh_bao" if d <= meta["warn_distance_m"] else "theo_doi"
        expected[(tr["cpi"], tr["track_id"])] = level
    got = {
        (round(a["t"] / meta["cpi_s"]) - 1, a["track_id"]): a["level"] for a in mock_run["alerts"]
    }
    assert got == expected


def test_rd_maps_have_axes_matching_power_shape(mock_run):
    for kind in ("rd_raw", "rd_svd"):
        for m in mock_run[kind]:
            power = np.asarray(m["power_db"])
            assert power.shape == (len(m["doppler_hz"]), len(m["range_m"])) == (128, 250)
            # prf = 1 / 2,5 ms = 400 Hz, 128 ô: từ −200 Hz, bước 3,125 Hz.
            np.testing.assert_allclose(m["doppler_hz"][:2], [-200.0, -196.875])
            # Bản đồ đo trên cả CPI: thời điểm tham chiếu là giữa CPI (làm tròn 4 chữ số).
            np.testing.assert_allclose(m["t"], (m["cpi"] + 0.5) * 0.32, atol=1e-4)


@pytest.mark.parametrize(
    "rd_override",
    [
        {"range_bin_m": 0.0},
        {"range_bin_m": 3000.0},
        {"range_bin_m": 7.0},  # 2000 / 7 không nguyên
        {"peak_width_bins": 0.0},
    ],
)
def test_invalid_rd_settings_raise(mock_cfg, rd_override):
    cfg = deep_merge(mock_cfg, {"mock": {"rd": rd_override}})
    with pytest.raises(ValueError, match=r"mock\.rd"):
        build_mock_run(cfg, SEED)


def test_rd_svd_peaks_sit_at_true_range_and_doppler(mock_cfg, mock_run):
    wavelength_m = c / mock_cfg["channel"]["carrier_hz"]
    target_db = mock_cfg["mock"]["target_power_db"]
    dt = 1e-3
    for m in mock_run["rd_svd"]:
        r_axis, f_axis = np.asarray(m["range_m"]), np.asarray(m["doppler_hz"])
        power = np.asarray(m["power_db"])
        for p in range(2):
            r0 = _true_r_bi(mock_cfg, p, m["t"], m["ue_id"])
            # rdot_bi bằng sai phân trung tâm, độc lập với công thức giải tích trong mock.py.
            rdot = (
                _true_r_bi(mock_cfg, p, m["t"] + dt, m["ue_id"])
                - _true_r_bi(mock_cfg, p, m["t"] - dt, m["ue_id"])
            ) / (2 * dt)
            f0 = wrap_doppler_hz(np.array(-rdot / wavelength_m), 400.0)
            i = np.argmin(np.abs(wrap_doppler_hz(f_axis - f0, 400.0)))
            j = np.argmin(np.abs(r_axis - r0))
            # Ô gần nhất lệch tâm đỉnh ≤ nửa ô mỗi chiều: suy hao ≤ 1,1 dB; chừa 3 dB.
            assert power[i, j] >= target_db - 3.0, (m["cpi"], m["ue_id"], p)


def test_rd_raw_has_direct_path_at_zero_doppler_and_svd_does_not(mock_cfg, mock_run):
    gnb = np.asarray(mock_cfg["channel"]["gnb_m"])
    direct_db = mock_cfg["mock"]["rd"]["direct_db"]
    for raw, svd in zip(mock_run["rd_raw"], mock_run["rd_svd"], strict=True):
        baseline = np.linalg.norm(gnb - np.asarray(mock_cfg["channel"]["ues_m"][raw["ue_id"]]))
        i = int(np.argmin(np.abs(np.asarray(raw["doppler_hz"]))))
        j = int(np.argmin(np.abs(np.asarray(raw["range_m"]) - baseline)))
        assert raw["power_db"][i][j] >= direct_db - 2.0
        # Chỉ còn nhiễu mũ trung bình 1: vượt 10 dB có xác suất e^−10 ≈ 5e-5 mỗi ô.
        assert svd["power_db"][i][j] < 10.0


def test_same_seed_same_run_and_other_seed_differs(mock_cfg, mock_run):
    assert build_mock_run(mock_cfg, SEED) == mock_run
    assert build_mock_run(mock_cfg, SEED + 1)["tracks"] != mock_run["tracks"]


def test_zone_distance_is_zero_inside_and_euclidean_outside():
    zone = {"east_m": [-100.0, 300.0], "north_m": [-200.0, 200.0]}
    xy = np.array([[0.0, 0.0], [300.0, 200.0], [400.0, 300.0], [-130.0, 0.0]])
    np.testing.assert_allclose(zone_distance_m(xy, zone), [0.0, 0.0, np.hypot(100.0, 100.0), 30.0])


def test_zone_with_reversed_bounds_raises():
    with pytest.raises(ValueError, match=r"mock\.zone"):
        zone_distance_m(np.zeros((1, 2)), {"east_m": [300.0, -100.0], "north_m": [-200.0, 200.0]})


@pytest.mark.parametrize(
    ("f_hz", "wrapped"),
    [(0.0, 0.0), (173.2, 173.2), (250.0, -150.0), (-200.0, -200.0), (200.0, -200.0)],
)
def test_wrap_doppler_into_unambiguous_interval(f_hz, wrapped):
    np.testing.assert_allclose(wrap_doppler_hz(np.array(f_hz), 400.0), wrapped, atol=1e-9)


def test_rd_cpi_outside_run_raises(mock_cfg):
    cfg = deep_merge(mock_cfg, {"mock": {"rd": {"cpis": [0, 187]}}})
    with pytest.raises(ValueError, match=r"mock\.rd\.cpis"):
        build_mock_run(cfg, SEED)


def test_cli_writes_every_table_as_json(tmp_path, config_dir):
    assert main(["--out", str(tmp_path), "--config-dir", str(config_dir)]) == 0

    meta = json.loads((tmp_path / "meta.json").read_text(encoding="utf-8"))
    assert meta["schema_version"] == SCHEMA_VERSION
    assert meta["mock"] is True
    assert meta["files"] == {name: f"{name}.json" for name in TABLES}
    for name in TABLES:
        assert json.loads((tmp_path / f"{name}.json").read_text(encoding="utf-8"))


# --- bistatic_measurements: trường hợp biên (#70) ------------------------------------------

GNB_M = np.array([0.0, 0.0, 25.0])
UES_M = np.array([[-240.0, 0.0, 2.0], [0.0, -240.0, 2.0]])


@pytest.mark.parametrize("sign", [1.0, -1.0])
@pytest.mark.parametrize("scale", [0.1, 0.3, 0.7, 1.0, 3.0, 7.0, 13.0, 100.0, 333.3])
def test_bistatic_theta_on_antenna_axis_is_plus_minus_half_pi_not_nan(scale, sign):
    # Mục tiêu nằm trên trục dãy anten: sin(theta) = ±1 về lý thuyết; sai số làm tròn có thể
    # cho |sin(theta)| lớn hơn 1 vài ULP, và arcsin trả NaN nếu không xử lý.
    axis = np.array([1.0, 1.0, 1.0])
    pos = GNB_M + sign * scale * axis
    _, _, theta = bistatic_measurements(pos, np.zeros(3), UES_M, GNB_M, axis)
    assert np.isfinite(theta)
    np.testing.assert_allclose(theta, sign * np.pi / 2, rtol=0, atol=1e-6)


def test_bistatic_theta_off_axis_is_unchanged():
    # Góc 30° so với pháp tuyến của dãy anten (trục bắc): sin(theta) = 0,5.
    pos = GNB_M + np.array([np.sqrt(3.0), 1.0, 0.0]) * 100.0
    _, _, theta = bistatic_measurements(pos, np.zeros(3), UES_M, GNB_M, np.array([0.0, 1.0, 0.0]))
    np.testing.assert_allclose(theta, np.pi / 6, rtol=0, atol=1e-12)


@pytest.mark.parametrize(
    ("pos", "axis", "match"),
    [
        (GNB_M, np.array([0.0, 1.0, 0.0]), "gNB"),
        (UES_M[1], np.array([0.0, 1.0, 0.0]), "UE"),
        (np.array([300.0, 0.0, 100.0]), np.zeros(3), "antenna_axis"),
    ],
)
def test_bistatic_rejects_coincident_station_or_zero_axis(pos, axis, match):
    with pytest.raises(ValueError, match=match):
        bistatic_measurements(pos, np.zeros(3), UES_M, GNB_M, axis)
