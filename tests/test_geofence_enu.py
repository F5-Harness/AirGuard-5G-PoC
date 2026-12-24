"""Tests for Tan Son Nhat OSM GeoJSON data and WGS84-to-ENU conversion (#28)."""

from __future__ import annotations

import math

import numpy as np
import pytest
from pyproj import Geod, Transformer

from airguard.geofence import (
    EnuOrigin,
    geojson_feature_to_enu,
    load_geojson,
    origin_from_config,
    to_enu,
    to_enu_from_config,
)

TSN_ORIGIN = EnuOrigin(lat_deg=10.8188, lon_deg=106.6520, alt_m=10.0)


def test_to_enu_origin_maps_to_zero():
    enu = to_enu(TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg, TSN_ORIGIN.alt_m, origin=TSN_ORIGIN)

    assert enu.shape == (3,)
    # Origin itself must map to (0, 0, 0) m within double-precision roundoff
    np.testing.assert_allclose(enu, [0.0, 0.0, 0.0], atol=1e-9)


def test_to_enu_pure_altitude_offset_maps_to_up_axis():
    enu = to_enu(
        TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg, TSN_ORIGIN.alt_m + 120.0, origin=TSN_ORIGIN
    )

    # Pure displacement along the ellipsoid normal changes only the Up axis by 120 m
    np.testing.assert_allclose(enu, [0.0, 0.0, 120.0], atol=1e-9)


def test_to_enu_matches_pyproj_topocentric_pipeline_exactly():
    """Cross-check ECEF->ENU implementation against PROJ ``+proj=topocentric``."""
    pipeline = (
        f"+proj=pipeline +step +proj=cart +ellps=WGS84 "
        f"+step +proj=topocentric +ellps=WGS84 "
        f"+lon_0={TSN_ORIGIN.lon_deg} +lat_0={TSN_ORIGIN.lat_deg} +h_0={TSN_ORIGIN.alt_m}"
    )
    ref_transformer = Transformer.from_pipeline(pipeline)

    lons = np.array([106.6371299, 106.6695315, 106.6520, 106.6620])
    lats = np.array([10.8150186, 10.8237028, 10.8288, 10.8088])
    alts = np.array([10.0, 10.0, 150.0, 85.0])

    actual = to_enu(lons, lats, alts, origin=TSN_ORIGIN)
    ref_e, ref_n, ref_u = ref_transformer.transform(lons, lats, alts)
    expected = np.stack([ref_e, ref_n, ref_u], axis=-1)

    assert actual.shape == (4, 3)
    # Both EPSG:9837 implementations must agree to better than 1 nm
    np.testing.assert_allclose(actual, expected, rtol=0.0, atol=1e-9)


def test_to_enu_known_points_match_wgs84_geodesic_and_analytical_radii():
    """Validate 1-arcminute North/East displacements against WGS84 radii of curvature and Geod."""
    # WGS84 ellipsoid parameters (NIMA TR8350.2, 3rd ed., 2000, Table 3.1)
    a = 6_378_137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    phi = math.radians(TSN_ORIGIN.lat_deg)
    sin_phi = math.sin(phi)
    # Prime vertical radius N(phi) and meridional radius M(phi) (NIMA TR8350.2)
    n_radius = a / math.sqrt(1.0 - e2 * sin_phi * sin_phi)
    m_radius = a * (1.0 - e2) / ((1.0 - e2 * sin_phi * sin_phi) ** 1.5)

    d_deg = 1.0 / 60.0  # 1 arcminute ~= 1.84 km
    d_rad = math.radians(d_deg)

    # Displace 1' North
    north_pt = to_enu(
        TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg + d_deg, TSN_ORIGIN.alt_m, origin=TSN_ORIGIN
    )
    # Displace 1' East
    east_pt = to_enu(
        TSN_ORIGIN.lon_deg + d_deg, TSN_ORIGIN.lat_deg, TSN_ORIGIN.alt_m, origin=TSN_ORIGIN
    )

    # Chord vs. arc difference on a 1.8 km tangent plane is < 0.5 m
    np.testing.assert_allclose(north_pt[0], 0.0, atol=1e-6)
    np.testing.assert_allclose(north_pt[1], (m_radius + TSN_ORIGIN.alt_m) * d_rad, atol=0.5)
    assert north_pt[2] < 0.0  # Ellipsoid curves downward below the tangent plane

    np.testing.assert_allclose(
        east_pt[0], (n_radius + TSN_ORIGIN.alt_m) * math.cos(phi) * d_rad, atol=0.5
    )
    assert abs(east_pt[1]) < 1.0  # Small meridian convergence (~0.05 m at 10.8 deg latitude)
    assert east_pt[2] < 0.0

    # Cross-check horizontal distances against WGS84 geodesic via pyproj.Geod
    geod = Geod(ellps="WGS84")
    az_n, _, dist_n = geod.inv(
        TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg, TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg + d_deg
    )
    az_e, _, dist_e = geod.inv(
        TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg, TSN_ORIGIN.lon_deg + d_deg, TSN_ORIGIN.lat_deg
    )
    np.testing.assert_allclose(az_n, 0.0, atol=1e-6)
    np.testing.assert_allclose(az_e, 90.0, atol=0.01)
    np.testing.assert_allclose(np.hypot(north_pt[0], north_pt[1]), dist_n, atol=0.1)
    np.testing.assert_allclose(np.hypot(east_pt[0], east_pt[1]), dist_e, atol=0.1)


def test_to_enu_from_config_reads_origin():
    cfg = {
        "channel": {
            "origin_wgs84": {
                "lat_deg": TSN_ORIGIN.lat_deg,
                "lon_deg": TSN_ORIGIN.lon_deg,
                "alt_m": TSN_ORIGIN.alt_m,
            }
        }
    }
    assert origin_from_config(cfg) == TSN_ORIGIN
    enu = to_enu_from_config(TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg, cfg, alt_m=TSN_ORIGIN.alt_m)
    np.testing.assert_allclose(enu, [0.0, 0.0, 0.0], atol=1e-9)


def test_tsn_geojson_has_valid_boundary_and_runways_in_enu(repo_root):
    geojson_path = repo_root / "data" / "geo" / "tsn.geojson"
    assert geojson_path.is_file()
    assert geojson_path.stat().st_size < 1_000_000  # Below pre-commit 1 MB limit

    data = load_geojson(geojson_path)
    assert data["attribution"] == "© OpenStreetMap contributors"
    by_id = {f["properties"]["id"]: f for f in data["features"]}
    assert {"TSN-AERODROME", "TSN-RWY-07L-25R", "TSN-RWY-07R-25L"} <= set(by_id)

    # Airport boundary polygon is closed and encloses the TSN ENU origin
    boundary_enu = geojson_feature_to_enu(by_id["TSN-AERODROME"], TSN_ORIGIN)
    assert boundary_enu.shape[0] >= 50
    np.testing.assert_allclose(boundary_enu[0], boundary_enu[-1], atol=1e-9)
    assert boundary_enu[:, 0].min() < 0.0 < boundary_enu[:, 0].max()
    assert boundary_enu[:, 1].min() < 0.0 < boundary_enu[:, 1].max()

    # Check runway lengths (07L/25R ~= 3048 m, 07R/25L ~= 3800 m) and 07/25 heading (~69 deg)
    for fid, nominal_len_m in [("TSN-RWY-07L-25R", 3048.0), ("TSN-RWY-07R-25L", 3800.0)]:
        rwy_enu = geojson_feature_to_enu(by_id[fid], TSN_ORIGIN)
        delta = rwy_enu[-1, :2] - rwy_enu[0, :2]
        measured_len_m = float(np.linalg.norm(delta))
        # OSM runway ways may differ by a few tens of meters from published AIP lengths
        assert abs(measured_len_m - nominal_len_m) < 100.0

        # Runway 07/25 true bearing ~= 69 deg (ENE) / 249 deg (WSW)
        bearing_deg = math.degrees(math.atan2(delta[0], delta[1])) % 180.0
        assert 65.0 <= bearing_deg <= 75.0


@pytest.mark.parametrize(
    ("lon", "lat", "alt"),
    [
        (181.0, 10.8, 0.0),
        (106.6, -91.0, 0.0),
        (math.nan, 10.8, 0.0),
        (106.6, 10.8, math.inf),
    ],
)
def test_to_enu_rejects_invalid_coordinates(lon, lat, alt):
    with pytest.raises(ValueError):
        to_enu(lon, lat, alt, origin=TSN_ORIGIN)


def test_origin_from_config_raises_when_missing():
    with pytest.raises(KeyError, match="origin_wgs84"):
        origin_from_config({})
