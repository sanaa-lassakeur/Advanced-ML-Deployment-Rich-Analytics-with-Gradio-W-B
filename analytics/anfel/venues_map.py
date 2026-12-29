import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .filters import filter_venues


# ==================================================
# 1. Standardisation dictionaries
# ==================================================

DISCIPLINE_ALIASES = {
    "Trampoline": "Trampoline Gymnastics"
}


VENUE_ALIASES = {
    "BMX Stadium":
        "Saint-Quentin-en-Yvelines BMX Stadium",

    "Champ-de-Mars Arena":
        "Champ de Mars Arena",

    "Chateauroux Shooting Ctr":
        "Chateauroux Shooting Centre",

    "La Chapelle Arena":
        "Porte de La Chapelle Arena",

    "La Concorde 1": "La Concorde",
    "La Concorde 2": "La Concorde",
    "La Concorde 3": "La Concorde",
    "La Concorde 4": "La Concorde",

    "Le Bourget Climbing Venue":
        "Le Bourget Sport Climbing Venue",

    "Le Golf National":
        "Golf National",

    "National Velodrome":
        "Saint-Quentin-en-Yvelines Velodrome",

    "Nautical St - Flat water":
        "Vaires-sur-Marne Nautical Stadium",

    "Nautical St - White water":
        "Vaires-sur-Marne Nautical Stadium",

    "Roland-Garros Stadium":
        "Stade Roland-Garros",

    "South Paris Arena 1":
        "South Paris Arena",

    "South Paris Arena 4":
        "South Paris Arena",

    "South Paris Arena 6":
        "South Paris Arena"
}


# ==================================================
# 2. Prepare venue reference data
# ==================================================

def prepare_venues(venues):
    """Prepare Olympic venue names and disciplines."""

    data = venues.copy()

    data["sports_list"] = data["sports"].apply(
        json.loads
    )

    data["sports_list"] = data["sports_list"].apply(
        lambda sports: [
            DISCIPLINE_ALIASES.get(sport, sport)
            for sport in sports
        ]
    )

    data["sport_count"] = (
        data["sports_list"].apply(len)
    )

    return data


# ==================================================
# 3. Standardise schedule venue names
# ==================================================

def prepare_schedules(schedules):
    """Standardise venue names in the schedule dataset."""

    data = schedules.copy()

    data["standard_venue"] = (
        data["venue"]
        .str.strip()
        .replace(VENUE_ALIASES)
    )

    return data


# ==================================================
# 4. Prepare official geographic coordinates
# ==================================================

def prepare_official_coordinates(official_venues):
    """Select Olympic sites and convert coordinates."""

    data = official_venues.loc[
        official_venues["category_id"] == "venue-olympic"
    ].copy()

    data["code_site"] = (
        data["code_site"]
        .str.strip()
        .str.upper()
    )

    for col in ["latitude", "longitude"]:

        data[col] = pd.to_numeric(
            data[col]
            .str.strip()
            .str.replace(",", ".", regex=False),
            errors="raise"
        )

    return data


# ==================================================
# 5. Associate venues with geographic coordinates
# ==================================================

def calculate_venue_coordinates(
    schedules, official_venues
):
    """Match reference venues with official coordinates."""

    schedules_data = prepare_schedules(schedules)

    official_data = prepare_official_coordinates(
        official_venues
    )

    venue_code_mapping = (
        schedules_data[
            ["standard_venue", "venue_code"]
        ]
        .dropna()
        .drop_duplicates()
        .rename(columns={
            "standard_venue": "venue",
            "venue_code": "code_site"
        })
        .reset_index(drop=True)
    )

    venue_geo_details = venue_code_mapping.merge(
        official_data[
            [
                "code_site",
                "nom_site",
                "latitude",
                "longitude"
            ]
        ],
        on="code_site",
        how="left",
        validate="one_to_one"
    )

    if venue_geo_details[
        ["latitude", "longitude"]
    ].isna().any().any():

        raise ValueError(
            "Some schedule venue codes have no coordinates."
        )

    # Aggregate coordinates for multi-site venues.
    # La Concorde has a dedicated official location.

    venue_geo_final = (
        venue_geo_details.loc[
            venue_geo_details["venue"] != "La Concorde"
        ]
        .groupby("venue", as_index=False)
        .agg(
            latitude=("latitude", "mean"),
            longitude=("longitude", "mean"),
            source_site_count=("code_site", "nunique")
        )
    )

    venue_geo_final["coordinate_method"] = np.where(
        venue_geo_final["source_site_count"] > 1,
        "Mean of official sub-site coordinates",
        "Direct official coordinates"
    )

    # Additional official reference locations

    additional_venues = {
        "LCO": "La Concorde",
        "HDV": "Hôtel de Ville"
    }

    additional_geo = official_data.loc[
        official_data["code_site"].isin(
            additional_venues
        ),
        ["code_site", "latitude", "longitude"]
    ].copy()

    additional_geo["venue"] = (
        additional_geo["code_site"]
        .map(additional_venues)
    )

    additional_geo["source_site_count"] = 1

    additional_geo["coordinate_method"] = (
        "Direct official coordinates"
    )

    venue_geo_final = pd.concat(
        [
            venue_geo_final,
            additional_geo.drop(columns="code_site")
        ],
        ignore_index=True
    )

    return venue_geo_final


# ==================================================
# 6. Prepare final map dataset
# ==================================================

def prepare_venue_map_data(
    venues, schedules, official_venues
):
    """Build the final geographic venue dataset."""

    venues_data = prepare_venues(venues)

    coordinates = calculate_venue_coordinates(
        schedules,
        official_venues
    )

    data = venues_data.merge(
        coordinates,
        on="venue",
        how="left",
        validate="one_to_one"
    )

    data["region"] = np.where(
        data["tag"] == "teahupo-o-tahiti",
        "Tahiti",
        "Metropolitan France"
    )

    data["coordinate_source"] = (
        "Paris 2024 - Sites de competition"
    )

    data["sports_display"] = data["sports_list"].apply(
        lambda sports: ", ".join(sports)
    )

    # Validate geographic coordinates

    if data[
        ["latitude", "longitude"]
    ].isna().any().any():

        raise ValueError(
            "Some reference venues have no coordinates."
        )

    if not data["latitude"].between(-90, 90).all():

        raise ValueError("Invalid latitude values.")

    if not data["longitude"].between(-180, 180).all():

        raise ValueError("Invalid longitude values.")

    return data


# ==================================================
# 7. Olympic venues map
# ==================================================

def plot_olympic_venues_map(
    df,
    region="All",
    discipline="All",
    sports=None
):
    """Create a filterable Olympic venues map."""

    valid_regions = [
        "All",
        "Metropolitan France",
        "Tahiti"
    ]

    if region not in valid_regions:
        raise ValueError("Invalid region.")

    data = df.copy()

    # Global sport filter (multi-select)
    data = filter_venues(data, sports=sports)

    # Region filter

    if region != "All":

        data = data.loc[
            data["region"] == region
        ].copy()

    # Discipline filter

    if discipline != "All":

        data = data.loc[
            data["sports_list"].apply(
                lambda sports: discipline in sports
            )
        ].copy()

    # Empty selection

    if data.empty:

        fig = go.Figure()

        fig.add_annotation(
            text="No venues match the selected filters.",
            x=0.5,
            y=0.5,
            showarrow=False
        )

        fig.update_layout(
            template="plotly_white",
            height=600,
            xaxis_visible=False,
            yaxis_visible=False
        )

        return fig

    # Identify venues sharing the same coordinates

    data["venues_at_location"] = (
        data.groupby(
            ["latitude", "longitude"]
        )["venue"]
        .transform(
            lambda names: ", ".join(names)
        )
    )

    # Map settings

    if region == "Metropolitan France":

        center = {
            "lat": 46.6,
            "lon": 2.5
        }

        zoom = 4

    elif region == "Tahiti":

        center = {
            "lat": -17.86693,
            "lon": -149.25208
        }

        zoom = 9

    else:

        center = {
            "lat": 15,
            "lon": -70
        }

        zoom = 0.5

    # Create map

    fig = px.scatter_map(
        data,
        lat="latitude",
        lon="longitude",
        color="region",
        hover_name="venue",
        hover_data={
            "latitude": False,
            "longitude": False,
            "sports_display": True,
            "sport_count": True,
            "coordinate_method": True,
            "venues_at_location": True,
            "region": True
        },
        labels={
            "sports_display": "Disciplines",
            "sport_count": "Number of disciplines",
            "coordinate_method": "Coordinate method",
            "venues_at_location": "Venues at location",
            "region": "Region"
        },
        map_style="carto-positron",
        center=center,
        zoom=zoom,
        title=f"Olympic Venues — {len(data)} venues",
        height=600
    )

    fig.update_traces(
        marker=dict(
            size=12,
            opacity=0.85
        )
    )

    fig.update_layout(
        template="plotly_white",
        margin=dict(
            l=0,
            r=0,
            t=60,
            b=0
        )
    )

    return fig
