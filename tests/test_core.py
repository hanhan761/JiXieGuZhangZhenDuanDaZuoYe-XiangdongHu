from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

from bearing_femto.data import BearingRecord, parse_acc_file, discover_bearings
from bearing_femto.features import extract_signal_features
from bearing_femto.labeling import health_stage, add_rul_and_stage_labels
from bearing_femto.modeling import accuracy_curve_by_training_fraction, train_classifiers
import bearing_femto.reporting as reporting


def test_parse_acc_file_reads_last_two_columns_as_vibration(tmp_path):
    path = tmp_path / "acc_00001.csv"
    path.write_text(
        "9,39,39,65664,0.552,-0.146\n"
        "9,39,39,65703,0.501,-0.480\n",
        encoding="utf-8",
    )

    frame = parse_acc_file(path)

    assert list(frame.columns) == ["hour", "minute", "second", "microsecond", "horizontal", "vertical"]
    assert frame.shape == (2, 6)
    assert frame["horizontal"].tolist() == [0.552, 0.501]
    assert frame["vertical"].tolist() == [-0.146, -0.480]


def test_discover_bearings_finds_bearing_directories(tmp_path):
    (tmp_path / "Learning_set" / "Bearing1_1").mkdir(parents=True)
    (tmp_path / "Learning_set" / "Bearing1_1" / "acc_00001.csv").write_text("1,2,3,4,0.1,0.2\n")
    (tmp_path / "Full_Test_Set" / "Bearing2_3").mkdir(parents=True)
    (tmp_path / "Full_Test_Set" / "Bearing2_3" / "acc_00001.csv").write_text("1,2,3,4,0.1,0.2\n")

    records = discover_bearings(tmp_path)

    assert records == [
        BearingRecord(split="Full_Test_Set", bearing="Bearing2_3", path=tmp_path / "Full_Test_Set" / "Bearing2_3"),
        BearingRecord(split="Learning_set", bearing="Bearing1_1", path=tmp_path / "Learning_set" / "Bearing1_1"),
    ]


def test_extract_signal_features_returns_stable_time_and_frequency_metrics():
    rng = np.random.default_rng(7)
    signal = np.sin(np.linspace(0, 16 * np.pi, 2560)) + rng.normal(0, 0.01, 2560)

    features = extract_signal_features(signal, sampling_rate=25600)

    expected = {
        "mean",
        "std",
        "rms",
        "peak",
        "skewness",
        "kurtosis",
        "crest_factor",
        "spectral_centroid",
        "spectral_bandwidth",
        "dominant_frequency",
        "band_energy_low",
        "band_energy_mid",
        "band_energy_high",
    }
    assert expected.issubset(features)
    assert all(np.isfinite(value) for value in features.values())
    assert features["rms"] > 0


def test_health_stage_maps_life_fraction_to_ordered_classes():
    assert health_stage(0.05, n_stages=4) == 0
    assert health_stage(0.30, n_stages=4) == 1
    assert health_stage(0.60, n_stages=4) == 2
    assert health_stage(0.95, n_stages=4) == 3


def test_add_rul_and_stage_labels_per_bearing_group():
    frame = pd.DataFrame(
        {
            "bearing": ["Bearing1_1"] * 4 + ["Bearing2_1"] * 2,
            "sample_index": [1, 2, 3, 4, 1, 2],
        }
    )

    labeled = add_rul_and_stage_labels(frame, n_stages=4)

    assert labeled.loc[labeled["bearing"] == "Bearing1_1", "rul"].tolist() == [3, 2, 1, 0]
    assert labeled.loc[labeled["bearing"] == "Bearing2_1", "rul"].tolist() == [1, 0]
    assert labeled["health_stage"].between(0, 3).all()
    assert labeled["rul_percent"].between(0, 1).all()


def test_accuracy_curve_accepts_full_training_fraction():
    rows = []
    for bearing_index, bearing in enumerate(["Bearing1_1", "Bearing1_2", "Bearing2_1", "Bearing2_2"]):
        for stage in range(4):
            for repeat in range(3):
                rows.append(
                    {
                        "bearing": bearing,
                        "health_stage": stage,
                        "f1": stage + repeat * 0.01,
                        "f2": bearing_index,
                    }
                )
    frame = pd.DataFrame(rows)
    model = Pipeline([("scaler", StandardScaler()), ("model", LogisticRegression(max_iter=300))])

    curve = accuracy_curve_by_training_fraction(model, frame, ["f1", "f2"], fractions=[0.5, 1.0])

    assert curve["training_fraction"].tolist() == [0.5, 1.0]
    assert curve["accuracy"].between(0, 1).all()


def test_train_classifiers_default_split_preserves_conditions_and_stages():
    rows = []
    for condition in [1, 2, 3]:
        for bearing_suffix in [1, 2]:
            bearing = f"Bearing{condition}_{bearing_suffix}"
            for stage in range(4):
                for repeat in range(8):
                    rows.append(
                        {
                            "condition": condition,
                            "bearing": bearing,
                            "health_stage": stage,
                            "signal": stage + repeat * 0.001 + condition * 0.01,
                        }
                    )
    frame = pd.DataFrame(rows)

    result = train_classifiers(frame, ["signal"], random_state=42)
    train = frame.iloc[result.train_index]
    test = frame.iloc[result.test_index]

    assert set(train["condition"]) == {1, 2, 3}
    assert set(test["condition"]) == {1, 2, 3}
    assert set(train["health_stage"]) == {0, 1, 2, 3}
    assert set(test["health_stage"]) == {0, 1, 2, 3}


def test_sample_usage_summary_detects_full_learning_set():
    assert hasattr(reporting, "sample_usage_summary")
    frame = pd.DataFrame(
        {
            "bearing": ["Bearing1_1"] * 3 + ["Bearing2_1"] * 2,
            "total_samples": [3, 3, 3, 2, 2],
        }
    )

    summary = reporting.sample_usage_summary(frame, requested_max_files_per_bearing=999)

    assert summary["run_mode"] == "full"
    assert summary["n_samples"] == 5
    assert summary["samples_per_bearing"] == {"Bearing1_1": 3, "Bearing2_1": 2}
    assert summary["total_files_per_bearing"] == {"Bearing1_1": 3, "Bearing2_1": 2}


def test_experiment_scope_sentence_uses_full_run_wording():
    assert hasattr(reporting, "experiment_scope_sentence")
    sentence = reporting.experiment_scope_sentence(
        {
            "run_mode": "full",
            "n_bearings": 2,
            "n_samples": 5,
            "n_features": 33,
            "samples_per_bearing": {"Bearing1_1": 3, "Bearing2_1": 2},
        }
    )

    assert "全量实验" in sentence
    assert "全部 CSV" in sentence
    assert "快速复现" not in sentence
    assert "999" not in sentence
