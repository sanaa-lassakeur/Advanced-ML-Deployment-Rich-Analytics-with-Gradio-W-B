# Paris 2024 — proposition d'intégration (Anfel + Malak)

Base : archive fournie du commit **f8323cc**, 29 décembre 2026. Cette proposition ne modifie pas le notebook original, les modules d'Anfel ni le dépôt distant.

## Diagnostic
- Le notebook de Malak comporte une partie d'analyse statistique (20 tables exportées ; 11 contrôles marqués PASS dans ses sorties) et une interface Gradio autonome à la cellule 48.
- Les sept onglets Gradio de Malak sont conservés : Overview & KPIs, Athlete Profiles, Demographic Analysis, Sports & Disciplines, Country Participation, Event Schedule, Results Explorer. Les onglets Medal Analytics et Geographic Analytics d'Anfel restent inchangés.
- Les deux côtés utilisent déjà `plotly_white`. Le thème Gradio est défini une seule fois dans `app.py`. Ouvrir l'URL avec `?__theme=light` pour choisir Light Mode.
- Le notebook de Malak chargeait des chemins locaux à Kaggle, utilisait "All" et des valeurs simples et estimait les médailles individuelles à partir des podiums de certaines finales (426 lignes signalées, non exhaustive). On réutilise la source `medallists.csv` confirmée et les filtres multisélection d'Anfel. Les nombres de médailles par délégation viennent de `medals.csv` (granularité différente).
- Les profils affichent les totaux Paris 2024 de l'athlète et l'historique des médailles correspondant aux filtres. La sélection de médaille ne réduit pas les statistiques de participation.
- Le graphe de performance n'agrège plus les valeurs entre épreuves ou unités différentes. Les résultats préparés sont préférés ; pour les temps, conversion en secondes.
- Event Schedule est une chronologie des résultats présents, pas un calendrier exhaustif ni un diagramme de Gantt officiel. Le filtre des sites reste Sport/région, comme documenté par Anfel.

## Fichiers à ajouter / remplacer
- Nouveau : `analytics/malak/__init__.py`, `analytics/malak/statistical_analytics.py`, `tabs/statistical_analytics.py`, `test_integration.py`.
- Remplacer : `app.py` et `requirements.txt` (ils étaient vides dans le commit fourni).
- Ne pas écraser vos modifications locales ultérieures. Ne pas toucher `analytics/anfel/`, `tabs/medal_analytics.py`, `tabs/geographic_analytics.py`, ni aux notebooks ou aux fichiers de données.

## Essai local sous Windows
1. Dans le projet, vérifier `git status` puis créer une branche `git switch -c integration/analytics`.
2. Extraire le contenu du ZIP à la racine du projet (conserver les chemins). L'archive ne contient aucune donnée ou clé secrète.
3. Les données générales nettoyées et le CSV officiel de géolocalisation doivent rester sous `data/global_data/datasets/` et `data/external/paris-2024-sites-de-competition.csv` comme dans le README d'Anfel. L'application cherche les 45 CSV de résultats dans les dossiers de données habituels et privilégie les résultats nettoyés. Si le dossier n'est pas trouvé, définir dans PowerShell `$env:PARIS_RESULTS_DIR = "D:\chemin\vers\les\45\CSV"` (dossier qui contient directement les fichiers, sans dossiers supplémentaires).
4. Dans l'environnement existant : `python -m pip install -r requirements.txt` (ne pas remplacer votre environnement ML si les versions sont incompatibles).
5. `python test_integration.py`, puis `python app.py`. Ouvrir `http://127.0.0.1:7860/?__theme=light` (adapter si le port affiché est différent). Aucun partage public n'est activé.
6. Vérifier dans le navigateur : sans filtre, ALG + Boxing + Gold Medal, tous les filtres réinitialisés, aucune médaille sélectionnée, recherche d'un athlète, sélection d'une épreuve performance compatible. Ne pas pousser vers main tant que l'équipe n'a pas validé.

## Validation réalisée sur une copie
Sources de données sauvegardées par Anfel : 13 CSV générales prétraitées et 45 CSV de résultats Dashboard, téléchargements du 26 décembre. Le CSV des coordonnées provient de [data.gouv.fr — Paris 2024 Sites de compétition](https://www.data.gouv.fr/datasets/paris-2024-sites-de-competition), la source indiquée dans le README original.

- 11 113 athlètes inscrits, 206 NOC, 45 fichiers et 21 316 lignes de résultats ; 329 codes d'épreuves.
- ALG + Boxing + Gold : 5 athlètes inscrits, 1 médaille et 1 médaillée confirmée, 2 sites de compétition.
- Le profil de l'athlète médaillée renvoie le bon événement et la médaille d'or.
- Aucune médaille sélectionnée : aucun profil admissible à la restriction de médaille ; participation inchangée.
- Source de résultats filtrée et graphique par groupe compatible testés.
- Application Gradio 6.34.0 construite et lancée localement (HTTP 200), callbacks statistiques et profil testés via client Gradio. Tests fonctionnels supplémentaires ci-dessus. Le rendu visuel dans ton navigateur Windows et les interactions manuelles restent à vérifier.
- Les modèles ML de Sanaa, W&B et le déploiement final ne sont pas intégrés dans ce patch. Les dépendances ML doivent être fusionnées ensuite, pas supprimées.
