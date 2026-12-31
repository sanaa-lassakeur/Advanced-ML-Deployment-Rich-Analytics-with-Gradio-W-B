"""Paris 2024 combined analytics and interactive ML inference."""
import gradio as gr
from analytics.anfel.data_loader import load_analytics_data
from analytics.anfel.filters import get_filter_options
from analytics.malak.statistical_analytics import load_results
from tabs.statistical_analytics import build_statistical_analytics_tabs
from tabs.medal_analytics import build_medal_analytics_tab
from tabs.geographic_analytics import build_geographic_analytics_tab
from tabs.medal_prediction import build_medal_prediction_tab


def build_app(data=None, results=None):
    if data is None:
        data = load_analytics_data()
    if results is None:
        results = load_results()
    options = get_filter_options(data)
    with gr.Blocks(title="Paris 2024 — Olympic Analytics") as demo:
        gr.Markdown("# 🏅 Paris 2024 — Olympic Analytics\nExplore participation, performance, medals, geography and AI predictions.")
        gr.Markdown("## Global Filters")
        with gr.Row():
            countries = gr.Dropdown(choices=options["countries"],value=[],multiselect=True,label="Country (NOC)")
            sports = gr.Dropdown(choices=options["sports"],value=[],multiselect=True,label="Sport")
            medals = gr.CheckboxGroup(choices=options["medal_types"],value=options["medal_types"],label="Medal Type")
        gr.Markdown("Empty country/sport = all. Medal selection affects medal analyses and athlete profiles, not general participation. Venue maps follow Sport, not Country or Medal Type.")
        filters = countries,sports,medals
        with gr.Tabs():
            build_statistical_analytics_tabs(data, results, filters)
            build_medal_analytics_tab(data, filters)
            build_geographic_analytics_tab(data, filters)
            build_medal_prediction_tab()
    return demo


if __name__ == "__main__":
    import os

    build_app().launch(
        theme=gr.themes.Soft(),
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", 7860)),
        share=False,
        show_error=False
    )