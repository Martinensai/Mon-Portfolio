# Pipeline e-commerce avec Airflow, dbt et Databricks

Pipeline de démonstration de bout en bout : fichiers CSV → AWS S3 → tables Bronze Delta Lake → modèles dbt Silver et Gold. Apache Airflow orchestre l'ingestion, le snapshot SCD Type 2, les transformations et les contrôles de qualité.

## Architecture

```mermaid
flowchart LR
    CSV["Lots CSV versionnés"] -->|"boto3 : landing/"| S3[("AWS S3")]
    CSV -->|"Databricks SDK : MERGE idempotent"| B["Bronze Delta Lake"]
    B -->|"dbt snapshot"| Snap["Historique clients SCD2"]
    B -->|"dbt incremental / MERGE"| S["Silver : stg_orders"]
    Snap --> D["Silver : dim_customers"]
    S --> G["Gold : fct_daily_sales"]
    D --> G
    A["Apache Airflow"] -. orchestre .-> CSV
    A -. orchestre .-> B
    A -. orchestre .-> Snap
    A -. orchestre .-> G
```

| Couche | Modèle | Rôle |
| --- | --- | --- |
| Bronze | `bronze_orders`, `raw_customers`, `raw_payments` | Données sources append-only, horodatage d'ingestion et URI S3 d'origine. Les lots sont chargés de façon idempotente. |
| Silver | `stg_orders` | Dernier état par commande via dbt incremental et `MERGE`, dédoublonnage par date de mise à jour. |
| Silver | `snap_customers`, `dim_customers` | Historisation des changements clients (SCD Type 2) et exposition des dates de validité. |
| Gold | `fct_daily_sales` | Agrégats journaliers des commandes terminées. |

Le DAG `ecommerce_end_to_end_pipeline` s'exécute chaque jour et enchaîne l'envoi S3, le contrôle d'accès Databricks, l'ingestion Bronze, le snapshot, les modèles dbt et les tests dbt.

## Prérequis

- Docker Desktop avec Docker Compose v2
- Un bucket AWS S3 et des identifiants IAM limités à ce bucket
- Un workspace Databricks avec SQL Warehouse et droits de création sur le catalogue/schéma ciblés

## Démarrage

1. Depuis ce dossier, copiez `.env.example` vers `.env`, puis renseignez les paramètres AWS et Databricks. `.env` est ignoré par Git.
2. Construisez les images et initialisez la base Airflow :

   ```powershell
   docker compose build
   docker compose up airflow-init
   docker compose up -d
   ```

3. Ouvrez [http://localhost:8080](http://localhost:8080), connectez-vous avec `admin` / `admin` et activez le DAG `ecommerce_end_to_end_pipeline`.
4. Suivez l'exécution dans Airflow. Pour lancer dbt manuellement :

   ```powershell
   docker compose run --rm dbt debug --profiles-dir .
   docker compose run --rm dbt snapshot --profiles-dir .
   docker compose run --rm dbt build --profiles-dir .
   ```

L'utilisateur Airflow local est créé avec le mot de passe de démonstration `admin`. Remplacez-le avant toute exposition du service hors de votre machine.

## Configuration

| Variable | Description |
| --- | --- |
| `DATABRICKS_HOST` | URL HTTPS du workspace |
| `DATABRICKS_TOKEN` | Jeton d'accès Databricks |
| `DATABRICKS_HTTP_PATH` | HTTP Path du SQL Warehouse |
| `DATABRICKS_CATALOG` | Catalogue cible (par défaut `ecommerce_catalog`) |
| `DATABRICKS_SCHEMA` | Schéma cible (par défaut `ecommerce_project`) |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | Identifiants IAM du bucket |
| `AWS_DEFAULT_REGION` | Région AWS |
| `AWS_S3_BUCKET_NAME` | Bucket cible |

Les données d'exemple sont synthétiques et stockées dans `data/`. L'infrastructure AWS et Databricks est réelle : un compte configuré est requis pour exécuter le DAG complet. La partie Gold présente les ventes par jour; `dim_customers` est construite et disponible séparément pour les usages analytiques.

## Arborescence

```text
AIRFLOW_DBT/
├── dags/ecommerce_pipeline_dag.py
├── data/                         # Lots CSV synthétiques
├── dbt_project/
│   ├── models/bronze/             # Sources Databricks
│   ├── models/silver/             # Modèles incrémental et dimension client
│   ├── models/gold/               # Faits journaliers
│   └── snapshots/                 # SCD Type 2
├── docs/                          # Guide détaillé (français)
├── scripts/                       # Upload S3 et ingestion Databricks
├── .env.example
├── Dockerfile
└── docker-compose.yaml
```

## Licence

Projet de portfolio. Les données présentes dans `data/` sont des données fictives conçues pour cette démonstration.
