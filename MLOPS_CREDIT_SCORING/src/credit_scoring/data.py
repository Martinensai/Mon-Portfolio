"""Dataset acquisition and feature policy for the UCI credit default benchmark."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

DATASET_ID = 350
DATASET_URL = "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip"
DATA_DIR = Path("data/raw")
DATA_FILE = DATA_DIR / "default_of_credit_card_clients.xls"
TARGET = "DEFAULT_NEXT_MONTH"

NUMERIC_FEATURES = [
    "LIMIT_BAL",
    *(f"BILL_AMT{i}" for i in range(1, 7)),
    *(f"PAY_AMT{i}" for i in range(1, 7)),
]
PAYMENT_HISTORY_FEATURES = ["PAY_0", *(f"PAY_{i}" for i in range(2, 7))]
MODEL_FEATURES = [*NUMERIC_FEATURES, *PAYMENT_HISTORY_FEATURES]
AUDIT_ONLY_FEATURES = ["SEX", "EDUCATION", "MARRIAGE", "AGE"]


def download_dataset(destination: Path = DATA_FILE) -> Path:
    """Download the original UCI ZIP and save its source workbook without editing it."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(DATASET_URL, timeout=(10, 90))
    response.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        workbook = next(
            (name for name in archive.namelist() if name.lower().endswith(".xls")), None
        )
        if workbook is None:
            raise ValueError("L'archive UCI ne contient pas le classeur XLS attendu.")
        destination.write_bytes(archive.read(workbook))
    return destination


def load_dataset(path: Path = DATA_FILE) -> pd.DataFrame:
    """Read and validate the source workbook while preserving raw feature values."""
    if not path.exists():
        raise FileNotFoundError(
            f"Jeu UCI introuvable ({path}). Lancez `python -m "
            "credit_scoring.download_data` d'abord."
        )

    frame = pd.read_excel(path, sheet_name=0, header=1)
    frame.columns = [str(column).strip().upper() for column in frame.columns]
    target_candidates = [
        column
        for column in frame.columns
        if column.replace("_", " ") == "DEFAULT PAYMENT NEXT MONTH"
    ]
    if target_candidates:
        frame = frame.rename(columns={target_candidates[0]: TARGET})

    required = {"ID", TARGET, *MODEL_FEATURES, *AUDIT_ONLY_FEATURES}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Colonnes attendues manquantes dans la source UCI : {missing}")
    if frame.empty or frame[TARGET].isna().any():
        raise ValueError("Le jeu source est vide ou sa cible contient des valeurs manquantes.")

    frame[TARGET] = frame[TARGET].astype(int)
    if not set(frame[TARGET].unique()).issubset({0, 1}):
        raise ValueError("La cible UCI doit être binaire (0/1).")
    return frame


def model_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Return only non-demographic inputs approved by the project's feature policy."""
    return frame.loc[:, MODEL_FEATURES].copy()


def audit_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Return demographic attributes for offline fairness review only."""
    return frame.loc[:, AUDIT_ONLY_FEATURES].copy()
