"""Kiểm thử khói ``airguard.eval.smoke`` (#2): chạy pipeline ngắn, phải thấy mục tiêu.

Cấu hình test dựng hình học có số tròn (gNB ở gốc ENU) để tính tay giá trị đúng:
UAV đi qua ``[300, 0, 400]`` đúng giữa CPI 0 (t = 0,16 s), bay về phía tây 5 m/s.

* gNB cách UAV 500 m; ``rdot`` phía gNB = ``(300 · -5) / 500 = -3`` m/s.
* UE0 ở ``[300, -300, 400]``: cách UAV 300 m theo trục bắc, vuông góc với vận tốc, nên
  ``r_bi = 800`` m, ``rdot_bi = -3`` m/s.
* UE1 ở ``[-600, 0, 400]``: cách UAV 900 m trên trục đông-tây, nên ``r_bi = 1400`` m,
  ``rdot_bi = -3 - 5 = -8`` m/s.
"""

import json
from typing import Any

import numpy as np
import pytest
import yaml
from scipy.constants import c

from airguard import pipeline
from airguard.eval import smoke
from airguard.io.config import deep_merge, load_scenario
from airguard.types import Detection, Track

CARRIER_HZ = 3.75e9
SRS_PERIOD_S = 2.5e-3
LAMBDA_M = c / CARRIER_HZ
RDOT_SPAN_MPS = LAMBDA_M / SRS_PERIOD_S  # λ · prf ≈ 32 m/s: chu kỳ nhập nhằng của rdot_bi
N_CPI, N_UE = 10, 2  # 3,2 s / 0,32 s
R_TOL_M, RDOT_TOL_MPS = 9.0, 0.5
MAX_FALSE_PER_PAIR = 2.0

SMOKE_OVERRIDES: dict[str, Any] = {
    "run": {"cpi_ms": 320},
    "scenario": {
        "duration_s": 60.0,
        "uav": {"start_m": [300.8, 0.0, 400.0], "velocity_mps": [-5.0, 0.0, 0.0]},
    },
    "channel": {
        "carrier_hz": CARRIER_HZ,
        "srs_period_s": SRS_PERIOD_S,
        "srs_per_cpi": 128,  # 128 × 2,5 ms = 320 ms = run.cpi_ms
        "num_tones": 8,
        "gnb_antennas": 2,
        "antenna_axis": [0.0, 1.0, 0.0],
        "gnb_m": [0.0, 0.0, 0.0],
        "ues_m": [[300.0, -300.0, 400.0], [-600.0, 0.0, 400.0]],
    },
    "eval": {
        "smoke": {
            "duration_s": 3.2,
            "r_bi_tol_m": R_TOL_M,
            "rdot_bi_tol_mps": RDOT_TOL_MPS,
            "min_hit_ratio": 0.8,
            "max_false_per_pair": MAX_FALSE_PER_PAIR,
        }
    },
}


@pytest.fixture
def smoke_cfg(config_dir) -> dict[str, Any]:
    return deep_merge(load_scenario("S1", config_dir), SMOKE_OVERRIDES)


def _det(cpi: int, ue_id: int, r_bi: float, rdot_bi: float) -> Detection:
    return Detection(cpi=cpi, ue_id=ue_id, r_bi=r_bi, rdot_bi=rdot_bi, theta=0.0, power_db=20.0)


def _oracle(cfg: dict[str, Any], pairs=None) -> list[Detection]:
    """Phát hiện đặt đúng giá trị thật, cho các cặp ``(cpi, ue)`` trong ``pairs`` (mặc định: tất cả)."""
    r_true, rdot_true = smoke.truth_bistatic(cfg, N_CPI)
    if pairs is None:
        pairs = [(i, u) for i in range(N_CPI) for u in range(N_UE)]
    return [_det(i, u, float(r_true[i, u]), float(rdot_true[i, u])) for i, u in pairs]


# --- Giá trị đúng ------------------------------------------------------------------------


def test_truth_follows_uav_at_mid_cpi(smoke_cfg):
    r_true, rdot_true = smoke.truth_bistatic(smoke_cfg, N_CPI)

    assert r_true.shape == rdot_true.shape == (N_CPI, N_UE)
    np.testing.assert_allclose(r_true[0], [800.0, 1400.0], rtol=0, atol=1e-9)
    np.testing.assert_allclose(rdot_true[0], [-3.0, -8.0], rtol=0, atol=1e-12)
    # Giữa CPI 1 (t = 0,48 s) UAV ở x = 298,4 m.
    d_gnb = np.hypot(298.4, 400.0)
    expected_r1 = [d_gnb + np.hypot(1.6, 300.0), d_gnb + 898.4]
    np.testing.assert_allclose(r_true[1], expected_r1, rtol=0, atol=1e-9)


def test_truth_without_uav_raises(smoke_cfg):
    del smoke_cfg["scenario"]["uav"]
    with pytest.raises(ValueError, match=r"scenario\.uav"):
        smoke.truth_bistatic(smoke_cfg, N_CPI)


def test_truth_without_ue_raises(smoke_cfg):
    smoke_cfg["channel"]["ues_m"] = []
    with pytest.raises(ValueError, match=r"channel\.ues_m"):
        smoke.truth_bistatic(smoke_cfg, N_CPI)


# --- Chấm điểm phát hiện -----------------------------------------------------------------


def test_oracle_detections_hit_every_pair(smoke_cfg):
    score = smoke.score(_oracle(smoke_cfg), smoke_cfg, N_CPI)

    assert score.hits.shape == (N_CPI, N_UE)
    assert score.hits.all()
    assert score.hit_ratio == 1.0
    assert score.n_detections == N_CPI * N_UE
    assert score.n_false == 0
    assert score.passed


def test_stub_like_detections_at_origin_miss(smoke_cfg):
    dets = [_det(i, u, 0.0, 0.0) for i in range(N_CPI) for u in range(N_UE)]
    score = smoke.score(dets, smoke_cfg, N_CPI)

    assert not score.hits.any()
    assert score.hit_ratio == 0.0
    assert score.n_false == len(dets)
    assert not score.passed


def test_no_detection_fails_without_error(smoke_cfg):
    score = smoke.score([], smoke_cfg, N_CPI)
    assert score.hit_ratio == 0.0
    assert score.n_detections == score.n_false == 0
    assert not score.passed


@pytest.mark.parametrize(
    ("dr", "drdot", "hit"),
    [
        (0.99 * R_TOL_M, 0.0, True),
        (-0.99 * R_TOL_M, 0.0, True),
        (1.01 * R_TOL_M, 0.0, False),
        (-1.01 * R_TOL_M, 0.0, False),
        (0.0, 0.99 * RDOT_TOL_MPS, True),
        (0.0, -0.99 * RDOT_TOL_MPS, True),
        (0.0, 1.01 * RDOT_TOL_MPS, False),
        (0.0, -1.01 * RDOT_TOL_MPS, False),
    ],
)
def test_hit_needs_both_errors_within_tolerance(smoke_cfg, dr, drdot, hit):
    r_true, rdot_true = smoke.truth_bistatic(smoke_cfg, N_CPI)
    det = _det(3, 1, float(r_true[3, 1] + dr), float(rdot_true[3, 1] + drdot))

    score = smoke.score([det], smoke_cfg, N_CPI)

    assert bool(score.hits[3, 1]) is hit
    assert score.hits.sum() == int(hit)
    assert score.n_false == int(not hit)


@pytest.mark.parametrize(
    ("periods", "hit"), [(1, True), (-1, True), (2, True), (0.5, False), (1.5, False)]
)
def test_doppler_aliased_by_whole_periods_still_hits(smoke_cfg, periods, hit):
    # FFT chậm thời gian chỉ đo rdot_bi theo modulo λ · prf: lệch số nguyên chu kỳ vẫn là trúng.
    r_true, rdot_true = smoke.truth_bistatic(smoke_cfg, N_CPI)
    det = _det(0, 0, float(r_true[0, 0]), float(rdot_true[0, 0] + periods * RDOT_SPAN_MPS))

    assert bool(smoke.score([det], smoke_cfg, N_CPI).hits[0, 0]) is hit


def test_flipped_doppler_sign_misses(smoke_cfg):
    # rdot_bi đúng là -3 và -8 m/s: đảo dấu thì lệch 6 và 16 m/s, xa ngưỡng 0,5 m/s.
    r_true, rdot_true = smoke.truth_bistatic(smoke_cfg, N_CPI)
    dets = [_det(0, u, float(r_true[0, u]), float(-rdot_true[0, u])) for u in range(N_UE)]

    score = smoke.score(dets, smoke_cfg, N_CPI)

    assert not score.hits.any()
    assert score.n_false == N_UE


def test_rdot_tolerance_must_be_below_half_ambiguity_span(smoke_cfg):
    # Ngưỡng ≥ λ · prf / 2 thì mọi giá trị rdot_bi đều khớp sau khi tính vòng.
    smoke_cfg["eval"]["smoke"]["rdot_bi_tol_mps"] = RDOT_SPAN_MPS / 2
    with pytest.raises(ValueError, match=r"eval\.smoke\.rdot_bi_tol_mps"):
        smoke.score([], smoke_cfg, N_CPI)


def test_detection_counts_only_for_its_own_ue(smoke_cfg):
    r_true, rdot_true = smoke.truth_bistatic(smoke_cfg, N_CPI)
    det = _det(0, 1, float(r_true[0, 0]), float(rdot_true[0, 0]))  # giá trị của UE0, gắn UE1

    score = smoke.score([det], smoke_cfg, N_CPI)

    assert not score.hits.any()
    assert score.n_false == 1


def test_false_detections_are_counted_but_do_not_hide_hits(smoke_cfg):
    dets = _oracle(smoke_cfg) + [_det(i, 0, 50.0, 0.0) for i in range(N_CPI)]

    score = smoke.score(dets, smoke_cfg, N_CPI)

    assert score.hits.all()
    assert score.n_detections == N_CPI * N_UE + N_CPI
    assert score.n_false == N_CPI
    assert score.false_per_pair == 0.5
    assert score.passed


@pytest.mark.parametrize(("n_false_per_pair", "passed"), [(2, True), (3, False)])
def test_flood_of_false_detections_fails(smoke_cfg, n_false_per_pair, passed):
    # Bộ dò báo gần như mọi ô vẫn trúng UAV; max_false_per_pair = 2 chặn trường hợp đó.
    pairs = [(i, u) for i in range(N_CPI) for u in range(N_UE)]
    flood = [_det(i, u, 50.0 + 20.0 * k, 0.0) for i, u in pairs for k in range(n_false_per_pair)]

    score = smoke.score(_oracle(smoke_cfg) + flood, smoke_cfg, N_CPI)

    assert score.hit_ratio == 1.0
    assert score.false_per_pair == n_false_per_pair
    assert score.passed is passed


def test_zero_max_false_per_pair_requires_clean_output(smoke_cfg):
    smoke_cfg["eval"]["smoke"]["max_false_per_pair"] = 0
    assert smoke.score(_oracle(smoke_cfg), smoke_cfg, N_CPI).passed
    extra = [_det(0, 0, 50.0, 0.0)]
    assert not smoke.score(_oracle(smoke_cfg) + extra, smoke_cfg, N_CPI).passed


def test_hit_ratio_per_ue(smoke_cfg):
    pairs = [(i, 0) for i in range(N_CPI)] + [(i, 1) for i in range(N_CPI // 2)]
    score = smoke.score(_oracle(smoke_cfg, pairs), smoke_cfg, N_CPI)

    np.testing.assert_allclose(score.hit_ratio_per_ue, [1.0, 0.5])
    assert score.hit_ratio == 0.75


@pytest.mark.parametrize(("n_hit", "passed"), [(16, True), (15, False)])
def test_pass_threshold_is_min_hit_ratio_inclusive(smoke_cfg, n_hit, passed):
    # 20 cặp (CPI, UE); min_hit_ratio = 0,8 nghĩa là cần ít nhất 16 cặp trúng.
    pairs = [(i, u) for i in range(N_CPI) for u in range(N_UE)][:n_hit]
    score = smoke.score(_oracle(smoke_cfg, pairs), smoke_cfg, N_CPI)

    assert score.hit_ratio == n_hit / (N_CPI * N_UE)
    assert score.passed is passed


@pytest.mark.parametrize(("cpi", "ue_id"), [(N_CPI, 0), (0, N_UE)])
def test_detection_outside_the_run_raises(smoke_cfg, cpi, ue_id):
    with pytest.raises(ValueError, match="ngoài"):
        smoke.score([_det(cpi, ue_id, 800.0, -3.0)], smoke_cfg, N_CPI)


# --- Cấu hình ----------------------------------------------------------------------------


def test_shorten_uses_smoke_duration_without_touching_input(smoke_cfg):
    short = smoke.shorten(smoke_cfg)

    assert short["scenario"]["duration_s"] == 3.2
    assert smoke_cfg["scenario"]["duration_s"] == 60.0


def test_smoke_longer_than_scenario_raises(smoke_cfg):
    smoke_cfg["scenario"]["duration_s"] = 2.0
    with pytest.raises(ValueError, match=r"eval\.smoke\.duration_s"):
        smoke.shorten(smoke_cfg)


def test_scenario_without_duration_raises(smoke_cfg):
    del smoke_cfg["scenario"]["duration_s"]
    with pytest.raises(ValueError, match=r"scenario\.duration_s"):
        smoke.shorten(smoke_cfg)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("duration_s", 0.0),
        ("r_bi_tol_m", 0.0),
        ("r_bi_tol_m", -1.0),
        ("r_bi_tol_m", float("nan")),
        ("rdot_bi_tol_mps", float("inf")),
        ("min_hit_ratio", 0.0),
        ("min_hit_ratio", 1.1),
        ("min_hit_ratio", True),
        ("r_bi_tol_m", "9"),
        ("max_false_per_pair", -1.0),
        ("max_false_per_pair", float("nan")),
    ],
)
def test_invalid_smoke_setting_raises(smoke_cfg, key, value):
    smoke_cfg["eval"]["smoke"][key] = value
    with pytest.raises(ValueError, match=rf"eval\.smoke\.{key}"):
        smoke.smoke_settings(smoke_cfg)


@pytest.mark.parametrize(
    "key", ["duration_s", "r_bi_tol_m", "rdot_bi_tol_mps", "min_hit_ratio", "max_false_per_pair"]
)
def test_missing_smoke_setting_raises(smoke_cfg, key):
    del smoke_cfg["eval"]["smoke"][key]
    with pytest.raises(ValueError, match=rf"eval\.smoke\.{key}"):
        smoke.smoke_settings(smoke_cfg)


def test_base_config_has_valid_smoke_settings(config_dir):
    settings = smoke.smoke_settings(load_scenario("S1", config_dir))
    assert set(settings) == {
        "duration_s",
        "r_bi_tol_m",
        "rdot_bi_tol_mps",
        "min_hit_ratio",
        "max_false_per_pair",
    }


# --- Dòng lệnh ---------------------------------------------------------------------------


@pytest.fixture
def smoke_config_dir(tmp_path, smoke_cfg):
    """Thư mục cấu hình chứa ``smoke_cfg`` làm base và kịch bản S1 rỗng."""
    (tmp_path / "scenarios").mkdir()
    base = {k: v for k, v in smoke_cfg.items() if k != "scenario"}
    base["scenario"] = {k: v for k, v in smoke_cfg["scenario"].items() if k != "id"}
    (tmp_path / "base.yaml").write_text(yaml.safe_dump(base), encoding="utf-8")
    (tmp_path / "scenarios" / "S1.yaml").write_text("scenario: {id: S1}\n", encoding="utf-8")
    return tmp_path


@pytest.fixture
def fake_steps(monkeypatch):
    """Thay 4 bước của pipeline bằng hàm giả của test, không phụ thuộc mô-đun nào đã nối.

    Kênh toàn 0 cho nhanh; ``detect`` báo mỗi UE một đỉnh ở ``r_bi = rdot_bi = 0`` (như hàm
    khung); ``track`` cho một track mỗi CPI có phát hiện; ``assess`` không cảnh báo gì.
    """

    def simulate(cfg, rng, t_start=0.0):
        ch = cfg["channel"]
        shape = (len(ch["ues_m"]), ch["gnb_antennas"], ch["num_tones"], ch["srs_per_cpi"])
        return np.zeros(shape, dtype=complex)

    def detect(h, cfg, cpi):
        return [_det(cpi, u, 0.0, 0.0) for u in range(h.shape[0])]

    def track(detections, cfg):
        cpis = sorted({d.cpi for d in detections})
        return [Track(track_id=0, cpi=i, x=0.0, y=0.0, z=0.0, vx=0.0, vy=0.0, vz=0.0) for i in cpis]

    def assess(tracks, cfg):
        return []

    for name, fn in {
        "simulate": simulate,
        "detect": detect,
        "track": track,
        "assess": assess,
    }.items():
        monkeypatch.setattr(pipeline, name, fn)


def _report(capsys) -> dict[str, Any]:
    report = json.loads(capsys.readouterr().out)
    elapsed_s = report.pop("elapsed_s")
    assert isinstance(elapsed_s, float) and elapsed_s >= 0.0
    return report


def test_cli_fails_with_detector_off_target(smoke_config_dir, fake_steps, capsys):
    code = smoke.main(["--scenario", "S1", "--seed", "7", "--config-dir", str(smoke_config_dir)])

    report = _report(capsys)
    assert code == 1
    assert report["passed"] is False
    assert report["hit_ratio"] == 0.0
    assert report["n_cpi"] == N_CPI


def test_cli_passes_with_detector_on_target(smoke_config_dir, fake_steps, monkeypatch, capsys):
    def oracle_detect(h, cfg, cpi):
        r_true, rdot_true = smoke.truth_bistatic(cfg, cpi + 1)
        return [_det(cpi, u, float(r_true[cpi, u]), float(rdot_true[cpi, u])) for u in range(N_UE)]

    monkeypatch.setattr(pipeline, "detect", oracle_detect)

    code = smoke.main(["--scenario", "S1", "--seed", "11", "--config-dir", str(smoke_config_dir)])

    report = _report(capsys)
    assert code == 0
    assert report == {
        "scenario": "S1",
        "seed": 11,
        "n_cpi": N_CPI,
        "n_ue": N_UE,
        "n_detections": N_CPI * N_UE,
        "n_hit": N_CPI * N_UE,
        "n_false": 0,
        "hit_ratio": 1.0,
        "hit_ratio_per_ue": [1.0, 1.0],
        "min_hit_ratio": 0.8,
        "false_per_pair": 0.0,
        "max_false_per_pair": MAX_FALSE_PER_PAIR,
        "n_tracks": N_CPI,
        "n_alerts": 0,
        "passed": True,
    }
