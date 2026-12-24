"""Chuyển đổi tọa độ địa lý WGS84 (EPSG:4326/4979) sang hệ cục bộ ENU (m) (#28).

Quy ước đồng nhất với ``config/base.yaml`` (#11) và ``docs/data-contract.md``:

* Đầu vào địa lý theo chuẩn GeoJSON / WGS84: kinh độ ``lon_deg`` (độ, ``[-180, 180]``),
  vĩ độ ``lat_deg`` (độ, ``[-90, 90]``), độ cao ellipsoid ``alt_m`` (m).
* Đầu ra hệ cục bộ **Đông – Bắc – Lên (ENU)** tính bằng mét ``(east_m, north_m, up_m)``,
  gốc đặt tại ``origin`` (chân gNB gần Cảng hàng không quốc tế Tân Sơn Nhất).
* Phép biến đổi gồm hai bước chuẩn trắc địa:
  1. WGS84 geodetic ``(lon, lat, h)`` → địa tâm ECEF ``(X, Y, Z)`` bằng ``pyproj``
     (``EPSG:4979 -> EPSG:4978``, NIMA TR8350.2, 3rd ed., 2000, Ch. 4).
  2. Quay tịnh tiến từ ECEF sang mặt phẳng tiếp tuyến cục bộ ENU tại ``(φ_0, λ_0)``
     (IOGP / EPSG Guidance Note 7-2, *Geocentric/Topocentric Conversions*, EPSG:9837).
"""

from __future__ import annotations

import json
import math
import numbers
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray
from pyproj import Transformer


@dataclass(frozen=True, slots=True)
class EnuOrigin:
    """Gốc hệ tọa độ cục bộ ENU trong hệ trắc địa WGS84.

    Attributes:
        lat_deg: vĩ độ gốc (độ, trong ``[-90, 90]``).
        lon_deg: kinh độ gốc (độ, trong ``[-180, 180]``).
        alt_m: độ cao trên ellipsoid WGS84 (m, mặc định ``0.0``).
    """

    lat_deg: float
    lon_deg: float
    alt_m: float = 0.0

    def __post_init__(self) -> None:
        for name in ("lat_deg", "lon_deg", "alt_m"):
            val = getattr(self, name)
            if isinstance(val, bool) or not isinstance(val, numbers.Real):
                raise TypeError(f"{name} phải là số thực, nhận {type(val).__name__} {val!r}")
            fval = float(val)
            if not math.isfinite(fval):
                raise ValueError(f"{name} phải là số hữu hạn, nhận {val!r}")
            object.__setattr__(self, name, fval)
        if not (-90.0 <= self.lat_deg <= 90.0):
            raise ValueError(f"lat_deg phải trong [-90, 90], nhận {self.lat_deg!r}")
        if not (-180.0 <= self.lon_deg <= 180.0):
            raise ValueError(f"lon_deg phải trong [-180, 180], nhận {self.lon_deg!r}")


@lru_cache(maxsize=1)
def _wgs84_to_ecef_transformer() -> Transformer:
    # Biến đổi tọa độ trắc địa WGS84 3D (EPSG:4979: lon, lat, h) sang địa tâm ECEF (EPSG:4978: X, Y, Z).
    # Nguồn: NIMA TR8350.2 (3rd ed., 2000), Department of Defense World Geodetic System 1984, Ch. 4.
    return Transformer.from_crs("EPSG:4979", "EPSG:4978", always_xy=True)


def origin_from_config(cfg: Mapping[str, Any]) -> EnuOrigin:
    """Đọc gốc tọa độ ENU từ cấu hình (ưu tiên ``geofence.origin_wgs84``, sau đó ``channel.origin_wgs84``).

    Raises:
        KeyError: cả ``geofence.origin_wgs84`` lẫn ``channel.origin_wgs84`` đều không có.
        ValueError, TypeError: giá trị tọa độ không hợp lệ.
    """
    raw = cfg.get("geofence", {}).get("origin_wgs84")
    if raw is None:
        raw = cfg.get("channel", {}).get("origin_wgs84")
    if raw is None:
        raise KeyError("Thiếu khóa origin_wgs84 trong cfg['geofence'] hoặc cfg['channel']")
    return EnuOrigin(
        lat_deg=raw["lat_deg"],
        lon_deg=raw["lon_deg"],
        alt_m=raw.get("alt_m", 0.0),
    )


def to_enu(
    lon_deg: ArrayLike,
    lat_deg: ArrayLike,
    alt_m: ArrayLike = 0.0,
    *,
    origin: EnuOrigin,
) -> NDArray[np.float64]:
    """Chuyển tọa độ WGS84 ``(lon_deg, lat_deg, alt_m)`` sang cục bộ ENU ``(east, north, up)`` (m).

    Hỗ trợ cả vô hướng lẫn mảng NumPy cùng shape (hoặc broadcast được với nhau).

    Args:
        lon_deg: kinh độ WGS84 (độ, ``[-180, 180]``).
        lat_deg: vĩ độ WGS84 (độ, ``[-90, 90]``).
        alt_m: độ cao trên ellipsoid WGS84 (m, mặc định ``0.0``).
        origin: gốc tọa độ ENU ``EnuOrigin``.

    Returns:
        Mảng ``float64`` shape ``(*shape_broadcast, 3)`` chứa ``(east_m, north_m, up_m)``
        tính bằng mét. Với đầu vào vô hướng, trả về shape ``(3,)``.

    Raises:
        ValueError: chứa ``NaN``/``Inf`` hoặc kinh độ/vĩ độ ngoài miền hợp lệ.
    """
    lon_arr, lat_arr, alt_arr = np.broadcast_arrays(
        np.asarray(lon_deg, dtype=np.float64),
        np.asarray(lat_deg, dtype=np.float64),
        np.asarray(alt_m, dtype=np.float64),
    )
    if not (
        np.all(np.isfinite(lon_arr))
        and np.all(np.isfinite(lat_arr))
        and np.all(np.isfinite(alt_arr))
    ):
        raise ValueError("lon_deg, lat_deg, alt_m không được chứa NaN hoặc Inf")
    if np.any((lat_arr < -90.0) | (lat_arr > 90.0)):
        raise ValueError("lat_deg phải nằm trong [-90, 90] độ")
    if np.any((lon_arr < -180.0) | (lon_arr > 180.0)):
        raise ValueError("lon_deg phải nằm trong [-180, 180] độ")

    # Bước 1: WGS84 geodetic (lon, lat, h) → ECEF (X, Y, Z) bằng pyproj.
    # X = (N(φ) + h) cos φ cos λ, Y = (N(φ) + h) cos φ sin λ, Z = (N(φ)(1 - e^2) + h) sin φ.
    # Nguồn: NIMA TR8350.2 (3rd ed., 2000), Department of Defense World Geodetic System 1984, Sec. 4.1.
    transformer = _wgs84_to_ecef_transformer()
    x0, y0, z0 = transformer.transform(origin.lon_deg, origin.lat_deg, origin.alt_m)
    x, y, z = transformer.transform(lon_arr, lat_arr, alt_arr)

    dx = np.asarray(x, dtype=np.float64) - float(x0)
    dy = np.asarray(y, dtype=np.float64) - float(y0)
    dz = np.asarray(z, dtype=np.float64) - float(z0)

    # Bước 2: Ma trận quay trực giao từ ECEF sang topocentric ENU tại gốc (φ_0, λ_0):
    #   e = -sin λ_0 · dx + cos λ_0 · dy
    #   n = -sin φ_0 cos λ_0 · dx - sin φ_0 sin λ_0 · dy + cos φ_0 · dz
    #   u =  cos φ_0 cos λ_0 · dx + cos φ_0 sin λ_0 · dy + sin φ_0 · dz
    # Nguồn: IOGP / EPSG Guidance Note 7-2, Coordinate Conversions and Transformations
    #        including Formulas — Geocentric/Topocentric Conversions (EPSG:9837).
    phi0 = math.radians(origin.lat_deg)
    lam0 = math.radians(origin.lon_deg)
    sin_phi, cos_phi = math.sin(phi0), math.cos(phi0)
    sin_lam, cos_lam = math.sin(lam0), math.cos(lam0)

    east_m = -sin_lam * dx + cos_lam * dy
    north_m = -sin_phi * cos_lam * dx - sin_phi * sin_lam * dy + cos_phi * dz
    up_m = cos_phi * cos_lam * dx + cos_phi * sin_lam * dy + sin_phi * dz

    return np.stack([east_m, north_m, up_m], axis=-1)


def to_enu_from_config(
    lon_deg: ArrayLike,
    lat_deg: ArrayLike,
    cfg: Mapping[str, Any],
    alt_m: ArrayLike = 0.0,
) -> NDArray[np.float64]:
    """Chuyển tọa độ WGS84 sang ENU (m) dùng gốc ``origin_wgs84`` trong ``cfg``."""
    return to_enu(lon_deg, lat_deg, alt_m, origin=origin_from_config(cfg))


def load_geojson(path: str | Path) -> dict[str, Any]:
    """Đọc tệp GeoJSON (UTF-8) và kiểm tra đối tượng gốc là ``FeatureCollection``."""
    file_path = Path(path)
    with file_path.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
        raise ValueError(f"{file_path}: cần GeoJSON FeatureCollection")
    if not isinstance(data.get("features"), list):
        raise ValueError(f"{file_path}: trường 'features' phải là danh sách")
    return data


def geojson_feature_to_enu(
    feature: Mapping[str, Any],
    origin: EnuOrigin,
    *,
    alt_m: float | None = None,
) -> NDArray[np.float64]:
    """Chuyển hình học ``Polygon`` (vòng ngoài) hoặc ``LineString`` trong GeoJSON sang ENU (m).

    Args:
        feature: một đối tượng GeoJSON ``Feature``.
        origin: gốc tọa độ ENU ``EnuOrigin``.
        alt_m: độ cao gán cho các đỉnh (m); nếu ``None`` thì lấy cao độ phần tử thứ 3
            trong tọa độ GeoJSON nếu có, ngược lại dùng ``origin.alt_m``.

    Returns:
        Mảng ``float64`` shape ``(P, 3)`` gồm ``(east_m, north_m, up_m)`` của ``P`` đỉnh.

    Raises:
        ValueError: kiểu hình học không hỗ trợ hoặc danh sách tọa độ rỗng.
    """
    geom = feature.get("geometry")
    if not isinstance(geom, Mapping):
        raise ValueError("Feature thiếu trường 'geometry'")
    geom_type = geom.get("type")
    coords = geom.get("coordinates")

    if geom_type == "Polygon":
        if not coords or not coords[0]:
            raise ValueError("Polygon không có vòng tọa độ ngoài")
        ring = coords[0]
    elif geom_type == "LineString":
        if not coords:
            raise ValueError("LineString không có tọa độ")
        ring = coords
    else:
        raise ValueError(f"Chỉ hỗ trợ Polygon hoặc LineString, nhận {geom_type!r}")

    pts = np.asarray(ring, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] < 2:
        raise ValueError(f"Mỗi đỉnh GeoJSON phải có ít nhất [lon, lat], nhận shape {pts.shape}")

    lons = pts[:, 0]
    lats = pts[:, 1]
    if alt_m is not None:
        alts: ArrayLike = float(alt_m)
    elif pts.shape[1] >= 3:
        alts = pts[:, 2]
    else:
        alts = origin.alt_m

    return to_enu(lons, lats, alts, origin=origin)
