"""Độ dài CPI và số CPI suy ra từ cấu hình (airguard.io.config)."""

import numpy as np
import pytest

from airguard.io.config import cpi_duration_s, deep_merge, num_cpis


def test_cpi_duration_is_srs_count_times_period(small_cfg):
    # 8 lần SRS × 40 ms; so với 1e-12 s vì chỉ có sai số làm tròn của một phép nhân.
    np.testing.assert_allclose(cpi_duration_s(small_cfg), 0.32, rtol=0, atol=1e-12)


def test_cpi_duration_mismatch_with_run_cpi_ms_raises(small_cfg):
    cfg = deep_merge(small_cfg, {"run": {"cpi_ms": 250}})
    with pytest.raises(ValueError, match=r"run\.cpi_ms"):
        cpi_duration_s(cfg)


@pytest.mark.parametrize(
    ("duration_s", "expected"),
    # 9.28 / 0.32 = 28.999... trong dấu phẩy động: phải vẫn đếm đủ 29 CPI.
    [(0.31, 0), (0.32, 1), (0.64, 2), (1.0, 3), (9.28, 29), (60.0, 187)],
)
def test_num_cpis_counts_only_whole_cpis(small_cfg, duration_s, expected):
    cfg = deep_merge(small_cfg, {"scenario": {"duration_s": duration_s}})
    assert num_cpis(cfg) == expected


@pytest.mark.parametrize("duration_s", [0.0, -1.0])
def test_num_cpis_non_positive_duration_raises(small_cfg, duration_s):
    cfg = deep_merge(small_cfg, {"scenario": {"duration_s": duration_s}})
    with pytest.raises(ValueError, match="duration_s"):
        num_cpis(cfg)
