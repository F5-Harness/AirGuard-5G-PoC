"""Kiểm thử khói (#2): chạy pipeline một đoạn ngắn, phải phát hiện được UAV.

    uv run python -m airguard.eval.smoke --scenario S1 --seed 7

Bắt lỗi tích hợp channel → dsp → tracker: ``pipeline.run`` chạy ``eval.smoke.duration_s``
giây đầu của kịch bản, rồi so phát hiện với giá trị đúng của UAV. Thoát mã 0 khi đạt,
1 khi không đạt. Báo cáo JSON in ra stdout.

Giá trị đúng tính từ ``scenario.uav`` (bay thẳng đều, ``start_m``, ``velocity_mps``) tại giữa
CPI, ``(cpi + 0.5) * cpi_s``, theo quy ước của ``Detection``; không dùng gì từ bộ sinh kênh
ngoài vị trí UE, gNB.

Một cặp (CPI, UE) **trúng** khi có ít nhất một phát hiện của UE đó trong CPI đó với
``|r_bi - r_bi đúng| ≤ eval.smoke.r_bi_tol_m`` và sai lệch ``rdot_bi`` tính vòng theo chu kỳ
``λ · prf`` không quá ``eval.smoke.rdot_bi_tol_mps``: FFT chậm thời gian chỉ đo Doppler theo
modulo ``prf``, nên lệch một số nguyên chu kỳ vẫn tính là trúng. **Đạt** khi cả hai:

* tỉ lệ cặp trúng ≥ ``eval.smoke.min_hit_ratio``;
* số phát hiện không khớp UAV trung bình mỗi cặp ≤ ``eval.smoke.max_false_per_pair``, để bộ
  dò báo gần như mọi ô (ngưỡng CFAR sai) không lọt.

Giới hạn của phép kiểm, cần biết khi chỉnh ngưỡng:

* Chỉ kiểm phát hiện. Track và cảnh báo chỉ được đếm trong báo cáo (``n_tracks``,
  ``n_alerts``); ``tracker`` hay ``geofence`` lỗi thì chỉ bị bắt khi chúng ném ngoại lệ.
* Sai thời điểm dưới khoảng một CPI không bị bắt: trong một CPI ``r_bi`` đổi vài mét, nhỏ
  hơn ``r_bi_tol_m``.
* Kịch bản có ``|rdot_bi|`` sát ``λ · prf / 2`` (như S1 cũ bay 8 m/s, #58) thì đảo dấu Doppler
  chỉ lệch ``λ · prf - 2|rdot_bi|`` sau khi tính vòng, có thể lọt ``rdot_bi_tol_mps``. S1 hiện
  tại (7 m/s) lệch ≥ 4,2 m/s.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import numbers
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.constants import c

from airguard import pipeline
from airguard.io.config import cpi_duration_s, load_scenario
from airguard.io.mock import bistatic_measurements, wrap_doppler_hz
from airguard.types import Detection

SETTING_KEYS = (
    "duration_s",
    "r_bi_tol_m",
    "rdot_bi_tol_mps",
    "min_hit_ratio",
    "max_false_per_pair",
)


def smoke_settings(cfg: dict[str, Any]) -> dict[str, float]:
    """Các khóa ``eval.smoke`` đã kiểm tra: ``duration_s`` (s), ``r_bi_tol_m`` (m),
    ``rdot_bi_tol_mps`` (m/s) là số hữu hạn > 0; ``min_hit_ratio`` trong (0, 1];
    ``max_false_per_pair`` là số hữu hạn ≥ 0.

    Raises:
        ValueError: thiếu khóa, sai kiểu hoặc ngoài khoảng cho phép.
    """
    raw = cfg.get("eval", {}).get("smoke", {})
    settings: dict[str, float] = {}
    for key in SETTING_KEYS:
        name = f"eval.smoke.{key}"
        if key not in raw:
            raise ValueError(f"Thiếu khóa cấu hình {name}")
        value = raw[key]
        if isinstance(value, bool) or not isinstance(value, numbers.Real):
            raise ValueError(f"{name} phải là số, nhận {value!r}")
        value = float(value)
        if key == "max_false_per_pair":
            if not (math.isfinite(value) and value >= 0):
                raise ValueError(f"{name} phải là số hữu hạn ≥ 0, nhận {value!r}")
        elif not (math.isfinite(value) and value > 0):
            raise ValueError(f"{name} phải là số hữu hạn > 0, nhận {value!r}")
        settings[key] = value
    if settings["min_hit_ratio"] > 1:
        raise ValueError(f"eval.smoke.min_hit_ratio phải ≤ 1, nhận {settings['min_hit_ratio']!r}")
    return settings


def shorten(cfg: dict[str, Any]) -> dict[str, Any]:
    """Bản sao của ``cfg`` với ``scenario.duration_s = eval.smoke.duration_s``.

    Raises:
        ValueError: kịch bản không có ``scenario.duration_s``, hoặc ngắn hơn đoạn khói.
    """
    duration_s = smoke_settings(cfg)["duration_s"]
    scenario = cfg.get("scenario", {})
    if "duration_s" not in scenario:
        raise ValueError(f"Kịch bản {scenario.get('id')!r} thiếu khóa scenario.duration_s")
    if duration_s > scenario["duration_s"]:
        raise ValueError(
            f"eval.smoke.duration_s = {duration_s:g} s dài hơn scenario.duration_s = "
            f"{scenario['duration_s']:g} s của kịch bản {scenario.get('id')!r}"
        )
    short = copy.deepcopy(cfg)
    short["scenario"]["duration_s"] = duration_s
    return short


def truth_bistatic(
    cfg: dict[str, Any], n_cpi: int
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """``r_bi`` (m) và ``rdot_bi`` (m/s) đúng của ``scenario.uav`` tại giữa ``n_cpi`` CPI đầu.

    Returns:
        Hai mảng shape ``(n_cpi, U)``, ``U = len(channel.ues_m)``.

    Raises:
        ValueError: thiếu ``scenario.uav`` hoặc ``channel.ues_m`` không có UE nào.
    """
    uav = cfg.get("scenario", {}).get("uav")
    if uav is None:
        raise ValueError(
            f"Kịch bản {cfg.get('scenario', {}).get('id')!r} thiếu scenario.uav "
            "(start_m, velocity_mps) để tính giá trị đúng"
        )
    ch = cfg["channel"]
    ues = np.asarray(ch["ues_m"], dtype=float)
    if ues.ndim != 2 or ues.shape[0] == 0 or ues.shape[1] != 3:
        raise ValueError(f"channel.ues_m phải có shape (U, 3) với U ≥ 1, nhận {ch['ues_m']!r}")
    t_mid = (np.arange(n_cpi) + 0.5) * cpi_duration_s(cfg)
    start = np.asarray(uav["start_m"], dtype=float)
    vel = np.asarray(uav["velocity_mps"], dtype=float)
    pos = start + t_mid[:, np.newaxis] * vel
    r_bi, rdot_bi, _ = bistatic_measurements(
        pos,
        np.broadcast_to(vel, pos.shape),
        ues,
        np.asarray(ch["gnb_m"], dtype=float),
        np.asarray(ch["antenna_axis"], dtype=float),
    )
    return r_bi, rdot_bi


@dataclass(frozen=True)
class SmokeScore:
    """Kết quả chấm phát hiện so với UAV.

    Attributes:
        hits: shape ``(n_cpi, U)``; ``True`` khi cặp (CPI, UE) có phát hiện trúng UAV.
        n_detections: tổng số phát hiện được chấm.
        n_false: số phát hiện không khớp UAV ở CPI và UE của nó.
        min_hit_ratio: ngưỡng đạt (``eval.smoke.min_hit_ratio``).
        max_false_per_pair: ngưỡng phát hiện sai (``eval.smoke.max_false_per_pair``).
    """

    hits: NDArray[np.bool_]
    n_detections: int
    n_false: int
    min_hit_ratio: float
    max_false_per_pair: float

    @property
    def hit_ratio(self) -> float:
        """Tỉ lệ cặp (CPI, UE) trúng, trong [0, 1]."""
        return float(self.hits.mean())

    @property
    def hit_ratio_per_ue(self) -> list[float]:
        """Tỉ lệ CPI trúng của từng UE, theo thứ tự ``channel.ues_m``."""
        return [float(v) for v in self.hits.mean(axis=0)]

    @property
    def false_per_pair(self) -> float:
        """Số phát hiện không khớp UAV trung bình mỗi cặp (CPI, UE)."""
        return self.n_false / self.hits.size

    @property
    def passed(self) -> bool:
        return (
            self.hit_ratio >= self.min_hit_ratio and self.false_per_pair <= self.max_false_per_pair
        )


def score(detections: Sequence[Detection], cfg: dict[str, Any], n_cpi: int) -> SmokeScore:
    """Chấm ``detections`` của ``n_cpi`` CPI đầu so với ``truth_bistatic``.

    Raises:
        ValueError: có phát hiện với ``cpi ≥ n_cpi`` hoặc ``ue_id ≥ U``; hoặc
            ``eval.smoke.rdot_bi_tol_mps ≥ λ · prf / 2``, khi đó mọi ``rdot_bi`` đều khớp.
    """
    settings = smoke_settings(cfg)
    lambda_m = c / cfg["channel"]["carrier_hz"]
    prf_hz = 1.0 / cfg["channel"]["srs_period_s"]
    half_span_mps = lambda_m * prf_hz / 2
    if settings["rdot_bi_tol_mps"] >= half_span_mps:
        raise ValueError(
            f"eval.smoke.rdot_bi_tol_mps = {settings['rdot_bi_tol_mps']:g} m/s phải nhỏ hơn "
            f"λ · prf / 2 = {half_span_mps:.3f} m/s"
        )
    r_true, rdot_true = truth_bistatic(cfg, n_cpi)
    n_ue = r_true.shape[1]
    cpi = np.array([d.cpi for d in detections], dtype=int)
    ue = np.array([d.ue_id for d in detections], dtype=int)
    outside = (cpi >= n_cpi) | (ue >= n_ue)
    if outside.any():
        bad = detections[int(np.flatnonzero(outside)[0])]
        raise ValueError(
            f"Phát hiện ngoài lần chạy ({n_cpi} CPI, {n_ue} UE): cpi={bad.cpi}, ue_id={bad.ue_id}"
        )

    r_err = np.array([d.r_bi for d in detections], dtype=float) - r_true[cpi, ue]
    rdot_err = np.array([d.rdot_bi for d in detections], dtype=float) - rdot_true[cpi, ue]
    doppler_err_hz = wrap_doppler_hz(-rdot_err / lambda_m, prf_hz)
    matched = (np.abs(r_err) <= settings["r_bi_tol_m"]) & (
        np.abs(doppler_err_hz) * lambda_m <= settings["rdot_bi_tol_mps"]
    )

    hits = np.zeros((n_cpi, n_ue), dtype=bool)
    hits[cpi[matched], ue[matched]] = True
    return SmokeScore(
        hits=hits,
        n_detections=len(detections),
        n_false=int((~matched).sum()),
        min_hit_ratio=settings["min_hit_ratio"],
        max_false_per_pair=settings["max_false_per_pair"],
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m airguard.eval.smoke",
        description="Kiểm thử khói: chạy pipeline ngắn, thoát mã 1 nếu không thấy UAV.",
    )
    parser.add_argument("--scenario", default="S1", help="tên kịch bản trong config/scenarios/")
    parser.add_argument("--seed", type=int, default=None, help="ghi đè run.seed trong cấu hình")
    parser.add_argument("--config-dir", default=None, help="thư mục cấu hình (mặc định: config/)")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # console Windows mặc định không phải UTF-8
        sys.stdout.reconfigure(encoding="utf-8")

    args = build_parser().parse_args(argv)
    cfg = load_scenario(args.scenario, config_dir=args.config_dir)
    if args.seed is not None:
        cfg.setdefault("run", {})["seed"] = args.seed

    short = shorten(cfg)
    start_s = time.perf_counter()
    result = pipeline.run(short)
    elapsed_s = time.perf_counter() - start_s
    result_score = score(result.detections, short, result.n_cpi)
    report = {
        "scenario": result.scenario_id,
        "seed": result.seed,
        "n_cpi": result.n_cpi,
        "n_ue": int(result_score.hits.shape[1]),
        "n_detections": result_score.n_detections,
        "n_hit": int(result_score.hits.sum()),
        "n_false": result_score.n_false,
        "hit_ratio": result_score.hit_ratio,
        "hit_ratio_per_ue": result_score.hit_ratio_per_ue,
        "min_hit_ratio": result_score.min_hit_ratio,
        "false_per_pair": result_score.false_per_pair,
        "max_false_per_pair": result_score.max_false_per_pair,
        "n_tracks": len(result.tracks),
        "n_alerts": len(result.alerts),
        "elapsed_s": round(elapsed_s, 3),
        "passed": result_score.passed,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if result_score.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
