"""Kiểm tra cấu trúc package: mọi mô-đun đều import được."""

import importlib

import pytest

import airguard

MODULES = ["channel", "dsp", "tracker", "geofence", "io", "eval"]


def test_version_is_set():
    assert airguard.__version__ != "0.0.0"


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name):
    module = importlib.import_module(f"airguard.{name}")
    assert module.__doc__, f"airguard.{name} cần docstring mô tả nhiệm vụ và người phụ trách"
