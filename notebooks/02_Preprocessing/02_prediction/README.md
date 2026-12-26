# Paris 2024 — Preprocessing Machine Learning

**Projet SEDS 2026 | Smart Olympic Athlete Medal Predictor**

Ce document présente le preprocessing dédié à la classification binaire des athlètes de Paris 2024 et explique comment exploiter les données préparées pour **Random Forest** et **XGBoost**. Il est distinct du preprocessing destiné au dashboard statistique.

## 1. Objectif

À partir des caractéristiques d'un athlète (genre, NOC, âge, disciplines et nombre d'épreuves), estimer la probabilité d'appartenir à la classe positive `medal_won`. Le modèle est multisport : une seule table couvre les 45 disciplines.

**Périmètre :** les données proviennent d'une seule édition olympique. Il s'agit d'une classification rétrospective. Une utilisation avant de futurs Jeux suppose des caractéristiques réellement disponibles à cette date et une validation sur une édition indépendante. Les résultats prédictifs ne sont pas fournis par ce preprocessing.

## 2. Sources et reproductibilité

- Dataset source : `paris_sport_dataset.zip` (Paris 2024 Olympic Summer Games).
- Notebook : `Preprocessing_ML_Olympic_Medal_Predictor.ipynb`.
- Archive de référence : `Paris2024_ML_Preprocessing(2).zip` (export Kaggle).
- Rapport : `Rapport_Preprocessing_ML_SEDS_2026.pdf`.

Deux fichiers sont nécessaires au traitement : `athletes.csv` (11 113 profils) et `medallists.csv` (2 315 enregistrements). Le notebook peut utiliser les données brutes ou les référentiels globaux déjà nettoyés. Les 45 CSV de résultats ne sont pas utilisés comme variables prédictives, car ils décrivent les performances observées pendant les Jeux.

Pour reproduire la génération, exécuter le notebook sur Kaggle (ou Jupyter) avec les CSV accessibles. Au besoin, définir les variables d'environnement **avant** la cellule de configuration :

```python
import os

# Adapter le chemin à votre environnement.
# os.environ["SEDS_ML_SOURCE"] = "/kaggle/input/.../dataset"
os.environ["SEDS_WORK_DIR"] = "/kaggle/working"
os.environ["SEDS_LABEL_MODE"] = "presence"  # ou "flag", selon décision validée
```

Le notebook génère un dossier `Paris2024_ML_Preprocessing` et son archive ZIP, ainsi que les rapports de validation. Ne pas modifier les fichiers générés manuellement, notamment l'ordre des lignes.

## 3. Organisation des fichiers

Extraire l'archive dans un dossier distinct du preprocessing statistique. L'arborescence comprend 33 fichiers :

```text
Paris2024_ML_Preprocessing/
├── data/
│   ├── athletes_ml.csv
│   ├── train.csv
│   ├── test.csv
│   └── split_assignments.csv
├── artifacts/
│   ├── X_train_base.npz
│   ├── X_test_base.npz
│   ├── X_train_height.npz
│   ├── X_test_height.npz
│   ├── y_train.npy
│   ├── y_test.npy
│   ├── y_train_presence.npy
│   ├── y_test_presence.npy
│   ├── y_train_flag.npy
│   ├── y_test_flag.npy
│   ├── preprocessor_base.joblib
│   ├── preprocessor_height.joblib
│   ├── feature_names_base.csv
│   ├── feature_names_height.csv
│   ├── train_row_order.csv
│   └── test_row_order.csv
├── reports/
│   ├── class_by_country.csv
│   ├── class_by_gender.csv
│   ├── feature_quality.csv
│   ├── height_coverage_by_sport.csv
│   ├── label_disagreements.csv
│   ├── label_sensitivity.csv
│   ├── label_summary.csv
│   ├── matrix_report.csv
│   ├── split_report.csv
│   └── validation_report.csv
├── config.json
├── ml_preprocessing.py
└── README.md
```

Ce document détaillé peut être placé dans le dossier ML du dépôt GitHub, sous le nom `README.md`. La notice courte d'origine de l'archive peut être conservée séparément.

## 4. Étapes du preprocessing

1. Charger les deux CSV, vérifier les colonnes attendues et nettoyer les noms et les chaînes.
2. Harmoniser les identifiants en chaînes ; vérifier l'unicité des codes athlètes et la correspondance des codes de medallists.csv.
3. Agréger les enregistrements de médailles par athlète avant la jointure : un athlète peut figurer plusieurs fois dans le fichier.
4. Construire les deux définitions de la cible, conserver par défaut `presence` et documenter les désaccords.
5. Transformer la date de naissance en âge au 26 juillet 2024 ; normaliser les listes des disciplines et épreuves ; calculer le nombre d'épreuves distinctes.
6. Convertir les zéros de taille en valeurs manquantes ; créer l'indicateur `height_missing` ; exclure le poids des entrées.
7. Séparer les profils en Train/Test, avec stratification sur les trois états de cible et graine 42.
8. Ajuster les encodeurs et imputations uniquement sur le Train ; appliquer les transformations au Test sans réajustement.
9. Exporter les tables, matrices creuses, vecteurs cibles, noms de variables, identifiants de ligne et rapports.
10. Contrôler l'intégrité des artefacts et les correspondances.

## 5. Variable cible : point à valider

La cible binaire est `medal_won`. Dans l'archive actuelle, elle suit la définition `presence`, conforme au rapport de cadrage initial.

| Définition | Règle | Positifs | Négatifs | Taux positif |
|---|---|---:|---:|---:|
| presence (par défaut) | Au moins une ligne dans medallists.csv | 2 054 | 9 059 | 18,48 % |
| flag (alternative) | Au moins une ligne avec is_medallist=True | 2 013 | 9 100 | 18,11 % |

Le fichier medallists.csv comporte 47 lignes avec `is_medallist=False`. Après agrégation, 41 athlètes présents ne disposent d'aucune ligne avec le statut True. Leur présence ne suffit donc pas à confirmer une médaille réelle.

**Décision à prendre avant l'entraînement définitif :** choisir la définition scientifique de la cible et la conserver pour toutes les comparaisons. Les deux définitions ont été exportées pour permettre une analyse de sensibilité sans refaire le split. Les désaccords sont documentés dans `reports/label_disagreements.csv`. Ne jamais intégrer la cible alternative ou `label_disagreement` aux prédicteurs.

## 6. Variables et justification

La table finale contient **11 113 lignes × 9 colonnes**, une ligne par athlète.

| Colonne | Type logique | Traitement | Rôle |
|---|---|---|---|
| athlete_code | string | Identifiant harmonisé | Traçabilité uniquement |
| gender | catégoriel | One-Hot | X |
| country_code | catégoriel | Code NOC, One-Hot | X |
| age_2024 | numérique | Âge en années révolues au 26/07/2024 | X |
| disciplines | multilabel | Liste JSON, Multi-Hot | X |
| nb_events | entier | Nombre d'épreuves distinctes | X |
| height | numérique (cm) | NA pour zéro, médiane du Train | X optionnel |
| height_missing | binaire | 1 si taille manquante, 0 sinon | X optionnel |
| medal_won | binaire | Cible sélectionnée | y |

L'âge et le nombre d'épreuves sont complets, mais une imputation médiane est prévue pour les entrées futures manquantes. Les catégories manquantes sont traitées par une modalité explicite. Les catégories inédites et les disciplines inconnues du Train sont ignorées à l'encodage ; ne pas assimiler cela à une prise en charge fiable d'un nouveau sport.

Les 45 disciplines correspondent exactement aux noms des 45 CSV de résultats. Le Multi-Hot est nécessaire parce que 32 athlètes pratiquent plusieurs disciplines. Les listes de disciplines ne sont pas éclatées en plusieurs lignes, afin de préserver une seule observation par athlète.

Sont exclus de X : identifiant, noms, dates de naissance brutes, poids, données de résultat, informations de médailles, statuts de médaillé et autres champs non sélectionnés. Ces exclusions limitent le risque de fuite de données et le bruit.

### Valeurs manquantes

| Variable | Manquants après assimilation des zéros à NA | Taux | Décision |
|---|---:|---:|---|
| height | 6 035 | 54,31 % | Variante expérimentale avec imputation + indicateur |
| weight | 10 797 | 97,16 % | Exclusion des entrées ML |
| Autres colonnes de la table ML | 0 | 0 % | Conservées selon leur rôle |

30 disciplines n'ont aucune mesure de taille, 14 ont une couverture supérieure à 98 % et le judo possède 2 mesures sur 378 athlètes. Le manque de taille est donc fortement associé au sport. Les 316 poids renseignés ne suffisent pas à justifier une imputation massive.

Médianes apprises sur le Train complet : âge = 26 ans ; nb_events = 1 ; taille = 178 cm. Ces valeurs sont recalculées sur chaque sous-ensemble d'entraînement en validation croisée. Aucune standardisation n'est nécessaire pour les deux modèles à arbres retenus.

## 7. Deux variantes et split commun

| Variante | Entrées avant encodage | Caractéristiques encodées |
|---|---|---:|
| Base (principale) | gender, country_code, age_2024, disciplines, nb_events | 254 |
| Height (expérimentale) | Base + height + height_missing | 256 |

Décomposition : 2 colonnes de genre, 205 NOC connus du Train, 45 disciplines, 2 variables numériques, et éventuellement 2 variables supplémentaires pour la taille. Le NOC COK apparaît seulement dans le Test.

| Partition | Lignes | Positifs presence | Négatifs presence | Positifs flag | Négatifs flag |
|---|---:|---:|---:|---:|---:|
| Train (80 %) | 8 890 | 1 643 | 7 247 | 1 610 | 7 280 |
| Test (20 %) | 2 223 | 411 | 1 812 | 403 | 1 820 |

La stratification commune est calculée sur trois groupes : absent de medallists, présent sans flag True, présent avec flag True. Aucun athlète n'est partagé entre Train et Test.

| Matrice | Train | Test |
|---|---|---|
| Base | 8 890 × 254 | 2 223 × 254 |
| Height | 8 890 × 256 | 2 223 × 256 |

Les quatre matrices sont au format creux NPZ (CSR), sans NaN ni infini. Les listes de variables et l'ordre des lignes permettent de vérifier l'alignement des matrices et cibles.

Toutes les disciplines figurent dans les deux partitions. Pour Cycling BMX Racing, le Test comporte 13 profils sans aucun positif selon presence ; les métriques propres à ce sous-groupe sont limitées.

## 8. Installation et chargement

L'environnement de génération Kaggle est enregistré dans `config.json` : Python 3.13.18, pandas 2.3.3, NumPy 2.1.3, SciPy 1.16.3, scikit-learn 1.6.1, joblib 1.6.0.

Pour repartir des CSV et reconstruire les transformations, utiliser un environnement Python compatible avec les bibliothèques suivantes. XGBoost est nécessaire seulement pour la phase de modélisation.

```bash
pip install pandas numpy scipy scikit-learn joblib xgboost
```

**Compatibilité joblib :** pour charger les préprocesseurs sauvegardés dans l'archive, utiliser les versions de génération, notamment scikit-learn 1.6.1, et avoir `ml_preprocessing.py` importable. Sinon, reconstruire les transformations avec le module et les CSV. Les versions différentes de scikit-learn ne garantissent pas la compatibilité des objets sérialisés.

Exécuter les exemples qui suivent depuis la racine extraite de l'archive ML. Dans un notebook situé ailleurs, adapter ROOT et ajouter ce dossier au chemin d'importation.

```python
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))

from ml_preprocessing import load_ml_table, prepare_X, build_preprocessor

train = load_ml_table(ROOT / "data/train.csv")
test = load_ml_table(ROOT / "data/test.csv")

assert train["athlete_code"].is_unique and test["athlete_code"].is_unique
assert set(train["athlete_code"]).isdisjoint(test["athlete_code"])

# Choisir une définition de cible identique pour toutes les expériences.
label_mode = "presence"  # ou "flag"
assert label_mode in {"presence", "flag"}

# Les vecteurs cibles suivent exactement l'ordre des CSV exportés.
for split, frame in [("train", train), ("test", test)]:
    order = pd.read_csv(
        ROOT / f"artifacts/{split}_row_order.csv",
        dtype={"athlete_code": "string"},
    )
    assert frame["athlete_code"].tolist() == order["athlete_code"].tolist()

y_train = np.load(ROOT / f"artifacts/y_train_{label_mode}.npy")
y_test = np.load(ROOT / f"artifacts/y_test_{label_mode}.npy")

with_height = False  # True pour la variante Height
X_train = prepare_X(train, with_height=with_height)
X_test = prepare_X(test, with_height=with_height)

assert len(X_train) == len(y_train) == 8890
assert len(X_test) == len(y_test) == 2223
assert "athlete_code" not in X_train and "medal_won" not in X_train
```

Ne pas réordonner les tableaux. Si un filtrage est nécessaire, aligner la cible via les identifiants, et reconstruire les données correspondant à ce nouveau périmètre.

## 9. Validation croisée : preprocessing sur chaque fold

**Utiliser les CSV non encodés pour la validation croisée.** Les matrices pré-encodées ont été ajustées sur le Train complet ; les employer à l'intérieur de la CV laisserait les informations des folds de validation intervenir dans l'imputation et l'encodage.

Exemple de vérification d'une séparation interne (sans entraîner de modèle) :

```python
from sklearn.model_selection import StratifiedKFold

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
fit_idx, val_idx = next(cv.split(X_train, y_train))

pre_fold = build_preprocessor(with_height=with_height)
X_fit_encoded = pre_fold.fit_transform(X_train.iloc[fit_idx])
X_val_encoded = pre_fold.transform(X_train.iloc[val_idx])

# Le rapport du fold ne connaît ni son ensemble de validation ni le Test.
y_fit = y_train[fit_idx]
y_val = y_train[val_idx]
fold_weight = (y_fit == 0).sum() / (y_fit == 1).sum()
assert X_fit_encoded.shape[0] == len(y_fit)
assert X_val_encoded.shape[0] == len(y_val)
```

Pour la modélisation réelle, intégrer le préprocesseur dans un Pipeline avec le classifieur et ajuster un nouveau Pipeline sur chaque fold du Train. Cet exemple montre simplement le principe : il ne réalise ni l'entraînement, ni la sélection des hyperparamètres.

### Random Forest et XGBoost

| Algorithme | Gestion éventuelle du déséquilibre | Préparation |
|---|---|---|
| Random Forest | `class_weight="balanced"` | Calcul de pondération à chaque fit |
| XGBoost | `scale_pos_weight = n_negatifs / n_positifs` | Recalculer la pondération dans chaque fold d'entraînement |

Le ratio de pondération sur le Train complet est 4,4108 pour presence et 4,5217 pour flag. Ne pas utiliser ces ratios fixes à l'intérieur de tous les folds ; les calculer à partir de leurs propres cibles.

Les deux algorithmes acceptent les données numériques encodées et ne nécessitent pas de normalisation. Les matrices creuses sont adaptées aux deux modèles, mais XGBoost interprète généralement les éléments implicites non stockés comme manquants ; les valeurs explicites nulles (notamment indicateurs binaires) peuvent donc avoir une sémantique différente. Pour une comparaison où 0 doit être traité comme une valeur numérique, envisager un format dense pour XGBoost ou évaluer systématiquement ce choix dans la CV (les dimensions de ce dataset le permettent). Ne pas comparer des configurations avec des cibles ou des partitions différentes.

Comparer la pondération et l'absence de pondération sur le Train. Aucun sur-échantillonnage avant la division Train/Test ; si un rééchantillonnage est retenu plus tard, l'effectuer uniquement dans les folds d'entraînement.

## 10. Utilisation des matrices pré-encodées

Les artefacts sont utiles pour les contrôles et pour l'entraînement final, **après** le choix de la variante et des hyperparamètres sur le Train. Charger les matrices et vérifier leur dimension :

```python
from scipy.sparse import load_npz

variant = "height" if with_height else "base"
X_train_ready = load_npz(ROOT / f"artifacts/X_train_{variant}.npz")
X_test_ready = load_npz(ROOT / f"artifacts/X_test_{variant}.npz")

features = pd.read_csv(
    ROOT / f"artifacts/feature_names_{variant}.csv"
)["encoded_feature"].tolist()

expected_cols = 256 if with_height else 254
assert X_train_ready.shape == (8890, expected_cols)
assert X_test_ready.shape == (2223, expected_cols)
assert len(features) == expected_cols
assert np.isfinite(X_train_ready.data).all()
assert np.isfinite(X_test_ready.data).all()

# Pour régénérer les features sans désérialiser un joblib incompatible :
pre_final = build_preprocessor(with_height=with_height)
X_train_rebuilt = pre_final.fit_transform(X_train)
X_test_rebuilt = pre_final.transform(X_test)

assert (X_train_ready - X_train_rebuilt).nnz == 0
assert (X_test_ready - X_test_rebuilt).nnz == 0
```

Les fichiers `y_train.npy` et `y_test.npy` suivent le mode de l'archive (presence). Les fichiers avec suffixes `_presence` et `_flag` permettent de choisir explicitement la cible. Les matrices X sont identiques quelle que soit la définition retenue. Dans le cas d'une régénération du notebook avec un autre mode, vérifier `config.json`.

## 11. Expériences recommandées

| Expérience | Algorithme | Variante |
|---|---|---|
| E1 | Random Forest | Base |
| E2 | XGBoost | Base |
| E3 | Random Forest | Height |
| E4 | XGBoost | Height |

Comparer également les options de pondération sur la validation croisée. Sélectionner les modèles et les seuils sur le Train uniquement ; évaluer le Test final une seule fois après verrouillage du protocole.

Métriques recommandées : précision, rappel, F1-score, ROC-AUC, average precision (AP, synthèse de la courbe précision-rappel), matrice de confusion et calibration si une probabilité est affichée. L'accuracy seule est insuffisante : près de 81,52 % des profils sont négatifs dans presence. Pour les sports ou sous-groupes à très faible effectif, préciser les limites de validité des métriques. Comparer les performances et la calibration par genre, NOC et discipline, en documentant les biais possibles.

## 12. Contrôles et limites

- 11 113 identifiants uniques ; tous les codes de medallists sont appariés.
- 45/45 disciplines couvertes par le Train et le Test ; aucune discipline oubliée.
- Aucun chevauchement des profils Train/Test ; toutes les lignes conservées.
- 16/16 contrôles réussis dans `reports/validation_report.csv`.
- Les quatre matrices ont été reconstruites et comparées aux artefacts, avec égalité exacte ; aucun résultat non fini.
- Intégrité ZIP vérifiée ; 33 fichiers exportés.
- Le statut des 41 athlètes divergents doit être arbitré avant l'entraînement définitif.
- Les caractéristiques de profil doivent être disponibles avant l'événement pour justifier une utilisation prospective ; notamment vérifier le nombre d'épreuves enregistré.
- Les membres d'une même équipe peuvent apparaître dans les deux partitions, et leurs résultats peuvent être corrélés. Une analyse par groupes indépendants ou une validation temporelle est recommandée avant toute généralisation.
- Les valeurs du NOC et du genre peuvent refléter des différences structurelles et des biais ; une association statistique ne démontre pas de causalité.
- Ce preprocessing ne mesure aucune performance de Random Forest ou XGBoost. Les résultats de modélisation, l'optimisation, le suivi W&B et le déploiement constituent la phase suivante.

**Conclusion :** le preprocessing est compatible avec les deux algorithmes, conserve les 11 113 profils et permet une comparaison contrôlée avec ou sans la taille. Il est prêt pour la modélisation sous réserve de valider la définition de la cible et de respecter la stratégie de validation.
