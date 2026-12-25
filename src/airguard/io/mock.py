"""Sinh bộ dữ liệu MẪU (mock run) cho giao diện, theo ``docs/data-contract.md``.

    uv run python -m airguard.io.mock --out results/mock

Tham số nằm trong ``config/mock.yaml`` (gộp đè lên ``base.yaml``). Mọi giá trị là giả lập
để dựng và thử giao diện, không phải kết quả thuật toán. ``Detection``, ``Track``,
``Alert`` được tạo qua ``airguard.types`` nên mỗi dòng dữ liệu đều đã qua kiểm tra giá trị.

Mô hình giả lập:

* Mỗi mục tiêu bay thẳng đều. Truth, track, alert lấy tại cuối CPI, ``(cpi + 1) * cpi_s``;
  detection và bản đồ RD đo trên cả CPI nên lấy tại giữa CPI, ``(cpi + 0.5) * cpi_s``.
* Truth có ở mọi CPI. Detection, track, alert và đỉnh trên bản đồ RD chỉ có ở các CPI mà
  mục tiêu nằm trong ``visible_s``; mỗi khoảng của ``visible_s`` là một ``track_id`` mới.
* Đo giả = giá trị hình học đúng + nhiễu Gauss (độ lệch chuẩn trong ``mock.noise``).
* Mức cảnh báo theo khoảng cách từ vị trí track (đúng các dòng của ``tracks``, đã làm
  tròn) tới vùng cấm hình chữ nhật, nên ``alerts`` luôn khớp ``tracks``.
* Bản đồ Range-Doppler: nền nhiễu mũ trung bình 1 (0 dB) cộng đỉnh Gauss có độ lệch
  chuẩn ``mock.rd.peak_width_bins`` ô tại ``(r_bi, f_D)`` của từng mục tiêu; ``rd_raw`` có thêm đường thẳng và vệt phản xạ tĩnh ở
  Doppler 0, ``rd_svd`` thì không (coi như SVD đã khử).
"""

from __future__ import annotations

import argparse
import json
import math
import numbers
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.constants import c

from airguard.io.config import (
    cpi_duration_s,
    deep_merge,
    load_yaml,
    num_cpis,
    resolve_config_dir,
)
from airguard.types import ALERT_LEVELS, Alert, Detection, Track

SCHEMA_VERSION = 2
MOCK_CONFIG_NAME = "mock.yaml"
TABLES = ("truth", "detections", "tracks", "alerts", "rd_raw", "rd_svd")
FLOAT_DIGITS = 4  # 0,1 mm, 0,1 mm/s, 0,1 mrad: thừa so với sai số đo giả
RD_DB_DIGITS = 1


def load_mock_config(config_dir: str | Path | None = None) -> dict[str, Any]:
    """``base.yaml`` gộp với ``mock.yaml`` trong thư mục cấu hình."""
    root = resolve_config_dir(config_dir)
    return deep_merge(load_yaml(root / "base.yaml"), load_yaml(root / MOCK_CONFIG_NAME))


def target_states(
    cfg: dict[str, Any], t: NDArray[np.float64]
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Vị trí (m) và vận tốc (m/s) ENU của các mục tiêu tại các thời điểm ``t`` (s).

    Returns:
        ``(pos, vel)``, cùng shape ``(T, P, 3)`` với ``T = len(t)``, ``P`` = số mục tiêu.
    """
    targets = cfg["scenario"]["targets"]
    start = np.array([tg["start_m"] for tg in targets], dtype=float)
    vel = np.array([tg["velocity_mps"] for tg in targets], dtype=float)
    pos = start[np.newaxis] + t[:, np.newaxis, np.newaxis] * vel[np.newaxis]
    return pos, np.broadcast_to(vel, pos.shape)


def bistatic_measurements(
    pos: NDArray[np.float64],
    vel: NDArray[np.float64],
    ues: NDArray[np.float64],
    gnb: NDArray[np.float64],
    antenna_axis: NDArray[np.float64],
) -> tuple[NDArray[np.float64], NDArray[np.float64], NDArray[np.float64]]:
    """Giá trị đo đúng (không nhiễu) theo quy ước của ``Detection``.

    Args:
        pos, vel: shape ``(..., 3)``, ENU (m, m/s).
        ues: shape ``(U, 3)`` (m). gnb, antenna_axis: shape ``(3,)``.

    Returns:
        ``r_bi`` (m) và ``rdot_bi`` (m/s) shape ``(..., U)``; ``theta`` (rad) shape ``(...)``.
    """
    to_ue = pos[..., np.newaxis, :] - ues
    to_gnb = pos - gnb
    d_ue = np.linalg.norm(to_ue, axis=-1)
    d_gnb = np.linalg.norm(to_gnb, axis=-1)
    r_bi = d_ue + d_gnb[..., np.newaxis]
    rdot_ue = np.einsum("...uk,...k->...u", to_ue, vel) / d_ue
    rdot_gnb = np.einsum("...k,...k->...", to_gnb, vel) / d_gnb
    rdot_bi = rdot_ue + rdot_gnb[..., np.newaxis]
    sin_theta = to_gnb @ antenna_axis / (d_gnb * np.linalg.norm(antenna_axis))
    return r_bi, rdot_bi, np.arcsin(sin_theta)


def zone_polygon_m(zone: dict[str, Any]) -> list[list[float]]:
    """Đa giác khép kín ``[[đông, bắc], ...]`` (m) của vùng chữ nhật ``zone``."""
    (e0, e1), (n0, n1) = zone["east_m"], zone["north_m"]
    if not (e0 < e1 and n0 < n1):
        raise ValueError(f"mock.zone cần east_m, north_m dạng [nhỏ, lớn], nhận {zone}")
    return [[e0, n0], [e1, n0], [e1, n1], [e0, n1], [e0, n0]]


def zone_distance_m(xy: NDArray[np.float64], zone: dict[str, Any]) -> NDArray[np.float64]:
    """Khoảng cách ngang (m) từ điểm ``xy`` shape ``(..., 2)`` tới vùng chữ nhật; 0 khi ở trong."""
    zone_polygon_m(zone)  # kiểm tra biên
    (e0, e1), (n0, n1) = zone["east_m"], zone["north_m"]
    x, y = xy[..., 0], xy[..., 1]
    dx = np.maximum(np.maximum(e0 - x, x - e1), 0.0)
    dy = np.maximum(np.maximum(n0 - y, y - n1), 0.0)
    return np.hypot(dx, dy)


def alert_levels(distance_m: NDArray[np.float64], warn_distance_m: float) -> NDArray[np.str_]:
    """``"khan"`` trong vùng, ``"canh_bao"`` cách vùng ≤ ``warn_distance_m``, còn lại ``"theo_doi"``."""
    theo_doi, canh_bao, khan = ALERT_LEVELS
    return np.where(
        distance_m == 0.0, khan, np.where(distance_m <= warn_distance_m, canh_bao, theo_doi)
    )


def wrap_doppler_hz(f_hz: NDArray[np.float64], prf_hz: float) -> NDArray[np.float64]:
    """Đưa Doppler về khoảng không nhập nhằng ``[-prf/2, prf/2)`` như FFT theo chậm thời gian."""
    return (f_hz + prf_hz / 2) % prf_hz - prf_hz / 2


def rd_axes(cfg: dict[str, Any]) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Trục quãng đường ``r_bi`` (m) shape ``(R,)`` và trục Doppler (Hz) shape ``(M,)``.

    Trục Doppler theo thứ tự sau ``fftshift``: ``(m - M//2) * prf / M``, ``m = 0..M-1``.
    """
    rd = cfg["mock"]["rd"]
    bin_m, max_m = rd["range_bin_m"], rd["range_max_m"]
    if not 0 < bin_m < max_m:
        raise ValueError(f"mock.rd cần 0 < range_bin_m < range_max_m, nhận {bin_m}, {max_m}")
    n_range = max_m / bin_m
    if not math.isclose(n_range, round(n_range), rel_tol=0.0, abs_tol=1e-9):
        raise ValueError(f"mock.rd.range_max_m phải là bội của range_bin_m, nhận {max_m} / {bin_m}")
    range_m = np.arange(round(n_range)) * bin_m
    n_doppler = cfg["channel"]["srs_per_cpi"]
    prf_hz = 1.0 / cfg["channel"]["srs_period_s"]
    doppler_hz = (np.arange(n_doppler) - n_doppler // 2) * prf_hz / n_doppler
    return range_m, doppler_hz


def _peaks(
    range_m: NDArray[np.float64],
    doppler_hz: NDArray[np.float64],
    r0_m: NDArray[np.float64],
    f0_hz: NDArray[np.float64],
    peak_db: NDArray[np.float64],
    width_bins: float,
) -> NDArray[np.float64]:
    """Tổng các đỉnh Gauss (công suất tuyến tính), shape ``(M, R)``.

    ``r0_m``, ``f0_hz``, ``peak_db`` shape ``(P,)``; ``width_bins`` là độ lệch chuẩn của đỉnh
    tính bằng số ô ở cả hai chiều. Khoảng cách Doppler tính vòng theo prf.
    """
    range_bin_m = range_m[1] - range_m[0]
    prf_hz = (doppler_hz[1] - doppler_hz[0]) * len(doppler_hz)
    dr = (range_m[np.newaxis, :] - r0_m[:, np.newaxis]) / range_bin_m
    df = wrap_doppler_hz(doppler_hz[np.newaxis, :] - f0_hz[:, np.newaxis], prf_hz)
    df = df / (prf_hz / len(doppler_hz))
    dr, df = dr / width_bins, df / width_bins
    amp = 10.0 ** (peak_db / 10.0)
    return np.einsum("p,pm,pr->mr", amp, np.exp(-0.5 * df**2), np.exp(-0.5 * dr**2))


STATE_KEYS = ("x", "y", "z", "vx", "vy", "vz")


def track_segments(
    cfg: dict[str, Any], t_mid: NDArray[np.float64]
) -> list[tuple[int, NDArray[np.intp]]]:
    """Các đoạn có track, xếp theo ``track_id``: list ``(mục tiêu, chỉ số các CPI)``.

    Mỗi khoảng ``[đầu, cuối)`` (s) trong ``scenario.targets[p].visible_s`` là một track;
    CPI ``k`` thuộc khoảng khi giữa CPI ``t_mid[k]`` nằm trong đó. ``track_id`` đánh số theo
    CPI đầu của đoạn, rồi theo mục tiêu; mất dấu rồi bắt lại thì có ``track_id`` mới.

    Args:
        cfg: cấu hình từ ``load_mock_config``.
        t_mid: giữa mỗi CPI (s), shape ``(T,)``.
    """
    duration_s = cfg["scenario"]["duration_s"]
    found = []
    for p, tg in enumerate(cfg["scenario"]["targets"]):
        key = f"scenario.targets[{p}].visible_s"
        if "visible_s" not in tg:
            raise ValueError(f"{key} thiếu: cần list các khoảng [đầu, cuối] (s), có thể rỗng")
        intervals = tg["visible_s"]
        if not isinstance(intervals, list) or not all(
            isinstance(iv, list) and len(iv) == 2 and all(map(_is_seconds, iv)) for iv in intervals
        ):
            raise ValueError(f"{key} phải là list các cặp số [đầu, cuối] (s), nhận {intervals!r}")
        prev_last_cpi = None
        for start_s, end_s in intervals:
            if not 0.0 <= start_s < end_s <= duration_s:
                raise ValueError(
                    f"{key} cần 0 ≤ đầu < cuối ≤ duration_s = {duration_s} s, "
                    f"nhận [{start_s}, {end_s}]"
                )
            cpis = np.flatnonzero((start_s <= t_mid) & (t_mid < end_s))
            if cpis.size == 0:
                raise ValueError(f"{key}: khoảng [{start_s}, {end_s}] không chứa giữa CPI nào")
            if prev_last_cpi is not None and cpis[0] <= prev_last_cpi + 1:
                raise ValueError(
                    f"{key} phải tăng dần, không chồng nhau, và giữa hai khoảng phải có ít nhất "
                    f"một CPI mất dấu; nhận {tg['visible_s']}"
                )
            found.append((int(cpis[0]), p, cpis))
            prev_last_cpi = int(cpis[-1])
    found.sort(key=lambda seg: (seg[0], seg[1]))
    return [(p, cpis) for _, p, cpis in found]


def _is_seconds(value: object) -> bool:
    """Số thực, không phải ``bool``: dùng để kiểm các mốc thời gian trong config."""
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def _state(pos: NDArray[np.float64], vel: NDArray[np.float64]) -> dict[str, float]:
    """Vị trí shape ``(3,)`` và vận tốc shape ``(3,)`` thành ``{"x": ..., "vz": ...}``."""
    return dict(zip(STATE_KEYS, (float(v) for v in (*pos, *vel)), strict=True))


def _round_row(row: dict[str, Any]) -> dict[str, Any]:
    return {k: round(v, FLOAT_DIGITS) if isinstance(v, float) else v for k, v in row.items()}


def build_mock_run(cfg: dict[str, Any], seed: int) -> dict[str, Any]:
    """Tạo nội dung các tệp mock run (đã sẵn để ghi JSON), khóa là tên tệp không đuôi.

    Args:
        cfg: cấu hình từ ``load_mock_config``.
        seed: seed cho ``np.random.default_rng``; cùng seed cho cùng kết quả.
    """
    rng = np.random.default_rng(seed)
    ch, mk = cfg["channel"], cfg["mock"]
    noise = mk["noise"]
    cpi_s = cpi_duration_s(cfg)
    n_cpi = num_cpis(cfg)
    t = (np.arange(n_cpi) + 1) * cpi_s  # cuối CPI: truth, track, alert
    t_mid = (np.arange(n_cpi) + 0.5) * cpi_s  # giữa CPI: detection, bản đồ RD

    ues = np.asarray(ch["ues_m"], dtype=float)
    gnb = np.asarray(ch["gnb_m"], dtype=float)
    axis = np.asarray(ch["antenna_axis"], dtype=float)
    pos, vel = target_states(cfg, t)
    r_bi, rdot_bi, theta = bistatic_measurements(*target_states(cfg, t_mid), ues, gnb, axis)
    n_t, n_p, n_u = r_bi.shape
    segments = track_segments(cfg, t_mid)
    visible = np.zeros((n_t, n_p), dtype=bool)  # mục tiêu p được phát hiện ở CPI i
    for p, cpis in segments:
        visible[cpis, p] = True

    truth = [
        _round_row({"cpi": i, "t": float(t[i]), "target_id": p, **_state(pos[i, p], vel[i, p])})
        for i in range(n_t)
        for p in range(n_p)
    ]

    shape = (n_t, n_p, n_u)
    det_r = r_bi + noise["r_bi_m"] * rng.standard_normal(shape)
    det_rdot = rdot_bi + noise["rdot_bi_mps"] * rng.standard_normal(shape)
    det_theta = theta[..., np.newaxis] + noise["theta_rad"] * rng.standard_normal(shape)
    det_power = mk["target_power_db"] + noise["power_db"] * rng.standard_normal(shape)
    detections = [
        Detection(
            cpi=i,
            ue_id=u,
            r_bi=float(det_r[i, p, u]),
            rdot_bi=float(det_rdot[i, p, u]),
            theta=float(det_theta[i, p, u]),
            power_db=float(det_power[i, p, u]),
        )
        for i in range(n_t)
        for u in range(n_u)
        for p in range(n_p)
        if visible[i, p]
    ]

    est_pos = pos + noise["position_m"] * rng.standard_normal(pos.shape)
    est_vel = vel + noise["velocity_mps"] * rng.standard_normal(vel.shape)
    # (cpi, track_id, mục tiêu) của từng dòng track, xếp theo cpi rồi track_id.
    track_keys = sorted(
        (int(i), track_id, p) for track_id, (p, cpis) in enumerate(segments) for i in cpis
    )
    tracks = [
        Track(track_id=track_id, cpi=i, **_state(est_pos[i, p], est_vel[i, p]))
        for i, track_id, p in track_keys
    ]
    track_rows = [_round_row(asdict(tr)) for tr in tracks]

    # Khoảng cách tính từ đúng các dòng sẽ ghi vào tracks.json, rồi làm tròn; mức tính từ
    # khoảng cách đã làm tròn. Nhờ vậy alerts.json khớp tracks.json và khớp chính nó.
    track_xy = np.array([[r["x"], r["y"]] for r in track_rows], dtype=float).reshape(-1, 2)
    distance = np.round(zone_distance_m(track_xy, mk["zone"]), FLOAT_DIGITS)
    levels = alert_levels(distance, mk["warn_distance_m"])
    alerts = [
        Alert(
            cpi=row["cpi"],
            t=float(t[row["cpi"]]),
            track_id=row["track_id"],
            level=str(level),
            zone_id=mk["zone"]["id"],
            distance_m=float(d),
        )
        for row, d, level in zip(track_rows, distance, levels, strict=True)
    ]

    rd_raw, rd_svd = _rd_maps(cfg, rng, r_bi, rdot_bi, visible, ues, gnb, n_cpi, t_mid)

    return {
        "meta": _meta(cfg, seed, cpi_s, n_cpi),
        "truth": truth,
        "detections": [_round_row(asdict(d)) for d in detections],
        "tracks": track_rows,
        "alerts": [_round_row(asdict(a)) for a in alerts],
        "rd_raw": rd_raw,
        "rd_svd": rd_svd,
    }


def _rd_maps(
    cfg: dict[str, Any],
    rng: np.random.Generator,
    r_bi: NDArray[np.float64],
    rdot_bi: NDArray[np.float64],
    visible: NDArray[np.bool_],
    ues: NDArray[np.float64],
    gnb: NDArray[np.float64],
    n_cpi: int,
    t_mid: NDArray[np.float64],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Bản đồ Range-Doppler mẫu cho từng CPI trong ``mock.rd.cpis`` và từng UE.

    ``r_bi``, ``rdot_bi`` shape ``(T, P, U)`` lấy tại giữa CPI ``t_mid`` (s), shape ``(T,)``.
    Chỉ mục tiêu có ``visible[k, p]`` (shape ``(T, P)``) mới có đỉnh trên bản đồ CPI ``k``.
    """
    rd = cfg["mock"]["rd"]
    width = rd["peak_width_bins"]
    if width <= 0:
        raise ValueError(f"mock.rd.peak_width_bins phải > 0, nhận {width!r}")
    cpis = list(rd["cpis"])
    bad = [k for k in cpis if not 0 <= k < n_cpi]
    if bad:
        raise ValueError(f"mock.rd.cpis có CPI ngoài [0, {n_cpi}): {bad}")

    range_m, doppler_hz = rd_axes(cfg)
    prf_hz = 1.0 / cfg["channel"]["srs_period_s"]
    wavelength_m = c / cfg["channel"]["carrier_hz"]
    baseline_m = np.linalg.norm(gnb - ues, axis=-1)
    target_db = np.full(r_bi.shape[1], float(cfg["mock"]["target_power_db"]))
    zero = np.zeros(1)

    ridge_db = rd["clutter_db"]
    ridge = 10.0 ** (ridge_db / 10.0) * np.exp(
        -0.5 * (doppler_hz / (width * prf_hz / len(doppler_hz))) ** 2
    )

    raw_maps, svd_maps = [], []
    for k in cpis:
        f_d = wrap_doppler_hz(-rdot_bi[k] / wavelength_m, prf_hz)  # (P, U)
        for u in range(len(ues)):
            noise = rng.exponential(1.0, (len(doppler_hz), len(range_m)))
            vis = visible[k]
            targets = _peaks(
                range_m, doppler_hz, r_bi[k, vis, u], f_d[vis, u], target_db[vis], width
            )
            direct = _peaks(
                range_m, doppler_hz, baseline_m[u : u + 1], zero, np.array([rd["direct_db"]]), width
            )
            svd = noise + targets
            raw = svd + direct + ridge[:, np.newaxis]
            header = {"cpi": k, "t": round(float(t_mid[k]), FLOAT_DIGITS), "ue_id": u}
            axes = {
                "range_m": np.round(range_m, FLOAT_DIGITS).tolist(),
                "doppler_hz": np.round(doppler_hz, FLOAT_DIGITS).tolist(),
            }
            for maps, power in ((raw_maps, raw), (svd_maps, svd)):
                db = np.round(10.0 * np.log10(power), RD_DB_DIGITS)
                maps.append(header | axes | {"power_db": db.tolist()})
    return raw_maps, svd_maps


def _meta(cfg: dict[str, Any], seed: int, cpi_s: float, n_cpi: int) -> dict[str, Any]:
    ch, mk, sc = cfg["channel"], cfg["mock"], cfg["scenario"]
    return {
        "schema_version": SCHEMA_VERSION,
        "mock": True,
        "run_id": f"mock-{sc['id']}-seed{seed}",
        "scenario_id": sc["id"],
        "scenario_name": sc["name"],
        "seed": seed,
        "duration_s": float(sc["duration_s"]),
        "cpi_s": round(cpi_s, FLOAT_DIGITS + 4),
        "n_cpi": n_cpi,
        "n_targets": len(sc["targets"]),
        "carrier_hz": float(ch["carrier_hz"]),
        "srs_period_s": float(ch["srs_period_s"]),
        "origin": {
            "lat_deg": float(mk["origin"]["lat_deg"]),
            "lon_deg": float(mk["origin"]["lon_deg"]),
        },
        "gnb_m": [float(v) for v in ch["gnb_m"]],
        "ues_m": [[float(v) for v in ue] for ue in ch["ues_m"]],
        "antenna_axis": [float(v) for v in ch["antenna_axis"]],
        "zones": [
            {
                "id": mk["zone"]["id"],
                "name": mk["zone"]["name"],
                "polygon_m": zone_polygon_m(mk["zone"]),
            }
        ],
        "alert_levels": list(ALERT_LEVELS),
        "warn_distance_m": float(mk["warn_distance_m"]),
        "files": {name: f"{name}.json" for name in TABLES},
    }


def write_mock_run(run: dict[str, Any], out_dir: str | Path) -> list[Path]:
    """Ghi mỗi khóa của ``run`` thành ``<out_dir>/<khóa>.json`` (UTF-8, không NaN)."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for name, payload in run.items():
        path = out / f"{name}.json"
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        path.write_text(text + "\n", encoding="utf-8", newline="\n")
        written.append(path)
    return written


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m airguard.io.mock", description="Sinh mock run cho giao diện (#17)."
    )
    parser.add_argument("--out", default=None, help="thư mục ghi (mặc định: <run.output_dir>/mock)")
    parser.add_argument("--seed", type=int, default=None, help="ghi đè run.seed trong mock.yaml")
    parser.add_argument("--config-dir", default=None, help="thư mục cấu hình (mặc định: config/)")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # console Windows mặc định không phải UTF-8
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    cfg = load_mock_config(args.config_dir)
    seed = cfg["run"]["seed"] if args.seed is None else args.seed
    out = Path(cfg["run"]["output_dir"]) / "mock" if args.out is None else Path(args.out)

    run = build_mock_run(cfg, seed)
    for path in write_mock_run(run, out):
        print(f"{path}  ({path.stat().st_size / 1024:.0f} KB)")
    levels = sorted({a["level"] for a in run["alerts"]}, key=ALERT_LEVELS.index)
    print(
        f"{run['meta']['run_id']}: {run['meta']['n_cpi']} CPI, mức cảnh báo có: {', '.join(levels)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
