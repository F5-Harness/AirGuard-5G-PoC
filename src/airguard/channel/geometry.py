from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.constants import c


class BistaticGeometry(NamedTuple):
    r_tx: NDArray[np.float64]  # Khoảng cách từ UE đến UAV (R1)
    r_rx: NDArray[np.float64]  # Khoảng cách từ UAV đến gNB (R2)
    baseline: NDArray[np.float64]  # Khoảng cách từ UE đến gNB (L)
    r_bi: NDArray[np.float64]  # Quãng đường hai trạm (R1 + R2)
    excess: NDArray[np.float64]  # Quãng đường thừa
    tau: NDArray[np.float64]  # Thời gian bay (τ)


def bistatic_geometry(ue: ArrayLike, gnb: ArrayLike, uav: ArrayLike) -> BistaticGeometry:
    ue = np.asarray(ue, dtype=float)
    gnb = np.asarray(gnb, dtype=float)
    uav = np.asarray(uav, dtype=float)

    r_tx = np.linalg.norm(uav - ue, axis=-1)
    r_rx = np.linalg.norm(gnb - uav, axis=-1)
    baseline = np.linalg.norm(gnb - ue, axis=-1)

    r_bi = r_tx + r_rx
    excess = r_bi - baseline
    tau = r_bi / c

    return BistaticGeometry(r_tx, r_rx, baseline, r_bi, excess, tau)


if __name__ == "__main__":
    g = bistatic_geometry((0, 0, 2), (240, 0, 25), (160, 50, 120))
    for name, value in g._asdict().items():
        print(f"{name} = {value}")
