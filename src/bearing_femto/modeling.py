from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC


@dataclass
class ClassificationResult:
    metrics: pd.DataFrame
    confusion: np.ndarray
    best_model_name: str
    best_model: Pipeline
    y_test: np.ndarray
    y_pred: np.ndarray
    train_index: np.ndarray
    test_index: np.ndarray
    mlp_validation_scores: list[float]


@dataclass
class RegressionResult:
    metrics: pd.DataFrame
    y_test: np.ndarray
    y_pred: np.ndarray
    model_name: str


def classification_models(random_state: int = 42) -> dict[str, Pipeline]:
    return {
        "LogisticRegression": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=random_state)),
            ]
        ),
        "SVM": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", SVC(kernel="rbf", C=5.0, gamma="scale", class_weight="balanced", random_state=random_state)),
            ]
        ),
        "RandomForest": Pipeline(
            [
                ("model", RandomForestClassifier(n_estimators=160, class_weight="balanced", random_state=random_state)),
            ]
        ),
        "GradientBoosting": Pipeline(
            [
                ("model", GradientBoostingClassifier(random_state=random_state)),
            ]
        ),
        "MLP": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "model",
                    MLPClassifier(
                        hidden_layer_sizes=(64, 32),
                        max_iter=160,
                        early_stopping=True,
                        n_iter_no_change=12,
                        random_state=random_state,
                    ),
                ),
            ]
        ),
    }


def group_train_test_indices(frame: pd.DataFrame, test_size: float = 0.34, random_state: int = 42) -> tuple[np.ndarray, np.ndarray]:
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    y = frame["health_stage"].to_numpy()
    groups = frame["bearing"].to_numpy()
    train_idx, test_idx = next(splitter.split(frame, y, groups))
    return train_idx, test_idx


def _stratification_labels(frame: pd.DataFrame) -> pd.Series | None:
    if "health_stage" not in frame.columns:
        return None

    if "condition" in frame.columns:
        labels = frame["condition"].astype(str) + "_" + frame["health_stage"].astype(str)
        if labels.value_counts().min() >= 2:
            return labels

    labels = frame["health_stage"]
    if labels.value_counts().min() >= 2:
        return labels
    return None


def stratified_train_test_indices(
    frame: pd.DataFrame,
    test_size: float = 0.30,
    random_state: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    indices = np.arange(len(frame))
    labels = _stratification_labels(frame)
    train_idx, test_idx = train_test_split(indices, test_size=test_size, stratify=labels, random_state=random_state)
    return np.asarray(train_idx), np.asarray(test_idx)


def train_classifiers(frame: pd.DataFrame, feature_cols: list[str], random_state: int = 42) -> ClassificationResult:
    train_idx, test_idx = stratified_train_test_indices(frame, random_state=random_state)
    x_train = frame.iloc[train_idx][feature_cols].to_numpy(dtype=float)
    y_train = frame.iloc[train_idx]["health_stage"].to_numpy(dtype=int)
    x_test = frame.iloc[test_idx][feature_cols].to_numpy(dtype=float)
    y_test = frame.iloc[test_idx]["health_stage"].to_numpy(dtype=int)

    rows = []
    trained: dict[str, Pipeline] = {}
    predictions: dict[str, np.ndarray] = {}
    mlp_validation_scores: list[float] = []
    for name, model in classification_models(random_state=random_state).items():
        fitted = model.fit(x_train, y_train)
        pred = fitted.predict(x_test)
        trained[name] = fitted
        predictions[name] = pred
        rows.append(
            {
                "model": name,
                "accuracy": accuracy_score(y_test, pred),
                "macro_f1": f1_score(y_test, pred, average="macro", zero_division=0),
            }
        )
        if name == "MLP":
            mlp = fitted.named_steps["model"]
            mlp_validation_scores = list(getattr(mlp, "validation_scores_", []))

    metrics = pd.DataFrame(rows).sort_values(["macro_f1", "accuracy"], ascending=False).reset_index(drop=True)
    best_name = str(metrics.iloc[0]["model"])
    best_pred = predictions[best_name]
    labels = sorted(frame["health_stage"].unique())
    return ClassificationResult(
        metrics=metrics,
        confusion=confusion_matrix(y_test, best_pred, labels=labels),
        best_model_name=best_name,
        best_model=trained[best_name],
        y_test=y_test,
        y_pred=best_pred,
        train_index=train_idx,
        test_index=test_idx,
        mlp_validation_scores=mlp_validation_scores,
    )


def train_rul_regressor(
    frame: pd.DataFrame,
    feature_cols: list[str],
    random_state: int = 42,
    target_column: str = "rul_percent",
) -> RegressionResult:
    train_idx, test_idx = stratified_train_test_indices(frame, random_state=random_state)
    x_train = frame.iloc[train_idx][feature_cols].to_numpy(dtype=float)
    y_train = frame.iloc[train_idx][target_column].to_numpy(dtype=float)
    x_test = frame.iloc[test_idx][feature_cols].to_numpy(dtype=float)
    y_test = frame.iloc[test_idx][target_column].to_numpy(dtype=float)
    candidates = {
        "RandomForestRegressor": RandomForestRegressor(n_estimators=160, random_state=random_state),
        "GradientBoostingRegressor": GradientBoostingRegressor(random_state=random_state),
    }
    rows = []
    preds: dict[str, np.ndarray] = {}
    for name, model in candidates.items():
        fitted = model.fit(x_train, y_train)
        pred = fitted.predict(x_test)
        preds[name] = pred
        rows.append(
            {
                "model": name,
                "target": target_column,
                "mae": mean_absolute_error(y_test, pred),
                "rmse": mean_squared_error(y_test, pred) ** 0.5,
                "r2": r2_score(y_test, pred),
            }
        )
    metrics = pd.DataFrame(rows).sort_values(["rmse", "mae"], ascending=True).reset_index(drop=True)
    best_name = str(metrics.iloc[0]["model"])
    return RegressionResult(metrics=metrics, y_test=y_test, y_pred=preds[best_name], model_name=best_name)


def accuracy_curve_by_training_fraction(
    model: Pipeline,
    frame: pd.DataFrame,
    feature_cols: list[str],
    fractions: list[float] | None = None,
    random_state: int = 42,
) -> pd.DataFrame:
    fractions = fractions or [0.2, 0.4, 0.6, 0.8, 1.0]
    train_idx, test_idx = stratified_train_test_indices(frame, random_state=random_state)
    train_frame = frame.iloc[train_idx].copy()
    test_frame = frame.iloc[test_idx].copy()
    x_test = test_frame[feature_cols].to_numpy(dtype=float)
    y_test = test_frame["health_stage"].to_numpy(dtype=int)
    rows = []
    for fraction in fractions:
        if fraction >= 1.0:
            subset = train_frame
        else:
            subset, _ = train_test_split(
                train_frame,
                train_size=fraction,
                stratify=train_frame["health_stage"],
                random_state=random_state,
            )
        fitted = clone(model).fit(subset[feature_cols].to_numpy(dtype=float), subset["health_stage"].to_numpy(dtype=int))
        pred = fitted.predict(x_test)
        rows.append({"training_fraction": fraction, "accuracy": accuracy_score(y_test, pred)})
    return pd.DataFrame(rows)


def cross_condition_experiment(frame: pd.DataFrame, feature_cols: list[str], random_state: int = 42) -> pd.DataFrame:
    rows = []
    for source_condition in sorted(frame["condition"].unique()):
        for target_condition in sorted(frame["condition"].unique()):
            if source_condition == target_condition:
                continue
            source = frame[frame["condition"] == source_condition]
            target = frame[frame["condition"] == target_condition]
            if source["health_stage"].nunique() < 2 or target["health_stage"].nunique() < 2:
                continue
            x_source = source[feature_cols].to_numpy(dtype=float)
            y_source = source["health_stage"].to_numpy(dtype=int)
            x_target = target[feature_cols].to_numpy(dtype=float)
            y_target = target["health_stage"].to_numpy(dtype=int)

            for method, x_train in {
                "direct": x_source,
                "CORAL": coral_align(x_source, x_target),
            }.items():
                model = classification_models(random_state=random_state)["LogisticRegression"]
                model.fit(x_train, y_source)
                pred = model.predict(x_target)
                rows.append(
                    {
                        "source_condition": int(source_condition),
                        "target_condition": int(target_condition),
                        "method": method,
                        "accuracy": accuracy_score(y_target, pred),
                        "macro_f1": f1_score(y_target, pred, average="macro", zero_division=0),
                    }
                )
    return pd.DataFrame(rows)


def _matrix_power_symmetric(matrix: np.ndarray, power: float) -> np.ndarray:
    values, vectors = np.linalg.eigh(matrix)
    values = np.clip(values, 1e-8, None)
    return vectors @ np.diag(values**power) @ vectors.T


def coral_align(source: np.ndarray, target: np.ndarray) -> np.ndarray:
    """Align source feature covariance to target covariance with CORAL."""
    source = np.asarray(source, dtype=float)
    target = np.asarray(target, dtype=float)
    source_mean = source.mean(axis=0, keepdims=True)
    target_mean = target.mean(axis=0, keepdims=True)
    source_centered = source - source_mean
    target_centered = target - target_mean
    source_cov = np.cov(source_centered, rowvar=False) + np.eye(source.shape[1]) * 1e-6
    target_cov = np.cov(target_centered, rowvar=False) + np.eye(target.shape[1]) * 1e-6
    whitening = _matrix_power_symmetric(source_cov, -0.5)
    coloring = _matrix_power_symmetric(target_cov, 0.5)
    return source_centered @ whitening @ coloring + target_mean


def few_shot_experiment(frame: pd.DataFrame, feature_cols: list[str], target_condition: int = 2, random_state: int = 42) -> pd.DataFrame:
    source = frame[frame["condition"] != target_condition]
    target = frame[frame["condition"] == target_condition]
    if source.empty or target.empty:
        return pd.DataFrame()
    rows = []
    rng = np.random.default_rng(random_state)
    for k in [1, 3, 5, 10]:
        sampled_indexes: list[int] = []
        for _, group in target.groupby("health_stage"):
            take = min(k, len(group))
            sampled_indexes.extend(rng.choice(group.index.to_numpy(), size=take, replace=False).tolist())
        support = target.loc[sampled_indexes]
        query = target.drop(index=sampled_indexes)
        if query.empty:
            continue
        train = pd.concat([source, support], ignore_index=True)
        model = classification_models(random_state=random_state)["LogisticRegression"]
        model.fit(train[feature_cols].to_numpy(dtype=float), train["health_stage"].to_numpy(dtype=int))
        pred = model.predict(query[feature_cols].to_numpy(dtype=float))
        rows.append(
            {
                "shots_per_class": k,
                "target_condition": target_condition,
                "accuracy": accuracy_score(query["health_stage"], pred),
                "macro_f1": f1_score(query["health_stage"], pred, average="macro", zero_division=0),
            }
        )
    return pd.DataFrame(rows)
