from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from bearing_femto.data import feature_columns, load_feature_table, parse_acc_file  # noqa: E402
from bearing_femto.labeling import STAGE_NAMES  # noqa: E402
from bearing_femto.modeling import (  # noqa: E402
    accuracy_curve_by_training_fraction,
    cross_condition_experiment,
    few_shot_experiment,
    train_classifiers,
    train_rul_regressor,
)
from bearing_femto.plots import (  # noqa: E402
    save_confusion_matrix,
    save_metric_line,
    save_model_bar,
    save_rul_prediction,
    save_spectrum,
    save_waveform,
    setup_matplotlib,
)
from bearing_femto.reporting import sample_usage_summary  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run FEMTO-ST bearing diagnosis experiments.")
    parser.add_argument("--raw-root", default="data/raw", help="Directory containing the extracted dataset.")
    parser.add_argument("--max-files-per-bearing", type=int, default=80, help="Evenly sampled CSV files per bearing.")
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument("--n-stages", type=int, default=4)
    return parser.parse_args()


def save_cross_condition_plot(cross_metrics: pd.DataFrame, output: Path) -> None:
    setup_matplotlib()
    output.parent.mkdir(parents=True, exist_ok=True)
    plot_data = cross_metrics.copy()
    plot_data["pair"] = plot_data["source_condition"].astype(str) + "→" + plot_data["target_condition"].astype(str)
    pivot = plot_data.pivot_table(index="pair", columns="method", values="accuracy", aggfunc="mean").fillna(0)
    ax = pivot.plot(kind="bar", figsize=(8, 4), ylim=(0, 1), rot=30)
    ax.set_title("跨工况诊断与 CORAL 迁移对比")
    ax.set_xlabel("源工况→目标工况")
    ax.set_ylabel("Accuracy")
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(output, dpi=150)
    plt.close()


def main() -> None:
    args = parse_args()
    raw_root = PROJECT_ROOT / args.raw_root
    processed_dir = PROJECT_ROOT / "data" / "processed"
    figures_dir = PROJECT_ROOT / "outputs" / "figures"
    metrics_dir = PROJECT_ROOT / "outputs" / "metrics"
    models_dir = PROJECT_ROOT / "outputs" / "models"
    for directory in [processed_dir, figures_dir, metrics_dir, models_dir]:
        directory.mkdir(parents=True, exist_ok=True)

    features = load_feature_table(
        raw_root,
        splits=("Learning_set",),
        max_files_per_bearing=args.max_files_per_bearing,
        n_stages=args.n_stages,
    )
    usage = sample_usage_summary(features, requested_max_files_per_bearing=args.max_files_per_bearing)
    features_path = processed_dir / "features_learning.csv"
    features.to_csv(features_path, index=False, encoding="utf-8-sig")
    features.to_csv(processed_dir / "features_learning_sample.csv", index=False, encoding="utf-8-sig")
    cols = feature_columns(features)

    selected = features[features["bearing"] == "Bearing1_1"].sort_values("sample_index")
    first_file = Path(selected.iloc[0]["file"])
    last_file = Path(selected.iloc[-1]["file"])
    first_signal = parse_acc_file(first_file)["horizontal"].to_numpy(dtype=float)
    last_signal = parse_acc_file(last_file)["horizontal"].to_numpy(dtype=float)
    save_waveform(first_signal, figures_dir / "waveform_early.png", "Bearing1_1 早期水平振动波形")
    save_waveform(last_signal, figures_dir / "waveform_late.png", "Bearing1_1 末期水平振动波形")
    save_spectrum(first_signal, figures_dir / "spectrum_early.png", "Bearing1_1 早期频谱")
    save_spectrum(last_signal, figures_dir / "spectrum_late.png", "Bearing1_1 末期频谱")
    save_metric_line(
        selected,
        "life_fraction",
        "h_rms",
        figures_dir / "degradation_trend.png",
        "Bearing1_1 RMS 退化趋势",
        "寿命比例",
        "水平 RMS",
    )

    classification = train_classifiers(features, cols, random_state=args.random_state)
    classification.metrics.to_csv(metrics_dir / "classification_metrics.csv", index=False, encoding="utf-8-sig")
    labels = [STAGE_NAMES.get(i, str(i)) for i in sorted(features["health_stage"].unique())]
    save_confusion_matrix(
        classification.confusion,
        labels,
        figures_dir / "confusion_matrix.png",
        f"{classification.best_model_name} 健康阶段识别混淆矩阵",
    )
    save_model_bar(classification.metrics, figures_dir / "model_comparison.png")
    joblib.dump(classification.best_model, models_dir / "best_classifier.joblib")

    accuracy_curve = accuracy_curve_by_training_fraction(
        classification.best_model,
        features,
        cols,
        random_state=args.random_state,
    )
    accuracy_curve.to_csv(metrics_dir / "accuracy_curve.csv", index=False, encoding="utf-8-sig")
    save_metric_line(
        accuracy_curve,
        "training_fraction",
        "accuracy",
        figures_dir / "accuracy_curve.png",
        "训练样本比例与诊断准确率",
        "训练样本比例",
        "Accuracy",
    )

    regression = train_rul_regressor(features, cols, random_state=args.random_state)
    regression.metrics.to_csv(metrics_dir / "rul_metrics.csv", index=False, encoding="utf-8-sig")
    save_rul_prediction(regression.y_test, regression.y_pred, figures_dir / "rul_prediction.png")

    cross_metrics = cross_condition_experiment(features, cols, random_state=args.random_state)
    cross_metrics.to_csv(metrics_dir / "cross_condition_metrics.csv", index=False, encoding="utf-8-sig")
    save_cross_condition_plot(cross_metrics, figures_dir / "cross_condition.png")

    few_shot = few_shot_experiment(features, cols, target_condition=2, random_state=args.random_state)
    few_shot.to_csv(metrics_dir / "few_shot_metrics.csv", index=False, encoding="utf-8-sig")
    if not few_shot.empty:
        save_metric_line(
            few_shot,
            "shots_per_class",
            "accuracy",
            figures_dir / "few_shot.png",
            "目标工况小样本诊断效果",
            "每类标注样本数",
            "Accuracy",
        )

    best_cls = classification.metrics.iloc[0].to_dict()
    best_rul = regression.metrics.iloc[0].to_dict()
    best_cross = cross_metrics.sort_values("accuracy", ascending=False).iloc[0].to_dict() if not cross_metrics.empty else {}
    best_few_shot = few_shot.sort_values("accuracy", ascending=False).iloc[0].to_dict() if not few_shot.empty else {}
    summary = {
        **usage,
        "n_features": int(len(cols)),
        "max_files_per_bearing": int(args.max_files_per_bearing),
        "primary_evaluation": {
            "split": "condition_stage_stratified_sample_holdout",
            "test_size": 0.30,
            "train_samples": int(len(classification.train_index)),
            "test_samples": int(len(classification.test_index)),
        },
        "best_classifier": best_cls,
        "best_rul_model": best_rul,
        "best_cross_condition": best_cross,
        "best_few_shot": best_few_shot,
        "feature_file": features_path.relative_to(PROJECT_ROOT).as_posix(),
        "figures": sorted(path.name for path in figures_dir.glob("*.png")),
    }
    with (metrics_dir / "summary_metrics.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
