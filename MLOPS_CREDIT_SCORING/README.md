# MLOps Credit Scoring API

Service de scoring reproductible de bout en bout sur un jeu de données public réel : le jeu UCI
*Default of Credit Card Clients* (30 000 lignes). Le pipeline télécharge la source officielle,
valide les données, compare une régression logistique à une forêt aléatoire, calibre les probabilités,
évalue le modèle sur un jeu de test tenu à l'écart, enregistre les métriques dans MLflow, puis expose
le modèle via une API FastAPI conteneurisée.

> **Limite d'usage :** le jeu UCI décrit des défauts de paiement à Taiwan en 2005 et ne représente pas
> des demandes de crédit actuelles. L'API est un démonstrateur technique et ne doit pas servir à
> approuver ou refuser une demande réelle.

## Architecture

```mermaid
flowchart LR
    UCI["UCI dataset 350"] --> ING["Téléchargement + validation"]
    ING --> SPLIT["Train / validation / test stratifiés"]
    SPLIT --> TRAIN["Logistic Regression / Random Forest"]
    TRAIN --> CAL["Calibration des probabilités"]
    CAL --> EVAL["Métriques holdout + audit d'équité"]
    EVAL --> MLFLOW["MLflow tracking"]
    EVAL --> ART["Modèle joblib + métadonnées"]
    ART --> API["FastAPI /score et /score/batch"]
    API --> MET["Prometheus : latence, volumes, distribution PD"]
    GH["GitHub Actions"] --> TEST["Lint, tests, entraînement, image Docker"]
    TEST --> API
```

### Feature policy et validation

- La cible est le défaut le mois suivant (`default payment next month`).
- L'identifiant `ID` est retiré des entrées.
- Le sexe, l'âge, le niveau d'éducation et l'état matrimonial sont exclus de l'inférence. Ils sont
  réservés à un rapport d'audit hors ligne par groupe; ils ne sont ni acceptés par l'API ni journalisés.
- Les comparaisons train/validation/test sont stratifiées et reproductibles. L'étude UCI ne fournit
  pas une population récente ni un calendrier de demandes permettant de revendiquer une validation
  hors temps.
- Les probabilités sont calibrées par validation croisée. Le rapport final contient ROC-AUC,
  Average Precision, Brier score et métriques au seuil de démonstration.

## Résultat de référence

Le run CI du 14 décembre 2026 a retenu la forêt aléatoire sur l'Average Precision de validation
(0,5615). Sur le test stratifié tenu à l'écart (6 000 lignes), il obtient ROC-AUC 0,7751,
Average Precision 0,5480 et Brier score 0,1361. Au seuil de démonstration de 0,25, la précision
est 0,5006 et le rappel 0,5976. Ces résultats sont reproductibles avec les graines documentées;
ils n'évaluent pas une population récente ni un usage de décision de crédit.

## Installation locale

Prérequis : Python 3.12, Git et (pour l'API) Docker avec Docker Compose v2.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pip install -e . --no-deps
```

## Télécharger les données et entraîner

```powershell
python -m credit_scoring.download_data
python -m credit_scoring.train
```

Le classeur source est téléchargé dans `data/raw/` et exclu de Git. Le pipeline écrit le modèle,
`model_metadata.json` et `fairness_report.csv` dans `artifacts/`, et suit les runs dans `mlflow.db`
avec les fichiers d'artifact sous `mlartifacts/`. Ces sorties locales sont ignorées par Git. Pour
consulter MLflow :

```powershell
mlflow ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5000
```

## Démarrer l'API et Prometheus

L'entraînement doit avoir généré `artifacts/credit_default_model.joblib` et
`artifacts/model_metadata.json` avant le démarrage du conteneur.

```powershell
docker compose up --build -d
```

- Swagger UI : [http://localhost:8000/docs](http://localhost:8000/docs)
- Readiness : [http://localhost:8000/health/ready](http://localhost:8000/health/ready)
- Prometheus : [http://localhost:9090](http://localhost:9090)

Exemple de requête de démonstration au format des variables UCI :

```powershell
$body = @{
  applicant_id = "demo-001"
  limit_bal = 20000
  pay_0 = 2; pay_2 = 2; pay_3 = 0; pay_4 = 0; pay_5 = 0; pay_6 = 0
  bill_amt1 = 3913; bill_amt2 = 3102; bill_amt3 = 689; bill_amt4 = 0; bill_amt5 = 0; bill_amt6 = 0
  pay_amt1 = 0; pay_amt2 = 689; pay_amt3 = 0; pay_amt4 = 0; pay_amt5 = 0; pay_amt6 = 0
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/v1/score -ContentType 'application/json' -Body $body
```

L'API retourne une probabilité de défaut le mois suivant et une bande de risque descriptive. Elle
n'émet aucune recommandation d'approbation ou de refus. Les métriques Prometheus n'exposent ni les
identifiants, ni les variables individuelles des dossiers.

## Tests et qualité

```powershell
ruff check src tests
pytest --cov=credit_scoring --cov-report=term-missing
bandit -q -r src
```

GitHub Actions exécute la qualité du code, les tests, le téléchargement UCI, l'entraînement complet,
un test API et la construction de l'image Docker à chaque pull request et push sur `main`. Les tags
`v*` publient l'image dans GitHub Container Registry.

## Monitoring de dérive

Comparer un nouvel export CSV avec le jeu de référence entraîne un rapport PSI par variable :

```powershell
python -m credit_scoring.monitoring.drift --candidate chemin\vers\nouveau_lot.csv
```

Le script ne copie pas le nouvel export et retourne un code de sortie non nul si une variable dépasse
le seuil PSI de 0,20.

## Source et citation du jeu de données

I-Cheng Yeh (2009), *Default of Credit Card Clients*, UCI Machine Learning Repository,
[DOI 10.24432/C55S3H](https://doi.org/10.24432/C55S3H), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Le jeu décrit 30 000 clients taïwanais observés d'avril à septembre 2005 et leur défaut le mois
suivant. Voir [la fiche dataset UCI](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients)
et la [model card](docs/model_card.md).
