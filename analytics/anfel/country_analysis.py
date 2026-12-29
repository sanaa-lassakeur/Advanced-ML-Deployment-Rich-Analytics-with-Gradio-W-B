
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


MEDAL_COLUMNS = [
    "gold_medal",
    "silver_medal",
    "bronze_medal"
]

MEDAL_COLORS = {
    "Gold": "#D4A017",
    "Silver": "#A8B2BF",
    "Bronze": "#B87333"
}


# ==================================================
# 1. Empty figure
# ==================================================

def empty_figure(title, message="No data matches the selected filters."):

    fig = go.Figure()

    fig.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False
    )

    fig.update_layout(
        title=title,
        template="plotly_white",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        height=450
    )

    return fig


# ==================================================
# 2. Country medal ranking
# ==================================================

def get_medal_ranking(df, method="gold"):

    if method == "gold":

        sort_columns = MEDAL_COLUMNS

    elif method == "total":

        sort_columns = [
            "total",
            *MEDAL_COLUMNS
        ]

    else:

        raise ValueError(
            "method must be 'gold' or 'total'"
        )

    ranking = df.loc[df["total"] > 0].copy()

    ranking = ranking.sort_values(
        sort_columns,
        ascending=False
    ).reset_index(drop=True)

    positions = pd.Series(
        range(1, len(ranking) + 1),
        index=ranking.index,
        dtype="Int64"
    )

    ties = ranking.duplicated(
        subset=sort_columns
    )

    ranking["rank"] = (
        positions.mask(ties)
        .ffill()
        .astype("Int64")
    )

    return ranking[
        [
            "rank",
            "country_code",
            "country",
            "gold_medal",
            "silver_medal",
            "bronze_medal",
            "total"
        ]
    ]


# ==================================================
# 3. Top countries chart
# ==================================================

def plot_top_countries(df, top_n=10, method="gold"):

    ranking = get_medal_ranking(
        df,
        method=method
    ).head(top_n)

    title = f"Top {top_n} Countries — {method.title()} Ranking"

    if ranking.empty:

        return empty_figure(title)

    metric = (
        "gold_medal"
        if method == "gold"
        else "total"
    )

    fig = px.bar(
        ranking,
        x=metric,
        y="country",
        orientation="h",
        color=metric,
        color_continuous_scale="Blues",
        text=metric,
        hover_data=[
            "rank",
            "country_code",
            "gold_medal",
            "silver_medal",
            "bronze_medal",
            "total"
        ],
        title=title
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    fig.update_layout(
        template="plotly_white",
        coloraxis_showscale=False,
        xaxis_title="Medals",
        yaxis_title="Country",
        height=max(450, len(ranking) * 30)
    )

    return fig


# ==================================================
# 4. Stacked medal chart
# ==================================================

def plot_stacked_medals(df, top_n=10, method="gold"):

    ranking = get_medal_ranking(
        df,
        method=method
    ).head(top_n)

    title = f"Medal Composition — Top {top_n} Countries"

    if ranking.empty:

        return empty_figure(title)

    long_data = ranking.melt(
        id_vars=[
            "rank",
            "country_code",
            "country",
            "total"
        ],
        value_vars=MEDAL_COLUMNS,
        var_name="medal_type",
        value_name="medal_count"
    )

    long_data["medal_type"] = (
        long_data["medal_type"].map({
            "gold_medal": "Gold",
            "silver_medal": "Silver",
            "bronze_medal": "Bronze"
        })
    )

    fig = px.bar(
        long_data,
        x="medal_count",
        y="country",
        color="medal_type",
        orientation="h",
        barmode="stack",
        color_discrete_map=MEDAL_COLORS,
        category_orders={
            "country": ranking["country"].tolist(),
            "medal_type": [
                "Gold",
                "Silver",
                "Bronze"
            ]
        },
        hover_data=[
            "rank",
            "country_code",
            "total"
        ],
        title=title
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title="Medals",
        yaxis_title="Country",
        legend_title="Medal Type",
        height=max(450, len(ranking) * 30)
    )

    return fig


# ==================================================
# 5. Participation vs medals
# ==================================================

def calculate_participation_medals(
    athletes,
    medals_total,
    nocs
):

    participation = (
        athletes.groupby("country_code")["code"]
        .nunique()
        .reset_index(name="athlete_count")
    )

    medal_counts = medals_total[
        [
            "country_code",
            *MEDAL_COLUMNS,
            "total"
        ]
    ].copy()

    # Preserve countries present in either dataset

    data = participation.merge(
        medal_counts,
        on="country_code",
        how="outer",
        validate="one_to_one"
    )

    numeric_columns = [
        "athlete_count",
        *MEDAL_COLUMNS,
        "total"
    ]

    for column in numeric_columns:

        data[column] = (
            data[column]
            .fillna(0)
            .astype("Int64")
        )

    country_reference = (
        nocs[["code", "country"]]
        .rename(columns={"code": "country_code"})
    )

    data = data.merge(
        country_reference,
        on="country_code",
        how="left",
        validate="one_to_one"
    )

    data["has_medal"] = data["total"] > 0

    return data


# ==================================================
# 6. Participation scatter plot
# ==================================================

def plot_participation_vs_medals(
    df,
    metric="total",
    show_labels=False
):

    if metric not in ["total", *MEDAL_COLUMNS]:

        raise ValueError("Invalid medal metric")

    title = "Athlete Participation vs Medals"

    if df.empty:

        return empty_figure(title)

    data = df.copy()

    data["medal_status"] = data["has_medal"].map({
        True: "Medal-winning NOC",
        False: "No selected medal"
    })

    fig = px.scatter(
        data,
        x="athlete_count",
        y=metric,
        color="medal_status",
        text="country_code" if show_labels else None,
        hover_name="country",
        hover_data=[
            "country_code",
            "gold_medal",
            "silver_medal",
            "bronze_medal",
            "total"
        ],
        title=title
    )

    fig.update_traces(
        marker=dict(size=9, opacity=0.8)
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_title="Registered Athletes",
        yaxis_title=metric.replace("_", " ").title(),
        legend_title="Medal Status",
        height=500
    )

    return fig


# ==================================================
# 7. Country medal share
# ==================================================

def calculate_country_medal_share(df):

    data = get_medal_ranking(
        df,
        method="total"
    )

    total_medals = data["total"].sum()

    if total_medals > 0:

        data["medal_share"] = (
            data["total"] / total_medals * 100
        )

    else:

        data["medal_share"] = 0.0

    data["cumulative_share"] = (
        data["medal_share"].cumsum()
    )

    return data


# ==================================================
# 8. Country medal share donut
# ==================================================

def plot_medal_share_donut(df, top_n=10):

    data = calculate_country_medal_share(df)

    title = "Country Medal Share"

    if data.empty:

        return empty_figure(title)

    top = data.head(top_n)[
        ["country", "total"]
    ].copy()

    remaining_medals = int(
        data.iloc[top_n:]["total"].sum()
    )

    if remaining_medals > 0:

        other = pd.DataFrame({
            "country": ["Other NOCs"],
            "total": [remaining_medals]
        })

        top = pd.concat(
            [top, other],
            ignore_index=True
        )

    fig = px.pie(
        top,
        names="country",
        values="total",
        hole=0.55,
        color_discrete_sequence=px.colors.qualitative.Safe,
        title=title
    )

    fig.update_traces(
        textinfo="percent"
    )

    fig.add_annotation(
        text=f"{int(data['total'].sum())}<br>Medals",
        x=0.5,
        y=0.5,
        showarrow=False
    )

    fig.update_layout(
        template="plotly_white",
        height=500
    )

    return fig
