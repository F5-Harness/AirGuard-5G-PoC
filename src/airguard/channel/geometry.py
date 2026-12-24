"""Hình học radar thụ động hai trạm (UE -> UAV -> gNB) trong hệ tọa độ ENU (mét, giây)."""

from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.constants import c


class BistaticGeometry(NamedTuple):
    """Các đại lượng hình học hai trạm tính theo chuẩn SI (m và s)."""

    r_tx: NDArray[np.float64]  # Khoảng cách từ UE đến UAV (R1, m)
    r_rx: NDArray[np.float64]  # Khoảng cách từ UAV đến gNB (R2, m)
    baseline: NDArray[np.float64]  # Khoảng cách từ UE đến gNB (L, m)
    r_bi: NDArray[np.float64]  # Quãng đường hai trạm (R1 + R2, m)
    excess: NDArray[np.float64]  # Quãng đường thừa (R1 + R2 - L, m)
    tau: NDArray[np.float64]  # Trễ truyền lan hai trạm (R_bi / c, s)


def bistatic_geometry(ue: ArrayLike, gnb: ArrayLike, uav: ArrayLike) -> BistaticGeometry:
    """Tính khoảng cách hai trạm R1, R2, L, R_bi, quãng đường thừa và trễ tau.

    Công thức bám mô hình radar hai trạm UL-SRS (Gurung et al. 2026, arXiv:2608.05826, Sec. III-B;
    Sturm & Wiesbeck 2011, doi:10.1109/JPROC.2011.2131110).

    Args:
        ue: Tọa độ ENU của UE phát (m), hình dạng ``(..., 3)``.
        gnb: Tọa độ ENU của gNB thu (m), hình dạng ``(..., 3)``.
        uav: Tọa độ ENU của mục tiêu/điểm phản xạ (m), hình dạng ``(..., 3)``.

    Returns:
        :class:`BistaticGeometry` với các trường cùng hình dạng quảng bá ``(...)``.
    """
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
