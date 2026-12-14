# Artefacts de modèle

Le modèle entraîné et ses métriques sont générés localement avec `python -m credit_scoring.train`.
Le modèle joblib reste ignoré par Git afin d'éviter de versionner un artefact dépendant des versions
Python et scikit-learn. Le workflow de déploiement construit le modèle dans la même image qui le sert.
