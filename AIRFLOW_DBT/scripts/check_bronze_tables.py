"""Print row counts for the three Delta bronze tables."""

import os
import re
import time
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service import sql
from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


def identifier(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise ValueError(f"Identifiant Databricks invalide : {value!r}")
    return f"`{value}`"


def main() -> None:
    host = os.environ["DATABRICKS_HOST"]
    token = os.environ["DATABRICKS_TOKEN"]
    http_path = os.environ["DATABRICKS_HTTP_PATH"].strip("/")
    warehouse_id = http_path.rsplit("/", 1)[-1]
    catalog = identifier(os.getenv("DATABRICKS_CATALOG", "ecommerce_catalog"))
    schema = identifier(os.getenv("DATABRICKS_SCHEMA", "ecommerce_project"))
    tables = ["bronze_orders", "raw_customers", "raw_payments"]
    query = " UNION ALL ".join(
        f"SELECT '{table}' AS table_name, COUNT(*) AS row_count FROM {catalog}.{schema}.{identifier(table)}"
        for table in tables
    )

    client = WorkspaceClient(host=host, token=token)
    response = client.statement_execution.execute_statement(
        statement=query,
        warehouse_id=warehouse_id,
        catalog=catalog.strip("`"),
        schema=schema.strip("`"),
        wait_timeout="50s",
    )
    while response.status.state in (sql.StatementState.PENDING, sql.StatementState.RUNNING):
        time.sleep(2)
        response = client.statement_execution.get_statement(response.statement_id)
    if response.status.state != sql.StatementState.SUCCEEDED:
        raise RuntimeError(f"Lecture Bronze échouée : {response.status.error}")

    for row in response.result.data_array or []:
        print(f"{row[0]}: {row[1]} lignes")


if __name__ == "__main__":
    main()
