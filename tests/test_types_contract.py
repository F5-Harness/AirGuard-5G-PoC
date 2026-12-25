"""Hợp đồng dữ liệu trong airguard.types: tạo được, bất biến, từ chối giá trị sai."""

import dataclasses
import json
import math

import numpy as np
import pytest

from airguard.types import ALERT_LEVELS, Alert, Detection, Track

VALID_DETECTION = {
    "cpi": 0,
    "ue_id": 1,
    "r_bi": 512.0,
    "rdot_bi": -8.0,
    "theta": 0.3,
    "power_db": 12.5,
}
VALID_TRACK = {
    "track_id": 0,
    "cpi": 4,
    "x": 800.0,
    "y": 0.0,
    "z": 120.0,
    "vx": -8.0,
    "vy": 0.0,
    "vz": 0.0,
}
VALID_ALERT = {
    "cpi": 3,
    "t": 1.28,
    "track_id": 0,
    "level": "canh_bao",
    "zone_id": "Z-MOCK",
    "distance_m": 120.5,
}


def test_detection_import_path_from_issue_10_works():
    from airguard.types import Detection as Imported

    assert Imported is Detection


def test_alert_levels_are_ordered_low_to_high():
    assert ALERT_LEVELS == ("theo_doi", "canh_bao", "khan")


@pytest.mark.parametrize(
    ("cls", "fields"),
    [(Detection, VALID_DETECTION), (Track, VALID_TRACK), (Alert, VALID_ALERT)],
)
def test_valid_values_construct_and_are_frozen(cls, fields):
    obj = cls(**fields)
    assert dataclasses.asdict(obj) == fields
    first_field = next(iter(fields))
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(obj, first_field, 1)


@pytest.mark.parametrize(
    ("cls", "base", "field", "bad"),
    [
        (Detection, VALID_DETECTION, "cpi", -1),
        (Detection, VALID_DETECTION, "ue_id", -1),
        (Detection, VALID_DETECTION, "r_bi", -1.0),
        (Detection, VALID_DETECTION, "theta", math.pi / 2 + 1e-6),
        (Detection, VALID_DETECTION, "power_db", math.nan),
        (Detection, VALID_DETECTION, "rdot_bi", math.inf),
        (Track, VALID_TRACK, "track_id", -1),
        (Track, VALID_TRACK, "cpi", -1),
        (Track, VALID_TRACK, "x", math.nan),
        (Track, VALID_TRACK, "vz", -math.inf),
        (Alert, VALID_ALERT, "t", -0.1),
        (Alert, VALID_ALERT, "t", math.nan),
        (Alert, VALID_ALERT, "track_id", -1),
        (Alert, VALID_ALERT, "level", "nguy_hiem"),
        (Alert, VALID_ALERT, "cpi", -1),
        (Alert, VALID_ALERT, "distance_m", -0.1),
        (Alert, VALID_ALERT, "distance_m", math.inf),
        (Alert, VALID_ALERT, "distance_m", math.nan),
        (Alert, VALID_ALERT, "zone_id", ""),
        (Alert, VALID_ALERT, "zone_id", "  "),
    ],
)
def test_invalid_field_raises_value_error(cls, base, field, bad):
    with pytest.raises(ValueError, match=field):
        cls(**{**base, field: bad})


@pytest.mark.parametrize("theta", [-math.pi / 2, 0.0, math.pi / 2])
def test_detection_theta_boundaries_are_accepted(theta):
    assert Detection(**{**VALID_DETECTION, "theta": theta}).theta == theta


def test_numpy_scalars_become_python_numbers_and_serialize_to_json():
    d = Detection(
        cpi=np.int64(3),
        ue_id=np.intp(1),
        r_bi=np.float64(512.0),
        rdot_bi=np.float32(-8.0),
        theta=0,
        power_db=np.float64(12.5),
    )
    row = dataclasses.asdict(d)
    assert [type(row[k]) for k in row] == [int, int, float, float, float, float]
    assert json.loads(json.dumps(row)) == row


def test_numpy_scalars_in_alert_become_python_types_and_serialize_to_json():
    a = Alert(
        cpi=np.int64(3),
        t=np.float64(1.28),
        track_id=np.intp(0),
        level=np.str_("canh_bao"),
        zone_id=np.str_("Z-MOCK"),
        distance_m=np.float32(120.5),
    )
    row = dataclasses.asdict(a)
    assert [type(row[k]) for k in row] == [int, float, int, str, str, float]
    assert json.loads(json.dumps(row)) == row


@pytest.mark.parametrize(
    ("distance_m", "level"),
    [
        pytest.param(0.0, "canh_bao", id="trong-vung-cam-bay-ngoai-hanh-lang"),
        pytest.param(0.0, "theo_doi", id="tren-tran-hanh-lang-3d"),
        pytest.param(0.0, "khan", id="trong-hanh-lang"),
        pytest.param(12.0, "khan", id="geofence-giu-muc-sau-khi-ra-khoi-vung"),
    ],
)
def test_alert_level_is_not_derived_from_distance(distance_m, level):
    # distance_m = 0 chỉ nói hình chiếu ngang của track nằm trong đa giác zone_id. Mức do
    # geofence quyết định theo vùng hai lớp (vùng cấm bay, hành lang 3D), nên Alert không
    # ép quan hệ nào giữa distance_m và level (#61).
    alert = Alert(**{**VALID_ALERT, "distance_m": distance_m, "level": level})
    assert (alert.distance_m, alert.level) == (distance_m, level)


@pytest.mark.parametrize(
    ("cls", "base", "field", "bad"),
    [
        (Detection, VALID_DETECTION, "cpi", 1.5),
        (Detection, VALID_DETECTION, "ue_id", True),
        (Detection, VALID_DETECTION, "r_bi", "512"),
        (Detection, VALID_DETECTION, "power_db", False),
        (Track, VALID_TRACK, "track_id", 0.0),
        (Track, VALID_TRACK, "x", None),
        (Alert, VALID_ALERT, "track_id", "0"),
        (Alert, VALID_ALERT, "t", True),
        (Alert, VALID_ALERT, "cpi", True),
        (Alert, VALID_ALERT, "zone_id", 5),
        (Alert, VALID_ALERT, "zone_id", None),
        (Alert, VALID_ALERT, "distance_m", "1"),
    ],
)
def test_wrong_type_raises_type_error(cls, base, field, bad):
    with pytest.raises(TypeError, match=field):
        cls(**{**base, field: bad})
