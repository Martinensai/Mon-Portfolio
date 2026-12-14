"""Train, calibrate, evaluate, and package the scoring model."""

from __future__ import annotations

import hashlib
import json
import os
import platform
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import mlflow
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from credit_scoring.data import (
    AUDIT_ONLY_FEATURES,
    DATA_FILE,
    DATASET_ID,
    MODEL_FEATURES,
    NUMERIC_FEATURES,
    PAYMENT_HISTORY_FEATURES,
    TARGET,
    load_dataset,
    model_features,
)


def make_preprocessor() -> ColumnTransformer:
    numeric = Pipeline(
        steps=[("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
    )
    categorical = Pipeline(
        steps=[
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("one_hot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("numeric", numeric, NUMERIC_FEATURES),
            ("payment_history", categorical, PAYMENT_HISTORY_FEATURES),
        ],
        remainder="drop",
    )


def classification_metrics(
    y_true: pd.Series, probabilities: np.ndarray, threshold: float
) -> dict[str, float]:
    predictions = np.asarray(probabilities, dtype=float) >= threshold
    return {
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
        "average_precision": float(average_precision_score(y_true, probabilities)),
        "brier_score": float(brier_score_loss(y_true, probabilities)),
        "precision_at_threshold": float(precision_score(y_true, predictions, zero_division=0)),
        "recall_at_threshold": float(recall_score(y_true, predictions, zero_division=0)),
        "f1_at_threshold": float(f1_score(y_true, predictions, zero_division=0)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, predictions)),
    }


def fairness_report(
    frame: pd.DataFrame,
    y_true: pd.Series,
    probabilities: np.ndarray,
    threshold: float,
) -> pd.DataFrame:
    """Summarize error/alert rates by audit group; these fields never enter the model."""
    predictions = np.asarray(probabilities, dtype=float) >= threshold
    report_rows: list[dict[str, Any]] = []
    groups = frame[AUDIT_ONLY_FEATURES].copy()
    groups["AGE_BAND"] = pd.cut(
        groups["AGE"], bins=[0, 30, 45, 60, 120], labels=["18-30", "31-45", "46-60", "60+"]
    )

    audit = pd.DataFrame({"target": y_true.to_numpy(), "prediction": predictions})
    for column in ["SEX", "EDUCATION", "MARRIAGE", "AGE_BAND"]:
        audit["group"] = groups[column].astype(str).to_numpy()
        for group_name, subset in audit.groupby("group", observed=True):
            if len(subset) < 30:
                continue
            positives = subset["target"] == 1
            negatives = ~positives
            report_rows.append(
                {
                    "attribute": column,
                    "group": group_name,
                    "n": int(len(subset)),
                    "default_rate": float(subset["target"].mean()),
                    "alert_rate": float(subset["prediction"].mean()),
                    "tpr": float(subset.loc[positives, "prediction"].mean())
                    if positives.any()
                    else None,
                    "fpr": float(subset.loc[negatives, "prediction"].mean())
                    if negatives.any()
                    else None,
                }
            )
    return pd.DataFrame(
        report_rows,
        columns=["attribute", "group", "n", "default_rate", "alert_rate", "tpr", "fpr"],
    )


def _candidate_models() -> dict[str, Any]:
    return {
        "logistic_regression": LogisticRegression(
            max_iter=2000, class_weight="balanced", C=0.5, random_state=42
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=240,
            max_depth=12,
            min_samples_leaf=15,
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=42,
        ),
    }


def train_model(
    data_path: Path = DATA_FILE,
    artifact_dir: Path = Path("artifacts"),
    mlflow_uri: str | None = None,
) -> dict[str, Any]:
    frame = load_dataset(data_path)
    X = model_features(frame)
    y = frame[TARGET]
    X_train_val, X_test, y_train_val, y_test, audit_train_val, audit_test = train_test_split(
        X,
        y,
        frame[AUDIT_ONLY_FEATURES],
        test_size=0.20,
        random_state=42,
        stratify=y,
    )
    X_train, X_valid, y_train, y_valid = train_test_split(
        X_train_val,
        y_train_val,
        test_size=0.25,
        random_state=43,
        stratify=y_train_val,
    )
    tracking_uri = mlflow_uri or os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment("uci-credit-default-mlops")

    candidates: list[tuple[str, Any, float]] = []
    candidate_metrics: dict[str, dict[str, float]] = {}
    for name, estimator in _candidate_models().items():
        pipeline = Pipeline([("preprocessor", make_preprocessor()), ("classifier", estimator)])
        calibrated = CalibratedClassifierCV(estimator=pipeline, method="sigmoid", cv=3)
        calibrated.fit(X_train, y_train)
        validation_probabilities = calibrated.predict_proba(X_valid)[:, 1]
        metrics = classification_metrics(y_valid, validation_probabilities, threshold=0.25)
        candidates.append((name, calibrated, metrics["average_precision"]))
        candidate_metrics[name] = metrics

    champion_name, champion, _ = max(candidates, key=lambda item: item[2])
    # Refit the chosen calibrated pipeline on train+validation data; reserve the test split.
    champion.fit(X_train_val, y_train_val)
    test_probabilities = champion.predict_proba(X_test)[:, 1]
    test_metrics = classification_metrics(y_test, test_probabilities, threshold=0.25)
    fairness = fairness_report(audit_test, y_test, test_probabilities, threshold=0.25)

    artifact_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifact_dir / "credit_default_model.joblib"
    joblib.dump(champion, model_path, compress=3)
    model_sha = hashlib.sha256(model_path.read_bytes()).hexdigest()
    metadata: dict[str, Any] = {
        "model_name": champion_name,
        "model_version": model_sha[:12],
        "model_sha256": model_sha,
        "trained_at_utc": datetime.now(UTC).isoformat(),
        "python_version": platform.python_version(),
        "scikit_learn_version": sklearn.__version__,
        "dataset": "UCI Default of Credit Card Clients (ID 350)",
        "dataset_doi": "10.24432/C55S3H",
        "dataset_rows": int(len(frame)),
        "target": "default payment in the following month",
        "model_features": MODEL_FEATURES,
        "excluded_from_inference": ["ID", *AUDIT_ONLY_FEATURES],
        "decision_threshold": 0.25,
        "validation_metrics": candidate_metrics[champion_name],
        "test_metrics": test_metrics,
        "splits": {"train": len(X_train), "validation": len(X_valid), "test": len(X_test)},
    }
    (artifact_dir / "model_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    fairness.to_csv(artifact_dir / "fairness_report.csv", index=False)

    with mlflow.start_run(run_name=champion_name):
        mlflow.log_param("champion_model", champion_name)
        mlflow.log_param("feature_count", len(MODEL_FEATURES))
        mlflow.log_param("decision_threshold", 0.25)
        mlflow.log_param("dataset_id", DATASET_ID)
        mlflow.log_metrics({f"test_{key}": value for key, value in test_metrics.items()})
        mlflow.log_artifact(str(artifact_dir / "model_metadata.json"))
        mlflow.log_artifact(str(artifact_dir / "fairness_report.csv"))
        # Trust only the model classes produced by this training code, never every type
        # discovered in a model artifact. The tree type is needed only for the forest candidate.
        mlflow.sklearn.log_model(
            champion,
            artifact_path="credit_default_model",
            skops_trusted_types=[
                "numpy.dtype",
                "sklearn.calibration._CalibratedClassifier",
                "sklearn.calibration._SigmoidCalibration",
                "sklearn.tree._tree.Tree",
            ],
        )

    return metadata
