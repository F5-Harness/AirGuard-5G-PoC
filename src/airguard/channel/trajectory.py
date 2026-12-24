"""Quỹ đạo chuyển động thẳng đều 3D của UAV trong hệ tọa độ ENU (mét, giây)."""

from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray


def trajectory(
    t: ArrayLike, start: ArrayLike, velocity: ArrayLike
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Tính vị trí và vận tốc 3D của UAV theo thời gian ``t`` (chuyển động thẳng đều).

    Args:
        t: Thời điểm (s), vô hướng hoặc mảng hình dạng ``(...)``.
        start: Vị trí ban đầu ENU ``(x, y, z)`` tính bằng mét, hình dạng ``(3,)``.
        velocity: Vectơ vận tốc ENU ``(vx, vy, vz)`` tính bằng m/s, hình dạng ``(3,)``.

    Returns:
        Bộ ``(position, velocity)`` với cùng hình dạng ``(..., 3)``, đơn vị ``m`` và ``m/s``.
    """
    t = np.asarray(t, dtype=float)
    start = np.asarray(start, dtype=float)
    velocity = np.asarray(velocity, dtype=float)

    position = start + t[..., np.newaxis] * velocity

    return position, np.broadcast_to(velocity, position.shape)


def scenario_trajectory(
    cfg: dict[str, Any], t: ArrayLike
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Đọc vị trí và vận tốc UAV của kịch bản đã nạp từ ``config/scenarios/*.yaml``.

    Args:
        cfg: Từ điển cấu hình trả về bởi :func:`airguard.io.config.load_scenario`.
        t: Thời điểm (s), vô hướng hoặc mảng hình dạng ``(...)``.

    Returns:
        Bộ ``(position, velocity)`` với hình dạng ``(..., 3)``, đơn vị ``m`` và ``m/s``.
    """
    uav = cfg["scenario"]["uav"]
    return trajectory(t, uav["start_m"], uav["velocity_mps"])
