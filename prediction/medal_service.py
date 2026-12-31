"""Inference using Sanaa's two exact, previously exported pipelines.

The original metadata.json was not tracked in Git. The decision thresholds and
model characteristics below are taken from the executed notebooks and README;
valid categories are recovered from the fitted preprocessing transformers.
The model hashes bind this adapter to the supplied b01db0f snapshot.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import sys
import threading
import time

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_ROOT = ROOT / "models"
FEATURES = ["gender", "country_code", "age_2024", "disciplines", "nb_events"]
ENTITY = "s-lassakeur-cole-sup-rieure-en-informatique-sidi-bel-abbes"
PROJECT = "seds-paris2024-medal-predictor"
WARNING = ("Retrospective classification of Paris 2024 athlete records. "
           "The model score is uncalibrated and is not a guaranteed or "
           "validated forecast of future Olympic success.")
MODEL_SPECS = {
    "Random Forest": {
        "folder": "01_Random_Forest", "file": "random_forest_pipeline.joblib",
        "algorithm": "RandomForestClassifier", "variant": "base_none_p1",
        "threshold": 0.48125, "cv_ap": 0.7453, "test_ap": 0.754188,
        "roc_auc": 0.873825, "f1": 0.673712, "accuracy": 0.888889,
        "test_predicted_positive": 346, "test_n": 2223,
        "artifact": "random-forest-paris2024-presence:v0",
        "sha256": "dd6e4a3cf56ac5400fc4dd591ea4202701779b6d5898767a2b7f732df77bc394",
    },
    "XGBoost": {
        "folder": "02_XGBoost", "file": "xgboost_pipeline.joblib",
        "algorithm": "XGBClassifier", "variant": "base_balanced_p3",
        "threshold": 0.5633905529975891, "cv_ap": 0.5846, "test_ap": 0.604557,
        "roc_auc": 0.815834, "f1": 0.566474, "accuracy": 0.831309,
        "test_predicted_positive": 454, "test_n": 2223,
        "artifact": "xgboost-paris2024-presence:v0",
        "sha256": "5ae0d9acb13facf29004f1c5105a38aa7dca52d887fc34f172dd170b06a7d4bd",
    },
}
_LOAD_LOCK = threading.RLock()


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _preprocessing_module():
    """Make the custom class available under its original serialized module name."""
    source = MODEL_ROOT / MODEL_SPECS["Random Forest"]["folder"] / "ml_preprocessing.py"
    other = MODEL_ROOT / MODEL_SPECS["XGBoost"]["folder"] / "ml_preprocessing.py"
    if source.read_bytes() != other.read_bytes():
        raise RuntimeError("The two preprocessing modules differ. Review the model versions.")
    existing = sys.modules.get("ml_preprocessing")
    if existing is not None:
        if Path(existing.__file__).resolve() != source.resolve():
            raise RuntimeError("A different ml_preprocessing module is already imported.")
        return existing
    spec = importlib.util.spec_from_file_location("ml_preprocessing", source)
    module = importlib.util.module_from_spec(spec)
    sys.modules["ml_preprocessing"] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop("ml_preprocessing", None)
        raise
    return module


@dataclass
class LoadedModel:
    name: str
    pipeline: object
    countries: list
    disciplines: list
    genders: list
    path: Path
    spec: dict


@lru_cache(maxsize=2)
def load_model(name):
    if name not in MODEL_SPECS:
        raise ValueError("Unknown model.")
    spec = MODEL_SPECS[name]
    path = MODEL_ROOT / spec["folder"] / spec["file"]
    with _LOAD_LOCK:
        # Never deserialize arbitrary uploaded models. Bind loading to the
        # exact team-provided version, reviewed from the supplied repository.
        if sha256(path) != spec["sha256"]:
            raise RuntimeError(f"{name}: model checksum changed. Review new metadata before loading.")
        _preprocessing_module()
        if name == "XGBoost":
            # XGBoost memory snapshots (pickle/joblib) are not portable
            # across every Python/platform build. The exact classifier was
            # exported with save_model from the original trusted pipeline.
            # Keep the fitted preprocessing unchanged and reconstruct the
            # inference-only sklearn pipeline from the two verified files.
            from sklearn.pipeline import Pipeline
            from xgboost import XGBClassifier
            assets = ROOT / "prediction" / "assets"
            prep_path = assets / "xgb_preprocessor.joblib"
            booster_path = assets / "xgb_booster.json"
            if (sha256(prep_path) != "21e047b6cfe9e448cf777d7a7c2ba46970cfcc537d1ff717fc104e49dcddb2f6"
                or sha256(booster_path) != "f73970d54c893b6733b5252c8ad4fd724eb2a0dda55bb53492acf5c2a0b20bce"):
                raise RuntimeError("Portable XGBoost model files have changed.")
            fitted_preprocessor = joblib.load(prep_path)
            classifier = XGBClassifier(importance_type="gain", n_jobs=2)
            classifier.load_model(booster_path)
            pipe = Pipeline([("preprocessor", fitted_preprocessor), ("classifier", classifier)])
        else:
            pipe = joblib.load(path)
        if list(pipe.feature_names_in_) != FEATURES or list(pipe.classes_) != [0, 1]:
            raise RuntimeError(f"{name}: model input/output contract differs from the reference.")
        if type(pipe.named_steps["classifier"]).__name__ != spec["algorithm"]:
            raise RuntimeError(f"{name}: unexpected classifier.")
        prep = pipe.named_steps["preprocessor"]
        encoder = prep.named_transformers_["categorical"].named_steps["onehot"]
        genders, countries = [[str(v) for v in values if pd.notna(v) and v != "__MISSING__"]
                              for values in encoder.categories_]
        disciplines = [str(v) for v in prep.named_transformers_["discipline"].classes_]
        # If the original metadata is available, validate rather than silently
        # substituting the recovered threshold or known categories.
        meta_path = path.parent / "metadata.json"
        if meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if (meta.get("label_mode") != "presence" or meta.get("with_height") is not False
                or not math.isclose(float(meta["threshold"]), spec["threshold"], abs_tol=1e-12, rel_tol=0)
                or set(meta["countries"]) != set(countries) or set(meta["disciplines"]) != set(disciplines)):
                raise RuntimeError(f"{name}: original metadata differs. Review the model version.")
        return LoadedModel(name, pipe, sorted(countries), sorted(disciplines), sorted(genders), path, spec)


def _frame(model, gender, country, age, disciplines, nb_events):
    if gender not in model.genders:
        raise ValueError("Select a gender known by the training data.")
    country = str(country).strip().upper()
    if country not in model.countries:
        raise ValueError("Select a country known by the training data.")
    if not isinstance(disciplines, (list, tuple)) or not disciplines:
        raise ValueError("Select at least one discipline.")
    disciplines = list(dict.fromkeys(disciplines))
    if any(d not in model.disciplines for d in disciplines):
        raise ValueError("Select only disciplines known by the training data.")
    try:
        age, events = float(age), float(nb_events)
    except (TypeError, ValueError):
        raise ValueError("Enter a valid age and number of events.") from None
    if not math.isfinite(age) or not 0 < age <= 120:
        raise ValueError("Age must be between 0 and 120 (exclusive of zero).")
    if not math.isfinite(events) or events < 1 or not events.is_integer():
        raise ValueError("Number of events must be a positive integer.")
    if len(disciplines) > int(events):
        raise ValueError("The number of events must be at least the number of selected disciplines.")
    raw = pd.DataFrame([{"gender": gender, "country_code": country, "age_2024": age,
                         "disciplines": json.dumps(disciplines), "nb_events": int(events)}])
    return _preprocessing_module().prepare_X(raw, with_height=False)


def global_importance(model):
    names = model.pipeline.named_steps["preprocessor"].get_feature_names_out()
    values = model.pipeline.named_steps["classifier"].feature_importances_
    groups = {}
    for name, importance in zip(names, values):
        short = name.split("__", 1)[-1]
        group = ("gender" if short.startswith("gender_") else
                 "country_code" if short.startswith("country_code_") else
                 "disciplines" if short.startswith("discipline_") else short)
        groups[group] = groups.get(group, 0.0) + float(importance)
    return pd.DataFrame({"Feature group": list(groups), "Global importance": list(groups.values())}).sort_values("Global importance", ascending=False)


def predict(name, gender, country, age, disciplines, nb_events):
    model = load_model(name)
    frame = _frame(model, gender, country, age, disciplines, nb_events)
    start = time.perf_counter()
    score = float(model.pipeline.predict_proba(frame)[0,1])
    latency_ms = (time.perf_counter() - start) * 1000
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise RuntimeError("The model returned an invalid score.")
    threshold = model.spec["threshold"]
    predicted = int(score >= threshold)
    # Small, labelled one-variable perturbations for local sensitivity,
    # not a causal or SHAP analysis. These are not counted as user queries.
    comparisons = []
    for label, col, value in [
        ("Age + 1 year", "age_2024", float(age)+1),
        ("One additional event", "nb_events", int(nb_events)+1),
    ]:
        if col == "age_2024" and value > 120:
            continue
        sample = frame.copy()
        sample.loc[0, col] = value
        after = float(model.pipeline.predict_proba(sample)[0,1])
        comparisons.append([label, round(after,6), round(after-score,6)])
    return {
        "model": name, "version": model.spec["artifact"], "score": score,
        "class": predicted, "threshold": threshold, "latency_ms": latency_ms,
        "label_mode": "presence", "warning": WARNING,
        "importance": global_importance(model),
        "sensitivity": pd.DataFrame(comparisons, columns=["Hypothetical change","New score","Score change"]),
    }
