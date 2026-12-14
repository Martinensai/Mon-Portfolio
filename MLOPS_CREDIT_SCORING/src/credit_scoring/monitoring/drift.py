"""Compute population stability index for a later CSV batch against UCI reference data."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from credit_scoring.data import DATA_FILE, MODEL_FEATURES, load_dataset


def population_stability_index(reference: pd.Series, candidate: pd.Series, bins: int = 10) -> float:
    quantiles = np.linspace(0, 1, bins + 1)
    edges = np.unique(reference.quantile(quantiles).to_numpy())
    if len(edges) < 2:
        return 0.0
    edges[0] = -np.inf
    edges[-1] = np.inf
    reference_counts = pd.cut(reference, bins=edges, include_lowest=True).value_counts(sort=False)
    candidate_counts = pd.cut(candidate, bins=edges, include_lowest=True).value_counts(sort=False)
    reference_pct = np.clip(reference_counts.to_numpy() / max(len(reference), 1), 1e-6, None)
    candidate_pct = np.clip(candidate_counts.to_numpy() / max(len(candidate), 1), 1e-6, None)
    return float(np.sum((candidate_pct - reference_pct) * np.log(candidate_pct / reference_pct)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--candidate", required=True, type=Path, help="CSV with model input columns"
    )
    parser.add_argument("--reference", type=Path, default=DATA_FILE)
    parser.add_argument("--threshold", type=float, default=0.20)
    args = parser.parse_args()

    reference = load_dataset(args.reference)[MODEL_FEATURES]
    candidate = pd.read_csv(args.candidate)
    missing = sorted(set(MODEL_FEATURES).difference(candidate.columns))
    if missing:
        raise SystemExit(f"Colonnes candidates manquantes : {missing}")
    scores = {
        feature: population_stability_index(reference[feature], candidate[feature])
        for feature in MODEL_FEATURES
    }
    result = {
        "threshold": args.threshold,
        "psi_by_feature": scores,
        "drifted": {k: v for k, v in scores.items() if v >= args.threshold},
    }
    print(json.dumps(result, indent=2))
    if result["drifted"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
