from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray


def trajectory(
    t: ArrayLike, start: ArrayLike, velocity: ArrayLike
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    t = np.asarray(t, dtype=float)
    start = np.asarray(start, dtype=float)
    velocity = np.asarray(velocity, dtype=float)

    position = start + t[..., np.newaxis] * velocity

    return position, np.broadcast_to(velocity, position.shape)


def scenario_trajectory(
    cfg: dict[str, Any], t: ArrayLike
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    uav = cfg["scenario"]["uav"]
    return trajectory(t, uav["start_m"], uav["velocity_mps"])
