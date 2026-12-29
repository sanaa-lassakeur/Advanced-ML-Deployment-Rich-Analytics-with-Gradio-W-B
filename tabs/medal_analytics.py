import gradio as gr

from analytics.anfel.data_loader import load_analytics_data
from analytics.anfel.filters import (
    get_filter_options, filter_medals, filter_medallists,
    filter_athletes, recalculate_medal_standings,
)
from analytics.anfel.medal_kpis import calculate_medal_kpis
from analytics.anfel.country_analysis import (
    get_medal_ranking, plot_top_countries, plot_stacked_medals,
    calculate_participation_medals, plot_participation_vs_medals,
    plot_medal_share_donut,
)
from analytics.anfel.medal_statistics import (
    plot_medal_type_distribution, plot_medals_by_discipline,
    plot_stacked_discipline_medals, plot_country_discipline_heatmap,
)

KPI_FIELDS = [
    ('total_medals', 'Total Medals'),
    ('unique_medallists', 'Unique Medallists'),
    ('medal_winning_nocs', 'Medal-winning NOCs'),
    ('gold_medals', 'Gold Medals'),
    ('silver_medals', 'Silver Medals'),
    ('bronze_medals', 'Bronze Medals'),
]


def build_medal_outputs(data, countries=None, sports=None, medal_types=None,
                        method='gold', country_top_n=10, sport_top_n=15,
                        metric='total', show_labels=False, medal_type='All',
                        top_countries=15, top_disciplines=15):
    """Compute all outputs from the same filter selection."""
    medals = filter_medals(data['medals'], countries, sports, medal_types)
    medallists = filter_medallists(data['medallists'], countries, sports, medal_types)
    athletes = filter_athletes(data['athletes'], countries, sports)
    standings = recalculate_medal_standings(medals, data['nocs'])
    kpis = calculate_medal_kpis(standings, medallists)
    participation = calculate_participation_medals(athletes, standings, data['nocs'])
    leading = (
        '### Leading Country - Gold-first Ranking\n\n'
        f"**{kpis['leading_country']}**\n\n"
        f"Selected medals: **{kpis['leading_country_medals']}**\n\n"
        f"Share of selected medals: **{kpis['leading_country_medal_share']}%**"
    )
    country_top_n, sport_top_n = int(country_top_n), int(sport_top_n)
    return (
        *(kpis[key] for key, _ in KPI_FIELDS), leading,
        get_medal_ranking(standings, method).head(country_top_n),
        plot_top_countries(standings, country_top_n, method),
        plot_stacked_medals(standings, country_top_n, method),
        plot_medal_share_donut(standings, country_top_n),
        plot_medal_type_distribution(medals),
        plot_medals_by_discipline(medals, sport_top_n),
        plot_stacked_discipline_medals(medals, sport_top_n),
        plot_participation_vs_medals(participation, metric, show_labels),
        plot_country_discipline_heatmap(
            medals, medal_type=medal_type,
            top_countries=int(top_countries), top_disciplines=int(top_disciplines)),
    )


def build_medal_analytics_tab(data=None, global_filters=None):
    """Use shared Gradio components or create local test controls.

    global_filters: tuple (country dropdown, sport dropdown, medal checkbox group).
    Empty country/sport selection means all; empty medal selection means none.
    """
    if data is None:
        data = load_analytics_data()
    options = get_filter_options(data)
    with gr.Tab('Medal Analytics'):
        gr.Markdown('# Paris 2024 - Medal Analytics')
        if global_filters is None:
            with gr.Row():
                countries = gr.Dropdown(choices=options['countries'], value=[],
                                        multiselect=True, label='Country (NOC)')
                sports = gr.Dropdown(choices=options['sports'], value=[],
                                     multiselect=True, label='Sport')
                medal_types = gr.CheckboxGroup(choices=options['medal_types'],
                    value=options['medal_types'], label='Medal Type')
        else:
            countries, sports, medal_types = global_filters
        initial = build_medal_outputs(data, countries.value, sports.value, medal_types.value)
        gr.Markdown('## Key Performance Indicators')
        kpi_components = []
        for start in (0, 3):
            with gr.Row():
                for i in range(start, start + 3):
                    kpi_components.append(gr.Number(value=initial[i],
                        label=KPI_FIELDS[i][1], interactive=False))
        leading = gr.Markdown(initial[6])
        with gr.Tabs():
            with gr.Tab('Country Ranking'):
                with gr.Row():
                    method = gr.Dropdown(choices=[('Gold-first ranking', 'gold'),
                        ('Total medals', 'total')], value='gold', label='Ranking Method')
                    country_top_n = gr.Slider(5, 30, value=10, step=5, label='Number of Countries')
                ranking = gr.Dataframe(value=initial[7], interactive=False, label='Country Medal Ranking')
                with gr.Row():
                    country_bar = gr.Plot(value=initial[8])
                    country_stacked = gr.Plot(value=initial[9])
                country_share = gr.Plot(value=initial[10])
                gr.Markdown('The medal share chart ranks countries by total selected medals.')
            with gr.Tab('Medals by Sport'):
                sport_top_n = gr.Slider(5, 45, value=15, step=5, label='Number of Disciplines')
                distribution = gr.Plot(value=initial[11])
                with gr.Row():
                    sport_bar = gr.Plot(value=initial[12])
                    sport_stacked = gr.Plot(value=initial[13])
            with gr.Tab('Participation vs Medals'):
                with gr.Row():
                    metric = gr.Dropdown(choices=[('Total medals', 'total'),
                        ('Gold medals', 'gold_medal'), ('Silver medals', 'silver_medal'),
                        ('Bronze medals', 'bronze_medal')], value='total', label='Medal Metric')
                    show_labels = gr.Checkbox(value=False, label='Show NOC Codes')
                participation_plot = gr.Plot(value=initial[14])
                gr.Markdown('Registered athletes and alternates are filtered by country and sport, '
                    'not medal type. Medal counts follow all global filters. Association does not imply causation.')
            with gr.Tab('Country x Sport Heatmap'):
                with gr.Row():
                    medal_type = gr.Dropdown(choices=['All', *options['medal_types']],
                        value='All', label='Local Medal Type')
                    top_countries = gr.Slider(5, 30, value=15, step=5, label='Number of Countries')
                    top_disciplines = gr.Slider(5, 45, value=15, step=5, label='Number of Disciplines')
                heatmap = gr.Plot(value=initial[15])
        with gr.Accordion('Data Sources and Limitations', open=False):
            gr.Markdown('''- All medal counts and dynamic standings use `medals.csv` (1,044 records).
- `medals_total.csv` contains 1,043 medals; Indonesia differs by one bronze. Original sources are unchanged.
- Unique medallists use confirmed athlete identifiers in `medallists.csv`.
- Heatmap zero means no recorded selected medal, not necessarily no participation.
- Empty country/sport selection means all; deselecting all medal types means no medals.
- Local medal filters intersect with global medal filters.''')
        inputs = [countries, sports, medal_types, method, country_top_n, sport_top_n,
                  metric, show_labels, medal_type, top_countries, top_disciplines]
        outputs = [*kpi_components, leading, ranking, country_bar, country_stacked,
                   country_share, distribution, sport_bar, sport_stacked, participation_plot, heatmap]

        def update(*values):
            return build_medal_outputs(data, *values)

        gr.on(triggers=[component.change for component in inputs],
              fn=update, inputs=inputs, outputs=outputs)


if __name__ == '__main__':
    with gr.Blocks() as demo:
        build_medal_analytics_tab()
    demo.launch()
