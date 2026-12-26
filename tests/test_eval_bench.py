import json

import numpy as np
import pytest

from airguard.eval import bench
from airguard.eval.bench import STAGES, main, run_bench, summarize


def test_summarize_known_values():
    stats = summarize([0.010, 0.020, 0.030, 0.040])

    assert stats.n == 4
    np.testing.assert_allclose(stats.median_ms, 25.0)
    np.testing.assert_allclose(stats.min_ms, 10.0)
    # Nội suy tuyến tính: vị trí 0.95 * 3 = 2.85 nằm giữa 30 và 40 ms.
    np.testing.assert_allclose(stats.p95_ms, 38.5)
    # Độ lệch chuẩn mẫu (ddof=1) của 10, 20, 30, 40 chia cho trung bình 25.
    np.testing.assert_allclose(stats.cv, np.sqrt(500 / 3) / 25)


@pytest.mark.parametrize("durations", [[], [0.01]])
def test_summarize_needs_two_samples(durations):
    with pytest.raises(ValueError, match="ít nhất 2"):
        summarize(durations)


@pytest.mark.parametrize("bad", [0.0, -0.01, np.nan])
def test_summarize_rejects_non_positive_durations(bad):
    with pytest.raises(ValueError, match="> 0"):
        summarize([0.01, bad])


def test_run_bench_reports_every_stage(small_cfg):
    stats, h_shape = run_bench(small_cfg, seed=7, repeats=3)

    assert tuple(stats) == STAGES
    for stage in stats.values():
        assert stage.n == 3
        assert 0 < stage.min_ms <= stage.median_ms <= stage.p95_ms
    assert h_shape == (2, 2, 16, 8)


def test_main_reports_shape_of_simulated_h_not_config(tmp_path, monkeypatch, config_dir):
    # Nếu simulate đổi shape mà config không đổi, bảng phải ghi shape thật của mảng đã đo.
    monkeypatch.setattr(bench, "git_commit", lambda: ("a" * 40, False))
    monkeypatch.setattr(
        bench, "simulate", lambda cfg, rng, t_start: np.ones((1, 2, 8, 4), dtype=complex)
    )
    out = tmp_path / "bench.json"

    main(["--repeats", "2", "--config-dir", str(config_dir), "--json", str(out)])

    assert json.loads(out.read_text(encoding="utf-8"))["h_shape"] == [1, 2, 8, 4]


def test_run_bench_rejects_single_repeat(small_cfg):
    with pytest.raises(ValueError, match="repeats"):
        run_bench(small_cfg, seed=7, repeats=1)


def test_main_prints_table_and_writes_json(tmp_path, capsys, config_dir):
    out = tmp_path / "nested" / "bench.json"

    code = main(
        [
            "--scenario",
            "S1",
            "--seed",
            "7",
            "--repeats",
            "2",
            "--config-dir",
            str(config_dir),
            "--json",
            str(out),
        ]
    )

    assert code == 0
    text = capsys.readouterr().out
    for stage in STAGES:
        assert f"| {stage} |" in text
    assert "seed 7" in text

    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["scenario"] == "S1"
    assert data["seed"] == 7
    assert data["repeats"] == 2
    assert data["h_shape"] == [2, 4, 1632, 128]
    assert len(data["commit"]) == 40
    assert isinstance(data["dirty"], bool)
    assert set(data["stages"]) == set(STAGES)
    assert data["stages"]["simulate"]["n"] == 2
    assert {"cpu", "logical_cpus", "numpy", "blas_threads"} <= set(data["machine"])


def test_main_requires_repeats(config_dir):
    with pytest.raises(SystemExit):
        main(["--scenario", "S1", "--config-dir", str(config_dir)])


def test_main_without_json_writes_nothing(tmp_path, monkeypatch, capsys, config_dir):
    monkeypatch.setattr(bench, "git_commit", lambda: ("a" * 40, False))
    monkeypatch.chdir(tmp_path)

    code = main(["--repeats", "2", "--config-dir", str(config_dir)])

    assert code == 0
    assert list(tmp_path.iterdir()) == []
    text = capsys.readouterr().out
    assert "commit aaaaaaa," in text
    assert "chưa commit" not in text


def test_git_commit_outside_repo_raises(monkeypatch):
    def no_git(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(bench.subprocess, "run", no_git)

    with pytest.raises(RuntimeError, match="repo git"):
        bench.git_commit()


def test_format_report_marks_dirty_tree():
    result = {
        "scenario": "S1",
        "seed": 7,
        "repeats": 2,
        "commit": "b" * 40,
        "dirty": True,
        "h_shape": [2, 4, 1632, 128],
        "machine": {
            "cpu": "CPU thử",
            "logical_cpus": 4,
            "os": "Linux",
            "python": "3.11.0",
            "numpy": "2.0.0",
            "blas": "openblas 0.3",
            "blas_threads": {"OPENBLAS_NUM_THREADS": "1"},
        },
        "stages": {
            "simulate": {"n": 2, "median_ms": 71.04, "p95_ms": 72.0, "min_ms": 70.0, "cv": 0.0123}
        },
    }

    text = bench.format_report(result)

    assert "commit bbbbbbb (có thay đổi chưa commit)" in text
    assert "| simulate | 71.0 | 72.0 | 70.0 | 1.2% |" in text
    assert "OPENBLAS_NUM_THREADS=1" in text
