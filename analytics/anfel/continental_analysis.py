
import pandas as pd
import country_converter as coco
import plotly.express as px

from .world_map import convert_ioc_to_iso3
from .country_analysis import empty_figure


# ==================================================
# 1. Continent configuration
# ==================================================

CONTINENT_ORDER = [
    "Africa",
    "Europe",
    "Asia",
    "America",
    "Oceania",
    "Special Delegations",
    "Unmapped"
]

SPECIAL_DELEGATIONS = {
    "AIN", "EOR", "IOA", "ROC"
}

CONTINENT_OVERRIDES = {
    "KOS": "Europe"
}

COUNTRY_CONVERTER = coco.CountryConverter()

MEDAL_TYPES = [
    "Gold Medal",
    "Silver Medal",
    "Bronze Medal"
]

MEDAL_COLORS = {
    "Gold Medal": "#D4A017",
    "Silver Medal": "#A8B2BF",
    "Bronze Medal": "#B87333"
}


# ==================================================
# 2. Convert NOC code to continent
# ==================================================

def get_continent(country_code):
    """Convert an Olympic NOC code into a continent."""

    if pd.isna(country_code):
        return "Unmapped"

    code = str(country_code).strip().upper()

    if code in SPECIAL_DELEGATIONS:
        return "Special Delegations"

    if code in CONTINENT_OVERRIDES:
        return CONTINENT_OVERRIDES[code]

    iso3 = convert_ioc_to_iso3(code)

    if iso3 is None:
        return "Unmapped"

    continent = COUNTRY_CONVERTER.convert(
        names=iso3,
        src="ISO3",
        to="continent",
        not_found="Unmapped"
    )

    if continent not in CONTINENT_ORDER:
        return "Unmapped"

    return continent


# ==================================================
# 3. Prepare continental medal data
# ==================================================

def prepare_continental_medal_data(medals):
    """Add continent information to detailed medal data."""

    data = medals.copy()

    country_codes = (
        data["country_code"]
        .dropna()
        .unique()
    )

    continent_mapping = {
        code: get_continent(code)
        for code in country_codes
    }

    data["continent"] = (
        data["country_code"]
        .map(continent_mapping)
        .fillna("Unmapped")
    )

    return data


# ==================================================
# 4. Continental medal statistics
# ==================================================

def calculate_continental_statistics(df):
    """Calculate medal statistics by continent."""

    result = pd.crosstab(
        df["continent"],
        df["medal_type"]
    ).reindex(
        columns=MEDAL_TYPES,
        fill_value=0
    )

    result["Total"] = result[
        MEDAL_TYPES
    ].sum(axis=1)

    total = result["Total"].sum()

    result["medal_share"] = (
        result["Total"] / total * 100
        if total > 0
        else 0.0
    )

    result = (
        result.sort_values(
            "Total",
            ascending=False
        )
        .reset_index()
    )

    return result


# ==================================================
# 5. Continental grouped bar chart
# ==================================================

def plot_continental_grouped_bars(df):
    """Compare medal types across continents."""

    data = calculate_continental_statistics(df)

    title = "Medal Comparison by Continent"

    if data.empty:

        return empty_figure(title)

    long_df = data.melt(
        id_vars=["continent", "Total"],
        value_vars=MEDAL_TYPES,
        var_name="medal_type",
        value_name="medal_count"
    )

    fig = px.bar(
        long_df,
        x="continent",
        y="medal_count",
        color="medal_type",
        barmode="group",
        color_discrete_map=MEDAL_COLORS,
        category_orders={
            "continent": data["continent"].tolist(),
            "medal_type": MEDAL_TYPES
        },
        text="medal_count",
        hover_data=["Total"],
        labels={
            "continent": "Continent / Delegation",
            "medal_count": "Number of medals",
            "medal_type": "Medal type"
        },
        title=title
    )

    fig.update_traces(
        textposition="outside"
    )

    fig.update_layout(
        template="plotly_white",
        height=500,
        xaxis_tickangle=-20
    )

    fig.update_yaxes(
        rangemode="tozero"
    )

    return fig


# ==================================================
# 6. Country grouped bar chart
# ==================================================

def plot_country_grouped_bars(
    df,
    continent="All",
    top_n=10
):
    """Compare countries by medal type."""

    data = df.copy()

    if continent != "All":

        data = data.loc[
            data["continent"].eq(continent)
        ]

    title = f"Country Medal Comparison — {continent}"

    if data.empty:

        return empty_figure(title)

    counts = pd.crosstab(
        data["country"],
        data["medal_type"]
    ).reindex(
        columns=MEDAL_TYPES,
        fill_value=0
    )

    counts["Total"] = counts[
        MEDAL_TYPES
    ].sum(axis=1)

    counts = (
        counts.sort_values(
            "Total",
            ascending=False
        )
        .head(int(top_n))
        .reset_index()
    )

    if counts.empty:

        return empty_figure(title)

    long_df = counts.melt(
        id_vars=["country", "Total"],
        value_vars=MEDAL_TYPES,
        var_name="medal_type",
        value_name="medal_count"
    )

    fig = px.bar(
        long_df,
        x="country",
        y="medal_count",
        color="medal_type",
        barmode="group",
        color_discrete_map=MEDAL_COLORS,
        category_orders={
            "country": counts["country"].tolist(),
            "medal_type": MEDAL_TYPES
        },
        text="medal_count",
        hover_data=["Total"],
        labels={
            "country": "Country",
            "medal_count": "Number of medals",
            "medal_type": "Medal type"
        },
        title=title
    )

    fig.update_traces(
        textposition="outside"
    )

    fig.update_layout(
        template="plotly_white",
        height=500,
        xaxis_tickangle=-30
    )

    fig.update_yaxes(
        rangemode="tozero"
    )

    return fig


# ==================================================
# 7. Medal hierarchy
# ==================================================

def calculate_medal_hierarchy(df):
    """Aggregate medals by continent, country and sport."""

    hierarchy = (
        df.groupby(
            [
                "continent",
                "country_code",
                "country",
                "discipline"
            ],
            dropna=False
        )
        .size()
        .reset_index(name="medal_count")
    )

    return hierarchy


# ==================================================
# 8. Interactive medal hierarchy
# ==================================================

def plot_medal_hierarchy(
    df,
    continent="All",
    medal_type="All"
):
    """Create an interactive medal hierarchy sunburst."""

    if medal_type not in ["All", *MEDAL_TYPES]:

        raise ValueError("Invalid medal type.")

    data = df.copy()

    if continent != "All":

        data = data.loc[
            data["continent"].eq(continent)
        ]

    if medal_type != "All":

        data = data.loc[
            data["medal_type"].eq(medal_type)
        ]

    title = (
        f"Medal Hierarchy — "
        f"{continent} — {medal_type}"
    )

    hierarchy = calculate_medal_hierarchy(data)

    if hierarchy.empty:

        return empty_figure(title)

    fig = px.sunburst(
        hierarchy,
        path=[
            "continent",
            "country",
            "discipline"
        ],
        values="medal_count",
        color="continent",
        color_discrete_map={
            "Africa": "#D97706",
            "Europe": "#2563EB",
            "Asia": "#DC2626",
            "America": "#16A34A",
            "Oceania": "#9333EA",
            "Special Delegations": "#64748B",
            "Unmapped": "#9CA3AF"
        },
        title=title,
        labels={
            "medal_count": "Medals",
            "continent": "Continent",
            "country": "Country",
            "discipline": "Sport"
        }
    )

    fig.update_traces(
        textinfo="label+value",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Medals: %{value}<br>"
            "Share of parent: %{percentParent:.1%}"
            "<extra></extra>"
        )
    )

    fig.update_layout(
        template="plotly_white",
        height=700,
        margin=dict(
            t=60,
            l=10,
            r=10,
            b=10
        )
    )

    return fig
