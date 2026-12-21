"""Điểm vào dòng lệnh: ``python -m airguard --scenario S1 --seed 7`` (hoặc ``make run``)."""

from __future__ import annotations

import argparse
import json
import sys

from airguard import __version__
from airguard.io.config import load_scenario


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="airguard", description="Chạy pipeline AirGuard 5G PoC.")
    parser.add_argument("--scenario", default="S1", help="tên kịch bản trong config/scenarios/")
    parser.add_argument("--seed", type=int, default=None, help="ghi đè run.seed trong cấu hình")
    parser.add_argument("--config-dir", default=None, help="thư mục cấu hình (mặc định: config/)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # console Windows mặc định không phải UTF-8
        sys.stdout.reconfigure(encoding="utf-8")

    args = build_parser().parse_args(argv)
    cfg = load_scenario(args.scenario, config_dir=args.config_dir)
    if args.seed is not None:
        cfg.setdefault("run", {})["seed"] = args.seed

    print(json.dumps(cfg, ensure_ascii=False, indent=2))
    # TODO(eval): nối pipeline channel -> dsp -> tracker -> geofence khi các mô-đun sẵn sàng.
    print("Pipeline chưa được nối: hiện lệnh này chỉ in cấu hình đã gộp của kịch bản.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
