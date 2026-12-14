import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from dbt.cli.main import dbtRunner

ROOT_DIR = Path(__file__).resolve().parent.parent
DBT_PROJECT_DIR = ROOT_DIR / "dbt_project"


def main() -> int:
    """Charge .env et exécute dbt via l'API Python officielle dbtRunner."""
    load_dotenv(ROOT_DIR / ".env")

    args = sys.argv[1:]
    if not args:
        print("Usage: python scripts/run_dbt.py <dbt-command> [options]")
        print("Exemple: python scripts/run_dbt.py run --select stg_orders")
        return 1

    # Ajoute --project-dir et --profiles-dir sauf pour --version / --help
    if args[0] not in {"--version", "-v", "--help", "-h"}:
        if "--project-dir" not in args:
            args.extend(["--project-dir", str(DBT_PROJECT_DIR)])
        if "--profiles-dir" not in args:
            args.extend(["--profiles-dir", str(DBT_PROJECT_DIR)])

    res = dbtRunner().invoke(args)
    if not res.success:
        if res.exception:
            print(f"[ERREUR dbt] {res.exception}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
