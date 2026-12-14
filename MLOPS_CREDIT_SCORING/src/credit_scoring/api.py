"""FastAPI scoring service with readiness checks and privacy-safe Prometheus metrics."""

from __future__ import annotations

import json
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from credit_scoring.schemas import (
    BatchScoreRequest,
    BatchScoreResponse,
    CreditApplication,
    ScoreResponse,
)

LOGGER = logging.getLogger("credit_scoring.api")
SCORE_REQUESTS = Counter(
    "credit_scoring_requests_total", "Scoring API requests", ["endpoint", "status"]
)
SCORE_LATENCY = Histogram(
    "credit_scoring_inference_seconds", "Scoring API inference latency", ["endpoint"]
)
SCORE_DISTRIBUTION = Histogram(
    "credit_scoring_default_probability",
    "Distribution of returned default probabilities",
    buckets=(0.01, 0.025, 0.05, 0.1, 0.15, 0.25, 0.4, 0.6, 0.8, 0.95, 1.0),
)


def _load_bundle() -> tuple[Any, dict[str, Any]] | None:
    model_path = Path(os.getenv("MODEL_PATH", "artifacts/credit_default_model.joblib"))
    metadata_path = Path(os.getenv("MODEL_METADATA_PATH", "artifacts/model_metadata.json"))
    if not model_path.is_file() or not metadata_path.is_file():
        return None
    model = joblib.load(model_path)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return model, metadata


def create_app(model_bundle: tuple[Any, dict[str, Any]] | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.model_bundle = model_bundle if model_bundle is not None else _load_bundle()
        yield

    app = FastAPI(
        title="Credit Default Scoring API",
        version="1.0.0",
        description=(
            "Research benchmark API for next-month default risk on UCI dataset 350. "
            "It does not make credit approval decisions."
        ),
        lifespan=lifespan,
    )

    @app.get("/health/live", tags=["health"])
    def liveness() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/health/ready", tags=["health"])
    def readiness(request: Request) -> dict[str, str]:
        if request.app.state.model_bundle is None:
            raise HTTPException(status_code=503, detail="Model artifact not loaded")
        return {"status": "ready"}

    @app.get("/health", tags=["health"])
    def health(request: Request) -> dict[str, Any]:
        bundle = request.app.state.model_bundle
        return {
            "status": "ready" if bundle else "not_ready",
            "model_version": bundle[1].get("model_version") if bundle else None,
            "target": "default payment in the following month",
        }

    def score_one(application: CreditApplication, request: Request, endpoint: str) -> ScoreResponse:
        bundle = request.app.state.model_bundle
        if bundle is None:
            raise HTTPException(status_code=503, detail="Model is not ready")
        model, metadata = bundle
        row = pd.DataFrame([application.model_features()])
        started = time.perf_counter()
        try:
            probability = float(model.predict_proba(row)[0, 1])
        except Exception as exc:
            LOGGER.exception("model inference failed")
            SCORE_REQUESTS.labels(endpoint=endpoint, status="error").inc()
            raise HTTPException(status_code=500, detail="Model inference failed") from exc
        elapsed = time.perf_counter() - started
        SCORE_LATENCY.labels(endpoint=endpoint).observe(elapsed)
        SCORE_DISTRIBUTION.observe(probability)
        SCORE_REQUESTS.labels(endpoint=endpoint, status="success").inc()
        threshold = float(metadata.get("decision_threshold", 0.25))
        risk_band = (
            "high"
            if probability >= threshold
            else "moderate"
            if probability >= threshold * 0.4
            else "low"
        )
        # Operational logs contain no applicant payload, identifier, or feature values.
        LOGGER.info(
            "score generated",
            extra={"model_version": metadata.get("model_version"), "risk_band": risk_band},
        )
        return ScoreResponse(
            applicant_id=application.applicant_id,
            probability_default_next_month=probability,
            risk_band=risk_band,
            model_version=str(metadata.get("model_version", "unknown")),
            decision_threshold=threshold,
        )

    @app.post("/api/v1/score", response_model=ScoreResponse, tags=["scoring"])
    def score(application: CreditApplication, request: Request) -> ScoreResponse:
        return score_one(application, request, "single")

    @app.post("/api/v1/score/batch", response_model=BatchScoreResponse, tags=["scoring"])
    def score_batch(payload: BatchScoreRequest, request: Request) -> BatchScoreResponse:
        results = [score_one(application, request, "batch") for application in payload.applications]
        return BatchScoreResponse(count=len(results), results=results)

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


app = create_app()
