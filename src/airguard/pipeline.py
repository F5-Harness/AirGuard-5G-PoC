"""Nối 4 bước: ``simulate`` → ``detect`` → ``track`` → ``assess``.

Hiện mọi bước lấy từ ``airguard.stubs`` (dữ liệu giả). Khi mô-đun thật có hàm cùng
chữ ký, đổi dòng import tương ứng bên dưới, ví dụ
``from airguard.channel.simulate import simulate``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from airguard.io.config import cpi_duration_s, num_cpis
from airguard.stubs import assess, detect, simulate, track
from airguard.types import Alert, Detection, Track


@dataclass(frozen=True)
class RunResult:
    """Kết quả một lần chạy pipeline.

    Attributes:
        scenario_id: ``scenario.id`` của cấu hình.
        seed: seed đã dùng để tạo ``rng``; ``None`` nếu người gọi tự truyền ``rng``.
        n_cpi: số CPI đã xử lý.
        cpi_s: độ dài một CPI (s).
        detections, tracks, alerts: đầu ra của ``detect``, ``track``, ``assess``.
    """

    scenario_id: str
    seed: int | None
    n_cpi: int
    cpi_s: float
    detections: tuple[Detection, ...]
    tracks: tuple[Track, ...]
    alerts: tuple[Alert, ...]


def run(cfg: dict[str, Any], rng: np.random.Generator | None = None) -> RunResult:
    """Chạy cả chuỗi trên ``num_cpis(cfg)`` CPI liên tiếp.

    Args:
        cfg: cấu hình đã gộp, từ ``airguard.io.config.load_scenario``.
        rng: nguồn ngẫu nhiên; bỏ trống thì tạo bằng ``np.random.default_rng(run.seed)``.

    Kênh H của từng CPI được tạo rồi bỏ ngay sau khi phát hiện, nên bộ nhớ không tăng
    theo số CPI.
    """
    seed = None
    if rng is None:
        seed = cfg["run"]["seed"]
        rng = np.random.default_rng(seed)

    n_cpi = num_cpis(cfg)
    cpi_s = cpi_duration_s(cfg)

    detections: list[Detection] = []
    for cpi in range(n_cpi):
        h = simulate(cfg, rng, t_start=cpi * cpi_s)
        detections.extend(detect(h, cfg, cpi))

    tracks = track(detections, cfg)
    alerts = assess(tracks, cfg)
    return RunResult(
        scenario_id=cfg["scenario"]["id"],
        seed=seed,
        n_cpi=n_cpi,
        cpi_s=cpi_s,
        detections=tuple(detections),
        tracks=tuple(tracks),
        alerts=tuple(alerts),
    )
