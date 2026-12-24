from pathlib import Path
from typing import Any

import pytest

from airguard.io.config import deep_merge, load_scenario

REPO_ROOT = Path(__file__).resolve().parents[1]

# Kênh nhỏ để test pipeline nhanh: 2 UE, 2 anten, 16 tone, 8 lần SRS cách 40 ms.
# 8 × 40 ms = 320 ms, khớp run.cpi_ms của base.yaml; 1.0 s chứa trọn 3 CPI.
SMALL_RUN_OVERRIDES: dict[str, Any] = {
    "scenario": {"duration_s": 1.0},
    "channel": {
        "ues_m": [[-240.0, 0.0, 2.0], [0.0, -240.0, 2.0]],
        "gnb_antennas": 2,
        "num_tones": 16,
        "srs_per_cpi": 8,
        "srs_period_s": 0.04,
    },
}


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def config_dir() -> Path:
    return REPO_ROOT / "config"


@pytest.fixture
def small_cfg(config_dir) -> dict[str, Any]:
    """Cấu hình S1 gộp với ``SMALL_RUN_OVERRIDES``: 3 CPI, H shape (2, 2, 16, 8)."""
    return deep_merge(load_scenario("S1", config_dir), SMALL_RUN_OVERRIDES)
