"""Malak's statistical analytics, adapted from notebook 02 (commit f8323cc).

No notebook globals, Kaggle-only paths or side effects at import.
Shared athlete and medal filter rules come from Anfel's tested modules.
"""
from pathlib import Path
import os
import json

import pandas as pd
import plotly.express as px

from analytics.anfel.filters import (
    filter_athletes, filter_athlete_profiles, filter_confirmed_medallists,
    normalise_selection, parse_list_column,
)

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_DATE = pd.Timestamp("2024-08-11")
TEMPLATE = "plotly_white"
RESULT_COLUMNS = [
    "sport", "discipline_name", "event_code", "event_name", "participant_code",
    "participant_name", "participant_type", "participant_country_code",
    "rank", "result", "result_type", "date", "result_value",
    "result_seconds", "result_unit",
]
UNITS = {"TIME":"seconds", "POINTS":"points", "DISTANCE":"m",
         "PERCENT":"percent", "SCORE":"score", "SETS":"sets",
         "STROKES":"strokes", "WEIGHT":"kg"}


def find_results_dir(root=ROOT):
    """Prefer processed result files; support existing layout without moving data."""
    override = os.environ.get("PARIS_RESULTS_DIR")
    if override:
        p = Path(override)
        if len(list(p.glob("*.csv"))) != 45:
            raise ValueError(f"PARIS_RESULTS_DIR must contain 45 CSV files: {p}")
        return p
    candidates = [root / "data" / p for p in (
        "results_data/results", "results_data/datasets", "results_data",
        "results", "processed/results", "results_dashboard/results",
    )]
    for base in (root / "data", root / "dataset"):
        if base.exists():
            candidates.extend(p.parent for p in sorted(base.rglob("Boxing.csv")))
    candidates.extend([root / "dataset/Preprocessing_Statistique/dashboard",
                       root / "dataset/raw/results", root / "results"])
    valid = [path for path in dict.fromkeys(candidates)
             if len(list(path.glob("*.csv"))) == 45]
    # Prefer the team's cleaned numerical results when both raw and processed
    # copies are present. Do not combine sources or duplicate result records.
    for path in valid:
        sample = path / "Boxing.csv"
        if sample.is_file():
            header = pd.read_csv(sample, nrows=0).columns.str.lower()
            if {"result_value", "result_seconds", "result_unit"}.issubset(header):
                return path
    if valid:
        return valid[0]
    raise FileNotFoundError(
        "Cannot locate the 45 results CSV files. Set PARIS_RESULTS_DIR to their folder.")
    

def load_results(directory=None):
    directory = Path(directory) if directory is not None else find_results_dir()
    files = sorted(directory.glob("*.csv"))
    if len(files) != 45:
        raise ValueError(f"Expected 45 CSV files, found {len(files)} in {directory}")
    frames = []
    for path in files:
        frame = pd.read_csv(path, dtype="string", keep_default_na=False, na_values=[""])
        frame.columns = frame.columns.str.strip().str.lower()
        frame["sport"] = path.stem
        for col in RESULT_COLUMNS:
            if col not in frame:
                frame[col] = pd.NA
        frames.append(frame[RESULT_COLUMNS])
    return pd.concat(frames, ignore_index=True)


def to_seconds(value):
    if pd.isna(value):
        return None
    try:
        parts = [float(x) for x in str(value).strip().split(":")]
        if 1 <= len(parts) <= 3:
            seconds = sum(v * 60**i for i, v in enumerate(reversed(parts)))
            return seconds if seconds >= 0 else None
    except ValueError:
        pass
    return None


class StatisticalAnalytics:
    def __init__(self, data, results):
        self.data = data
        self.results = results.copy()
        self.results["sport"] = self.results["sport"].astype("string").str.strip()
        self.results["participant_country_code"] = (
            self.results["participant_country_code"].astype("string").str.strip().str.upper())
        athletes = data["athletes"].copy()
        athletes["code"] = athletes["code"].astype("string").str.strip()
        athletes = athletes.dropna(subset=["code"]).drop_duplicates("code")
        birth = pd.to_datetime(athletes["birth_date"], errors="coerce")
        athletes["age"] = ((REFERENCE_DATE - birth).dt.days / 365.2425).round(2)
        athletes["height_numeric"] = pd.to_numeric(athletes["height"], errors="coerce")
        self.athletes = athletes
        self.disciplines = athletes[["code", "gender", "disciplines"]].copy()
        self.disciplines["discipline"] = self.disciplines["disciplines"].apply(parse_list_column)
        self.disciplines = self.disciplines.explode("discipline").dropna(subset=["discipline"])
        self.disciplines = self.disciplines.drop_duplicates(["code", "discipline"])

    def filter_participation(self, countries=None, sports=None):
        return filter_athletes(self.athletes, countries, sports)

    def filter_results(self, countries=None, sports=None):
        result = self.results
        countries, sports = normalise_selection(countries), normalise_selection(sports)
        if countries:
            result = result[result["participant_country_code"].isin(countries)]
        if sports:
            result = result[result["sport"].isin(sports)]
        return result.copy()

    def profile_choices(self, countries=None, sports=None, medal_types=None):
        profiles = filter_athlete_profiles(self.athletes, self.data["medallists"],
                                           countries, sports, medal_types)
        profiles = profiles.sort_values(["name", "code"])
        return [(f"{r.name} — {r.code}", str(r.code)) for r in profiles.itertuples(index=False)]

    def athlete_profile(self, selected, countries=None, sports=None, medal_types=None):
        columns = ["Year", "Sport", "Event", "Medal"]
        if not selected:
            return pd.DataFrame({"Attribute":["Select an athlete"], "Information":[""]}), pd.DataFrame(columns=columns)
        profiles = filter_athlete_profiles(self.athletes, self.data["medallists"],
                                           countries, sports, medal_types)
        match = profiles.loc[profiles["code"].eq(str(selected))]
        if match.empty:
            return pd.DataFrame({"Attribute":["Athlete not in selected filters"], "Information":[""]}), pd.DataFrame(columns=columns)
        row = match.iloc[0]
        # Lifetime here means Paris 2024 only, not historical Olympic editions.
        all_history = filter_confirmed_medallists(self.data["medallists"])
        all_history = all_history.loc[all_history["code_athlete"].eq(str(selected))]
        all_history = all_history.drop_duplicates(["code_athlete","discipline","event","medal_type"])
        counts = all_history["medal_type"].value_counts()
        fields = {"Name":row["name"], "Country":row["country_code"],
                  "Gender":row["gender"], "Age":row["age"],
                  "Height":row["height"], "Weight":row["weight"],
                  "Coach":row.get("coach"), "Disciplines":row["disciplines"],
                  "Gold (Paris 2024)":int(counts.get("Gold Medal",0)),
                  "Silver (Paris 2024)":int(counts.get("Silver Medal",0)),
                  "Bronze (Paris 2024)":int(counts.get("Bronze Medal",0)),
                  "Total (Paris 2024)":int(counts.sum())}
        profile = pd.DataFrame({"Attribute":list(fields),
                               "Information":[str(v) if pd.notna(v) else "Not available" for v in fields.values()]})
        history = filter_confirmed_medallists(self.data["medallists"], countries, sports, medal_types)
        history = history.loc[history["code_athlete"].eq(str(selected))]
        history = history.drop_duplicates(["code_athlete","discipline","event","medal_type"])
        history = history.assign(Year=2024).rename(columns={"discipline":"Sport","event":"Event","medal_type":"Medal"})
        return profile, history[columns].reset_index(drop=True)

    def performance_data(self, r):
        d = r.copy()
        d["result_type"] = d["result_type"].astype("string").str.upper()
        d = d[d["result_type"].isin(UNITS)].copy()
        # Prefer the team's validated preprocessed numerical columns.
        numeric = pd.to_numeric(d["result_value"], errors="coerce")
        raw_numeric = pd.to_numeric(d["result"], errors="coerce")
        d["numeric_result"] = numeric.fillna(raw_numeric)
        time = d["result_type"].eq("TIME")
        d.loc[time,"numeric_result"] = pd.to_numeric(d.loc[time,"result_seconds"], errors="coerce").fillna(
            d.loc[time,"result"].apply(to_seconds))
        d["unit"] = d["result_unit"].fillna(d["result_type"].map(UNITS))
        d = d.dropna(subset=["numeric_result","event_code","event_name","unit"])
        keys = ["sport","event_code","result_type","unit"]
        d["group"] = [json.dumps(list(v), ensure_ascii=False) for v in d[keys].itertuples(index=False, name=None)]
        return d

    def performance_choices(self, countries=None, sports=None):
        d = self.performance_data(self.filter_results(countries, sports))
        groups = d.drop_duplicates("group").sort_values(["sport","event_name","result_type","unit"])
        return [(f"{r.sport} · {r.event_name} · {r.result_type} ({r.unit})", r.group)
                for r in groups.itertuples(index=False)]

    def performance_chart(self, selected, countries=None, sports=None):
        if not selected:
            return None
        d = self.performance_data(self.filter_results(countries, sports))
        d = d[d["group"].eq(selected)]
        if d.empty:
            return None
        row = d.iloc[0]
        return px.histogram(d, x="numeric_result", template=TEMPLATE,
            title=f"{row['sport']} — {row['event_name']} ({row['result_type']})",
            labels={"numeric_result":f"Result ({row['unit']})"})

    def outputs(self, countries=None, sports=None):
        """All overview, demographic, sports, country, event and result outputs."""
        a = self.filter_participation(countries, sports)
        r = self.filter_results(countries, sports)
        h = a["height_numeric"]
        h = h[h.between(100,250)]
        kpis = {
            "Registered Athletes (incl. alternates)":a["code"].nunique(),
            "Countries / NOCs":a["country_code"].nunique(),
            "Sports in results":r["sport"].nunique(),
            "Disciplines in results":r["discipline_name"].nunique(),
            "Competition Events":r["event_code"].nunique(),
            "Competition Result Records":len(r),
            "Male Athletes":a.loc[a["gender"].str.casefold().eq("male"),"code"].nunique(),
            "Female Athletes":a.loc[a["gender"].str.casefold().eq("female"),"code"].nunique(),
            "Average Age":round(a["age"].mean(),2) if a["age"].notna().any() else None,
            "Average Height (cm)":round(h.mean(),2) if not h.empty else None,
        }
        kpis = pd.DataFrame({"Indicator":list(kpis), "Value":list(kpis.values())})
        gender = a.dropna(subset=["gender"]).groupby("gender")["code"].nunique().reset_index(name="Athletes")
        pie = px.pie(gender,names="gender",values="Athletes",hole=.45,template=TEMPLATE,title="Gender Distribution") if not gender.empty else None
        if pie is not None:
            pie.update_traces(textinfo="label+percent+value")
        ages = a.dropna(subset=["age","gender"])
        violin = px.violin(ages,x="gender",y="age",color="gender",box=True,points="outliers",template=TEMPLATE,title="Age Distribution — Violin") if not ages.empty else None
        box = px.box(ages,x="gender",y="age",color="gender",template=TEMPLATE,title="Age Distribution — Box Plot") if not ages.empty else None
        d = self.disciplines[self.disciplines["code"].isin(a["code"])]
        selections = normalise_selection(sports)
        if selections:
            d=d[d["discipline"].isin(selections)]
        counts=d.groupby("discipline")["code"].nunique().nlargest(15).reset_index(name="Athletes")
        disciplines=px.bar(counts.sort_values("Athletes"),x="Athletes",y="discipline",orientation="h",template=TEMPLATE,title="Athletes by Discipline — Top 15") if not counts.empty else None
        by_gender=d[d["discipline"].isin(counts["discipline"])].groupby(["discipline","gender"])["code"].nunique().reset_index(name="Athletes")
        gender_sport=px.bar(by_gender,x="discipline",y="Athletes",color="gender",barmode="group",template=TEMPLATE,title="Gender by Discipline") if not by_gender.empty else None
        c=a.groupby("country_code")["code"].nunique().nlargest(15).reset_index(name="Athletes")
        country=px.bar(c.sort_values("Athletes"),x="Athletes",y="country_code",orientation="h",template=TEMPLATE,title="Top 15 Countries by Athlete Participation") if not c.empty else None
        t=r.assign(date=pd.to_datetime(r["date"],errors="coerce",utc=True,format="mixed").dt.floor("D")).dropna(subset=["date","sport"])
        schedule=t.groupby(["date","sport","event_name"],dropna=False).size().reset_index(name="Result_Records")
        timeline=px.scatter(schedule,x="date",y="sport",size="Result_Records",color="sport",hover_name="event_name",template=TEMPLATE,title="Competition Results Timeline") if not schedule.empty else None
        explorer=r[["sport","discipline_name","event_name","participant_name","participant_country_code","rank","result","result_type","date"]].head(500)
        ranks=pd.to_numeric(r["rank"],errors="coerce").dropna().value_counts().sort_index().rename_axis("Rank").reset_index(name="Records")
        ranking=px.bar(ranks,x="Rank",y="Records",template=TEMPLATE,title="Competition Rank Distribution") if not ranks.empty else None
        return kpis,pie,violin,box,disciplines,country,timeline,explorer,gender_sport,ranking
