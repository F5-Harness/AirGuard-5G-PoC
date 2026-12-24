"""Đọc cấu hình YAML: ``config/base.yaml`` gộp với ``config/scenarios/<tên>.yaml``.

Kịch bản chỉ cần ghi những khóa khác với base; dict lồng nhau được gộp đệ quy,
các giá trị khác (số, chuỗi, list) ở kịch bản thay thế giá trị ở base.

Thư mục cấu hình mặc định là ``config/`` tính từ thư mục đang chạy lệnh; đặt biến
môi trường ``AIRGUARD_CONFIG_DIR`` để dùng thư mục khác.
"""

from __future__ import annotations

import copy
import math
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


def cpi_duration_s(cfg: dict[str, Any]) -> float:
    """Độ dài một CPI (s) = ``channel.srs_per_cpi * channel.srs_period_s``.

    ``run.cpi_ms`` ghi lại cùng giá trị này (dùng làm hạn thời gian xử lý mỗi CPI);
    hai nơi lệch nhau quá 1 µs thì báo ``ValueError`` thay vì chọn ngầm một bên.
    """
    ch = cfg["channel"]
    duration_s = ch["srs_per_cpi"] * ch["srs_period_s"]
    declared_s = cfg["run"]["cpi_ms"] / 1000.0
    if not math.isclose(duration_s, declared_s, rel_tol=0.0, abs_tol=1e-6):
        raise ValueError(
            f"run.cpi_ms = {cfg['run']['cpi_ms']} ms lệch với channel.srs_per_cpi × "
            f"channel.srs_period_s = {duration_s * 1000:g} ms"
        )
    return duration_s


def num_cpis(cfg: dict[str, Any]) -> int:
    """Số CPI trọn vẹn trong ``scenario.duration_s``; CPI dở dang ở cuối bị bỏ."""
    duration_s = cfg["scenario"]["duration_s"]
    if duration_s <= 0:
        raise ValueError(f"scenario.duration_s phải > 0, nhận {duration_s!r}")
    # Cộng 1e-9 để 0.64 / 0.32 không ra 1.9999999 vì sai số dấu phẩy động.
    return math.floor(duration_s / cpi_duration_s(cfg) + 1e-9)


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
