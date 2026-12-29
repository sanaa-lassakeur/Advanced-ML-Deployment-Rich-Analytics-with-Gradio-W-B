
import pandas as pd
import plotly.express as px

from .country_analysis import empty_figure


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
# 1. Medal type distribution
# ==================================================

def calculate_medal_type_distribution(medals):

    distribution = (
        medals["medal_type"]
        .value_counts()
        .reindex(MEDAL_TYPES, fill_value=0)
        .rename_axis("medal_type")
        .reset_index(name="medal_count")
    )

    total = distribution["medal_count"].sum()

    distribution["percentage"] = (
        distribution["medal_count"] / total * 100
        if total > 0
        else 0.0
    )

    return distribution


# ==================================================
# 2. Medal type donut chart
# ==================================================

def plot_medal_type_distribution(medals):

    data = calculate_medal_type_distribution(
        medals
    )

    title = "Medal Type Distribution"

    if data["medal_count"].sum() == 0:

        return empty_figure(title)

    data = data.loc[
        data["medal_count"] > 0
    ]

    fig = px.pie(
        data,
        names="medal_type",
        values="medal_count",
        color="medal_type",
        color_discrete_map=MEDAL_COLORS,
        hole=0.55,
        title=title
    )

    fig.update_traces(
        textinfo="label+percent"
    )

    fig.add_annotation(
        text=f"{int(data['medal_count'].sum())}<br>Medals",
        x=0.5,
        y=0.5,
        showarrow=False
    )

    fig.update_layout(
        template="plotly_white",
        height=500
    )

    return fig


# ==================================================
# 3. Medals by discipline
# ==================================================

def calculate_medals_by_discipline(medals):

    data = (
        medals.groupby("discipline")
        .size()
        .reset_index(name="total_medals")
        .sort_values(
            "total_medals",
            ascending=False
        )
        .reset_index(drop=True)
    )

    total = data["total_medals"].sum()

    data["medal_share"] = (
        data["total_medals"] / total * 100
        if total > 0
        else 0.0
    )

    return data


# ==================================================
# 4. Medals by discipline bar chart
# ==================================================

def plot_medals_by_discipline(medals, top_n=15):

    data = calculate_medals_by_discipline(
        medals
    ).head(top_n)

    title = f"Top {top_n} Sports by Medal Count"

    if data.empty:

        return empty_figure(title)

    fig = px.bar(
        data,
        x="total_medals",
        y="discipline",
        orientation="h",
        color="total_medals",
        color_continuous_scale="Blues",
        text="total_medals",
        hover_data=["medal_share"],
        title=title
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    fig.update_layout(
        template="plotly_white",
        coloraxis_showscale=False,
        xaxis_title="Medals",
        yaxis_title="Sport",
        height=max(450, len(data) * 30)
    )

    return fig


# ==================================================
# 5. Medal composition by discipline
# ==================================================

def calculate_discipline_medal_types(medals):

    data = pd.crosstab(
        medals["discipline"],
        medals["medal_type"]
    )

    data = data.reindex(
        columns=MEDAL_TYPES,
        fill_value=0
    )

    data["Total"] = data[
        MEDAL_TYPES
    ].sum(axis=1)

    data = data.sort_values(
        "Total",
        ascending=False
    )

    return data.reset_index()


# ==================================================
# 6. Stacked medals by discipline
# ==================================================

def plot_stacked_discipline_medals(
    medals,
    top_n=15
):

    data = calculate_discipline_medal_types(
        medals
    ).head(top_n)

    title = "Medal Composition by Sport"

    if data.empty:

        return empty_figure(title)

    long_data = data.melt(
        id_vars=["discipline", "Total"],
        value_vars=MEDAL_TYPES,
        var_name="medal_type",
        value_name="medal_count"
    )

    fig = px.bar(
        long_data,
        x="medal_count",
        y="discipline",
        color="medal_type",
        orientation="h",
        barmode="stack",
        color_discrete_map=MEDAL_COLORS,
        category_orders={
            "medal_type": MEDAL_TYPES,
            "discipline":
                data["discipline"].tolist()
        },
        hover_data=["Total"],
        title=title
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title="Medals",
        yaxis_title="Sport",
        legend_title="Medal Type",
        height=max(450, len(data) * 30)
    )

    return fig


# ==================================================
# 7. Country x discipline matrix
# ==================================================

def calculate_country_discipline_matrix(
    medals,
    medal_type="All"
):

    if medal_type not in ["All", *MEDAL_TYPES]:

        raise ValueError("Invalid medal type")

    data = medals.copy()

    if medal_type != "All":

        data = data.loc[
            data["medal_type"].eq(medal_type)
        ]

    matrix = pd.crosstab(
        data["country_code"],
        data["discipline"]
    )

    return matrix


# ==================================================
# 8. Country x discipline heatmap
# ==================================================

def plot_country_discipline_heatmap(
    medals,
    medal_type="All",
    top_countries=15,
    top_disciplines=15
):

    matrix = calculate_country_discipline_matrix(
        medals,
        medal_type=medal_type
    )

    title = f"Country × Sport Heatmap — {medal_type}"

    if matrix.empty:

        return empty_figure(title)

    selected_countries = (
        matrix.sum(axis=1)
        .sort_values(ascending=False)
        .head(top_countries)
        .index
    )

    selected_disciplines = (
        matrix.sum(axis=0)
        .sort_values(ascending=False)
        .head(top_disciplines)
        .index
    )

    matrix = matrix.loc[
        selected_countries,
        selected_disciplines
    ]

    fig = px.imshow(
        matrix.astype(int),
        text_auto=True,
        aspect="auto",
        color_continuous_scale="Blues",
        labels={
            "x": "Sport",
            "y": "Country (NOC)",
            "color": "Medals"
        },
        title=title
    )

    fig.update_layout(
        template="plotly_white",
        height=max(500, len(matrix) * 35)
    )

    return fig
