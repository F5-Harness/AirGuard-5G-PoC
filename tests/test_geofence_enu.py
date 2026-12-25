"""Tests for Tan Son Nhat OSM GeoJSON data and WGS84-to-ENU conversion (#28)."""

from __future__ import annotations

import dataclasses
import json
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


def _point_in_polygon_2d(px: float, py: float, ring_xy: np.ndarray) -> bool:
    """Ray-casting check for whether ``(px, py)`` lies strictly inside a closed 2D polygon."""
    inside = False
    n = len(ring_xy)
    for i in range(n - 1):
        x1, y1 = float(ring_xy[i, 0]), float(ring_xy[i, 1])
        x2, y2 = float(ring_xy[i + 1, 0]), float(ring_xy[i + 1, 1])
        if (y1 > py) != (y2 > py):
            x_intersect = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            if px < x_intersect:
                inside = not inside
    return inside


def test_enu_origin_defaults_coercion_boundaries_and_immutability():
    origin = EnuOrigin(lat_deg=10, lon_deg=106)
    assert origin.lat_deg == 10.0 and isinstance(origin.lat_deg, float)
    assert origin.lon_deg == 106.0 and isinstance(origin.lon_deg, float)
    assert origin.alt_m == 0.0 and isinstance(origin.alt_m, float)

    # Exact boundary coordinates and negative ellipsoidal altitude are valid
    for lat_deg, lon_deg, alt_m in [
        (-90.0, -180.0, -100.0),
        (90.0, 180.0, 8848.86),
        (0.0, 0.0, 0.0),
    ]:
        o = EnuOrigin(lat_deg=lat_deg, lon_deg=lon_deg, alt_m=alt_m)
        assert (o.lat_deg, o.lon_deg, o.alt_m) == (lat_deg, lon_deg, alt_m)

    with pytest.raises(dataclasses.FrozenInstanceError):
        origin.lat_deg = 11.0  # type: ignore[misc]


@pytest.mark.parametrize(
    ("kwargs", "exc"),
    [
        ({"lat_deg": True, "lon_deg": 106.6, "alt_m": 0.0}, TypeError),
        ({"lat_deg": 10.8, "lon_deg": False, "alt_m": 0.0}, TypeError),
        ({"lat_deg": 10.8, "lon_deg": 106.6, "alt_m": True}, TypeError),
        ({"lat_deg": "10.8", "lon_deg": 106.6, "alt_m": 0.0}, TypeError),
        ({"lat_deg": 10.8, "lon_deg": None, "alt_m": 0.0}, TypeError),
        ({"lat_deg": math.nan, "lon_deg": 106.6, "alt_m": 0.0}, ValueError),
        ({"lat_deg": 10.8, "lon_deg": math.inf, "alt_m": 0.0}, ValueError),
        ({"lat_deg": 10.8, "lon_deg": 106.6, "alt_m": -math.inf}, ValueError),
        ({"lat_deg": -90.001, "lon_deg": 106.6, "alt_m": 0.0}, ValueError),
        ({"lat_deg": 90.001, "lon_deg": 106.6, "alt_m": 0.0}, ValueError),
        ({"lat_deg": 10.8, "lon_deg": -180.001, "alt_m": 0.0}, ValueError),
        ({"lat_deg": 10.8, "lon_deg": 180.001, "alt_m": 0.0}, ValueError),
    ],
)
def test_enu_origin_rejects_invalid_values(kwargs, exc):
    with pytest.raises(exc):
        EnuOrigin(**kwargs)


def test_to_enu_cardinal_signs_and_default_altitude():
    d_deg = 1.0 / 60.0

    # South and West displacements yield negative North and negative East components
    south_pt = to_enu(
        TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg - d_deg, TSN_ORIGIN.alt_m, origin=TSN_ORIGIN
    )
    west_pt = to_enu(
        TSN_ORIGIN.lon_deg - d_deg, TSN_ORIGIN.lat_deg, TSN_ORIGIN.alt_m, origin=TSN_ORIGIN
    )
    down_pt = to_enu(
        TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg, TSN_ORIGIN.alt_m - 50.0, origin=TSN_ORIGIN
    )

    np.testing.assert_allclose(south_pt[0], 0.0, atol=1e-6)
    assert south_pt[1] < -1800.0 and south_pt[2] < 0.0
    assert west_pt[0] < -1800.0 and west_pt[2] < 0.0
    np.testing.assert_allclose(down_pt, [0.0, 0.0, -50.0], atol=1e-9)

    # Default alt_m=0.0 at origin lat/lon produces up = -origin.alt_m (-10.0 m)
    default_alt_pt = to_enu(TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg, origin=TSN_ORIGIN)
    np.testing.assert_allclose(default_alt_pt, [0.0, 0.0, -TSN_ORIGIN.alt_m], atol=1e-9)


def test_to_enu_preserves_3d_ecef_euclidean_chord_distance():
    """ECEF -> ENU is an orthogonal rigid-body transform, so 3D Euclidean distances are exact."""
    ecef_tf = Transformer.from_crs("EPSG:4979", "EPSG:4978", always_xy=True)
    pts = [
        (106.6371299, 10.8150186, 10.0),
        (106.6695315, 10.8237028, 125.0),
        (-122.4194, 37.7749, 500.0),  # Cross-hemisphere pair to stress rigid isometry
    ]
    lons = np.array([p[0] for p in pts])
    lats = np.array([p[1] for p in pts])
    alts = np.array([p[2] for p in pts])

    enu = to_enu(lons, lats, alts, origin=TSN_ORIGIN)
    x, y, z = ecef_tf.transform(lons, lats, alts)
    ecef = np.stack([x, y, z], axis=-1)

    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            d_enu = float(np.linalg.norm(enu[i] - enu[j]))
            d_ecef = float(np.linalg.norm(ecef[i] - ecef[j]))
            # Earth-scale chord distance (~12,500 km) agrees to < 1e-7 m in float64
            np.testing.assert_allclose(d_enu, d_ecef, rtol=1e-14, atol=1e-7)


def test_to_enu_broadcasting_nd_arrays_empty_array_and_immutability():
    # 2D (2, 3) grid with scalar altitude -> (2, 3, 3) float64
    lons_2d = np.array([[106.64, 106.65, 106.66], [106.64, 106.65, 106.66]], dtype=np.float64)
    lats_2d = np.array([[10.81, 10.81, 10.81], [10.83, 10.83, 10.83]], dtype=np.float64)
    lons_orig = lons_2d.copy()
    lats_orig = lats_2d.copy()

    enu_2d = to_enu(lons_2d, lats_2d, 25.0, origin=TSN_ORIGIN)
    assert enu_2d.shape == (2, 3, 3)
    assert enu_2d.dtype == np.float64
    np.testing.assert_array_equal(lons_2d, lons_orig)
    np.testing.assert_array_equal(lats_2d, lats_orig)

    # Scalar lon broadcast with 1D lat and 1D alt -> (3, 3)
    enu_bc = to_enu(
        TSN_ORIGIN.lon_deg,
        np.array([10.81, 10.8188, 10.83]),
        np.array([10.0, 10.0, 10.0]),
        origin=TSN_ORIGIN,
    )
    assert enu_bc.shape == (3, 3)
    np.testing.assert_allclose(enu_bc[1], [0.0, 0.0, 0.0], atol=1e-9)

    # Empty 1D array edge case -> (0, 3) float64
    enu_empty = to_enu(np.array([]), np.array([]), origin=TSN_ORIGIN)
    assert enu_empty.shape == (0, 3)
    assert enu_empty.dtype == np.float64


@pytest.mark.parametrize(
    "origin",
    [
        EnuOrigin(lat_deg=90.0, lon_deg=0.0, alt_m=0.0),
        EnuOrigin(lat_deg=-90.0, lon_deg=0.0, alt_m=0.0),
        EnuOrigin(lat_deg=0.0, lon_deg=0.0, alt_m=0.0),
        EnuOrigin(lat_deg=-33.8688, lon_deg=-151.2093, alt_m=50.0),
    ],
)
def test_to_enu_extreme_origins_match_pyproj_topocentric(origin):
    pipeline = (
        f"+proj=pipeline +step +proj=cart +ellps=WGS84 "
        f"+step +proj=topocentric +ellps=WGS84 "
        f"+lon_0={origin.lon_deg} +lat_0={origin.lat_deg} +h_0={origin.alt_m}"
    )
    ref_tf = Transformer.from_pipeline(pipeline)

    lons = np.array([origin.lon_deg, 106.6520, -180.0, 180.0])
    lats = np.array([origin.lat_deg, 10.8188, 0.0, 0.0])
    alts = np.array([origin.alt_m, 100.0, 0.0, 0.0])

    actual = to_enu(lons, lats, alts, origin=origin)
    ref_e, ref_n, ref_u = ref_tf.transform(lons, lats, alts)
    expected = np.stack([ref_e, ref_n, ref_u], axis=-1)

    # Global-scale coordinates match PROJ topocentric to < 1e-7 m in float64
    np.testing.assert_allclose(actual, expected, rtol=0.0, atol=1e-7)


def test_to_enu_antimeridian_longitude_continuity():
    enu_pos = to_enu(180.0, 10.8188, 0.0, origin=TSN_ORIGIN)
    enu_neg = to_enu(-180.0, 10.8188, 0.0, origin=TSN_ORIGIN)

    # +180 deg and -180 deg represent the exact same meridian on WGS84
    np.testing.assert_allclose(enu_pos, enu_neg, rtol=0.0, atol=1e-7)


@pytest.mark.parametrize(
    ("lon", "lat", "alt"),
    [
        (-180.001, 10.8, 0.0),
        (106.6, 90.001, 0.0),
        (106.6, math.nan, 0.0),
        (math.inf, 10.8, 0.0),
        (106.6, 10.8, -math.inf),
        ([106.6, 181.0], [10.8, 10.8], 0.0),
        ([106.6, 106.6], [10.8, -90.5], 0.0),
        ([106.6, 106.6], [10.8, 10.8], [0.0, math.nan]),
        ([106.6, 106.7], [10.8, 10.8, 10.9], 0.0),
    ],
)
def test_to_enu_rejects_additional_invalid_coordinates_and_shapes(lon, lat, alt):
    with pytest.raises(ValueError):
        to_enu(lon, lat, alt, origin=TSN_ORIGIN)


def test_origin_from_config_precedence_and_defaults():
    # geofence.origin_wgs84 takes precedence over channel.origin_wgs84
    cfg_both = {
        "geofence": {"origin_wgs84": {"lat_deg": 10.82, "lon_deg": 106.66}},
        "channel": {"origin_wgs84": {"lat_deg": 10.81, "lon_deg": 106.65, "alt_m": 15.0}},
    }
    assert origin_from_config(cfg_both) == EnuOrigin(lat_deg=10.82, lon_deg=106.66, alt_m=0.0)

    # Empty or null (YAML blank) geofence section falls back to channel.origin_wgs84
    for geofence_val in ({}, None):
        cfg_fallback = {
            "geofence": geofence_val,
            "channel": {"origin_wgs84": {"lat_deg": 10.8188, "lon_deg": 106.6520}},
        }
        assert origin_from_config(cfg_fallback) == EnuOrigin(
            lat_deg=10.8188, lon_deg=106.6520, alt_m=0.0
        )


@pytest.mark.parametrize(
    ("cfg", "exc"),
    [
        ({"geofence": None, "channel": None}, KeyError),
        ({"geofence": "bad"}, TypeError),
        ({"geofence": None, "channel": "bad"}, TypeError),
        ({"geofence": {"origin_wgs84": {"lat_deg": 10.8}}}, KeyError),
        ({"channel": {"origin_wgs84": {"lon_deg": 106.6}}}, KeyError),
        ({"geofence": {"origin_wgs84": {"lat_deg": 95.0, "lon_deg": 106.6}}}, ValueError),
        ({"geofence": {"origin_wgs84": {"lat_deg": 10.8, "lon_deg": "bad"}}}, TypeError),
    ],
)
def test_origin_from_config_rejects_malformed_origin(cfg, exc):
    with pytest.raises(exc):
        origin_from_config(cfg)


def test_load_geojson_accepts_str_path_and_empty_feature_collection(tmp_path):
    empty_path = tmp_path / "empty.geojson"
    empty_path.write_text('{"type": "FeatureCollection", "features": []}', encoding="utf-8")

    loaded = load_geojson(str(empty_path))
    assert loaded == {"type": "FeatureCollection", "features": []}


def test_load_geojson_rejects_missing_malformed_and_invalid_root(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_geojson(tmp_path / "does_not_exist.geojson")

    bad_json = tmp_path / "bad.geojson"
    bad_json.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        load_geojson(bad_json)

    for idx, content in enumerate(
        [
            "[]",
            '{"type": "Feature", "geometry": null}',
            '{"type": "FeatureCollection"}',
            '{"type": "FeatureCollection", "features": {}}',
        ]
    ):
        p = tmp_path / f"invalid_{idx}.geojson"
        p.write_text(content, encoding="utf-8")
        with pytest.raises(ValueError, match=r"FeatureCollection|features"):
            load_geojson(p)


def test_geojson_feature_to_enu_altitude_modes_and_polygon_hole():
    # 3D LineString vertices: alt_m=None uses per-vertex 3rd coordinate
    feat_3d = {
        "type": "Feature",
        "geometry": {
            "type": "LineString",
            "coordinates": [
                [TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg, 10.0],
                [TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg, 85.0],
            ],
        },
    }
    enu_3d = geojson_feature_to_enu(feat_3d, TSN_ORIGIN)
    np.testing.assert_allclose(enu_3d, [[0.0, 0.0, 0.0], [0.0, 0.0, 75.0]], atol=1e-9)

    # Explicit alt_m overrides 3rd coordinate in GeoJSON
    enu_override = geojson_feature_to_enu(feat_3d, TSN_ORIGIN, alt_m=210.0)
    np.testing.assert_allclose(enu_override, [[0.0, 0.0, 200.0], [0.0, 0.0, 200.0]], atol=1e-9)

    # Polygon with exterior ring + interior hole converts only the exterior ring
    exterior = [
        [TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg],
        [TSN_ORIGIN.lon_deg + 0.001, TSN_ORIGIN.lat_deg],
        [TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg + 0.001],
        [TSN_ORIGIN.lon_deg, TSN_ORIGIN.lat_deg],
    ]
    hole = [
        [TSN_ORIGIN.lon_deg + 0.0001, TSN_ORIGIN.lat_deg + 0.0001],
        [TSN_ORIGIN.lon_deg + 0.0002, TSN_ORIGIN.lat_deg + 0.0001],
        [TSN_ORIGIN.lon_deg + 0.0001, TSN_ORIGIN.lat_deg + 0.0002],
        [TSN_ORIGIN.lon_deg + 0.0001, TSN_ORIGIN.lat_deg + 0.0001],
    ]
    poly_with_hole = {
        "type": "Feature",
        "geometry": {"type": "Polygon", "coordinates": [exterior, hole]},
    }
    enu_poly = geojson_feature_to_enu(poly_with_hole, TSN_ORIGIN, alt_m=30.0)
    assert enu_poly.shape == (4, 3)
    np.testing.assert_allclose(enu_poly[0], [0.0, 0.0, 20.0], atol=1e-9)
    np.testing.assert_allclose(enu_poly[0], enu_poly[-1], atol=1e-9)


@pytest.mark.parametrize(
    ("feature", "alt_m", "match"),
    [
        ({}, None, "geometry"),
        ({"geometry": None}, None, "geometry"),
        ({"geometry": "Polygon"}, None, "geometry"),
        ({"geometry": {"type": "Point", "coordinates": [106.65, 10.82]}}, None, "Polygon"),
        ({"geometry": {"type": "MultiPolygon", "coordinates": []}}, None, "Polygon"),
        ({"geometry": {"type": "Polygon", "coordinates": []}}, None, "exterior"),
        ({"geometry": {"type": "Polygon", "coordinates": [[]]}}, None, "exterior"),
        ({"geometry": {"type": "LineString", "coordinates": []}}, None, "no coordinates"),
        ({"geometry": {"type": "LineString", "coordinates": [[106.65]]}}, None, "at least"),
        (
            {"geometry": {"type": "Polygon", "coordinates": [[106.65, 10.82]]}},
            None,
            "at least",
        ),
        (
            {"geometry": {"type": "LineString", "coordinates": [[200.0, 10.82]]}},
            None,
            "lon_deg",
        ),
        (
            {"geometry": {"type": "LineString", "coordinates": [[106.65, 10.82]]}},
            math.nan,
            "finite",
        ),
    ],
)
def test_geojson_feature_to_enu_rejects_invalid_features(feature, alt_m, match):
    with pytest.raises(ValueError, match=match):
        geojson_feature_to_enu(feature, TSN_ORIGIN, alt_m=alt_m)


@pytest.mark.parametrize("bad_alt", [True, False, "10.0"])
def test_geojson_feature_to_enu_rejects_non_real_or_bool_alt_m(bad_alt):
    feat = {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": [[106.652, 10.8188]]},
    }
    with pytest.raises(TypeError, match="alt_m"):
        geojson_feature_to_enu(feat, TSN_ORIGIN, alt_m=bad_alt)


def test_tsn_geojson_strict_polygon_containment_parallel_runways_and_metadata(repo_root):
    data = load_geojson(repo_root / "data" / "geo" / "tsn.geojson")
    assert data["source"] == "OpenStreetMap"
    assert data["license"] == "ODbL-1.0"
    assert data["attribution"] == "© OpenStreetMap contributors"

    by_id = {f["properties"]["id"]: f for f in data["features"]}
    boundary_enu = geojson_feature_to_enu(by_id["TSN-AERODROME"], TSN_ORIGIN)

    # Ray-casting proves ENU origin (0, 0) lies strictly inside the 223-vertex aerodrome polygon
    assert _point_in_polygon_2d(0.0, 0.0, boundary_enu[:, :2])

    rwy_north = geojson_feature_to_enu(by_id["TSN-RWY-07L-25R"], TSN_ORIGIN)
    rwy_south = geojson_feature_to_enu(by_id["TSN-RWY-07R-25L"], TSN_ORIGIN)

    # Check both runways are parallel within 1 degree and separated by ~365 m laterally
    v_n = rwy_north[-1, :2] - rwy_north[0, :2]
    v_s = rwy_south[-1, :2] - rwy_south[0, :2]
    bearing_n = math.degrees(math.atan2(v_n[0], v_n[1])) % 180.0
    bearing_s = math.degrees(math.atan2(v_s[0], v_s[1])) % 180.0
    assert abs(bearing_n - bearing_s) < 1.0

    unit_dir = v_n / np.linalg.norm(v_n)
    unit_perp = np.array([-unit_dir[1], unit_dir[0]])
    mid_n = 0.5 * (rwy_north[0, :2] + rwy_north[-1, :2])
    mid_s = 0.5 * (rwy_south[0, :2] + rwy_south[-1, :2])
    lateral_sep_m = abs(float(np.dot(mid_n - mid_s, unit_perp)))
    assert 300.0 <= lateral_sep_m <= 450.0

    # All runway vertices lie within the airport boundary bounding box
    for rwy in (rwy_north, rwy_south):
        assert boundary_enu[:, 0].min() <= rwy[:, 0].min()
        assert rwy[:, 0].max() <= boundary_enu[:, 0].max()
        assert boundary_enu[:, 1].min() <= rwy[:, 1].min()
        assert rwy[:, 1].max() <= boundary_enu[:, 1].max()
