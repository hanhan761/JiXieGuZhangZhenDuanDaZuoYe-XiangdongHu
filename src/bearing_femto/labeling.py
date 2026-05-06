from __future__ import annotations

import numpy as np
import pandas as pd


STAGE_NAMES = {
    0: "正常阶段",
    1: "早期退化",
    2: "中期退化",
    3: "失效临近",
}


def health_stage(life_fraction: float, n_stages: int = 4) -> int:
    if n_stages < 2:
        raise ValueError("n_stages must be at least 2")
    clipped = float(np.clip(life_fraction, 0.0, 1.0))
    return min(int(clipped * n_stages), n_stages - 1)


def add_rul_and_stage_labels(frame: pd.DataFrame, n_stages: int = 4) -> pd.DataFrame:
    required = {"bearing", "sample_index"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    result = frame.copy()
    result["_original_order"] = np.arange(len(result))
    labeled_parts: list[pd.DataFrame] = []
    for _, group in result.sort_values(["bearing", "sample_index"]).groupby("bearing", sort=False):
        group = group.copy()
        if "total_samples" in group.columns and group["total_samples"].notna().all():
            total = group["total_samples"].astype(int)
            group["rul"] = (total - group["sample_index"].astype(int)).clip(lower=0)
            denominator = (total - 1).replace(0, 1)
            group["life_fraction"] = ((group["sample_index"].astype(int) - 1) / denominator).clip(0, 1)
        else:
            count = len(group)
            positions = np.arange(count)
            group["rul"] = count - positions - 1
            group["life_fraction"] = positions / max(count - 1, 1)
        group["health_stage"] = group["life_fraction"].map(lambda value: health_stage(value, n_stages=n_stages))
        group["rul_percent"] = 1.0 - group["life_fraction"]
        labeled_parts.append(group)

    labeled = pd.concat(labeled_parts, ignore_index=True)
    labeled = labeled.sort_values("_original_order").drop(columns=["_original_order"]).reset_index(drop=True)
    labeled["rul"] = labeled["rul"].astype(int)
    labeled["health_stage"] = labeled["health_stage"].astype(int)
    return labeled
