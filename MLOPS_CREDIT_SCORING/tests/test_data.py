import pandas as pd

from credit_scoring.data import AUDIT_ONLY_FEATURES, MODEL_FEATURES, model_features
from credit_scoring.training import fairness_report


def test_protected_and_identifier_fields_are_excluded_from_model_input():
    frame = pd.DataFrame(
        {column: [0, 1] for column in ["ID", *MODEL_FEATURES, *AUDIT_ONLY_FEATURES]}
    )
    result = model_features(frame)
    assert result.columns.tolist() == MODEL_FEATURES
    assert "ID" not in result.columns
    assert set(AUDIT_ONLY_FEATURES).isdisjoint(result.columns)


def test_fairness_report_contains_supported_group_statistics():
    audit = pd.DataFrame(
        {
            "SEX": [1] * 30 + [2] * 30,
            "EDUCATION": [1] * 60,
            "MARRIAGE": [1] * 60,
            "AGE": [24] * 30 + [48] * 30,
        }
    )
    labels = pd.Series([0, 1] * 30)
    report = fairness_report(audit, labels, probabilities=[0.1, 0.8] * 30, threshold=0.25)
    assert {"attribute", "group", "n", "default_rate", "alert_rate", "tpr", "fpr"}.issubset(
        report.columns
    )
