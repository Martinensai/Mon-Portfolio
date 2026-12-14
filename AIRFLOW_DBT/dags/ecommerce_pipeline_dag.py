from datetime import datetime, timedelta
import os
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from databricks.sdk import WorkspaceClient

default_args = {
    'owner': 'data_engineering',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'retries': 1,
    'retry_delay': timedelta(minutes=2)
}

def monitor_databricks():
    w = WorkspaceClient(
        host=os.getenv("DATABRICKS_HOST"),
        token=os.getenv("DATABRICKS_TOKEN")
    )
    print("Vérification de l'état du workspace Databricks...")
    me = w.current_user.me()
    print(f"Connecté en tant que : {me.user_name}")

with DAG(
    dag_id='ecommerce_end_to_end_pipeline',
    default_args=default_args,
    schedule_interval='@daily',
    catchup=False,
    description='Pipeline Réel AWS S3 -> Databricks Bronze -> dbt Silver & Gold'
) as dag:

    # 1. Upload des fichiers CSV locaux vers AWS S3 réel
    task_upload_s3 = BashOperator(
        task_id='upload_csv_to_aws_s3',
        bash_command='python /opt/airflow/scripts/upload_to_s3.py'
    )

    # 2. Ingestion Bronze via SDK
    task_ingest_bronze = BashOperator(
        task_id='ingest_bronze_tables',
        bash_command='python /opt/airflow/scripts/ingest_bronze_sdk.py'
    )

    # 3. Health check Databricks
    task_health_check = PythonOperator(
        task_id='databricks_health_check',
        python_callable=monitor_databricks
    )

    # 4. Exécution du dbt Snapshot (SCD2)
    task_dbt_snapshot = BashOperator(
        task_id='dbt_snapshot',
        bash_command='cd /opt/airflow/dbt_project && /opt/dbt_venv/bin/dbt snapshot --profiles-dir .'
    )

    # 5. Exécution des modèles dbt (Silver & Gold)
    task_dbt_run = BashOperator(
        task_id='dbt_run_models',
        bash_command='cd /opt/airflow/dbt_project && /opt/dbt_venv/bin/dbt run --profiles-dir .'
    )

    # 6. Tests de qualité dbt
    task_dbt_test = BashOperator(
        task_id='dbt_quality_tests',
        bash_command='cd /opt/airflow/dbt_project && /opt/dbt_venv/bin/dbt test --profiles-dir .'
    )

    task_upload_s3 >> task_health_check >> task_ingest_bronze >> task_dbt_snapshot >> task_dbt_run >> task_dbt_test
