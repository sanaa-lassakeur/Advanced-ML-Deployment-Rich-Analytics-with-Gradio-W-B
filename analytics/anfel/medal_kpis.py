
# ==================================================
# Medal KPIs
# Compatible with global filters
# ==================================================


def get_confirmed_medallists(medallists):
    """Return confirmed athlete medal records."""

    mask = (
        medallists["is_medallist"]
        .str.strip()
        .str.lower()
        .eq("true")
        .fillna(False)
    )

    return medallists.loc[mask].copy()


def calculate_medal_kpis(medals_total, medallists):
    """Calculate medal KPIs from filtered datasets."""

    # ==================================================
    # 1. Medal counts
    # ==================================================

    total_medals = int(
        medals_total["total"].sum()
    )

    total_gold = int(
        medals_total["gold_medal"].sum()
    )

    total_silver = int(
        medals_total["silver_medal"].sum()
    )

    total_bronze = int(
        medals_total["bronze_medal"].sum()
    )

    # ==================================================
    # 2. Medal-winning countries
    # ==================================================

    winning_countries = medals_total.loc[
        medals_total["total"] > 0
    ]

    medal_winning_nocs = int(
        winning_countries["country_code"].nunique()
    )

    # ==================================================
    # 3. Unique confirmed medallists
    # ==================================================

    confirmed_medallists = get_confirmed_medallists(
        medallists
    )

    unique_medallists = int(
        confirmed_medallists["code_athlete"].nunique()
    )

    # ==================================================
    # 4. Leading country
    # ==================================================

    if winning_countries.empty:

        leading_country = "N/A"
        leading_country_code = None
        leading_country_medals = 0
        leading_country_medal_share = 0.0

    else:

        ranking = winning_countries.sort_values(
            [
                "gold_medal",
                "silver_medal",
                "bronze_medal"
            ],
            ascending=False
        )

        leader = ranking.iloc[0]

        leading_country = str(
            leader["country"]
        )

        leading_country_code = str(
            leader["country_code"]
        )

        leading_country_medals = int(
            leader["total"]
        )

        leading_country_medal_share = (
            round(
                leading_country_medals
                / total_medals * 100,
                2
            )
            if total_medals > 0
            else 0.0
        )

    # ==================================================
    # 5. Return KPIs
    # ==================================================

    return {
        "total_medals": total_medals,
        "gold_medals": total_gold,
        "silver_medals": total_silver,
        "bronze_medals": total_bronze,
        "unique_medallists": unique_medallists,
        "medal_winning_nocs": medal_winning_nocs,
        "leading_country": leading_country,
        "leading_country_code": leading_country_code,
        "leading_country_medals": leading_country_medals,
        "leading_country_medal_share":
            leading_country_medal_share
    }
