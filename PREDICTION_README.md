# Paris 2024 - Intégration Medal Prediction & W&B

Base : commit **b01db0f** (Data Analytics déjà fusionnée). Cette proposition réutilise les modèles entraînés par Sanaa au lieu de relancer le training. Les fichiers des modèles, leurs notebooks, rapports et les modules d'analytics ne sont pas écrasés. La branche proposée est `integration/prediction`.

## 1. Diagnostic des travaux de Sanaa

| Élément | Random Forest | XGBoost |
|---|---:|---:|
| Configuration retenue | base_none_p1 | base_balanced_p3 |
| AP moyenne CV | 0.7453 | 0.5846 |
| AP Test | 0.754188 | 0.604557 |
| ROC-AUC Test | 0.873825 | 0.815834 |
| F1 positif Test | 0.673712 | 0.566474 |
| Accuracy Test | 0.888889 | 0.831309 |
| Seuil OOF F1 (exact) | 0.48125 | 0.5633905529975891 |
| Runs journalisés (rapport SDK) | 17/17 | 17/17 |

RF est le meilleur modèle selon la métrique de sélection (AP CV) et reste le modèle par défaut. Les deux modèles retenus utilisent la variante Base : genre, NOC, âge à Paris 2024, liste des disciplines et nombre d'épreuves. Ni taille ni poids. La classe positive représente le statut médaillé en 2024 (`label_mode=presence`). Les scores bruts ne sont pas des probabilités calibrées de succès futur.

Les notebooks/README exécutés de Sanaa indiquent 16 configurations CV et un run final par modèle, des artefacts modèle v0 et un manifeste de dataset sans lignes. Le statut du registre est `link_requested`, pas une vérification distante de la visibilité. Le dataset complet, la visibilité publique des runs/artefacts, et une éventuelle Sweep native W&B doivent être confirmés avec Sanaa. Ne pas recréer inutilement les 34 runs. Le monitoring live était encore à implémenter.

Projet de Sanaa : https://wandb.ai/s-lassakeur-cole-sup-rieure-en-informatique-sidi-bel-abbes/seds-paris2024-medal-predictor

## 2. Nouveautés de cette branche

- Dix onglets : les neuf Analytics restent intacts, plus **Medal Prediction**.
- Formulaire indépendant avec choix RF/XGB, profil fictif, score, classe et seuil documenté, latence, comparaison des métriques Test et deux analyses explicatives (importance globale et sensibilité à une petite modification d'une variable). La sensibilité n'est pas causale ; les importances RF/XGB ne sont pas directement comparables.
- Les deux modèles du dépôt sont chargés une seule fois, avec vérification des SHA-256 et des catégories extraites des encodeurs entraînés. Random Forest utilise le joblib original. XGBoost utilise le préprocesseur ajusté exporté en joblib et le booster au format JSON portable, dérivés de la version originale v0 (voir correctif ci-dessous). Les `metadata.json` originaux sont absents du Git fourni ; le seuil et la variante proviennent des sorties exactes du notebook, pas d'une réoptimisation. Si les JSON originaux sont récupérés, la cohérence est vérifiée. Le code de preprocessing original est identique entre les deux modèles et est réutilisé.
- Journal local sous `runtime/inference_events.jsonl` et, sur activation explicite, W&B offline ou online. Par modèle/version : score, classe, latence, volumes, erreurs, feedback et histogramme des scores. Indicateur de changement de distribution = écart entre le taux de prédictions positives live et celui du **même modèle** sur le Test (RF 346/2223, XGB 454/2223). Ce n'est pas une mesure de baisse d'accuracy ni un test statistique formel.
- En online, création d'un run de type inference par modèle utilisé et tentative de liaison à l'artefact v0 après comparaison des octets du modèle. Si l'artefact ne peut pas être vérifié, les logs portent toujours le SHA local et indiquent que la lignée n'est pas confirmée.
- Confidentialité : aucun nom, code athlète, NOC, genre, âge exact ou discipline nominative n'est envoyé. Le journal utilise un identifiant aléatoire, les scores/classes, une tranche d'âge, le nombre d'épreuves/disciplines et le feedback facultatif. Le feedback mesure l'utilité perçue, pas la vérité terrain. Le journal et les runs sont ignorés par Git via `runtime/.gitignore`.

## 3. Installation / validation Windows

1. Rester sur la branche `integration/prediction`. Extraire ce patch à la racine du projet. Il contient seulement les nouveaux modules, `app.py`, les dépendances, les tests, ce README et un .gitignore pour runtime.
2. Dans l'environnement Conda du projet :

   ```powershell
   conda activate seds-olympics
   python -m pip install -r requirements.txt
   ```

   NumPy est épinglé à 2.1.3 (environnement d'export Sanaa, compatible avec les Analytics testées). En cas de dépendances d'autres travaux, préférer un clone de l'environnement avant installation. Ne jamais installer des variantes non vérifiées de scikit-learn pour lire les joblib.
3. Exécuter les tests sans communication réseau W&B :

   ```powershell
   $env:WANDB_MODE = "disabled"
   python test_prediction.py
   python test_integration.py
   python app.py
   ```

   Ouvrir http://127.0.0.1:7860/?__theme=light (ou le port affiché). Dans Medal Prediction, choisir `Female, FRA, 25, Swimming, 2` : Random Forest attend 0.08125, XGBoost 0.2575192451477051. Ce sont les exemples fictifs des notebooks de Sanaa. Tester aussi le feedback facultatif.
4. Vérifier W&B offline sans envoi : fermer l'application, exécuter `python test_prediction.py --offline-wandb`. Deux runs de test sont placés sous runtime/test_offline ; ne pas les synchroniser avec le projet réel.

## 4. Activer et vérifier le vrai monitoring W&B

Une fois membre autorisée du projet de Sanaa, utiliser son propre compte W&B. Ne jamais copier une clé API dans le code, Git, le chat ou une capture vidéo.

Dans le terminal du projet, authentifier le SDK avec `wandb login` (saisir la clé uniquement dans le terminal sécurisé) puis :

```powershell
$env:WANDB_ENTITY = "s-lassakeur-cole-sup-rieure-en-informatique-sidi-bel-abbes"
$env:WANDB_PROJECT = "seds-paris2024-medal-predictor"
$env:WANDB_MODE = "online"
$env:WANDB_DISABLE_CODE = "true"
$env:WANDB_DISABLE_GIT = "true"
python app.py
```

Déclencher une prédiction pour chaque modèle et un feedback de démonstration dans Gradio. Dans W&B, vérifier que deux nouveaux runs `gradio-...` sont visibles (job_type=inference). Vérifier les courbes de scores/classes, latence, taux positif, écart à la référence, histogramme et feedback, ainsi que `artifact_verified` pour la lignée. Le premier appel peut prendre plus de temps pour initialiser le suivi W&B ; la latence affichée mesure uniquement l'inférence du modèle principal. Si W&B est indisponible, l'interface continue à fonctionner et le journal local est disponible.

Fermer proprement l'app via Ctrl+C pour termin­er les runs. Remettre `$env:WANDB_MODE = "disabled"` si nécessaire. La connexion et les écritures online ne sont **pas exécutées** dans cette proposition ; elles restent à confirmer dans le compte W&B de l'équipe.

Référence : [W&B - Download and use artifacts](https://docs.wandb.ai/models/artifacts/download-and-use-an-artifact).

## 5. Tests réalisés et contributions

- Les deux modèles exacts chargés avec les versions d'export ; reproduction des deux scores des notebooks ; catégories de Train, seuils et rejet d'un NOC inconnu testés.
- Journal local, classe, score, explications et feedback (y compris prévention du doublon) testés.
- W&B offline testé avec deux runs sans envoi au serveur.
- Le précédent test Analytics fonctionne avec les versions fusionnées.
- Les tests ne démontrent pas la validité prospective du modèle, ni l'état actuel du registre ou l'accès public au projet. La mise en ligne, le dataset versionné complet si autorisé, les Sweeps natives si requises et le rapport final avec voix off restent à terminer avec l'équipe.

Répartition recommandée : Sanaa conserve le training, les métriques et les artefacts ; Anfel prend en charge la prédiction interactive, la liaison entre les modèles et Gradio et le monitoring d'inférence. Chaque membre doit comprendre et contribuer au travail ML/MLOps ainsi qu'au déploiement.

## Correctif de portabilité XGBoost sous Windows

Le chargement de la mémoire snapshot joblib XGBoost a échoué sous Windows avec `input stream corrupted`, alors que l'empreinte du fichier original est correcte. Le format snapshot n'est pas garanti portable ; le format de modèle JSON est recommandé par [la documentation XGBoost](https://xgboost.readthedocs.io/en/stable/tutorials/saving_model.html).

Le correctif contient `prediction/assets/xgb_preprocessor.joblib` (préprocesseur déjà ajusté, inchangé), `prediction/assets/xgb_booster.json` (export `save_model` du classificateur original), et la mise à jour de `prediction/medal_service.py`. Aucun réentraînement ni changement du seuil. Le joblib original reste en place pour la traçabilité W&B. Les deux nouveaux fichiers sont vérifiés par SHA-256 avant utilisation.

Les 501 profils fictifs testés avec les deux représentations ont obtenu des scores strictement identiques (différence maximale 0), y compris l'exemple exact du notebook. Le test de prédiction local passe. Le chargement Windows reste à confirmer sur le PC.
