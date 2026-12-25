"""Hợp đồng dữ liệu giữa các bước của pipeline: ``Detection``, ``Track``, ``Alert``.

Quy ước chung:

* Đơn vị SI: m, s, m/s, rad; công suất ghi bằng dB (hậu tố ``_db``).
* Tọa độ ENU (đông, bắc, lên) tính bằng m, gốc ở mặt đất ngay dưới gNB, như
  ``channel.gnb_m`` trong ``config/base.yaml``.
* ``cpi`` là chỉ số CPI đếm từ 0; CPI thứ ``i`` bắt đầu tại ``i * cpi_duration_s(cfg)``.
* Kênh ``H`` mà ``simulate`` trả về có shape ``(U, N, K, M)``: UE, anten gNB,
  tone SRS, lần SRS trong một CPI.

Các lớp đều bất biến (``frozen``) và kiểm tra khi tạo: sai giá trị báo ``ValueError``,
sai kiểu báo ``TypeError``. Số nguyên, số thực của NumPy được đổi về ``int``, ``float``
của Python, để ``dataclasses.asdict`` ghi JSON được; ``bool`` không được nhận là số.
"""

from __future__ import annotations

import math
import numbers
import operator
from dataclasses import dataclass
from typing import Literal, get_args

AlertLevel = Literal["theo_doi", "canh_bao", "khan"]
"""Mức cảnh báo, tăng dần: theo dõi, cảnh báo, khẩn."""

ALERT_LEVELS: tuple[str, ...] = get_args(AlertLevel)


def _index(name: str, value: object) -> int:
    """Số nguyên ≥ 0 dạng ``int`` của Python; nhận cả kiểu số nguyên của NumPy."""
    if isinstance(value, bool):
        raise TypeError(f"{name} phải là số nguyên, nhận bool {value!r}")
    try:
        index = operator.index(value)
    except TypeError:
        raise TypeError(
            f"{name} phải là số nguyên, nhận {type(value).__name__} {value!r}"
        ) from None
    if index < 0:
        raise ValueError(f"{name} phải ≥ 0, nhận {value!r}")
    return index


def _finite(name: str, value: object) -> float:
    """Số thực hữu hạn dạng ``float`` của Python; nhận cả kiểu số của NumPy."""
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise TypeError(f"{name} phải là số thực, nhận {type(value).__name__} {value!r}")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} phải là số hữu hạn, nhận {value!r}")
    return result


def _set(obj: object, name: str, value: object) -> None:
    object.__setattr__(obj, name, value)  # dataclass frozen: chỉ gán được trong __post_init__


@dataclass(frozen=True, slots=True)
class Detection:
    """Một đỉnh phát hiện trên bản đồ Range-Doppler của một cặp UE–gNB trong một CPI.

    Giá trị đo trên cả CPI; thời điểm tham chiếu là giữa CPI,
    ``(cpi + 0.5) * cpi_duration_s(cfg)``.

    Attributes:
        cpi: chỉ số CPI, đếm từ 0.
        ue_id: chỉ số UE, là số thứ tự hàng trong ``channel.ues_m``, đếm từ 0.
        r_bi: quãng đường hai trạm R1 + R2 (m): UE → mục tiêu → gNB.
        rdot_bi: tốc độ thay đổi ``r_bi`` (m/s); âm khi quãng đường đang ngắn lại.
            Doppler tương ứng là ``f_D = -rdot_bi / λ``.
        theta: góc tới tại gNB (rad), trong [-π/2, π/2]. ``sin(theta)`` là cosin
            của góc giữa hướng gNB → mục tiêu và trục ``channel.antenna_axis``;
            ``theta = 0`` là hướng vuông góc với dãy anten.
        power_db: công suất đỉnh (dB) so với mức nhiễu nền trung bình của bản đồ
            Range-Doppler mà phát hiện được lấy ra (sau tích lũy FFT), tức SNR của đỉnh
            trên bản đồ đó.
    """

    cpi: int
    ue_id: int
    r_bi: float
    rdot_bi: float
    theta: float
    power_db: float

    def __post_init__(self) -> None:
        _set(self, "cpi", _index("cpi", self.cpi))
        _set(self, "ue_id", _index("ue_id", self.ue_id))
        for name in ("r_bi", "rdot_bi", "theta", "power_db"):
            _set(self, name, _finite(name, getattr(self, name)))
        if self.r_bi < 0:
            raise ValueError(f"r_bi phải ≥ 0, nhận {self.r_bi!r}")
        if abs(self.theta) > math.pi / 2:
            raise ValueError(f"theta phải trong [-π/2, π/2] rad, nhận {self.theta!r}")


@dataclass(frozen=True, slots=True)
class Track:
    """Trạng thái ước lượng của một mục tiêu tại cuối một CPI.

    Attributes:
        track_id: mã track, đếm từ 0, giữ nguyên qua các CPI và không dùng lại trong một
            lần chạy: track mất rồi bắt lại thì có mã mới.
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
        _set(self, "track_id", _index("track_id", self.track_id))
        _set(self, "cpi", _index("cpi", self.cpi))
        for name in ("x", "y", "z", "vx", "vy", "vz"):
            _set(self, name, _finite(name, getattr(self, name)))


@dataclass(frozen=True, slots=True)
class Alert:
    """Mức cảnh báo của một track tại cuối một CPI, so với vùng ``zone_id`` quyết định mức.

    Attributes:
        cpi: chỉ số CPI, cùng ``cpi`` với dòng ``Track`` được đánh giá.
        t: thời điểm (s) tính từ đầu lần chạy, cuối CPI: ``(cpi + 1) * cpi_duration_s(cfg)``.
        track_id: track được cảnh báo.
        level: một trong ``ALERT_LEVELS``.
        zone_id: mã vùng cấm quyết định ``level``: vùng cho mức cao nhất; bằng mức thì vùng
            gần hơn; vẫn bằng thì vùng đứng trước trong danh sách vùng.
        distance_m: khoảng cách ngang (m) từ track tới đa giác của vùng ``zone_id``; 0 khi
            hình chiếu ngang của track nằm trong đa giác.

    ``level`` không suy ra từ ``distance_m``: geofence quyết định mức theo vùng hai lớp. Ví
    dụ ``distance_m == 0`` mà ``level`` là ``"canh_bao"`` khi track ở trong vùng cấm bay
    nhưng ngoài hành lang cất hạ cánh, hay ``"theo_doi"`` khi track ở trên trần của hành lang
    3D. Ngược lại geofence có thể giữ ``"khan"`` một lúc sau khi track ra khỏi vùng để mức
    không nhảy ở biên; khi đó ``zone_id`` là vùng đang giữ mức.
    """

    cpi: int
    t: float
    track_id: int
    level: AlertLevel
    zone_id: str
    distance_m: float

    def __post_init__(self) -> None:
        _set(self, "cpi", _index("cpi", self.cpi))
        _set(self, "t", _finite("t", self.t))
        if self.t < 0:
            raise ValueError(f"t phải ≥ 0, nhận {self.t!r}")
        _set(self, "track_id", _index("track_id", self.track_id))
        if self.level not in ALERT_LEVELS:
            raise ValueError(f"level phải thuộc {ALERT_LEVELS}, nhận {self.level!r}")
        _set(self, "level", str(self.level))
        if not isinstance(self.zone_id, str):
            raise TypeError(
                f"zone_id phải là chuỗi, nhận {type(self.zone_id).__name__} {self.zone_id!r}"
            )
        if not self.zone_id.strip():
            raise ValueError(f"zone_id không được rỗng, nhận {self.zone_id!r}")
        _set(self, "zone_id", str(self.zone_id))
        _set(self, "distance_m", _finite("distance_m", self.distance_m))
        if self.distance_m < 0:
            raise ValueError(f"distance_m phải ≥ 0, nhận {self.distance_m!r}")
