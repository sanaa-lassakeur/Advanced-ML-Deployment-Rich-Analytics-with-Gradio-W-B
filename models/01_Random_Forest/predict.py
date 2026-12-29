import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from ml_preprocessing import prepare_X

ROOT = Path(__file__).resolve().parent
META = json.loads((ROOT / "metadata.json").read_text(encoding="utf-8"))

def load_model():
    return joblib.load(ROOT / "random_forest_pipeline.joblib")

def predict_athlete(model, gender, country_code, age, disciplines, nb_events, height=None):
    if gender not in ("Female", "Male"):
        raise ValueError("Genre attendu : Female ou Male")
    country_code = str(country_code).strip().upper()
    if country_code not in META["countries"]:
        raise ValueError("NOC non connu du Train")
    if not isinstance(disciplines, (list, tuple)) or not disciplines or any(d not in META["disciplines"] for d in disciplines):
        raise ValueError("Sélectionner au moins une discipline connue")
    if not np.isfinite(float(age)) or not 0 < float(age) <= 120:
        raise ValueError("Âge invalide")
    if not np.isfinite(float(nb_events)) or float(nb_events) != int(float(nb_events)) or int(float(nb_events)) < 1:
        raise ValueError("Nombre d'épreuves invalide")
    missing = height is None or pd.isna(height) or float(height) == 0
    if not missing and (not np.isfinite(float(height)) or float(height) < 0):
        raise ValueError("Taille invalide")
    row = pd.DataFrame([dict(gender=gender, country_code=country_code,
        age_2024=float(age), disciplines=json.dumps(list(dict.fromkeys(disciplines))),
        nb_events=int(float(nb_events)), height=np.nan if missing else float(height),
        height_missing=int(missing))])
    X = prepare_X(row, with_height=META["with_height"])
    p = float(model.predict_proba(X)[0,1])
    return {"positive_probability": p, "prediction": int(p >= META["threshold"]),
            "threshold": META["threshold"], "label_mode": META["label_mode"],
            "warning": META["warning"]}
