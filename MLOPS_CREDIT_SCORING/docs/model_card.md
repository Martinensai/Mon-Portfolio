# Model card — UCI credit default benchmark

## Intention

Démontrer entraînement, calibration, traçabilité, API, conteneurisation et monitoring dans un projet
de portfolio. Le modèle estime la probabilité du défaut de paiement le mois suivant dans le dataset
UCI; il ne décide pas d'accorder un crédit.

## Données

- Source originale : I-Cheng Yeh, UCI dataset 350, [DOI 10.24432/C55S3H](https://doi.org/10.24432/C55S3H).
- Licence déclarée par UCI : CC BY 4.0; l'attribution et la source sont conservées dans ce dépôt.
- 30 000 observations de clients taïwanais; informations historiques d'avril à septembre 2005.
- Cible : défaut de paiement le mois suivant.
- L'archive brute est récupérée à l'exécution et n'est pas recopiée dans Git.

## Méthode

L'identifiant `ID` est supprimé. Sexe, âge, niveau d'éducation et état matrimonial sont exclus des
caractéristiques et de l'API. Les derniers sont utilisés uniquement dans un résumé d'erreurs par
groupe. Les seules entrées de modèle sont la limite de crédit, les statuts de remboursement et les
montants de facture et de paiement. La séparation train/validation/test est stratifiée et fixée par
graine; elle ne constitue pas un test hors temps.

La régression logistique et la forêt aléatoire sont comparées sur Average Precision de validation.
Le modèle sélectionné est calibré par sigmoid et évalué une seule fois sur le test holdout.

## Résultats et limites

Run de référence CI du 14 décembre 2026 : la forêt aléatoire est sélectionnée sur la validation
(Average Precision 0,5615). Le test stratifié non vu pendant le choix du modèle (6 000 lignes)
atteint ROC-AUC 0,7751, Average Precision 0,5480 et Brier score 0,1361. Au seuil expérimental de
0,25, précision = 0,5006 et rappel = 0,5976. Les métriques complètes et le rapport d'audit sont
générés lors de `python -m credit_scoring.train` dans `artifacts/`.

Ces performances ne sont pas un indicateur sur des clients actuels : les données sont anciennes,
propres à Taiwan et leur prévalence ne représente pas les portefeuilles d'un autre pays ou d'une
autre période. Aucun seuil ne représente un seuil d'approbation bancaire.

## Risques et suivi

- Le modèle peut produire des erreurs et des écarts de taux de faux positifs entre groupes.
- Le rapport `fairness_report.csv` expose taille des groupes, taux observé, taux d'alertes, TPR et FPR;
  il ne prouve pas l'absence de biais.
- Les distributions de probabilité, requêtes et latences sont suivies avec Prometheus, sans journaliser
  les données de demande ou l'identifiant de l'échantillon.
- Le script de monitoring PSI est une alerte de dérive de distribution, pas une validation métier.
