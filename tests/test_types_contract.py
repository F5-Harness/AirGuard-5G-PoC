"""Hợp đồng dữ liệu trong airguard.types: tạo được, bất biến, từ chối giá trị sai."""

import dataclasses
import math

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
VALID_ALERT = {"t": 1.28, "track_id": 0, "level": "canh_bao"}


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
    ],
)
def test_invalid_field_raises_value_error(cls, base, field, bad):
    with pytest.raises(ValueError, match=field):
        cls(**{**base, field: bad})


@pytest.mark.parametrize("theta", [-math.pi / 2, 0.0, math.pi / 2])
def test_detection_theta_boundaries_are_accepted(theta):
    assert Detection(**{**VALID_DETECTION, "theta": theta}).theta == theta
