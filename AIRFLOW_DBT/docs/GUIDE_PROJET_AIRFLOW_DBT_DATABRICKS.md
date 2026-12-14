# Guide Complet du Projet Data Engineering : AWS S3 + Airflow + dbt + Databricks

Ce guide documente pas à pas l'architecture, la configuration et l'exécution complète du pipeline Data Engineering **100 % réel** (sans simulation) construit dans ce dépôt :

- **Zone de dépôt Cloud :** AWS S3 (`boto3`) alimenté par les fichiers CSV du dossier [`data/`](../data).
- **Lakehouse & Calcul :** Databricks (Unity Catalog `ecommerce_catalog.ecommerce_project`, Delta Lake, SQL Warehouse Serverless).
- **Ingestion Bronze :** `databricks-sdk` officiel en Python (API Statement Execution & WorkspaceClient). Le script lit les lots locaux versionnés et conserve l'URI S3 comme colonne de traçabilité; il ne lit pas directement les objets depuis S3.
- **Transformations, CDC, SCD2 & Qualité :** `dbt-databricks` exécuté dans un conteneur Docker isolé (`/opt/dbt_venv`).
- **Orchestration :** Apache Airflow 2.9.2 + PostgreSQL 15 via Docker Compose.

---

## Table des matières
1. [Architecture & Données Sources](#1-architecture--données-sources)
2. [Structure du Projet](#2-structure-du-projet)
3. [Phase 1 : Environnement AWS, Databricks & Docker](#3-phase-1--environnement-aws-databricks--docker)
4. [Phase 2 : Upload S3 & Ingestion Bronze via `databricks-sdk`](#4-phase-2--upload-s3--ingestion-bronze-via-databricks-sdk)
5. [Phase 3 : Couche Silver Incrémentale & CDC Merge avec dbt](#5-phase-3--couche-silver-incrémentale--cdc-merge-avec-dbt)
6. [Phase 4 : Historisation SCD Type 2 & dbt Snapshots](#6-phase-4--historisation-scd-type-2--dbt-snapshots)
7. [Phase 5 : Couche Gold & Tests de Qualité des Données](#7-phase-5--couche-gold--tests-de-qualité-des-données)
8. [Phase 6 : Orchestration de bout en bout avec Apache Airflow](#8-phase-6--orchestration-de-bout-en-bout-avec-apache-airflow)
9. [Commandes utiles, Dépannage & Préparation GitHub](#9-commandes-utiles-dépannage--préparation-github)

---

## 1. Architecture & Données Sources

### Architecture Médaillon
```text
[Fichiers CSV dans data/]
        │  scripts/upload_to_s3.py (boto3)
        ▼
[AWS S3 : s3://<bucket>/landing/{customers,orders,payments}/]
        │  scripts/ingest_bronze_sdk.py (databricks-sdk)
        ▼
[BRONZE - Delta Lake] (ecommerce_catalog.ecommerce_project)
  ├── bronze_orders
  ├── raw_customers
  └── raw_payments
        │  dbt snapshot + dbt run (Docker)
        ▼
[SILVER - Delta Lake]
  ├── stg_orders       (Incrémental + MERGE CDC sur order_id, updated_at)
  ├── snap_customers   (dbt Snapshot timestamp -> historique SCD2)
  └── dim_customers    (Dimension client avec valid_from / valid_to / is_current)
        │  dbt run (Docker)
        ▼
[GOLD - Delta Lake]
  └── fct_daily_sales  (Agrégat journalier des commandes COMPLETED)
        │  dbt test (Docker)
        ▼
[QUALITY CHECKS] (unique, not_null, accepted_values)
```

### Données Sources ([`data/`](../data))
| Fichier | Rôle dans le pipeline |
| :--- | :--- |
| `data/customers_batch_1.csv` | 10 clients initiaux (`CUST_001` à `CUST_010`) : villes et niveaux de fidélité. |
| `data/customers_batch_2.csv` | Évolutions clients (déménagement, montée de tier) + nouveau client (`CUST_011`) pour valider le **SCD Type 2**. |
| `data/orders_batch_1.csv` | 8 commandes initiales (`op = 'I'`, statuts `PENDING` ou `COMPLETED`). |
| `data/orders_batch_2.csv` | Mises à jour CDC (`op = 'U'`) sur des commandes existantes + nouvelles commandes (`ORD_1009` à `ORD_1011`). |
| `data/payments.csv` | Paiements associés aux commandes pour la cohérence financière. |

---

## 2. Structure du Projet

```text
AIRFLOW_DBT/
├── .env                          # Secrets locaux (NE PAS commit sur GitHub)
├── .env.example                  # Modèle de configuration des variables
├── Dockerfile                    # Image Airflow + SDKs + venv isolé dbt-databricks (/opt/dbt_venv)
├── docker-compose.yaml           # Services postgres, airflow-init, airflow-webserver, airflow-scheduler, dbt
├── requirements.txt              # Dépendances Python locales
├── dags/
│   └── ecommerce_pipeline_dag.py # DAG Airflow orchestrant tout le pipeline
├── data/                         # Jeu de données CSV du projet
│   ├── customers_batch_1.csv
│   ├── customers_batch_2.csv
│   ├── orders_batch_1.csv
│   ├── orders_batch_2.csv
│   └── payments.csv
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── models/
│   │   ├── bronze/sources.yml
│   │   ├── silver/stg_orders.sql
│   │   ├── silver/dim_customers.sql
│   │   ├── gold/fct_daily_sales.sql
│   │   └── schema.yml
│   └── snapshots/
│       └── snap_customers.sql
├── docs/
│   └── GUIDE_PROJET_AIRFLOW_DBT_DATABRICKS.md
└── scripts/
    ├── generate_csv_data.py      # Génération des CSV dans data/
    ├── upload_to_s3.py           # Envoi des CSV vers AWS S3 via boto3
    ├── test_databricks_sdk.py    # Test de connexion au workspace Databricks
    ├── ingest_bronze_sdk.py      # Création & chargement des tables Bronze via databricks-sdk
    └── check_bronze_tables.py    # Inspection rapide des tables Bronze depuis Python
```

---

## 3. Phase 1 : Environnement AWS, Databricks & Docker

### 3.1. Préparer AWS S3 & IAM
1. Dans la console AWS, créez un bucket S3 (ex. dans la région `eu-north-1`).
2. Dans **IAM > Utilisateurs**, créez un utilisateur (ex. `airflow-databricks-pipeline`), attachez la stratégie `AmazonS3FullAccess` (ou une politique restreinte à votre bucket), puis générez une **Access Key** (`AWS_ACCESS_KEY_ID` et `AWS_SECRET_ACCESS_KEY`).

### 3.2. Préparer Databricks (Serverless SQL Warehouse & Unity Catalog)
1. **Host :** URL du workspace (`https://dbc-xxxxxxx.cloud.databricks.com`).
2. **Token :** **Settings > Developer > Access tokens > Generate new token**.
3. **HTTP Path :** **SQL Warehouses > Serverless Starter Warehouse > Connection details > HTTP Path** (ex. `/sql/1.0/warehouses/xxxxxxxxxxxx`).
4. **Catalogue & Schéma :** Créez votre catalogue `ecommerce_catalog` et votre schéma `ecommerce_project` (ou laissez `ingest_bronze_sdk.py` les créer).

### 3.3. Configurer le fichier `.env`
Copiez `.env.example` vers `.env` à la racine et remplissez vos valeurs réelles :

```ini
# --- DATABRICKS ---
DATABRICKS_HOST=https://dbc-xxxxxxx.cloud.databricks.com
DATABRICKS_TOKEN=dapi_votre_token_secret
DATABRICKS_HTTP_PATH=/sql/1.0/warehouses/xxxxxxxxxxxx
DATABRICKS_CATALOG=ecommerce_catalog
DATABRICKS_SCHEMA=ecommerce_project

# --- AWS S3 RÉEL ---
AWS_ACCESS_KEY_ID=AKIAxxxxxxxxxxxxx
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
AWS_DEFAULT_REGION=eu-north-1
AWS_S3_BUCKET_NAME=votre-nom-de-bucket

# --- AIRFLOW ---
AIRFLOW_UID=50000
```

### 3.4. Environnement Python local & Conteneur Docker `dbt`
- **Scripts Python locaux :**
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
- **Pourquoi `dbt` tourne dans Docker ?**
  Sous Windows 11 avec stratégie de contrôle d'application activée, les exécutables non signés générés par `pip` (`dbt.exe` ou certaines DLL natives `.pyd`) peuvent être bloqués. Le `Dockerfile` installe donc `dbt-databricks` dans un environnement virtuel Linux isolé (`/opt/dbt_venv`) partagé entre le service CLI `dbt` et Airflow.

Vérifiez les connexions avant de continuer :
```powershell
# 1. Test SDK Databricks
python scripts/test_databricks_sdk.py

# 2. Test dbt -> Databricks (démarre et valide via Docker Desktop)
docker compose run --rm dbt debug --profiles-dir .
```
Vous devez obtenir `All checks passed!` pour `dbt debug`.

---

## 4. Phase 2 : Upload S3 & Ingestion Bronze via `databricks-sdk`

### 4.1. Envoyer les fichiers CSV vers AWS S3
```powershell
python scripts/upload_to_s3.py
```
Le script classe et dépose automatiquement les fichiers dans :
- `s3://<bucket>/landing/customers/`
- `s3://<bucket>/landing/orders/`
- `s3://<bucket>/landing/payments/`

### 4.2. Alimenter les tables Bronze dans Databricks
```powershell
python scripts/ingest_bronze_sdk.py
```
Ce script utilise le **`databricks-sdk`** (`w.statement_execution.execute_statement`) pour piloter le SQL Warehouse à distance, vérifier l'existence du catalogue/schéma ciblé et alimenter les 3 tables Delta Lake Bronze (`bronze_orders`, `raw_customers`, `raw_payments`) avec les colonnes de traçabilité (`ingested_at`, `input_source`). Il prend en compte les deux lots de clients et de commandes; des `MERGE` par identifiant d'événement rendent les relances idempotentes. L'upload S3 et l'ingestion Databricks sont deux étapes de la même orchestration; l'URI S3 est stockée pour chaque enregistrement.

### 4.3. Vérifier le contenu des tables Bronze
- **Depuis votre terminal :**
  ```powershell
  python scripts/check_bronze_tables.py
  ```
- **Ou depuis le SQL Editor de Databricks :**
  ```sql
  SELECT 'bronze_orders' AS table_name, count(*) AS total_rows FROM ecommerce_catalog.ecommerce_project.bronze_orders
  UNION ALL
  SELECT 'raw_customers' AS table_name, count(*) AS total_rows FROM ecommerce_catalog.ecommerce_project.raw_customers
  UNION ALL
  SELECT 'raw_payments' AS table_name, count(*) AS total_rows FROM ecommerce_catalog.ecommerce_project.raw_payments;
  ```

---

## 5. Phase 3 : Couche Silver Incrémentale & CDC Merge avec dbt

### Principe
- **`sources.yml`** (`dbt_project/models/bronze/sources.yml`) déclare les tables Bronze existantes dans `ecommerce_catalog.ecommerce_project`.
- **`stg_orders.sql`** (`dbt_project/models/silver/stg_orders.sql`) utilise :
  - `materialized='incremental'` et `incremental_strategy='merge'` avec `unique_key='order_id'` : dbt génère automatiquement un `MERGE INTO` Delta Lake pour insérer les nouvelles commandes et mettre à jour les commandes existantes dont le statut change (`PENDING` $\to$ `COMPLETED` ou `CANCELLED`).
  - `is_incremental()` : ne lit que les lignes arrivées après le dernier `ingested_at` déjà traité.
  - `row_number() over (partition by order_id order by cast(updated_at as timestamp) desc, ingested_at desc)` : déduplique si plusieurs événements pour un même `order_id` arrivent dans le même lot.

### Exécution
Depuis la racine `D:\OWN_PRACTICE\AIRFLOW_DBT` :
```powershell
docker compose run --rm dbt run --select stg_orders --profiles-dir .
```

---

## 6. Phase 4 : Historisation SCD Type 2 & dbt Snapshots

### Principe
- **SCD Type 1 :** écrase l'ancienne valeur (ex. `stg_orders` conserve uniquement le dernier état d'une commande).
- **SCD Type 2 :** conserve l'historique complet des changements (ex. un client déménage ou change de niveau de fidélité `tier`) grâce à des dates de validité.

### Implémentation
1. **`dbt_project/snapshots/snap_customers.sql`** utilise `strategy='timestamp'` sur la colonne `updated_at` de `raw_customers`. dbt ajoute et maintient automatiquement `dbt_valid_from`, `dbt_valid_to` et `dbt_updated_at`.
2. **`dbt_project/models/silver/dim_customers.sql`** expose proprement les colonnes métier avec `valid_from`, `valid_to` et un booléen `is_current` (`dbt_valid_to is null`).

### Exécution
```powershell
docker compose run --rm dbt snapshot --profiles-dir .
docker compose run --rm dbt run --select dim_customers --profiles-dir .
```

---

## 7. Phase 5 : Couche Gold & Tests de Qualité des Données

### Modèle Analytique Gold
**`dbt_project/models/gold/fct_daily_sales.sql`** agrège les commandes `COMPLETED` issues de `stg_orders` par jour (`sales_date`, `total_orders`, `total_customers`, `gross_revenue`, `avg_order_value`).

### Règles de Qualité (`dbt_project/models/schema.yml`)
- `stg_orders` : `order_id` (`unique`, `not_null`), `amount` (`not_null`), `status` (`accepted_values` avec `arguments.values: ['PENDING', 'PROCESSING', 'COMPLETED', 'CANCELLED']`).
- `dim_customers` : `customer_id` (`not_null`), `is_current` (`not_null`).
- `fct_daily_sales` : `sales_date` (`unique`, `not_null`), `gross_revenue` (`not_null`).

### Exécution complète (Silver + Gold + Tests)
```powershell
docker compose run --rm dbt snapshot --profiles-dir .
docker compose run --rm dbt run --profiles-dir .
docker compose run --rm dbt test --profiles-dir .
```

---

## 8. Phase 6 : Orchestration de bout en bout avec Apache Airflow

Le DAG **`ecommerce_end_to_end_pipeline`** défini dans [`dags/ecommerce_pipeline_dag.py`](../dags/ecommerce_pipeline_dag.py) enchaîne automatiquement toutes les étapes :

```text
upload_csv_to_aws_s3
  >> ingest_bronze_tables
  >> databricks_health_check   (PythonOperator + databricks-sdk)
  >> dbt_snapshot              (/opt/dbt_venv/bin/dbt snapshot)
  >> dbt_run_models            (/opt/dbt_venv/bin/dbt run)
  >> dbt_quality_tests         (/opt/dbt_venv/bin/dbt test)
```

### Démarrer Airflow
1. **Première initialisation uniquement** (migration DB + création de l'utilisateur `admin` / `admin`) :
   ```powershell
   docker compose up airflow-init
   ```
2. **Démarrer les services Airflow en arrière-plan :**
   ```powershell
   docker compose up -d
   ```
3. Patientez ~1 minute le temps que `airflow-webserver` scanne les providers, puis ouvrez **http://localhost:8080** (`admin` / `admin`).
4. Activez le DAG `ecommerce_end_to_end_pipeline` puis déclenchez-le manuellement avec le bouton **Trigger DAG**.

### Arrêter Airflow & Docker proprement
- **Arrêt standard (recommandé, conserve la base Postgres et l'historique des runs) :**
  ```powershell
  docker compose down
  ```
- **Pause temporaire sans supprimer les conteneurs :**
  ```powershell
  docker compose stop
  ```
- **Réinitialisation complète (supprime le volume Postgres) :**
  ```powershell
  docker compose down -v
  ```

---

## 9. Commandes utiles, Dépannage & Préparation GitHub

### Dépannage rapide
| Symptôme | Cause | Solution |
| :--- | :--- | :--- |
| `dbt.exe` ou `pandas_parser` bloqué sous Windows | Stratégie de contrôle d'application Windows | Toujours exécuter dbt via `docker compose run --rm dbt ... --profiles-dir .`. |
| `TABLE_OR_VIEW_NOT_FOUND` lors de `dbt test` | Le modèle n'a pas encore été exécuté dans Databricks | Lancer `docker compose run --rm dbt snapshot --profiles-dir .` puis `docker compose run --rm dbt run --profiles-dir .` avant `dbt test`. |
| `ERR_EMPTY_RESPONSE` sur `localhost:8080` juste après `docker compose up -d` | Le webserver finit de scanner les providers | Attendre ~60 secondes et vérifier avec `docker compose logs --tail 20 airflow-webserver` jusqu'à voir `Listening at: http://0.0.0.0:8080`. |
| `AccessDenied` AWS S3 (`PutObject`) | L'utilisateur IAM n'a pas la permission S3 | Attacher `AmazonS3FullAccess` (ou une policy S3 ciblée) à l'utilisateur IAM. |

### Checklist avant `git push` sur GitHub
Vérifiez que votre fichier `.gitignore` exclut bien tous les secrets et fichiers générés :
```gitignore
.env
.venv/
__pycache__/
*.pyc
dbt_project/target/
dbt_project/logs/
dbt_project/dbt_packages/
```
Ne poussez **jamais** votre fichier `.env` (qui contient vos tokens Databricks et clés AWS) sur GitHub — seul `.env.example` doit être versionné.
