"""Đọc cấu hình YAML: ``config/base.yaml`` gộp với ``config/scenarios/<tên>.yaml``.

Kịch bản chỉ cần ghi những khóa khác với base; dict lồng nhau được gộp đệ quy,
các giá trị khác (số, chuỗi, list) ở kịch bản thay thế giá trị ở base.

Thư mục cấu hình mặc định là ``config/`` tính từ thư mục đang chạy lệnh; đặt biến
môi trường ``AIRGUARD_CONFIG_DIR`` để dùng thư mục khác.
"""

from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR_ENV = "AIRGUARD_CONFIG_DIR"


def resolve_config_dir(config_dir: str | Path | None = None) -> Path:
    """Trả về thư mục cấu hình: tham số truyền vào, rồi biến môi trường, rồi ``config/``."""
    if config_dir is not None:
        return Path(config_dir)
    return Path(os.environ.get(CONFIG_DIR_ENV, "config"))


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Gộp ``override`` vào bản sao của ``base``; không sửa hai dict đầu vào."""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Đọc một tệp YAML có gốc là mapping; tệp rỗng cho ra dict rỗng."""
    with Path(path).open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(
            f"{path}: gốc của tệp cấu hình phải là mapping, nhận {type(data).__name__}"
        )
    return data


def list_scenarios(config_dir: str | Path | None = None) -> list[str]:
    """Tên các kịch bản có trong ``<config_dir>/scenarios/``, đã sắp xếp."""
    scenario_dir = resolve_config_dir(config_dir) / "scenarios"
    return sorted(p.stem for p in scenario_dir.glob("*.yaml"))


def load_scenario(name: str, config_dir: str | Path | None = None) -> dict[str, Any]:
    """Cấu hình đầy đủ của kịch bản ``name`` (ví dụ ``"S1"``): base gộp với kịch bản."""
    root = resolve_config_dir(config_dir)
    path = root / "scenarios" / f"{name}.yaml"
    if not path.is_file():
        available = ", ".join(list_scenarios(root)) or "không có"
        raise FileNotFoundError(f"Không thấy kịch bản {name!r} tại {path} (có sẵn: {available})")
    cfg = deep_merge(load_yaml(root / "base.yaml"), load_yaml(path))
    cfg.setdefault("scenario", {}).setdefault("id", name)
    return cfg
