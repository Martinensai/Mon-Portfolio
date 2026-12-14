from __future__ import annotations

import numpy as np
from fastapi.testclient import TestClient

from credit_scoring.api import create_app


class FixedProbabilityModel:
    def __init__(self, probability: float):
        self.probability = probability

    def predict_proba(self, frame):
        return np.array([[1 - self.probability, self.probability]] * len(frame))


def sample_application() -> dict:
    return {
        "applicant_id": "demo-001",
        "limit_bal": 20000,
        "pay_0": 2,
        "pay_2": 2,
        "pay_3": 0,
        "pay_4": 0,
        "pay_5": 0,
        "pay_6": 0,
        "bill_amt1": 3913,
        "bill_amt2": 3102,
        "bill_amt3": 689,
        "bill_amt4": 0,
        "bill_amt5": 0,
        "bill_amt6": 0,
        "pay_amt1": 0,
        "pay_amt2": 689,
        "pay_amt3": 0,
        "pay_amt4": 0,
        "pay_amt5": 0,
        "pay_amt6": 0,
    }


def test_health_and_single_score():
    with TestClient(
        create_app((FixedProbabilityModel(0.31), {"model_version": "test-v1"}))
    ) as client:
        assert client.get("/health/ready").json() == {"status": "ready"}
        response = client.post("/api/v1/score", json=sample_application())
    assert response.status_code == 200
    assert response.json()["probability_default_next_month"] == 0.31
    assert response.json()["risk_band"] == "high"
    assert "ne pas utiliser" in response.json()["disclaimer"]


def test_batch_score_and_metrics():
    with TestClient(
        create_app((FixedProbabilityModel(0.08), {"model_version": "test-v1"}))
    ) as client:
        response = client.post(
            "/api/v1/score/batch",
            json={"applications": [sample_application(), sample_application()]},
        )
        assert response.status_code == 200
        assert response.json()["count"] == 2
        assert response.json()["results"][0]["risk_band"] == "low"
        assert "credit_scoring_requests_total" in client.get("/metrics").text


def test_api_rejects_sensitive_or_unknown_fields():
    with TestClient(
        create_app((FixedProbabilityModel(0.1), {"model_version": "test-v1"}))
    ) as client:
        payload = sample_application() | {"sex": 2}
        assert client.post("/api/v1/score", json=payload).status_code == 422


def test_not_ready_without_model():
    with TestClient(create_app(None)) as client:
        assert client.get("/health/live").status_code == 200
        assert client.get("/health/ready").status_code == 503
