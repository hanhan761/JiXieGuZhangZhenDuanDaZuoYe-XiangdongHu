from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

from .features import extract_signal_features
from .labeling import add_rul_and_stage_labels, health_stage


ACC_COLUMNS = ["hour", "minute", "second", "microsecond", "horizontal", "vertical"]
DEFAULT_SPLITS = ("Learning_set", "Full_Test_Set", "Test_set")
CONDITION_META = {
    1: {"speed_rpm": 1800, "load_n": 4000},
    2: {"speed_rpm": 1650, "load_n": 4200},
    3: {"speed_rpm": 1500, "load_n": 5000},
}


@dataclass(frozen=True, order=True)
class BearingRecord:
    split: str
    bearing: str
    path: Path


def parse_acc_file(path: str | Path) -> pd.DataFrame:
    """Read one FEMTO-ST acceleration CSV file.

    The PHM 2012 files have no header. The last two columns are horizontal and
    vertical vibration acceleration channels.
    """
    frame = pd.read_csv(path, header=None)
    if frame.shape[1] < 6:
        raise ValueError(f"Expected at least 6 columns in {path}, got {frame.shape[1]}")
    frame = frame.iloc[:, -6:].copy()
    frame.columns = ACC_COLUMNS
    return frame.apply(pd.to_numeric, errors="coerce")


def discover_bearings(raw_root: str | Path, splits: Iterable[str] = DEFAULT_SPLITS) -> list[BearingRecord]:
    raw_root = Path(raw_root)
    records: list[BearingRecord] = []
    for split in sorted(splits):
        split_dir = raw_root / split
        if not split_dir.exists():
            continue
        for bearing_dir in sorted(split_dir.glob("Bearing*_*")):
            if bearing_dir.is_dir() and any(bearing_dir.glob("acc_*.csv")):
                records.append(BearingRecord(split=split, bearing=bearing_dir.name, path=bearing_dir))
    return records


def condition_from_bearing(bearing: str) -> int:
    try:
        return int(bearing.replace("Bearing", "").split("_", 1)[0])
    except (IndexError, ValueError) as exc:
        raise ValueError(f"Cannot infer condition from bearing name: {bearing}") from exc


def sample_files(files: list[Path], max_files: int | None = None) -> list[Path]:
    files = sorted(files)
    if max_files is None or max_files <= 0 or len(files) <= max_files:
        return files
    indexes = np.linspace(0, len(files) - 1, max_files, dtype=int)
    return [files[int(i)] for i in np.unique(indexes)]


def sample_index_from_name(path: Path) -> int:
    stem = path.stem.replace("acc_", "")
    return int(stem)


def extracted_data_root(data_root: str | Path) -> Path:
    """Return the directory that directly contains Learning_set/Test_set."""
    data_root = Path(data_root)
    if (data_root / "Learning_set").exists():
        return data_root
    candidates = sorted(data_root.glob("phm-ieee-2012-data-challenge-dataset-master"))
    if candidates:
        return candidates[0]
    nested = [p for p in data_root.iterdir() if p.is_dir() and (p / "Learning_set").exists()] if data_root.exists() else []
    if nested:
        return sorted(nested)[0]
    return data_root


def load_feature_table(
    raw_root: str | Path,
    splits: Iterable[str] = ("Learning_set",),
    max_files_per_bearing: int | None = 120,
    sampling_rate: int = 25600,
    n_stages: int = 4,
) -> pd.DataFrame:
    """Build a feature table from sampled FEMTO-ST CSV files."""
    root = extracted_data_root(raw_root)
    rows: list[dict[str, float | int | str]] = []
    for record in discover_bearings(root, splits=splits):
        all_files = sorted(record.path.glob("acc_*.csv"))
        selected_files = sample_files(all_files, max_files=max_files_per_bearing)
        total_samples = len(all_files)
        condition = condition_from_bearing(record.bearing)
        meta = CONDITION_META.get(condition, {"speed_rpm": np.nan, "load_n": np.nan})

        for csv_path in selected_files:
            sample_index = sample_index_from_name(csv_path)
            frame = parse_acc_file(csv_path)
            horizontal = frame["horizontal"].to_numpy(dtype=float)
            vertical = frame["vertical"].to_numpy(dtype=float)
            h_features = extract_signal_features(horizontal, sampling_rate=sampling_rate)
            v_features = extract_signal_features(vertical, sampling_rate=sampling_rate)
            row: dict[str, float | int | str] = {
                "split": record.split,
                "bearing": record.bearing,
                "condition": condition,
                "speed_rpm": meta["speed_rpm"],
                "load_n": meta["load_n"],
                "sample_index": sample_index,
                "total_samples": total_samples,
                "file": str(csv_path),
            }
            row.update({f"h_{key}": value for key, value in h_features.items()})
            row.update({f"v_{key}": value for key, value in v_features.items()})
            row["hv_rms_ratio"] = row["h_rms"] / (row["v_rms"] + 1e-12)
            life_fraction = (sample_index - 1) / max(total_samples - 1, 1)
            row["life_fraction"] = float(np.clip(life_fraction, 0.0, 1.0))
            row["rul"] = int(max(total_samples - sample_index, 0))
            row["health_stage"] = health_stage(row["life_fraction"], n_stages=n_stages)
            rows.append(row)

    if not rows:
        raise FileNotFoundError(f"No FEMTO-ST bearing CSV files found under {root}")
    table = pd.DataFrame(rows).sort_values(["bearing", "sample_index"]).reset_index(drop=True)
    return add_rul_and_stage_labels(table, n_stages=n_stages)


def feature_columns(frame: pd.DataFrame) -> list[str]:
    excluded = {
        "split",
        "bearing",
        "condition",
        "sample_index",
        "total_samples",
        "file",
        "rul",
        "rul_percent",
        "health_stage",
        "life_fraction",
    }
    return [col for col in frame.columns if col not in excluded and pd.api.types.is_numeric_dtype(frame[col])]
