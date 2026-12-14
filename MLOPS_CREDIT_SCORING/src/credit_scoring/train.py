"""Train the real UCI benchmark and write a versioned local model bundle."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from credit_scoring.data import DATA_FILE, download_dataset
from credit_scoring.training import train_model


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA_FILE)
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    parser.add_argument(
        "--download", action="store_true", help="Download the original UCI XLS first"
    )
    args = parser.parse_args()
    if args.download or not args.data.exists():
        download_dataset(args.data)
    metadata = train_model(args.data, args.artifacts)
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
