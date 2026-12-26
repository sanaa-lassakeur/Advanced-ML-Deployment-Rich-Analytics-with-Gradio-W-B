# Paris 2024 — Preprocessing pour l'analyse statistique

**Projet SEDS 2026 | Dashboard statistique multisport (Gradio)**

Ce document explique comment exploiter les datasets nettoyés des Jeux olympiques de Paris 2024 pour réaliser des analyses descriptives, des visualisations et des filtres interactifs. Ce preprocessing est indépendant de celui du Machine Learning : il conserve les informations historiques utiles au dashboard, y compris les résultats réels des compétitions.

## 1. Données et fichiers nécessaires

Le preprocessing statistique est constitué de deux archives complémentaires, issues du dataset source `paris_sport_dataset.zip` :

| Archive | Contenu | Rôle |
|---|---|---|
| `Paris2024_Preprocessing_SEDS_2026 (5)(1).zip` | 13 CSV globaux nettoyés | Profils, médailles, pays, équipes, calendrier et référentiels |
| `Paris2024_Results_Dashboard(2).zip` | 45 CSV de résultats harmonisés et tables de synthèse | Performances, épreuves, étapes, analyses par sport et pays |

Notebooks de référence : `Preprocessing_13_Global_Datasets_ID_Harmonises.ipynb` et `Preprocessing_45_Results_Dashboard.ipynb`.

Rapports associés : `Rapport_Preprocessing_13_Datasets_SEDS_2026.pdf` et `Rapport_Preprocessing_45_Results_SEDS_2026.pdf`.

## 2. Organisation recommandée

Extraire les deux archives dans **deux dossiers séparés**. Ne pas les extraire dans le même dossier, car elles contiennent des rapports portant les mêmes noms.

```text
Paris2024_Statistiques/
├── global_data/
│   ├── datasets/                 # 13 fichiers nettoyés
│   ├── reports/                  # Rapports qualité
│   └── audit/                    # Détails des décisions et anomalies
├── results_data/
│   ├── results/                  # 45 fichiers par discipline
│   ├── dashboard/
│   │   ├── all_results.csv
│   │   ├── event_catalog.csv
│   │   ├── stage_catalog.csv
│   │   ├── sport_summary.csv
│   │   ├── country_sport_summary.csv
│   │   └── daily_summary.csv
│   ├── reports/
│   ├── results_schema.json
│   ├── load_results.py
│   └── README.md                 # Notice propre aux résultats
└── README.md                     # Ce document
```

## 3. Preprocessing des 13 datasets globaux

### Principales transformations

- Uniformisation des noms de colonnes et nettoyage des espaces.
- Conservation des identifiants sous forme de chaînes de caractères afin de garantir les correspondances avec les 45 CSV de résultats.
- Normalisation des dates, des booléens et des variables numériques.
- Conversion des champs de listes concernés en listes normalisées (exportées en chaînes JSON dans le CSV).
- Suppression de neuf colonnes très incomplètes : sept dans athletes, une dans schedules_preliminary et une dans technical_officials.
- Conversion des zéros impossibles de height et weight en valeurs manquantes, sans imputation.
- Suppression de huit répétitions exactes de séances de voile annulées dans schedules.csv.
- Conservation des 292 répétitions observées dans schedules_preliminary.csv : leur identité métier n'est pas suffisamment établie pour les supprimer automatiquement.
- Conservation des autres valeurs manquantes, car leur absence peut avoir un sens structurel.

### Datasets disponibles

| Fichier | Lignes | Colonnes | Utilisation |
|---|---:|---:|---|
| athletes.csv | 11 113 | 29 | Profils, âge, genre, NOC et disciplines |
| coaches.csv | 974 | 12 | Entraîneurs |
| events.csv | 329 | 5 | Catalogue des épreuves |
| medallists.csv | 2 315 | 21 | Statuts et enregistrements de médaillés individuels |
| medals.csv | 1 044 | 13 | Enregistrements de médailles, analyse par épreuve/pays |
| medals_total.csv | 92 | 7 | Tableau officiel fourni des médailles par NOC |
| nocs.csv | 224 | 5 | Référentiel des comités olympiques |
| schedules.csv | 3 887 | 16 | Calendrier, statut et lieux |
| schedules_preliminary.csv | 2 298 | 17 | Programme préliminaire |
| teams.csv | 1 698 | 16 | Équipes et compositions |
| technical_officials.csv | 1 021 | 10 | Officiels techniques |
| torch_route.csv | 73 | 7 | Parcours de la flamme |
| venues.csv | 35 | 6 | Sites olympiques |
| **Total** | **25 103** | — | |

### Données physiques

| Variable | Valeurs manquantes après nettoyage | Taux | Mesures disponibles |
|---|---:|---:|---:|
| height (cm) | 6 035 | 54,31 % | 5 078 |
| weight (kg) | 10 797 | 97,16 % | 316 |

Ne jamais remplacer les valeurs absentes par zéro. Pour les moyennes et médianes, utiliser les mesures disponibles et afficher le nombre d'observations valides, idéalement par discipline. Ne pas interpréter les mesures du poids comme représentatives de l'ensemble des athlètes.

## 4. Preprocessing des 45 datasets de résultats

Les fichiers ont un **schéma commun de 39 colonnes**. Les colonnes non disponibles pour une discipline sont conservées avec des valeurs manquantes plutôt que supprimées.

Une ligne correspond à une observation de **participant × étape**, pas nécessairement à une personne, un match, une médaille ou une épreuve unique.

### Transformations

- Harmonisation du schéma, des identifiants, des noms et des types.
- Conservation de l'intégralité des 21 316 lignes sans suppression ni duplication.
- Conservation des résultats bruts (`result`) et ajout de variables numériques adaptées.
- Conversion des chronomètres reconnus en secondes (`result_seconds`).
- Conversion des scores, distances, poids, points et autres valeurs reconnues en `result_value`, avec `result_unit`.
- Conservation des codes IRM (Invalid Result Mark), notamment les abandons, non-départs et disqualifications, sans les introduire dans les calculs numériques.
- Conversion de l'ordre de départ en entier lorsqu'il est applicable ; conservation de sa valeur originale.
- Ajout de dates UTC et de la journée locale de Paris.
- Ajout d'indicateurs de validité des relations et de colonnes de traçabilité.

### Bilan

| Indicateur | Valeur |
|---|---:|
| Disciplines | 45 |
| Observations | 21 316 |
| Observations individuelles (Person) | 16 814 |
| Observations d'équipes (Team) | 4 502 |
| Épreuves distinctes | 329 |
| Étapes distinctes | 4 399 |
| Résultats numériques convertis (hors temps) | 12 784 |
| Chronomètres convertis | 6 594 |
| Total des conversions réussies | 19 378 |
| IRM exclus des calculs numériques | 504 |
| Contrôles automatiques réussis | 13/13 |

### Valeurs manquantes de la table consolidée

| Colonne | Nombre | Taux |
|---|---:|---:|
| venue | 703 | 3,30 % |
| result | 1 048 | 4,92 % |
| result_type | 1 168 | 5,48 % |
| rank | 6 954 | 32,62 % |

Consulter `reports/missing_values_report.csv` pour les taux par fichier et par colonne. L'absence d'un classement peut notamment être normale pour des matchs et certaines phases. Un résultat présent sous forme textuelle n'est pas forcément une mesure numérique exploitable.

### Colonnes importantes

| Colonnes | Description |
|---|---|
| discipline_code, discipline_name | Discipline sportive |
| event_code, event_name, gender | Épreuve et catégorie de l'épreuve |
| stage_code, stage, event_stage | Étape et phase |
| participant_code, participant_name, participant_type | Participant, Person ou Team |
| participant_country_code, participant_country | NOC et pays représenté |
| date_utc, result_day, venue | Temps UTC, jour local de Paris et lieu |
| result, result_type, rank | Résultat brut, type et classement |
| result_irm, result_wlt | Statut IRM et victoire/défaite/nul (W/L/T) |
| result_value, result_seconds, result_unit | Mesures converties et unité |
| conversion_status, has_irm, has_result | Qualité et disponibilité du résultat |
| participant_link_ok, country_link_ok, discipline_link_ok, event_link_ok | Contrôles des correspondances |
| source_file, source_record_number | Traçabilité du résultat source |

Le schéma exhaustif et les types figurent dans `results_schema.json`.

## 5. Relations entre les tables

Utiliser les codes plutôt que les noms, qui peuvent varier ou être ambigus.

| Clé dans results | Table de référence | Clé de référence | Condition |
|---|---|---|---|
| participant_code | athletes.csv | code | participant_type = Person |
| participant_code | teams.csv | code | participant_type = Team |
| participant_country_code | nocs.csv | code | Toutes les observations |
| discipline_code | events.csv | sport_code | Référentiel distinct des sports |
| discipline_code + event_name | events.csv | sport_code + event | Jointure composite |

Ne pas joindre directement les résultats à events.csv uniquement par sport_code : un sport peut correspondre à plusieurs épreuves, ce qui multiplierait les lignes. Pour la correspondance sport seule, construire un référentiel unique par code sport.

Autres relations utiles :

- `medallists.code_athlete` → `athletes.code`.
- `medallists.code_team` → `teams.code` lorsque renseigné.
- `country_code` → `nocs.code` pour les tables de profils, équipes et médailles.
- `teams.athletes_codes` → `athletes.code` et `teams.coaches_codes` → `coaches.code`, après lecture des listes JSON. Ces relations sont de type multiple ; elles ne doivent pas multiplier artificiellement les performances collectives.

### Correspondances vérifiées

- Person : 16 811 sur 16 814 observations appariées aux athlètes.
- Team : 4 502 sur 4 502 observations appariées aux équipes.
- Pays, disciplines et épreuves : 21 316 sur 21 316 observations appariées.
- Trois codes athlètes non appariés restent dans les résultats : 1980524, 1878325, 1918038.

Utiliser une jointure à gauche et contrôler la cardinalité, afin de conserver les observations non appariées. Les anomalies sont documentées dans les rapports d'audit ; ne pas les masquer.

## 6. Installation et chargement Python

Python 3.10+ et pandas 2.x sont recommandés. Pour créer un dashboard, installer également Gradio et une bibliothèque graphique (par exemple Plotly).

```bash
pip install "pandas>=2.0" gradio plotly
```

Exécuter ce code depuis la racine `Paris2024_Statistiques/` (après avoir extrait les deux archives comme indiqué plus haut).

```python
from pathlib import Path
import sys
import json
import pandas as pd

ROOT = Path.cwd()
GLOBAL = ROOT / "global_data" / "datasets"
RESULTS = ROOT / "results_data"

sys.path.insert(0, str(RESULTS))
from load_results import load_results_csv


def load_global(filename):
    # Un CSV ne mémorise pas les types Pandas : lire les codes en chaînes.
    # Ne convertir que les colonnes numériques ou temporelles nécessaires.
    return pd.read_csv(
        GLOBAL / filename,
        dtype="string",
        keep_default_na=False,
        na_values=[""],
        encoding="utf-8",
    )


athletes = load_global("athletes.csv")
teams = load_global("teams.csv")
nocs = load_global("nocs.csv")
events = load_global("events.csv")
medals_total = load_global("medals_total.csv")

for c in ["height", "weight"]:
    athletes[c] = pd.to_numeric(athletes[c], errors="raise").astype("Float64")
athletes["birth_date"] = pd.to_datetime(athletes["birth_date"], errors="raise")
athletes["disciplines"] = athletes["disciplines"].map(
    lambda v: json.loads(v) if pd.notna(v) else []
)

for c in ["gold_medal", "silver_medal", "bronze_medal", "total"]:
    medals_total[c] = pd.to_numeric(medals_total[c], errors="raise").astype("Int64")

# Le chargeur fourni restaure les 39 types du schéma.
results = load_results_csv(RESULTS / "dashboard" / "all_results.csv")
```

Le rapport global `reports/dtypes_report.csv` contient les types attendus pour chaque colonne ; procéder de même pour les autres variables numériques, booléennes, dates et listes utilisées dans le dashboard. Éviter `astype(str)` sur les valeurs manquantes et ne jamais transformer les identifiants en nombres.

## 7. Exemples d'analyse

### Filtrage dynamique par discipline et NOC

```python
def filter_results(discipline=None, noc=None):
    filtered = results
    if discipline:
        filtered = filtered.loc[filtered["discipline_code"].eq(discipline)]
    if noc:
        filtered = filtered.loc[filtered["participant_country_code"].eq(noc)]
    return filtered.copy()

swimming = filter_results("SWM")
```

### Jointure des performances individuelles avec les profils

```python
persons = results.loc[results["participant_type"].eq("Person")].copy()
persons = persons.merge(
    athletes[["code", "height", "weight", "birth_date"]],
    left_on="participant_code",
    right_on="code",
    how="left",
    validate="many_to_one",
)
assert len(persons) == 16814
```

### Tableau de médailles

```python
medal_ranking = medals_total.sort_values(
    ["gold_medal", "silver_medal", "bronze_medal"],
    ascending=False,
)
```

### Analyse des chronomètres dans une épreuve et une phase

```python
def race_times(event_code, stage_code):
    subset = results.loc[
        results["event_code"].eq(event_code)
        & results["stage_code"].eq(stage_code)
        & results["conversion_status"].eq("parsed")
        & results["result_seconds"].notna()
    ]
    return subset[["participant_name", "result_seconds", "rank"]].sort_values(
        "result_seconds"
    )
```

Une comparaison de temps suppose également une distance, des conditions et un type de résultat comparables.

### Nombre de participants distincts

```python
persons_count = results.loc[
    results["participant_type"].eq("Person"), "participant_code"
].nunique()
teams_count = results.loc[
    results["participant_type"].eq("Team"), "participant_code"
].nunique()
```

Ces nombres concernent uniquement les participants observés dans les résultats. Utiliser athletes.csv et teams.csv pour analyser les profils inscrits.

## 8. Tables pré-agrégées pour le dashboard

| Table | Lignes | Usage |
|---|---:|---|
| all_results.csv | 21 316 | Table principale pour les filtres dynamiques |
| event_catalog.csv | 329 | Choix des épreuves |
| stage_catalog.csv | 4 399 | Phases et étapes observées |
| sport_summary.csv | 45 | Vue globale par discipline |
| country_sport_summary.csv | 2 046 | Vue par couple NOC / discipline |
| daily_summary.csv | 18 | Activité par jour local de Paris |

Les tables de synthèse sont des agrégations non filtrées. Pour calculer un indicateur après sélection d'un jour, d'un sport ou d'une épreuve, repartir de `all_results.csv`. Les comptes d'entités distinctes ne sont pas additifs entre groupes.

## 9. Indicateurs recommandés pour le dashboard Gradio

| Onglet | Indicateurs | Source principale |
|---|---|---|
| Vue d'ensemble | Nombre de profils, pays, disciplines et épreuves | Global + catalogues |
| Athlètes | Âge, genre, répartition des profils par NOC et sport | athletes.csv |
| Médailles | Classement NOC, or/argent/bronze, détail par épreuve | medals_total.csv, medals.csv |
| Sports et résultats | Observations, participants uniques, distributions des performances comparables | all_results.csv |
| Équipes | Effectifs et résultats par équipe | teams.csv, résultats Team |
| Calendrier | Épreuves planifiées, lieu, statut, horaires | schedules.csv |
| Qualité des données | Taux de manquants, correspondances et conversions | reports/ et audit/ |

## 10. Règles d'interprétation

- **Ne pas confondre** observations de résultats, athlètes inscrits, équipes, matchs, étapes et épreuves.
- Ne pas additionner les résultats de différents types, unités, épreuves ou phases. Comparer seulement des mesures réellement comparables.
- Ne pas considérer un rang 1, 2 ou 3 dans une phase intermédiaire comme une médaille olympique. Utiliser les tables de médailles adaptées au niveau d'analyse. Un enregistrement individuel de médaillé d'une équipe n'est pas une médaille supplémentaire pour le pays.
- Dans medallists.csv, 41 athlètes présents n'ont aucune ligne avec is_medallist=True : documenter le critère employé dans tout comptage des médaillés et ne pas assimiler automatiquement présence à une médaille confirmée.
- Une valeur absente, un IRM ou un classement non disponible n'est pas un zéro, une défaite ou une performance nulle.
- Calculer les taux de victoires parmi les résultats W/L/T renseignés, et préciser si les matchs nuls sont inclus dans le dénominateur.
- La colonne gender dans results désigne la catégorie de l'épreuve (M, W, X, etc.) et non nécessairement le sexe d'une personne.
- Les dates observées dans stage_catalog ne constituent pas les horaires officiels des épreuves : utiliser schedules.csv pour le calendrier ; afficher le fuseau horaire choisi.
- Les statistiques sur la taille ou le poids doivent mentionner la couverture et les données manquantes.
- Les listes de membres d'équipes ne doivent pas être éclatées pour compter les performances collectives ou les médailles par équipe.
- Les 292 répétitions du programme préliminaire sont conservées. Ne pas les interpréter automatiquement comme 292 épreuves distinctes.
- Une divergence d'une médaille de bronze pour INA entre medals.csv et medals_total.csv reste documentée ; indiquer la source utilisée et ne pas corriger arbitrairement.

## 11. Validation et reproductibilité

Les deux archives ont passé le contrôle d'intégrité ZIP. Les rapports exportés contiennent quatre contrôles globaux et treize contrôles des résultats réussis. Les correspondances non appariées ne sont pas masquées ; elles figurent dans les fichiers d'audit.

Pour reproduire ou vérifier le preprocessing :
1. Utiliser le dataset source Paris 2024.
2. Exécuter le notebook des 13 datasets globaux.
3. Exécuter le notebook des 45 résultats avec les référentiels harmonisés.
4. Vérifier les rapports `validation_report.csv`, `datasets_summary.csv`, `missing_values_report.csv` et `result_links_report.csv` dans leurs dossiers respectifs (ce dernier se trouve dans audit/ pour les données globales).
5. Extraire et exploiter les archives selon la structure ci-dessus.

**Conclusion :** les 58 CSV nettoyés sont prêts pour l'analyse statistique multisport, sous réserve des règles d'interprétation et des anomalies documentées. Les tables d'analyse statistique ne sont pas des données d'entraînement ML : elles contiennent des résultats historiques qui constitueraient une fuite de données pour une prédiction avant compétition.
