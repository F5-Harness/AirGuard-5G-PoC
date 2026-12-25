"""Hàm khung trả dữ liệu GIẢ, đúng kiểu và đúng shape, cho 4 bước của pipeline.

Mục đích: các mô-đun làm song song mà không phải chờ nhau. ``airguard.pipeline`` lấy
từng bước từ đây cho tới khi mô-đun thật có hàm cùng chữ ký; khi đó chỉ cần đổi một
dòng import trong ``pipeline.py`` và xóa hàm giả tương ứng ở file này.

Không dùng kết quả của file này để báo số liệu: mọi giá trị ở đây là giả.

Chữ ký mà hàm thật phải giữ:

* ``simulate(cfg, rng, t_start) -> H``, H phức, shape ``(U, N, K, M)`` (``channel``).
* ``detect(h, cfg, cpi) -> list[Detection]`` (``dsp``).
* ``track(detections, cfg) -> list[Track]`` (``tracker``).
* ``assess(tracks, cfg) -> list[Alert]`` (``geofence``).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
from numpy.typing import NDArray

from airguard.io.config import cpi_duration_s
from airguard.types import Alert, Detection, Track


def simulate(
    cfg: dict[str, Any], rng: np.random.Generator, t_start: float = 0.0
) -> NDArray[np.complex128]:
    """Kênh giả của một CPI bắt đầu tại ``t_start`` (s): chỉ có nhiễu phức CN(0, 1).

    Shape ``(U, N, K, M)`` lấy từ cấu hình, cùng tên khóa với bộ sinh kênh thật:
    ``U = len(channel.ues_m)``, ``N = channel.gnb_antennas``,
    ``K = channel.num_tones``, ``M = channel.srs_per_cpi``.
    """
    ch = cfg["channel"]
    shape = (len(ch["ues_m"]), ch["gnb_antennas"], ch["num_tones"], ch["srs_per_cpi"])
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / np.sqrt(2)


def detect(h: NDArray[np.complexfloating], cfg: dict[str, Any], cpi: int) -> list[Detection]:
    """Phát hiện giả: mỗi UE một ``Detection`` tại ``r_bi = rdot_bi = theta = 0``.

    ``power_db`` là công suất trung bình của ``h[u]`` (dB), để kiểm tra luồng dữ liệu.

    Args:
        h: kênh một CPI, shape ``(U, N, K, M)``.
        cfg: cấu hình kịch bản (chưa dùng).
        cpi: chỉ số CPI của ``h``.
    """
    if h.ndim != 4:
        raise ValueError(f"h phải có shape (U, N, K, M), nhận shape {h.shape}")
    power_db = 10.0 * np.log10(np.mean(np.abs(h) ** 2, axis=(1, 2, 3)))
    return [
        Detection(cpi=cpi, ue_id=u, r_bi=0.0, rdot_bi=0.0, theta=0.0, power_db=float(p))
        for u, p in enumerate(power_db)
    ]


def track(detections: Sequence[Detection], cfg: dict[str, Any]) -> list[Track]:
    """Bám giả: một track (``track_id = 0``) đứng yên ở gốc ENU cho mỗi CPI có phát hiện.

    Args:
        detections: phát hiện của cả lần chạy, xếp theo ``cpi`` tăng dần.
        cfg: cấu hình kịch bản (chưa dùng).
    """
    cpis = sorted({d.cpi for d in detections})
    return [Track(track_id=0, cpi=c, x=0.0, y=0.0, z=0.0, vx=0.0, vy=0.0, vz=0.0) for c in cpis]


STUB_ZONE_ID = "STUB"
"""Mã của vùng cấm giả mà ``assess`` dùng: một điểm ở gốc ENU, không phải vùng thật."""


def assess(tracks: Sequence[Track], cfg: dict[str, Any]) -> list[Alert]:
    """Đánh giá giả: mỗi trạng thái track cho một ``Alert`` so với vùng giả ``STUB_ZONE_ID``.

    Vùng giả là điểm gốc ENU: ``distance_m`` là khoảng cách ngang (m) từ track tới gốc;
    track ở đúng gốc thì ``"khan"``, còn lại ``"theo_doi"``. ``Alert.t`` là cuối CPI (s):
    ``(cpi + 1) * cpi_duration_s(cfg)``.
    """
    cpi_s = cpi_duration_s(cfg)
    alerts = []
    for tr in tracks:
        distance_m = float(np.hypot(tr.x, tr.y))
        alerts.append(
            Alert(
                cpi=tr.cpi,
                t=(tr.cpi + 1) * cpi_s,
                track_id=tr.track_id,
                level="khan" if distance_m == 0 else "theo_doi",
                zone_id=STUB_ZONE_ID,
                distance_m=distance_m,
            )
        )
    return alerts
