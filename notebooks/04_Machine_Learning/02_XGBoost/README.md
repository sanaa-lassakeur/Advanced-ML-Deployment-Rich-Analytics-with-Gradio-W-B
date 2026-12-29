# SEDS 2026 — Smart Olympic Athlete Medal Predictor : XGBoost

Documentation du notebook d’entraînement **XGBoost**, exécuté sur Kaggle avec Weights & Biases (W&B) en ligne.

- Notebook exécuté : `seds-xgboost(1).ipynb`
- Notebook réutilisable : `SEDS_XGB_Training_WandB_Online.ipynb`
- Dataset d’entrée : `Paris2024_ML_Preprocessing(3).zip`
- Session de référence : 29 décembre 2026 — `20261229_181242_e340bf`
- Archive de sortie de référence : `Paris2024_XGB_presence_online_20261229_181242_e340bf.zip`
- Rapport détaillé : `Rapport_XGBoost_WandB_Integration_Gradio_SEDS_2026.pdf`

## 1. Objectif et périmètre

Classifier rétrospectivement les profils olympiques de Paris 2024 selon la variable binaire `medal_won` : présence ou absence dans la table des médaillés (mode `presence`). Ce modèle est entraîné sur 45 disciplines et doit rester une démonstration de classification, pas une prédiction validée pour les futurs Jeux.

Le notebook compare quatre familles de configurations (Base/Height × sans/avec pondération), sélectionne le meilleur modèle sur le Train, évalue une seule fois le modèle choisi sur Test, suit l’expérience dans W&B et exporte un pipeline complet.

## 2. Données nécessaires

| Partition | Profils | Positifs | Négatifs |
|---|---:|---:|---:|
| Train | 8 890 | 1 643 | 7 247 |
| Test | 2 223 | 411 | 1 812 |
| Total | 11 113 | 2 054 | 9 059 |

Le ZIP ML (3) doit être ajouté comme **Input** Kaggle, et non comme artefact W&B. Ne pas refaire le preprocessing général ou statistique. Le notebook découvre automatiquement l’archive si elle est unique, vérifie l’alignement des cibles et identifiants, puis calcule les empreintes SHA-256 des neuf fichiers utilisés.

### Variables
- Base : genre (`gender`), NOC (`country_code`), âge en 2024 (`age_2024`), disciplines (`disciplines`), nombre d’épreuves (`nb_events`).
- Height : ajoute la taille et son indicateur de valeur manquante.
- Exclusions : poids, identifiants et toutes les variables révélant les résultats/médailles. Les 45 CSV de résultats sont réservés à l’analyse descriptive.
- Cible alternative `flag` : au moins une ligne de médaillé marquée vraie. Les 41 cas divergents entre les deux définitions imposent une réserve d’interprétation. Garder `presence` pour reproduire les résultats ci-dessous.

## 3. Installation et configuration Kaggle

1. Importer le notebook dans Kaggle et sélectionner une session CPU.
2. Ajouter le dataset privé contenant le ZIP ML via **Add Input**.
3. Activer Internet.
4. Dans **Add-ons → Secrets**, créer `WANDB_API_KEY` et autoriser son accès au notebook. Ne jamais écrire la clé dans le code, le README, les logs ou Git.
5. Dans W&B, vérifier que l’équipe et le projet existent et que vous disposez des droits d’écriture.
6. Vérifier les paramètres dans la cellule de configuration avant **Run All**.

| Paramètre | Configuration de référence |
|---|---|
| `ML_SOURCE` / `SEDS_XGB_SOURCE` | Vide si détection automatique ; sinon chemin absolu du ZIP ou dossier extrait. |
| `LABEL_MODE` / `SEDS_XGB_LABEL_MODE` | `presence` |
| `RANDOM_STATE` | 42 |
| `N_SPLITS` | 5 |
| `N_JOBS` | min(4, nombre de CPU disponibles) |
| `QUICK_TEST` / `SEDS_XGB_QUICK_TEST` | False / 0 (mode complet) |
| `WANDB_MODE` / `SEDS_XGB_WANDB_MODE` | online |
| `WANDB_ENTITY` | `s-lassakeur-cole-sup-rieure-en-informatique-sidi-bel-abbes` (adapter si changement d’équipe) |
| `WANDB_PROJECT` | `seds-paris2024-medal-predictor` |
| `LOG_DATASET_ARTIFACT` | False : manifeste seulement |
| `WANDB_REGISTRY_TARGET` | `wandb-registry-model/Paris2024-XGBoost` |
| `ALLOW_OFFLINE_AFTER_START` | True (secours après le début des expériences) |
| `WORK_DIR` / `SEDS_XGB_WORK_DIR` | `/kaggle/working` |
| `SEDS_XGB_RF_FOLDS` | Vide par défaut ; chemin facultatif du CSV de folds RF pour vérifier la correspondance. |

**Important :** la cellule de contrôle W&B vérifie l’authentification et l’accès au projet. Si elle échoue, corriger le secret, Internet, le slug ou les droits ; consulter `tracking_status["errors"]`. Le premier run doit s’initialiser avant le premier fit. En cas d’échec ultérieur de création de run, un passage hors ligne peut être signalé. L’archive locale reste utile même si la publication échoue.

Le mode `QUICK_TEST=True` est réservé à un test technique (2 folds et grille réduite). Il ne doit pas servir au rapport, ni à publier un modèle final.

### Versions de référence

Python 3.13.18 ; W&B 0.28.1 (cellule d’installation du notebook).

```txt
numpy==2.1.3
pandas==2.3.3
scipy==1.16.3
scikit-learn==1.6.1
joblib==1.6.0
xgboost==3.4.1
wandb==0.28.1
```

Les versions exactes d'inférence figurent dans `model/requirements.txt` ; W&B est une dépendance de suivi et téléchargement, pas du classifieur lui-même.

## 4. Méthodologie d’entraînement

1. Charger le dataset, contrôler les codes, cibles et partitions, créer le manifeste.
2. Construire les variantes Base et Height. Encodage, imputation et transformations sont ajustés sur chaque fold Train pour éviter la fuite.
3. Utiliser une validation croisée stratifiée à cinq folds (graine 42).
4. Tester les quatre grilles d’hyperparamètres pour les quatre familles : **16 configurations × 5 folds = 80 fits CV**.
5. Sélectionner sur la moyenne de l’Average Precision (AP) CV, puis ROC-AUC et identifiant pour départager.
6. Sur les prédictions out-of-fold (OOF) du gagnant, choisir le seuil qui maximise F1 sur le Train.
7. Réajuster le pipeline sur le Train complet, puis évaluer sur le Test isolé avec le seuil OOF et, à titre comparatif, 0.5.
8. Sauvegarder le pipeline et vérifier le rechargement ; publier les artefacts et générer le ZIP.

Dans ce notebook : matrice dense. Pondération : sans correction (scale_pos_weight=1) ou ratio négatifs/positifs, calculé dans chaque fold. Valeur finale : 4.410833840535606. Les arbres sont ajoutés séquentiellement ; log-loss par itération sur Train et Validation, avec nombre d’arbres fixé (sans early stopping). Matrices denses pour conserver explicitement les zéros des variables encodées.

### Grille complète

| Paramètre | p1 | p2 | p3 | p4 |
|---|---:|---:|---:|---:|
| n_estimators | 180 | 220 | 200 | 300 |
| max_depth | 3 | 4 | 6 | 3 |
| learning_rate | 0.08 | 0.05 | 0.06 | 0.03 |
| subsample | 0.9 | 0.85 | 0.8 | 0.9 |
| colsample_bytree | 0.9 | 0.85 | 0.8 | 0.7 |
| min_child_weight | 1 | 3 | 4 | 2 |
| reg_alpha | 0 | 0.1 | 0.2 | 0.05 |
| reg_lambda | 1 | 2 | 3 | 1.5 |

## 5. Résultats de la session en ligne

Meilleure configuration : `base_balanced_p3` — 200 arbres, profondeur 6, learning_rate=0.06, subsample=0.8, colsample_bytree=0.8, min_child_weight=4, reg_alpha=0.2, reg_lambda=3 ; variante Base pondérée.

### Meilleures configurations par famille (CV)

| Configuration | AP moyenne ± écart-type | ROC-AUC moyenne | F1 moyen (seuil 0.5) |
|---|---:|---:|---:|
| `base_balanced_p3` | 0.5846 ± 0.0413 | 0.8120 | 0.5271 |
| `height_balanced_p3` | 0.5818 ± 0.0437 | 0.8117 | 0.5305 |
| `height_none_p1` | 0.5616 ± 0.0370 | 0.7893 | 0.2914 |
| `base_none_p1` | 0.5579 ± 0.0346 | 0.7885 | 0.2913 |

### Test indépendant (seuil OOF = 0.563390552998)

| Métrique | Valeur |
|---|---:|
| AP | 0.6046 |
| ROC-AUC | 0.8158 |
| Accuracy | 83.13% |
| Balanced accuracy | 0.7404 |
| Précision positive | 0.5396 |
| Rappel positif | 0.5961 |
| F1 positif | 0.5665 |
| Brier score | 0.1646 |
| Log-loss | 0.5044 |

| Réel / prédit | Négatif | Positif |
|---|---:|---:|
| Négatif | 1603 | 209 |
| Positif | 166 | 245 |

Temps cumulé fit + prédiction CV : 67.99 s ; refit final : 0.80 s. Ces valeurs ne sont pas la durée totale de la session Kaggle.

XGBoost est proposé en alternative dans Gradio, mais Random Forest obtient une AP CV supérieure. La pondération déplace les scores ; le Brier et la log-loss Test sont plus défavorables que la référence constante égale à la prévalence Train. Les importances gain ne sont pas directement comparables aux importances MDI de RF. Le score retourné est brut, non une certitude individuelle. Le Test n’est pas utilisé pour ajuster le seuil ou sélectionner les hyperparamètres.

## 6. Suivi et artefacts W&B

Projet : [seds-paris2024-medal-predictor](https://wandb.ai/s-lassakeur-cole-sup-rieure-en-informatique-sidi-bel-abbes/seds-paris2024-medal-predictor)

Run final : [final_base_balanced_p3 (50bx709x)](https://wandb.ai/s-lassakeur-cole-sup-rieure-en-informatique-sidi-bel-abbes/seds-paris2024-medal-predictor/runs/50bx709x)

- Groupe : `XGB-presence`
- Session : `20261229_181242_e340bf` (filtrer le champ `session_id`).
- 16 runs de CV et 1 run final, 17/17 terminés en ligne selon le statut SDK, 0 offline et 0 erreur rapportée.
- Modèle : `xgboost-paris2024-presence:v0`, statut `uploaded`.
- Manifeste partagé : `paris2024-ml-manifest-presence:v0`, statut `uploaded`, `contains_rows=false`.
- Registre : `wandb-registry-model/Paris2024-XGBoost`, statut `link_requested` ; vérifier la version dans l’interface W&B avant la remise.

Le suivi enregistre hyperparamètres, scores par fold et moyennes, métriques finales, figures, manifeste et modèle. Le ZIP et les sorties exécutées attestent les opérations côté SDK ; ils ne prouvent pas la visibilité actuelle des runs ni l’accès public à la collection. Le dataset complet n’a pas été publié. Le publier **une seule fois** pour les deux modèles, si le partage des données est autorisé, puis le lier au registre Datasets. Le monitoring d’inférence Gradio reste à implémenter.

## 7. Fichiers générés

Télécharger le ZIP depuis **Output** / `/kaggle/working`. Chaque session utilise un identifiant distinct pour ne pas écraser les précédentes.

```text
Paris2024_XGB_presence_online_20261229_181242_e340bf/
├── README.md
├── model/
│   ├── xgboost_pipeline.joblib
│   ├── metadata.json
│   ├── ml_preprocessing.py
│   ├── predict.py
│   └── requirements.txt
├── reports/
├── plots/
├── tracking/
│   ├── dataset_manifest.json
│   └── tracking_status.json
└── publish_model.py
```

Le ZIP contient les fichiers directement à sa racine ; le dossier ci-dessus représente le dossier d’extraction. 30 fichiers dans l’archive de référence ; contrôle CRC réussi.
Le fichier `model/xgboost_booster.json` contient le booster natif. Il ne remplace pas le pipeline complet pour les entrées brutes.


### Rapports CSV principaux

- `cv_results.csv`, `variant_comparison.csv` : classement des configurations et des familles.
- `cv_fold_metrics.csv`, `cv_fold_assignments.csv` : métriques et affectations des folds.
- `train_oof_predictions.csv`, `threshold_curve_oof.csv` : scores OOF et optimisation du seuil.
- `test_metrics.csv`, `classification_report.csv`, `test_predictions.csv` : évaluation finale.
- `feature_importance.csv`, `feature_importance_grouped.csv`, `test_subgroup_metrics.csv` : interprétation et sous-groupes.
- `summary.json` : modèle choisi, seuil, métriques et statut du suivi.
- `reports/cv_learning_curves.csv` : log-loss par configuration, fold et itération (18 000 lignes).
- `reports/final_train_learning_curve.csv` : courbe finale Train (200 lignes).

Figures : cv_average_precision.png, cv_learning_curves.png, threshold_oof.png, test_evaluation.png, feature_importance.png.

## 8. Réutilisation du modèle sans réentraînement

Extraire le ZIP dans un dossier distinct. Lancer Python depuis le dossier extrait (qui contient `model/`) et installer les dépendances exactes :

```bash
python -m pip install -r model/requirements.txt
```

Exemple de profil fictif :

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path("model").resolve()))
from predict import load_model, predict_athlete

model = load_model()
result = predict_athlete(
    model, gender="Female", country_code="ALG",
    age=24, disciplines=["Athletics"], nb_events=1
)
print(result)
```

Le résultat contient `positive_probability`, `prediction`, `threshold`, `label_mode` et un avertissement. La décision applique le seuil exact issu de `metadata.json` ; ne pas remplacer ce seuil par 0.5 avec `model.predict()`. Charger uniquement des fichiers joblib de provenance fiable.

### Téléchargement via W&B

Une fois authentifié avec `WANDB_API_KEY` côté serveur :

```python
import os
import wandb

entity = os.environ["WANDB_ENTITY"]
project = os.environ.get("WANDB_PROJECT", "seds-paris2024-medal-predictor")
artifact = wandb.Api().artifact(
    f"{entity}/{project}/xgboost-paris2024-presence:v0"
)
model_dir = artifact.download(root="models/xgb_v0")
```

Utiliser ensuite le chemin `model_dir` au lieu de `model/`, en conservant ensemble tous les fichiers du pipeline. Figer `v0` pour reproduire cette session. Vérifier les droits sur l’artefact.

## 9. Intégration dans Gradio

L’application commune doit contenir les quatre onglets statistiques exigés (Overview, Global & Continental Analysis, Athlete Profiles, Competition Arena), plus l’onglet IA et le suivi de production.

- Charger le pipeline une seule fois au démarrage ; ne pas relancer le training dans un callback.
- Afficher un formulaire : genre, NOC, âge, disciplines multiples et nombre d’épreuves. Ni la taille ni le poids ne sont utilisés par le gagnant.
- Valider les catégories à partir de `metadata.json`, appeler `predict_athlete`, afficher classe, score brut, seuil, version et limites.
- Si les deux modèles sont chargés dans un même processus, utiliser des modules `predict.py` distincts (ou des bundles isolés) pour éviter le cache d’import Python. Les modules de preprocessing des deux versions de référence sont identiques.
- Créer un run de service W&B (`job_type="inference"`) et utiliser le modèle versionné comme entrée via `run.use_artifact`.
- Journaliser par modèle/versions : score, classe, temps de réponse, erreurs, volume et feedback facultatif. Ne pas collecter de données personnelles inutiles ; comparer les distributions de scores live à la référence **du même modèle**. Un feedback n’est pas un label réel.
- Prévoir un fonctionnement local si W&B est indisponible, et documenter les incidents de suivi.

Recommandation : consulter le rapport PDF associé pour les exemples Gradio, le monitoring et la checklist de déploiement. La mise en production et le suivi live ne sont pas exécutés par le notebook d’entraînement.

## 10. Reproductibilité, limites et collaboration

- Pour comparer RF et XGB : garder exactement la même archive ML, cible, seed et folds. Les fichiers de folds des deux sessions en ligne sont identiques.
- Pour relancer : conserver les versions, distinguer les nouvelles sessions des anciennes ; mêmes scores à la précision numérique attendue, temps variables selon la machine.
- La sélection par CV puis seuil OOF peut présenter un optimisme post-sélection ; le Test reste isolé. Les 41 cibles ambiguës, les coéquipiers potentiellement dépendants, les petits sous-groupes et les biais NOC/genre limitent l’interprétation.
- Les résultats concernent une seule édition. Éviter toute généralisation prospective ou causalité non soutenue.
- Dans GitHub, conserver code/notebooks, README et requirements compatibles ; exclure les secrets, caches et données privées. Partager les liens W&B/Gradio selon les droits prévus par l’équipe et la consigne.

**Sources internes :** notebook exécuté, archive online de référence, archive ML (3), `SEDS_2026_Team_Project.ipynb` et rapport PDF associé. Les métriques et le statut W&B sont issus des fichiers de la session indiquée, pas d’un nouvel entraînement ni d’une vérification distante.
