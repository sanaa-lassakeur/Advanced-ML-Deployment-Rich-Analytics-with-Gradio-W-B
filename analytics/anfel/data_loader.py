
from pathlib import Path
import pandas as pd


# Project paths
ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data"

GLOBAL_DIR = DATA_DIR / "global_data" / "datasets"

EXTERNAL_DIR = DATA_DIR / "external"

OFFICIAL_VENUES_PATH = (
    EXTERNAL_DIR / "paris-2024-sites-de-competition.csv"
)


def load_global(filename):
    """Load a cleaned global Olympic dataset."""

    path = GLOBAL_DIR / filename

    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {path}"
        )

    return pd.read_csv(
        path,
        dtype="string",
        keep_default_na=False,
        na_values=[""],
        encoding="utf-8"
    )


def load_official_venues():
    """Load the official geographic venue dataset."""

    if not OFFICIAL_VENUES_PATH.is_file():
        raise FileNotFoundError(
            f"Geographic dataset not found: "
            f"{OFFICIAL_VENUES_PATH}"
        )

    df = pd.read_csv(
        OFFICIAL_VENUES_PATH,
        sep=";",
        dtype="string",
        encoding="utf-8-sig"
    )

    df.columns = df.columns.str.strip().str.lower()

    return df


def load_analytics_data():
    """Load all datasets required by Anfel's analytics."""

    datasets = {
        "athletes": load_global("athletes.csv"),
        "medals": load_global("medals.csv"),
        "medallists": load_global("medallists.csv"),
        "medals_total": load_global("medals_total.csv"),
        "nocs": load_global("nocs.csv"),
        "events": load_global("events.csv"),
        "venues": load_global("venues.csv"),
        "schedules": load_global("schedules.csv"),
        "official_venues": load_official_venues()
    }

    # Convert medal counts to numeric values
    medal_columns = [
        "gold_medal",
        "silver_medal",
        "bronze_medal",
        "total"
    ]

    for col in medal_columns:
        datasets["medals_total"][col] = pd.to_numeric(
            datasets["medals_total"][col],
            errors="raise"
        ).astype("Int64")

    return datasets
