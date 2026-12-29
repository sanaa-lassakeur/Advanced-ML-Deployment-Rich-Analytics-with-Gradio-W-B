
import gradio as gr

from analytics.anfel.data_loader import load_analytics_data
from analytics.anfel.filters import get_filter_options

from tabs.medal_analytics import build_medal_analytics_tab
from tabs.geographic_analytics import build_geographic_analytics_tab


def build_test_dashboard():

    # 1. Load data once
    data = load_analytics_data()
    options = get_filter_options(data)

    with gr.Blocks(title="Paris 2024 - Analytics Dashboard") as demo:

        gr.Markdown(
            """
            # Paris 2024 - Olympic Analytics Dashboard
            Explore Olympic medal performance and geographic statistics.
            """
        )

        # 2. Shared Global Filters
        gr.Markdown("## Global Filters")

        with gr.Row():

            countries = gr.Dropdown(
                choices=options["countries"],
                value=[],
                multiselect=True,
                label="Country (NOC)"
            )

            sports = gr.Dropdown(
                choices=options["sports"],
                value=[],
                multiselect=True,
                label="Sport"
            )

            medal_types = gr.CheckboxGroup(
                choices=options["medal_types"],
                value=options["medal_types"],
                label="Medal Type"
            )

        gr.Markdown(
            "Empty country or sport selection means all. "
            "Unchecking all medal types means no medals."
        )

        # 3. Shared components
        global_filters = (
            countries,
            sports,
            medal_types
        )

        # 4. Analytics Tabs
        with gr.Tabs():

            build_medal_analytics_tab(
                data=data,
                global_filters=global_filters
            )

            build_geographic_analytics_tab(
                data=data,
                global_filters=global_filters
            )

    return demo


if __name__ == "__main__":

    demo = build_test_dashboard()
    demo.launch()
