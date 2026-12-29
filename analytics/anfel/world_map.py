
import pandas as pd
import pycountry
import plotly.express as px

from .country_analysis import (
    calculate_participation_medals,
    empty_figure
)

from .medal_kpis import get_confirmed_medallists


# ==================================================
# 1. IOC to ISO-3 mapping
# ==================================================

IOC_TO_ISO3 = {
    "ALG": "DZA",
    "ANG": "AGO",
    "ANT": "ATG",
    "ARU": "ABW",
    "ASA": "ASM",
    "BAH": "BHS",
    "BAN": "BGD",
    "BAR": "BRB",
    "BER": "BMU",
    "BHU": "BTN",
    "BIZ": "BLZ",
    "BOT": "BWA",
    "BRN": "BHR",
    "BRU": "BRN",
    "BUL": "BGR",
    "BUR": "BFA",
    "CAM": "KHM",
    "CAY": "CYM",
    "CGO": "COG",
    "CHA": "TCD",
    "CHI": "CHL",
    "CRC": "CRI",
    "CRO": "HRV",
    "DEN": "DNK",
    "ESA": "SLV",
    "FIJ": "FJI",
    "GAM": "GMB",
    "GBS": "GNB",
    "GBR": "GBR",
    "GEQ": "GNQ",
    "GER": "DEU",
    "GRE": "GRC",
    "GRN": "GRD",
    "GUA": "GTM",
    "GUI": "GIN",
    "HAI": "HTI",
    "HON": "HND",
    "INA": "IDN",
    "IRI": "IRN",
    "ISV": "VIR",
    "IVB": "VGB",
    "KSA": "SAU",
    "KUW": "KWT",
    "LAT": "LVA",
    "LBA": "LBY",
    "LES": "LSO",
    "LIB": "LBN",
    "MAD": "MDG",
    "MAS": "MYS",
    "MAW": "MWI",
    "MGL": "MNG",
    "MON": "MCO",
    "MRI": "MUS",
    "MTN": "MRT",
    "MYA": "MMR",
    "NCA": "NIC",
    "NED": "NLD",
    "NEP": "NPL",
    "NGR": "NGA",
    "NIG": "NER",
    "OMA": "OMN",
    "PAR": "PRY",
    "PHI": "PHL",
    "PLE": "PSE",
    "POR": "PRT",
    "PUR": "PRI",
    "RSA": "ZAF",
    "SAM": "WSM",
    "SEY": "SYC",
    "SGP": "SGP",
    "SKN": "KNA",
    "SLO": "SVN",
    "SOL": "SLB",
    "SRI": "LKA",
    "SUD": "SDN",
    "SUI": "CHE",
    "TAN": "TZA",
    "TGA": "TON",
    "TOG": "TGO",
    "TPE": "TWN",
    "UAE": "ARE",
    "URU": "URY",
    "VAN": "VUT",
    "VIE": "VNM",
    "VIN": "VCT",
    "ZAM": "ZMB",
    "ZIM": "ZWE"
}


NON_GEOGRAPHIC_NOCS = {
    "AIN", "EOR", "IOA", "ROC"
}

NON_STANDARD_GEOGRAPHIC_NOCS = {
    "KOS"
}


def convert_ioc_to_iso3(code):
    """Convert an Olympic NOC code into an ISO-3 code."""

    if pd.isna(code):
        return None

    code = str(code).strip().upper()

    if code in NON_GEOGRAPHIC_NOCS:
        return None

    if code in NON_STANDARD_GEOGRAPHIC_NOCS:
        return None

    iso3 = IOC_TO_ISO3.get(code, code)

    if pycountry.countries.get(alpha_3=iso3) is None:
        return None

    return iso3


# ==================================================
# 2. Geographic medal data
# ==================================================

def prepare_medal_geo_data(
    athletes, medals_total, nocs
):
    """Prepare country-level geographic medal data."""

    data = calculate_participation_medals(
        athletes,
        medals_total,
        nocs
    )

    data["iso3"] = (
        data["country_code"]
        .apply(convert_ioc_to_iso3)
        .astype("string")
    )

    def mapping_status(code, iso3):

        if code in NON_GEOGRAPHIC_NOCS:
            return "Non-geographic delegation"

        if code in NON_STANDARD_GEOGRAPHIC_NOCS:
            return "Non-standard geographic code"

        if pd.isna(iso3):
            return "Unmapped"

        if code == iso3:
            return "Direct ISO-3"

        return "Converted IOC to ISO-3"

    data["mapping_status"] = [
        mapping_status(code, iso3)
        for code, iso3 in zip(
            data["country_code"],
            data["iso3"]
        )
    ]

    return data


# ==================================================
# 3. World medal map
# ==================================================

def plot_world_medal_map(df, metric="total"):
    """Create an interactive world medal choropleth."""

    metric_labels = {
        "total": "Total medals",
        "gold_medal": "Gold medals",
        "silver_medal": "Silver medals",
        "bronze_medal": "Bronze medals"
    }

    color_scales = {
        "total": "Blues",
        "gold_medal": [
            "#FFF7D6", "#E6B800", "#926A00"
        ],
        "silver_medal": [
            "#F1F5F9", "#94A3B8", "#475569"
        ],
        "bronze_medal": [
            "#FFF1E6", "#CD7F32", "#78350F"
        ]
    }

    if metric not in metric_labels:
        raise ValueError("Invalid medal metric.")

    title = f"World Medal Map — {metric_labels[metric]}"

    data = df.loc[df["iso3"].notna()].copy()

    # Handle empty or non-mappable selections
    if data.empty:

        return empty_figure(
            title,
            "No geographically mappable countries "
            "match the selected filters."
        )

    fig = px.choropleth(
        data,
        locations="iso3",
        locationmode="ISO-3",
        color=metric,
        hover_name="country",
        hover_data={
            "iso3": False,
            "country_code": True,
            "athlete_count": True,
            "gold_medal": True,
            "silver_medal": True,
            "bronze_medal": True,
            "total": True
        },
        color_continuous_scale=color_scales[metric],
        range_color=(
            0, max(1, int(data[metric].max()))
        ),
        projection="natural earth",
        labels={
            **metric_labels,
            "country_code": "NOC",
            "athlete_count": "Registered athletes"
        },
        title=title
    )

    fig.update_geos(
        showland=True,
        landcolor="#E5E7EB",
        showocean=True,
        oceancolor="#F0F7FC",
        showcoastlines=True
    )

    excluded = df.loc[
        df["iso3"].isna(), "country_code"
    ].tolist()

    if excluded:
        fig.add_annotation(
            text=(
                "Not represented on the ISO-3 map: "
                + ", ".join(sorted(excluded))
            ),
            x=0.5,
            y=-0.06,
            xref="paper",
            yref="paper",
            showarrow=False,
            font_size=11
        )

    fig.update_layout(
        template="plotly_white",
        height=600,
        margin=dict(l=0, r=0, t=60, b=45)
    )

    return fig


# ==================================================
# 4. Geographic athlete data
# ==================================================

def prepare_athlete_geo_data(
    athletes, medallists, medals_total, nocs
):
    """Prepare athlete counts and medal data by country."""

    data = prepare_medal_geo_data(
        athletes,
        medals_total,
        nocs
    )

    gender_counts = pd.crosstab(
        athletes["country_code"],
        athletes["gender"]
    ).reindex(
        columns=["Male", "Female"],
        fill_value=0
    ).rename(
        columns={
            "Male": "male_athletes",
            "Female": "female_athletes"
        }
    ).reset_index()

    confirmed = get_confirmed_medallists(medallists)

    medallist_counts = (
        confirmed.groupby("country_code")["code_athlete"]
        .nunique()
        .reset_index(name="unique_medallists")
    )

    data = data.merge(
        gender_counts,
        on="country_code",
        how="left",
        validate="one_to_one"
    )

    data = data.merge(
        medallist_counts,
        on="country_code",
        how="left",
        validate="one_to_one"
    )

    count_columns = [
        "male_athletes",
        "female_athletes",
        "unique_medallists"
    ]

    data[count_columns] = (
        data[count_columns]
        .fillna(0)
        .astype(int)
    )

    return data


# ==================================================
# 5. World athlete map
# ==================================================

def plot_world_athlete_map(
    df, metric="athlete_count"
):
    """Create an interactive world athlete choropleth."""

    metric_labels = {
        "athlete_count": "Registered athletes",
        "male_athletes": "Male athletes",
        "female_athletes": "Female athletes",
        "unique_medallists": "Unique medallists"
    }

    color_scales = {
        "athlete_count": "Blues",
        "male_athletes": "Teal",
        "female_athletes": "Purples",
        "unique_medallists": [
            "#FFF7D6", "#E6B800", "#926A00"
        ]
    }

    if metric not in metric_labels:
        raise ValueError("Invalid athlete metric.")

    title = f"World Athlete Map — {metric_labels[metric]}"

    data = df.loc[df["iso3"].notna()].copy()

    # Handle empty or non-mappable selections
    if data.empty:

        return empty_figure(
            title,
            "No geographically mappable countries "
            "match the selected filters."
        )

    fig = px.choropleth(
        data,
        locations="iso3",
        locationmode="ISO-3",
        color=metric,
        hover_name="country",
        hover_data={
            "iso3": False,
            "country_code": True,
            "athlete_count": True,
            "male_athletes": True,
            "female_athletes": True,
            "unique_medallists": True,
            "total": True
        },
        color_continuous_scale=color_scales[metric],
        range_color=(
            0, max(1, int(data[metric].max()))
        ),
        projection="natural earth",
        labels={
            **metric_labels,
            "country_code": "NOC",
            "total": "Total medals"
        },
        title=title
    )

    fig.update_geos(
        showland=True,
        landcolor="#E5E7EB",
        showocean=True,
        oceancolor="#F0F7FC",
        showcoastlines=True
    )

    excluded = df.loc[
        df["iso3"].isna(), "country_code"
    ].tolist()

    if excluded:
        fig.add_annotation(
            text=(
                "Not represented on the ISO-3 map: "
                + ", ".join(sorted(excluded))
            ),
            x=0.5,
            y=-0.06,
            xref="paper",
            yref="paper",
            showarrow=False,
            font_size=11
        )

    fig.update_layout(
        template="plotly_white",
        height=600,
        margin=dict(l=0, r=0, t=60, b=45)
    )

    return fig
