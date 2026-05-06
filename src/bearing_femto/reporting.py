from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def read_summary(path: str | Path) -> dict:
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def fmt(value: float | int | str, digits: int = 3) -> str:
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def sample_usage_summary(frame: pd.DataFrame, requested_max_files_per_bearing: int | None) -> dict:
    if "bearing" not in frame.columns:
        raise ValueError("Feature table must contain a bearing column")

    samples = frame.groupby("bearing").size().sort_index().astype(int)
    if "total_samples" in frame.columns:
        totals = frame.groupby("bearing")["total_samples"].max().sort_index().astype(int)
    else:
        totals = samples.copy()

    samples_per_bearing = {str(key): int(value) for key, value in samples.items()}
    total_files_per_bearing = {str(key): int(value) for key, value in totals.items()}
    is_full = all(samples_per_bearing[key] >= total_files_per_bearing.get(key, samples_per_bearing[key]) for key in samples_per_bearing)

    return {
        "run_mode": "full" if is_full else "sampled",
        "requested_max_files_per_bearing": None if requested_max_files_per_bearing is None else int(requested_max_files_per_bearing),
        "n_samples": int(len(frame)),
        "n_bearings": int(frame["bearing"].nunique()),
        "samples_per_bearing": samples_per_bearing,
        "total_files_per_bearing": total_files_per_bearing,
    }


def experiment_scope_sentence(summary: dict) -> str:
    n_bearings = int(summary.get("n_bearings", 0))
    n_samples = int(summary.get("n_samples", 0))
    n_features = int(summary.get("n_features", 0))
    run_mode = summary.get("run_mode", "sampled")

    if run_mode == "full":
        counts = summary.get("samples_per_bearing", {})
        count_text = "，".join(f"{bearing}={count}" for bearing, count in counts.items())
        suffix = f"各轴承样本数为：{count_text}。" if count_text else ""
        return (
            f"本次全量实验读取 Learning_set 的 {n_bearings} 个训练轴承全部 CSV 文件，"
            f"共生成 {n_samples} 个样本、{n_features} 个数值特征。{suffix}"
        )

    requested = summary.get("requested_max_files_per_bearing", summary.get("max_files_per_bearing", "-"))
    return (
        f"本次抽样复现实验从 {n_bearings} 个训练轴承中均匀抽样，"
        f"每个轴承最多读取 {requested} 个 CSV 文件，共生成 {n_samples} 个样本、{n_features} 个数值特征。"
    )
