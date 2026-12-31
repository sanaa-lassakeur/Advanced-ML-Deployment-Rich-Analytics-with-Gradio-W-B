"""Seven tabs adapted from Malak's notebook, within the team Blocks app."""
import gradio as gr
from analytics.malak.statistical_analytics import StatisticalAnalytics

def build_statistical_analytics_tabs(data, results, global_filters):
    analytics = StatisticalAnalytics(data, results)
    countries, sports, medals = global_filters
    initial = analytics.outputs(countries.value, sports.value)
    with gr.Tab("Overview & KPIs"):
        gr.Markdown("## General Olympic statistics\nParticipation follows Country and Sport, not medal type.")
        kpis = gr.Dataframe(value=initial[0], interactive=False)
        gender = gr.Plot(value=initial[1])
    with gr.Tab("Athlete Profiles"):
        gr.Markdown("Select an athlete. Medal history uses confirmed records in medallists.csv. Profile totals refer to all Paris 2024 medals.")
        search = gr.Dropdown(choices=analytics.profile_choices(countries.value,sports.value,medals.value),
                             value=None, label="Search athlete", filterable=True)
        p, h = analytics.athlete_profile(None)
        profile = gr.Dataframe(value=p,label="Athlete Information and Medal Statistics",interactive=False)
        history = gr.Dataframe(value=h,label="Selected Paris 2024 Medal History",interactive=False)
        gr.on(triggers=[search.change], fn=analytics.athlete_profile,
              inputs=[search,countries,sports,medals], outputs=[profile,history], api_name="athlete_profile")
        def update_profiles(c,s,m):
            p,h=analytics.athlete_profile(None,c,s,m)
            return gr.update(choices=analytics.profile_choices(c,s,m),value=None),p,h
        gr.on(triggers=[i.change for i in global_filters],fn=update_profiles,
              inputs=list(global_filters),outputs=[search,profile,history],api_name="filter_profiles")
    with gr.Tab("Demographic Analysis"):
        violin=gr.Plot(value=initial[2])
        box=gr.Plot(value=initial[3])
        gender_sport=gr.Plot(value=initial[8])
    with gr.Tab("Sports & Disciplines"):
        disciplines=gr.Plot(value=initial[4])
    with gr.Tab("Country Participation"):
        country=gr.Plot(value=initial[5])
    with gr.Tab("Event Schedule"):
        gr.Markdown("Timeline derived from available competition result records; not a complete official schedule.")
        timeline=gr.Plot(value=initial[6])
    with gr.Tab("Results Explorer"):
        gr.Markdown("First 500 result records. Select one event and measurement type to compare compatible results.")
        explorer=gr.Dataframe(value=initial[7],interactive=False)
        group=gr.Dropdown(choices=analytics.performance_choices(countries.value,sports.value),
                          value=None,label="Sport · Event · Result Type / Unit",filterable=True)
        performance=gr.Plot(label="Performance Distribution")
        ranks=gr.Plot(value=initial[9])
        def update_performance_groups(c,s):
            return gr.update(choices=analytics.performance_choices(c,s),value=None),None
        gr.on(triggers=[countries.change,sports.change],fn=update_performance_groups,
              inputs=[countries,sports],outputs=[group,performance],api_name="filter_performance_groups")
        gr.on(triggers=[group.change],fn=analytics.performance_chart,
              inputs=[group,countries,sports],outputs=performance,api_name="performance_chart")
    gr.on(triggers=[countries.change,sports.change],fn=analytics.outputs,inputs=[countries,sports],
          outputs=[kpis,gender,violin,box,disciplines,country,timeline,explorer,gender_sport,ranks],
          api_name="statistical_outputs")
    return analytics
