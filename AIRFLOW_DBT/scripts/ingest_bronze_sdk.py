"""Load the checked-in CSV batches into idempotent Delta bronze tables."""

import csv
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from databricks.sdk import WorkspaceClient
from databricks.sdk.service import sql


ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
load_dotenv(ROOT_DIR / ".env")


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"La variable {name} doit être renseignée dans .env")
    return value


def quote_identifier(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise ValueError(f"Identifiant Databricks invalide : {value!r}")
    return f"`{value}`"


def quote_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def build_client() -> tuple[WorkspaceClient, str, str]:
    host = required_env("DATABRICKS_HOST")
    token = required_env("DATABRICKS_TOKEN")
    http_path = required_env("DATABRICKS_HTTP_PATH").strip("/")
    warehouse_id = http_path.rsplit("/", 1)[-1]
    if not warehouse_id:
        raise ValueError("DATABRICKS_HTTP_PATH ne contient pas d'identifiant SQL Warehouse")
    catalog = os.getenv("DATABRICKS_CATALOG", "ecommerce_catalog")
    schema = os.getenv("DATABRICKS_SCHEMA", "ecommerce_project")
    return WorkspaceClient(host=host, token=token), warehouse_id, f"{quote_identifier(catalog)}.{quote_identifier(schema)}"


def execute(client: WorkspaceClient, warehouse_id: str, catalog_schema: str, statement: str) -> None:
    response = client.statement_execution.execute_statement(
        statement=statement,
        warehouse_id=warehouse_id,
        catalog=catalog_schema.split(".", 1)[0].strip("`"),
        schema=catalog_schema.split(".", 1)[1].strip("`"),
        wait_timeout="50s",
    )
    state = response.status.state
    while state in (sql.StatementState.PENDING, sql.StatementState.RUNNING):
        response = client.statement_execution.get_statement(response.statement_id)
        state = response.status.state
    if state != sql.StatementState.SUCCEEDED:
        raise RuntimeError(f"Échec SQL Databricks : {response.status.error}")


TABLES = {
    "orders": {
        "table": "bronze_orders",
        "columns": ["order_id", "customer_id", "order_date", "amount", "status", "op", "updated_at"],
        "key": "order_id, updated_at",
        "ddl": "order_id STRING, customer_id STRING, order_date STRING, amount STRING, status STRING, op STRING, updated_at STRING, ingested_at TIMESTAMP, input_source STRING",
    },
    "customers": {
        "table": "raw_customers",
        "columns": ["customer_id", "name", "email", "tier", "city", "updated_at"],
        "key": "customer_id, updated_at",
        "ddl": "customer_id STRING, name STRING, email STRING, tier STRING, city STRING, updated_at STRING, ingested_at TIMESTAMP, input_source STRING",
    },
    "payments": {
        "table": "raw_payments",
        "columns": ["payment_id", "order_id", "payment_method", "amount", "payment_status", "created_at"],
        "key": "payment_id",
        "ddl": "payment_id STRING, order_id STRING, payment_method STRING, amount STRING, payment_status STRING, created_at STRING, ingested_at TIMESTAMP, input_source STRING",
    },
}


def table_for(filename: str) -> str:
    if filename.startswith("orders_"):
        return "orders"
    if filename.startswith("customers_"):
        return "customers"
    if filename.startswith("payments"):
        return "payments"
    raise ValueError(f"Fichier CSV non reconnu : {filename}")


def merge_csv(client: WorkspaceClient, warehouse_id: str, catalog_schema: str, kind: str, files: list[Path], bucket: str) -> None:
    config = TABLES[kind]
    target = f"{catalog_schema}.{quote_identifier(config['table'])}"
    execute(client, warehouse_id, catalog_schema, f"CREATE TABLE IF NOT EXISTS {target} ({config['ddl']}) USING DELTA")

    rows = []
    for path in files:
        s3_key = f"landing/{kind}/{path.name}"
        with path.open(newline="", encoding="utf-8-sig") as stream:
            for row in csv.DictReader(stream):
                values = [quote_literal(row[column]) for column in config["columns"]]
                values.extend(["current_timestamp()", quote_literal(f"s3://{bucket}/{s3_key}")])
                rows.append("(" + ", ".join(values) + ")")

    if not rows:
        print(f"[INFO] Aucun enregistrement à charger pour {kind}.")
        return

    columns = config["columns"] + ["ingested_at", "input_source"]
    column_sql = ", ".join(quote_identifier(column) for column in columns)
    values_sql = ",\n".join(rows)
    keys = [key.strip() for key in config["key"].split(",")]
    match_sql = " AND ".join(f"target.{quote_identifier(key)} = source.{quote_identifier(key)}" for key in keys)
    statement = f"""
      MERGE INTO {target} AS target
      USING (SELECT * FROM VALUES {values_sql} AS source({column_sql})) AS source
      ON {match_sql}
      WHEN NOT MATCHED THEN INSERT ({column_sql}) VALUES ({', '.join(f'source.{quote_identifier(column)}' for column in columns)})
    """
    execute(client, warehouse_id, catalog_schema, statement)
    print(f"[OK] {config['table']} : {len(rows)} lignes candidates, {len(files)} fichier(s).")


def main() -> None:
    bucket = required_env("AWS_S3_BUCKET_NAME")
    client, warehouse_id, catalog_schema = build_client()
    catalog = catalog_schema.split(".", 1)[0].strip("`")
    if catalog != "hive_metastore":
        execute(client, warehouse_id, catalog_schema, f"CREATE CATALOG IF NOT EXISTS {quote_identifier(catalog)}")
    execute(client, warehouse_id, catalog_schema, f"CREATE SCHEMA IF NOT EXISTS {catalog_schema}")

    csv_files = sorted(DATA_DIR.glob("*.csv"))
    grouped = {kind: [] for kind in TABLES}
    for path in csv_files:
        grouped[table_for(path.name)].append(path)
    for kind, files in grouped.items():
        merge_csv(client, warehouse_id, catalog_schema, kind, files, bucket)


if __name__ == "__main__":
    main()
