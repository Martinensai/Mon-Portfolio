FROM apache/airflow:2.9.2-python3.11

USER root
RUN apt-get update && \
    apt-get install -y --no-install-recommends git && \
    rm -rf /var/lib/apt/lists/* && \
    mkdir -p /opt/dbt_venv && \
    chown -R airflow:0 /opt/dbt_venv

USER airflow

# Dépendances Python utilisées par les DAGs et scripts (SDK Databricks & AWS S3)
RUN pip install --no-cache-dir \
    "databricks-sdk>=0.20.0" \
    "boto3>=1.34.0" \
    "python-dotenv>=1.0.0"

# Environnement virtuel isolé pour dbt-databricks (évite les conflits de dépendances avec Airflow)
RUN python -m venv /opt/dbt_venv && \
    /opt/dbt_venv/bin/pip install --no-cache-dir --upgrade pip "dbt-databricks>=1.8.0,<2.0.0"
