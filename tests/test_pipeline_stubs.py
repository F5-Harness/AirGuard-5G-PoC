"""Pipeline nối 4 bước: đúng hợp đồng dữ liệu, tái hiện được theo seed.

Hai nhóm test:

* Test hợp đồng (không ghim bước nào): chạy với các bước mà ``pipeline.py`` đang import,
  chỉ kiểm kiểu dữ liệu và tính tái hiện. Phải vẫn xanh khi thay hàm giả bằng hàm thật.
* Test dùng fixture ``stub_steps``: ghim cả 4 bước về ``airguard.stubs`` để kiểm luồng
  dữ liệu với kết quả biết trước, không phụ thuộc ``pipeline.py`` đang nối hàm nào.
"""

import numpy as np
import pytest

from airguard import pipeline, stubs
from airguard.pipeline import RunResult, run
from airguard.types import ALERT_LEVELS, Alert, Detection, Track

N_UE, N_ANT, N_TONE, N_SRS = 2, 2, 16, 8  # khớp SMALL_RUN_OVERRIDES trong conftest
N_CPI = 3
STEPS = ("simulate", "detect", "track", "assess")


@pytest.fixture
def stub_steps(monkeypatch):
    """Ghim 4 bước của pipeline về hàm khung, dù ``pipeline.py`` đang import hàm nào."""
    for name in STEPS:
        monkeypatch.setattr(pipeline, name, getattr(stubs, name))


def test_simulate_stub_shape_and_dtype_follow_config(small_cfg):
    h = stubs.simulate(small_cfg, np.random.default_rng(7))
    assert h.shape == (N_UE, N_ANT, N_TONE, N_SRS)
    assert np.iscomplexobj(h)


def test_simulate_stub_noise_has_unit_power(small_cfg):
    h = stubs.simulate(small_cfg, np.random.default_rng(7))
    # Nhiễu CN(0, 1): E|h|² = 1. Với 512 mẫu, độ lệch chuẩn của trung bình là 1/√512 ≈ 0.044;
    # atol 0.2 ≈ 4.5 lần độ lệch chuẩn.
    np.testing.assert_allclose(np.mean(np.abs(h) ** 2), 1.0, atol=0.2)


def test_detect_stub_rejects_h_without_four_axes(small_cfg):
    with pytest.raises(ValueError, match=r"\(U, N, K, M\)"):
        stubs.detect(np.zeros((2, 16, 8), dtype=complex), small_cfg, cpi=0)


def test_run_returns_contract_types_for_every_step(small_cfg):
    result = run(small_cfg)

    assert isinstance(result, RunResult)
    assert result.scenario_id == "S1"
    assert result.seed == small_cfg["run"]["seed"]
    assert result.n_cpi == N_CPI
    assert all(isinstance(d, Detection) for d in result.detections)
    assert all(isinstance(t, Track) for t in result.tracks)
    assert all(isinstance(a, Alert) for a in result.alerts)


def test_run_alerts_are_one_per_existing_track_at_end_of_its_cpi(small_cfg):
    result = run(small_cfg)

    assert result.alerts
    # Mỗi track tồn tại ở một CPI có đúng một Alert; không có Alert cho track không tồn tại.
    assert sorted((a.cpi, a.track_id) for a in result.alerts) == sorted(
        (tr.cpi, tr.track_id) for tr in result.tracks
    )
    # Alert.t là cuối CPI của chính nó: (cpi + 1) × 0,32 s; chỉ có sai số làm tròn.
    np.testing.assert_allclose(
        [a.t for a in result.alerts], [(a.cpi + 1) * 0.32 for a in result.alerts], atol=1e-12
    )


def test_assess_stub_measures_horizontal_distance_to_its_point_zone(small_cfg):
    tracks = [
        Track(track_id=0, cpi=0, x=0.0, y=0.0, z=120.0, vx=0.0, vy=0.0, vz=0.0),
        Track(track_id=1, cpi=0, x=3.0, y=4.0, z=120.0, vx=0.0, vy=0.0, vz=0.0),
    ]
    alerts = stubs.assess(tracks, small_cfg)
    # Vùng giả là điểm gốc ENU: khoảng cách ngang √(3² + 4²) = 5 m, bỏ qua độ cao.
    assert [(a.distance_m, a.level) for a in alerts] == [(0.0, "khan"), (5.0, "theo_doi")]


@pytest.mark.usefixtures("stub_steps")
def test_run_produces_one_detection_per_ue_per_cpi(small_cfg):
    result = run(small_cfg)

    pairs = [(d.cpi, d.ue_id) for d in result.detections]
    assert pairs == [(c, u) for c in range(N_CPI) for u in range(N_UE)]
    # Stub detect lấy công suất trung bình của nhiễu CN(0, 1) trên 256 mẫu mỗi UE:
    # độ lệch chuẩn ≈ 1/√256 = 0.0625 (≈ 0.27 dB); atol 1.2 dB ≈ 4.5 lần.
    np.testing.assert_allclose([d.power_db for d in result.detections], 0.0, atol=1.2)


@pytest.mark.usefixtures("stub_steps")
def test_run_alerts_follow_tracks_at_end_of_each_cpi(small_cfg):
    result = run(small_cfg)

    assert [t.cpi for t in result.tracks] == list(range(N_CPI))
    assert all(a.level in ALERT_LEVELS for a in result.alerts)
    # Alert.t là cuối CPI: (cpi + 1) × 0.32 s; chỉ có sai số làm tròn.
    np.testing.assert_allclose(
        [a.t for a in result.alerts], [(c + 1) * 0.32 for c in range(N_CPI)], atol=1e-12
    )


@pytest.fixture
def recorded_simulate(monkeypatch, stub_steps):
    """Thay ``pipeline.simulate`` bằng hàm khung có ghi lại ``t_start`` và H của từng lần gọi."""
    calls = []

    def recording(cfg, rng, t_start=0.0):
        h = stubs.simulate(cfg, rng, t_start)
        calls.append((t_start, h))
        return h

    monkeypatch.setattr(pipeline, "simulate", recording)
    return calls


def test_run_passes_start_time_of_each_cpi_to_simulate(small_cfg, recorded_simulate):
    run(small_cfg)
    # CPI k bắt đầu tại k × 0,32 s; chỉ có sai số làm tròn của một phép nhân.
    np.testing.assert_allclose([t for t, _ in recorded_simulate], [0.0, 0.32, 0.64], atol=1e-12)


def test_run_cpi_k_is_reproducible_from_its_child_generator(small_cfg, recorded_simulate):
    run(small_cfg)
    children = np.random.default_rng(small_cfg["run"]["seed"]).spawn(N_CPI)
    for k, (t_start, h) in enumerate(recorded_simulate):
        np.testing.assert_array_equal(h, stubs.simulate(small_cfg, children[k], t_start))


def test_run_shorter_than_one_cpi_raises(small_cfg):
    cfg = {**small_cfg, "scenario": {**small_cfg["scenario"], "duration_s": 0.31}}
    with pytest.raises(ValueError, match="duration_s"):
        run(cfg)


def test_run_same_seed_gives_identical_result(small_cfg):
    assert run(small_cfg) == run(small_cfg)


@pytest.mark.usefixtures("stub_steps")
def test_run_different_rng_changes_detections(small_cfg):
    a = run(small_cfg, rng=np.random.default_rng(1))
    b = run(small_cfg, rng=np.random.default_rng(2))
    assert a.seed is None
    assert a.detections != b.detections
