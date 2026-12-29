
import pandas as pd
import json


# ==================================================
# 1. Global filter configuration
# ==================================================

MEDAL_TYPES = [
    "Gold Medal",
    "Silver Medal",
    "Bronze Medal"
]


# ==================================================
# 2. Normalise filter selections
# ==================================================

def normalise_selection(selection):
    """Convert a filter selection into a list."""

    if selection is None:
        return []

    if isinstance(selection, str):
        selection = [selection]

    return [
        str(value).strip()
        for value in selection
        if value is not None
        and str(value).strip()
    ]


# ==================================================
# 3. Get available filter options
# ==================================================

def get_filter_options(data):
    """Return available global filter choices."""

    countries = (
        data["nocs"][["code", "country"]]
        .dropna()
        .drop_duplicates(subset=["code"])
        .sort_values("country")
    )

    participating_codes = set(
        data["athletes"]["country_code"].dropna()
    )

    countries = countries.loc[
        countries["code"].isin(participating_codes)
    ]

    country_choices = [
        (f"{row.country} ({row.code})", row.code)
        for row in countries.itertuples(index=False)
    ]

    sport_choices = sorted(
        data["events"]["sport"]
        .dropna()
        .unique()
        .tolist()
    )

    return {
        "countries": country_choices,
        "sports": sport_choices,
        "medal_types": MEDAL_TYPES.copy()
    }


# ==================================================
# 4. Filter medal records
# ==================================================

def filter_medal_records(
    df,
    countries=None,
    sports=None,
    medal_types=None
):
    """Filter medal records using global selections."""

    data = df.copy()

    countries = normalise_selection(countries)
    sports = normalise_selection(sports)

    # Country filter

    if countries:
        data = data.loc[
            data["country_code"].isin(countries)
        ]

    # Sport filter

    if sports:
        data = data.loc[
            data["discipline"].isin(sports)
        ]

    # Medal type filter

    if medal_types is not None:

        selected_medals = normalise_selection(
            medal_types
        )

        data = data.loc[
            data["medal_type"].isin(selected_medals)
        ]

    return data.copy()


# ==================================================
# 5. Filter medals
# ==================================================

def filter_medals(
    medals,
    countries=None,
    sports=None,
    medal_types=None
):
    """Filter detailed medal records."""

    return filter_medal_records(
        medals,
        countries=countries,
        sports=sports,
        medal_types=medal_types
    )


# ==================================================
# 6. Filter medallists
# ==================================================

def filter_medallists(
    medallists,
    countries=None,
    sports=None,
    medal_types=None
):
    """Filter athlete medal records."""

    return filter_medal_records(
        medallists,
        countries=countries,
        sports=sports,
        medal_types=medal_types
    )

# ==================================================
# 7. Parse JSON list columns
# ==================================================

def parse_list_column(value):
    """Convert a JSON list into a Python list."""

    if isinstance(value, list):
        return value

    if pd.isna(value):
        return []

    try:
        parsed = json.loads(value)

    except (json.JSONDecodeError, TypeError) as error:
        raise ValueError(
            f"Invalid JSON list: {value}"
        ) from error

    if not isinstance(parsed, list):
        raise ValueError(
            f"Expected a list, received: {value}"
        )

    return parsed


# ==================================================
# 8. Filter registered athletes
# ==================================================

def filter_athletes(
    athletes,
    countries=None,
    sports=None
):
    """Filter registered athletes by country and sport."""

    data = athletes.copy()

    countries = normalise_selection(countries)
    sports = normalise_selection(sports)

    # Country filter

    if countries:

        data = data.loc[
            data["country_code"].isin(countries)
        ]

    # Sport filter

    if sports:

        selected_sports = set(sports)

        disciplines = data["disciplines"].apply(
            parse_list_column
        )

        sport_mask = disciplines.apply(
            lambda values: bool(
                selected_sports.intersection(values)
            )
        )

        data = data.loc[sport_mask]

    return data.copy()


# ==================================================
# 9. Filter confirmed medallists
# ==================================================

def filter_confirmed_medallists(
    medallists,
    countries=None,
    sports=None,
    medal_types=None
):
    """Return filtered and confirmed athlete medal records."""

    data = filter_medallists(
        medallists,
        countries=countries,
        sports=sports,
        medal_types=medal_types
    )

    confirmed_mask = (
        data["is_medallist"]
        .str.strip()
        .str.lower()
        .eq("true")
        .fillna(False)
    )

    return data.loc[confirmed_mask].copy()


# ==================================================
# 10. Filter athlete profiles by medal selection
# ==================================================

def filter_athlete_profiles(
    athletes,
    medallists,
    countries=None,
    sports=None,
    medal_types=None
):
    """Filter athlete profiles using global selections."""

    data = filter_athletes(
        athletes,
        countries=countries,
        sports=sports
    )

    # No medal restriction

    if medal_types is None:
        return data

    selected_medals = set(
        normalise_selection(medal_types)
    )

    if selected_medals == set(MEDAL_TYPES):
        return data

    # Filter confirmed medallists

    confirmed = filter_confirmed_medallists(
        medallists,
        countries=countries,
        sports=sports,
        medal_types=medal_types
    )

    athlete_codes = (
        confirmed["code_athlete"]
        .dropna()
        .unique()
    )

    data = data.loc[
        data["code"].isin(athlete_codes)
    ]

    return data.copy()

# ==================================================
# 11. Recalculate medal standings
# ==================================================

def recalculate_medal_standings(medals, nocs):
    """Recalculate country medal totals from detailed records."""

    medal_columns = [
        "gold_medal",
        "silver_medal",
        "bronze_medal"
    ]

    # Count medals by country and medal type

    counts = pd.crosstab(
        medals["country_code"],
        medals["medal_type"]
    )

    counts = counts.reindex(
        columns=MEDAL_TYPES,
        fill_value=0
    )

    counts = counts.rename(
        columns={
            "Gold Medal": "gold_medal",
            "Silver Medal": "silver_medal",
            "Bronze Medal": "bronze_medal"
        }
    )

    counts = counts.reset_index()

    # Calculate total medals

    counts["total"] = counts[
        medal_columns
    ].sum(axis=1)

    # Add country information

    country_reference = (
        nocs[["code", "country", "country_long"]]
        .rename(columns={"code": "country_code"})
    )

    standings = counts.merge(
        country_reference,
        on="country_code",
        how="left",
        validate="one_to_one"
    )

    # Keep the same structure as medals_total.csv

    standings = standings[
        [
            "country_code",
            "country",
            "country_long",
            "gold_medal",
            "silver_medal",
            "bronze_medal",
            "total"
        ]
    ]

    # Ensure numeric columns

    for column in medal_columns + ["total"]:

        standings[column] = standings[
            column
        ].astype("Int64")

    # Sort by Olympic medal ranking

    standings = standings.sort_values(
        [
            "gold_medal",
            "silver_medal",
            "bronze_medal"
        ],
        ascending=False
    ).reset_index(drop=True)

    return standings


# ==================================================
# 12. Get filtered medal standings
# ==================================================

def get_filtered_medal_standings(
    data,
    countries=None,
    sports=None,
    medal_types=None
):
    """Return medal standings matching global filters."""

    filtered_medals = filter_medals(
        data["medals"],
        countries=countries,
        sports=sports,
        medal_types=medal_types
    )

    return recalculate_medal_standings(
        filtered_medals,
        data["nocs"]
    )

# ==================================================
# 13. Filter events
# ==================================================

def filter_events(events, sports=None):
    """Filter Olympic events by sport."""

    data = events.copy()

    sports = normalise_selection(sports)

    if sports:

        data = data.loc[
            data["sport"].isin(sports)
        ]

    return data.copy()


# ==================================================
# 14. Filter schedules
# ==================================================

def filter_schedules(schedules, sports=None):
    """Filter competition schedules by discipline."""

    data = schedules.copy()

    sports = normalise_selection(sports)

    if sports:

        data = data.loc[
            data["discipline"].isin(sports)
        ]

    return data.copy()


# ==================================================
# 15. Filter prepared Olympic venues
# ==================================================

def filter_venues(venue_map_data, sports=None):
    """Filter prepared venue data by selected sports."""

    data = venue_map_data.copy()

    sports = normalise_selection(sports)

    if sports:

        selected_sports = set(sports)

        sport_mask = data["sports_list"].apply(
            lambda values: bool(
                selected_sports.intersection(
                    parse_list_column(values)
                )
            )
        )

        data = data.loc[sport_mask]

    return data.copy()
