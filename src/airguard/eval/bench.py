"""Đo thời gian các bước tính toán của một CPI, để so các máy (VPS, laptop) với nhau.

Chạy (cố định 1 luồng BLAS để số đo không phụ thuộc số nhân rảnh)::

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \\
        uv run python -m airguard.eval.bench --scenario S1 --seed 7 --repeats 15

Ba bước được đo trên cùng tensor ``H`` của mỗi lần chạy:

- ``simulate``: :func:`airguard.channel.simulate.simulate`, code thật.
- ``fft2``: FFT 2D trên trục tone và trục SRS của ``H``, cùng shape, không đệm 0, không
  cửa sổ. Đại diện cho ``range_doppler()``, không phải thời gian của hàm đó.
- ``gram_eigh``: ma trận Gram ``H^H H`` (M x M) cho mỗi cặp (UE, anten) rồi ``eigh``.
  Đại diện cho bước khử phản xạ tĩnh đề xuất ở #73.

Hai bước đại diện dùng để so tốc độ FFT và BLAS giữa các máy. Thời gian thật của pipeline
đo bằng test ``@pytest.mark.perf`` (#6).
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray

from airguard.channel.simulate import simulate
from airguard.io.config import cpi_duration_s, load_scenario

STAGES = ("simulate", "fft2", "gram_eigh")
BLAS_THREAD_VARS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")


@dataclass(frozen=True)
class StageStats:
    """Thống kê thời gian của một bước qua ``n`` lần chạy.

    Attributes:
        n: số lần chạy được tính (không gồm lần chạy nóng).
        median_ms, p95_ms, min_ms: trung vị, phân vị 95 (nội suy tuyến tính), nhỏ nhất (ms).
        cv: hệ số biến thiên, độ lệch chuẩn mẫu (ddof=1) chia trung bình; không đơn vị.
    """

    n: int
    median_ms: float
    p95_ms: float
    min_ms: float
    cv: float


def summarize(durations_s: ArrayLike) -> StageStats:
    """Thống kê các thời gian đo ``durations_s`` (s, mảng 1D, ít nhất 2 phần tử, mỗi phần tử > 0).

    Raises:
        ValueError: ít hơn 2 giá trị, hoặc có giá trị không dương hay NaN.
    """
    d = np.asarray(durations_s, dtype=float)
    if d.ndim != 1 or d.size < 2:
        raise ValueError(f"cần ít nhất 2 thời gian đo (mảng 1D), nhận shape {d.shape}")
    if not np.all(d > 0):
        raise ValueError(f"mọi thời gian đo phải > 0 s, nhận {d.tolist()}")
    ms = d * 1e3
    return StageStats(
        n=int(ms.size),
        median_ms=float(np.median(ms)),
        p95_ms=float(np.percentile(ms, 95)),
        min_ms=float(ms.min()),
        cv=float(ms.std(ddof=1) / ms.mean()),
    )


def _fft2(h: NDArray[np.complex128]) -> NDArray[np.complex128]:
    return np.fft.fft2(h, axes=(-2, -1))


def _gram_eigh(h: NDArray[np.complex128]) -> tuple[NDArray[np.float64], NDArray[np.complex128]]:
    gram = np.conj(np.swapaxes(h, -1, -2)) @ h
    return np.linalg.eigh(gram)


def _timed(fn: Callable[[], Any]) -> tuple[Any, float]:
    start = time.perf_counter_ns()
    out = fn()
    return out, (time.perf_counter_ns() - start) / 1e9


def run_bench(
    cfg: dict[str, Any], seed: int, repeats: int
) -> tuple[dict[str, StageStats], tuple[int, ...]]:
    """Đo ``repeats`` lần mỗi bước trong :data:`STAGES`, sau một lần chạy nóng không tính.

    Lần chạy thứ ``i`` dùng generator con ``np.random.default_rng(seed).spawn(repeats + 1)[i]``
    và ``t_start = i * cpi_duration_s(cfg)`` (lần 0 là lần chạy nóng), nên mỗi lần là một
    CPI khác nhau của cùng kịch bản.

    Args:
        cfg: cấu hình đã gộp, từ :func:`airguard.io.config.load_scenario`.
        seed: seed gốc.
        repeats: số lần đo được tính, ít nhất 2.

    Returns:
        ``({tên bước: StageStats}, h_shape)``: thống kê theo thứ tự :data:`STAGES`, và shape
        ``(U, N, K, M)`` của mảng H mà ``simulate`` trả về ở lần đo cuối.

    Raises:
        ValueError: ``repeats < 2``.
    """
    if repeats < 2:
        raise ValueError(f"repeats phải ≥ 2 để tính độ dao động, nhận {repeats}")
    cpi_s = cpi_duration_s(cfg)
    rngs = np.random.default_rng(seed).spawn(repeats + 1)
    durations: dict[str, list[float]] = {stage: [] for stage in STAGES}
    for i, rng in enumerate(rngs):
        h, t_sim = _timed(lambda rng=rng, i=i: simulate(cfg, rng, t_start=i * cpi_s))
        _, t_fft = _timed(lambda h=h: _fft2(h))
        _, t_eigh = _timed(lambda h=h: _gram_eigh(h))
        if i == 0:
            continue  # lần chạy nóng: nạp thư viện, cấp phát bộ nhớ lần đầu
        for stage, t in zip(STAGES, (t_sim, t_fft, t_eigh), strict=True):
            durations[stage].append(t)
    return {stage: summarize(durations[stage]) for stage in STAGES}, tuple(h.shape)


def _cpu_model() -> str:
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def machine_info() -> dict[str, Any]:
    """CPU, số CPU logic dùng được, phiên bản Python, NumPy, BLAS và biến số luồng BLAS."""
    usable = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()
    blas = np.show_config(mode="dicts")["Build Dependencies"]["blas"]
    return {
        "cpu": _cpu_model(),
        "logical_cpus": usable,
        "os": platform.platform(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "blas": f"{blas.get('name')} {blas.get('version')}",
        "blas_threads": {var: os.environ.get(var, "chưa đặt") for var in BLAS_THREAD_VARS},
    }


def git_commit() -> tuple[str, bool]:
    """Commit đang đứng (40 ký tự) và cờ có thay đổi chưa commit.

    Raises:
        RuntimeError: không chạy trong một repo git.
    """
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain"], capture_output=True, text=True, check=True
        ).stdout
    except (OSError, subprocess.CalledProcessError) as err:
        raise RuntimeError("không đọc được commit: hãy chạy lệnh trong thư mục repo git") from err
    return sha, bool(status.strip())


def format_report(result: dict[str, Any]) -> str:
    """Bảng Markdown để dán vào issue hoặc PR (kèm máy, kịch bản, seed, commit)."""
    m = result["machine"]
    threads = ", ".join(f"{k}={v}" for k, v in m["blas_threads"].items())
    dirty = " (có thay đổi chưa commit)" if result["dirty"] else ""
    lines = [
        f"Máy: {m['cpu']} · {m['logical_cpus']} CPU logic · {m['os']}",
        f"Python {m['python']} · NumPy {m['numpy']} · BLAS {m['blas']} · {threads}",
        f"Kịch bản {result['scenario']}, seed {result['seed']}, {result['repeats']} lần"
        f" (thêm 1 lần chạy nóng không tính), commit {result['commit'][:7]}{dirty},"
        f" H shape {tuple(result['h_shape'])}",
        "",
        "| Bước | median (ms) | p95 (ms) | min (ms) | CV |",
        "|---|---|---|---|---|",
    ]
    for stage, s in result["stages"].items():
        lines.append(
            f"| {stage} | {s['median_ms']:.1f} | {s['p95_ms']:.1f} | {s['min_ms']:.1f}"
            f" | {s['cv']:.1%} |"
        )
    lines += [
        "",
        "`fft2` và `gram_eigh` là phép tính đại diện để so máy, không phải thời gian của"
        " `range_doppler()` hay bước khử phản xạ tĩnh thật.",
    ]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m airguard.eval.bench",
        description="Đo thời gian các bước của một CPI để so các máy với nhau.",
    )
    parser.add_argument("--scenario", default="S1", help="tên kịch bản trong config/scenarios/")
    parser.add_argument("--seed", type=int, default=None, help="ghi đè run.seed trong cấu hình")
    parser.add_argument("--repeats", type=int, required=True, help="số lần đo được tính, ≥ 2")
    parser.add_argument("--config-dir", default=None, help="thư mục cấu hình (mặc định: config/)")
    parser.add_argument("--json", type=Path, default=None, help="ghi kết quả JSON vào file này")
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # console Windows mặc định không phải UTF-8
        sys.stdout.reconfigure(encoding="utf-8")

    args = build_parser().parse_args(argv)
    cfg = load_scenario(args.scenario, config_dir=args.config_dir)
    seed = cfg["run"]["seed"] if args.seed is None else args.seed
    commit, dirty = git_commit()

    stats, h_shape = run_bench(cfg, seed=seed, repeats=args.repeats)
    result = {
        "scenario": cfg["scenario"]["id"],
        "seed": seed,
        "repeats": args.repeats,
        "commit": commit,
        "dirty": dirty,
        "h_shape": list(h_shape),
        "machine": machine_info(),
        "stages": {stage: asdict(s) for stage, s in stats.items()},
    }
    print(format_report(result))
    if args.json is not None:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
