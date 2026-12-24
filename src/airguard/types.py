"""Hợp đồng dữ liệu giữa các bước của pipeline: ``Detection``, ``Track``, ``Alert``.

Quy ước chung:

* Đơn vị SI: m, s, m/s, rad; công suất ghi bằng dB (hậu tố ``_db``).
* Tọa độ ENU (đông, bắc, lên) tính bằng m, gốc ở mặt đất ngay dưới gNB, như
  ``channel.gnb_m`` trong ``config/base.yaml``.
* ``cpi`` là chỉ số CPI đếm từ 0; CPI thứ ``i`` bắt đầu tại ``i * cpi_duration_s(cfg)``.
* Kênh ``H`` mà ``simulate`` trả về có shape ``(U, N, K, M)``: UE, anten gNB,
  tone SRS, lần SRS trong một CPI.

Các lớp đều bất biến (``frozen``) và kiểm tra giá trị khi tạo; sai thì báo ``ValueError``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, get_args

AlertLevel = Literal["theo_doi", "canh_bao", "khan"]
"""Mức cảnh báo, tăng dần: theo dõi, cảnh báo, khẩn."""

ALERT_LEVELS: tuple[str, ...] = get_args(AlertLevel)


def _require_non_negative(name: str, value: int | float) -> None:
    if value < 0:
        raise ValueError(f"{name} phải ≥ 0, nhận {value!r}")


def _require_finite(**values: float) -> None:
    for name, value in values.items():
        if not math.isfinite(value):
            raise ValueError(f"{name} phải là số hữu hạn, nhận {value!r}")


@dataclass(frozen=True, slots=True)
class Detection:
    """Một đỉnh phát hiện trên bản đồ Range-Doppler của một cặp UE–gNB trong một CPI.

    Attributes:
        cpi: chỉ số CPI, đếm từ 0.
        ue_id: chỉ số UE, là số thứ tự hàng trong ``channel.ues_m``, đếm từ 0.
        r_bi: quãng đường hai trạm R1 + R2 (m): UE → mục tiêu → gNB.
        rdot_bi: tốc độ thay đổi ``r_bi`` (m/s); âm khi quãng đường đang ngắn lại.
            Doppler tương ứng là ``f_D = -rdot_bi / λ``.
        theta: góc tới tại gNB (rad), trong [-π/2, π/2]. ``sin(theta)`` là cosin
            của góc giữa hướng gNB → mục tiêu và trục ``channel.antenna_axis``;
            ``theta = 0`` là hướng vuông góc với dãy anten.
        power_db: công suất đỉnh (dB, tương đối so với công suất nhiễu một mẫu).
    """

    cpi: int
    ue_id: int
    r_bi: float
    rdot_bi: float
    theta: float
    power_db: float

    def __post_init__(self) -> None:
        _require_non_negative("cpi", self.cpi)
        _require_non_negative("ue_id", self.ue_id)
        _require_finite(
            r_bi=self.r_bi, rdot_bi=self.rdot_bi, theta=self.theta, power_db=self.power_db
        )
        _require_non_negative("r_bi", self.r_bi)
        if abs(self.theta) > math.pi / 2:
            raise ValueError(f"theta phải trong [-π/2, π/2] rad, nhận {self.theta!r}")


@dataclass(frozen=True, slots=True)
class Track:
    """Trạng thái ước lượng của một mục tiêu tại cuối một CPI.

    Attributes:
        track_id: mã track, đếm từ 0, giữ nguyên qua các CPI.
        cpi: chỉ số CPI của trạng thái này.
        x, y, z: vị trí ENU (m).
        vx, vy, vz: vận tốc ENU (m/s).
    """

    track_id: int
    cpi: int
    x: float
    y: float
    z: float
    vx: float
    vy: float
    vz: float

    def __post_init__(self) -> None:
        _require_non_negative("track_id", self.track_id)
        _require_non_negative("cpi", self.cpi)
        _require_finite(x=self.x, y=self.y, z=self.z, vx=self.vx, vy=self.vy, vz=self.vz)


@dataclass(frozen=True, slots=True)
class Alert:
    """Mức cảnh báo của một track tại một thời điểm.

    Attributes:
        t: thời điểm (s) tính từ đầu lần chạy.
        track_id: track được cảnh báo.
        level: một trong ``ALERT_LEVELS``.
    """

    t: float
    track_id: int
    level: AlertLevel

    def __post_init__(self) -> None:
        _require_finite(t=self.t)
        _require_non_negative("t", self.t)
        _require_non_negative("track_id", self.track_id)
        if self.level not in ALERT_LEVELS:
            raise ValueError(f"level phải thuộc {ALERT_LEVELS}, nhận {self.level!r}")
