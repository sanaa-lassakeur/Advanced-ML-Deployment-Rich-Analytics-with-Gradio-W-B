"""Smoke tests for the team's analytics app; run from the project root."""
from analytics.anfel.data_loader import load_analytics_data
from analytics.malak.statistical_analytics import load_results, StatisticalAnalytics
from tabs.medal_analytics import build_medal_outputs
from tabs.geographic_analytics import build_geographic_outputs
from app import build_app

def main():
    data = load_analytics_data()
    results = load_results()
    analytics = StatisticalAnalytics(data, results)
    assert len(results) == 21316, "Different source snapshot? Verify result records."
    assert analytics.outputs([], [])[0].iloc[0, 1] == 11113
    assert build_medal_outputs(data)[:6] == (1044, 2013, 92, 329, 330, 385)
    countries, sports, medals = ["ALG"], ["Boxing"], ["Gold Medal"]
    assert analytics.outputs(countries, sports)[0].iloc[0, 1] == 5
    assert build_medal_outputs(data, countries, sports, medals)[:2] == (1, 1)
    geography = build_geographic_outputs(data, countries, sports, medals)
    assert int(geography[1]["Total"].sum()) == 1
    assert sum(len(trace.lat) for trace in geography[6].data) == 2
    choices = analytics.profile_choices(countries, sports, medals)
    assert len(choices) == 1
    _, history = analytics.athlete_profile(choices[0][1], countries, sports, medals)
    assert len(history) == 1 and history.iloc[0]["Medal"] == "Gold Medal"
    assert analytics.profile_choices(countries, sports, []) == []
    assert analytics.outputs(["NONEXISTENT"], sports)[0].iloc[0, 1] == 0
    groups = analytics.performance_choices([], ["Swimming"])
    assert groups and analytics.performance_chart(groups[0][1], [], ["Swimming"]) is not None
    demo = build_app(data, results)
    endpoints = {d.get("api_name") for d in demo.config["dependencies"]}
    assert "statistical_outputs" in endpoints
    assert len(demo.config["dependencies"]) >= 7
    print("Integration smoke checks passed.")

if __name__ == "__main__":
    main()
