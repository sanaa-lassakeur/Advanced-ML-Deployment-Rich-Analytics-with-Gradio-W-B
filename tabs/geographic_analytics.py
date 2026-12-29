import gradio as gr

from analytics.anfel.data_loader import load_analytics_data
from analytics.anfel.filters import (
    get_filter_options, filter_medals, filter_medallists, filter_athletes,
    recalculate_medal_standings,
)
from analytics.anfel.world_map import (
    prepare_athlete_geo_data, plot_world_medal_map, plot_world_athlete_map,
)
from analytics.anfel.venues_map import prepare_venue_map_data, plot_olympic_venues_map
from analytics.anfel.continental_analysis import (
    prepare_continental_medal_data, calculate_continental_statistics,
    plot_continental_grouped_bars, plot_country_grouped_bars,
    plot_medal_hierarchy, CONTINENT_ORDER,
)


def build_geographic_outputs(data, countries=None, sports=None, medal_types=None,
                             medal_metric='total', continent='All', medal_type='All',
                             top_n=10, athlete_metric='athlete_count', region='All',
                             discipline='All', venue_data=None):
    """Compute seven geographic outputs using shared filter semantics."""
    medals = filter_medals(data['medals'], countries, sports, medal_types)
    medallists = filter_medallists(data['medallists'], countries, sports, medal_types)
    athletes = filter_athletes(data['athletes'], countries, sports)
    standings = recalculate_medal_standings(medals, data['nocs'])
    geo = prepare_athlete_geo_data(athletes, medallists, standings, data['nocs'])
    continental = prepare_continental_medal_data(medals)
    if continent != 'All':
        continental = continental.loc[continental['continent'].eq(continent)]
    if medal_type != 'All':
        continental = continental.loc[continental['medal_type'].eq(medal_type)]
    if venue_data is None:
        venue_data = prepare_venue_map_data(data['venues'], data['schedules'], data['official_venues'])
    return (
        plot_world_medal_map(geo, metric=medal_metric),
        calculate_continental_statistics(continental),
        plot_continental_grouped_bars(continental),
        plot_country_grouped_bars(continental, continent=continent, top_n=int(top_n)),
        plot_medal_hierarchy(continental, continent=continent, medal_type=medal_type),
        plot_world_athlete_map(geo, metric=athlete_metric),
        plot_olympic_venues_map(venue_data, region=region, discipline=discipline, sports=sports),
    )


def build_geographic_analytics_tab(data=None, global_filters=None):
    """Accept the same shared components as build_medal_analytics_tab."""
    if data is None:
        data = load_analytics_data()
    options = get_filter_options(data)
    venue_data = prepare_venue_map_data(data['venues'], data['schedules'], data['official_venues'])
    continental = prepare_continental_medal_data(data['medals'])
    continents = ['All'] + [c for c in CONTINENT_ORDER if c in continental['continent'].unique()]
    with gr.Tab('Geographic Analytics'):
        gr.Markdown('# Geographic Analytics')
        if global_filters is None:
            with gr.Row():
                countries = gr.Dropdown(choices=options['countries'], value=[], multiselect=True, label='Country (NOC)')
                sports = gr.Dropdown(choices=options['sports'], value=[], multiselect=True, label='Sport')
                medal_types = gr.CheckboxGroup(choices=options['medal_types'], value=options['medal_types'], label='Medal Type')
        else:
            countries, sports, medal_types = global_filters
        initial = build_geographic_outputs(data, countries.value, sports.value, medal_types.value, venue_data=venue_data)
        with gr.Tabs():
            with gr.Tab('World Medals'):
                medal_metric = gr.Dropdown(choices=[('Total Medals','total'), ('Gold Medals','gold_medal'), ('Silver Medals','silver_medal'), ('Bronze Medals','bronze_medal')], value='total', label='Medal metric')
                medal_map = gr.Plot(value=initial[0])
                gr.Markdown('Medal counts follow all global filters. Countries with no selected medals may appear with zero. Unsupported geographic delegations remain in statistics.')
            with gr.Tab('Continental Analysis'):
                with gr.Row():
                    continent = gr.Dropdown(choices=continents, value='All', label='Continent')
                    medal_type = gr.Dropdown(choices=['All', *options['medal_types']], value='All', label='Local Medal Type')
                    top_n = gr.Slider(5, 30, value=10, step=1, label='Top Countries')
                table = gr.Dataframe(value=initial[1], interactive=False, label='Continental Medal Statistics')
                with gr.Row():
                    continental_bars = gr.Plot(value=initial[2])
                    country_bars = gr.Plot(value=initial[3])
                hierarchy = gr.Plot(value=initial[4])
                gr.Markdown('Click the sunburst to explore the medal hierarchy. Local filters intersect with global filters. Special delegations are displayed separately.')
            with gr.Tab('World Athletes'):
                athlete_metric = gr.Dropdown(choices=[('Registered Athletes','athlete_count'), ('Male Athletes','male_athletes'), ('Female Athletes','female_athletes'), ('Unique Medallists','unique_medallists')], value='athlete_count', label='Athlete metric')
                athlete_map = gr.Plot(value=initial[5])
                gr.Markdown('Registered athlete counts (including alternates) follow country and sport filters. Unique medallists follow all three global filters.')
            with gr.Tab('Olympic Venues'):
                with gr.Row():
                    region = gr.Dropdown(choices=['All','Metropolitan France','Tahiti'], value='All', label='Region')
                    discipline = gr.Dropdown(choices=['All', *options['sports']], value='All', label='Local Sport')
                venues = gr.Plot(value=initial[6])
                gr.Markdown('Venue map follows global sport and local region/sport filters. Country and medal type do not currently filter venues. Coordinates: Paris 2024 - Sites de competition.')
        with gr.Accordion('Data Sources and Limitations', open=False):
            gr.Markdown('''- Dynamic medal standings use `medals.csv` (1,044 records); `medals_total.csv` has 1,043 medals. The difference is one Indonesian bronze. Sources are unchanged.
- AIN, EOR and Kosovo are excluded from ISO-3 maps but retained in statistics; Kosovo is included in Europe.
- Unique medallists use confirmed athlete identifiers.
- Venue coordinates are computed once from complete schedules and official competition sites. Two grouped venues use mean sub-site coordinates.
- Empty country/sport selection means all; empty medal selection means no medals.
- Venue country and medal-type filtering is not implemented.''')
        inputs = [countries, sports, medal_types, medal_metric, continent, medal_type, top_n, athlete_metric, region, discipline]
        outputs = [medal_map, table, continental_bars, country_bars, hierarchy, athlete_map, venues]

        def update(*values):
            return build_geographic_outputs(data, *values, venue_data=venue_data)

        gr.on(triggers=[component.change for component in inputs], fn=update, inputs=inputs, outputs=outputs)


if __name__ == '__main__':
    with gr.Blocks() as demo:
        build_geographic_analytics_tab()
    demo.launch()
