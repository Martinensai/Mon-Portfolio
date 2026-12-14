# Données

Le jeu brut n'est pas versionné dans ce dépôt. Téléchargez-le depuis la source officielle UCI avec :

```bash
python -m credit_scoring.download_data
```

Source : I-Cheng Yeh, *Default of Credit Card Clients*, UCI Machine Learning Repository,
[DOI 10.24432/C55S3H](https://doi.org/10.24432/C55S3H), licence CC BY 4.0. L'archive téléchargée
est conservée localement dans `data/raw/` et exclue de Git.

Le fichier comprend 30 000 lignes historiques de clients taïwanais observées d'avril à septembre
2005. La cible décrit le défaut de paiement le mois suivant. Il s'agit d'un jeu de recherche ancien,
pas d'une population actuelle ni d'un échantillon de demandes de crédit récentes.
