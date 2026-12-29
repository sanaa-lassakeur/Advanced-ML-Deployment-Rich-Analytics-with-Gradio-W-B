# Paris 2024 — Medal and Geographic Analytics

## 1. Overview

This module provides interactive medal and geographic analytics for the Paris 2024 Olympic Games using Python, Pandas, Plotly and Gradio.

**Contributor:** Anfel Benzaamia

The module includes two interactive dashboards:

- Medal Analytics
- Geographic Analytics

Both dashboards support shared global filters and can be integrated into the main team application.

## 2. Project Structure

```text
analytics/
├── __init__.py
└── anfel/
    ├── __init__.py
    ├── README.md
    ├── data_loader.py
    ├── filters.py
    ├── medal_kpis.py
    ├── country_analysis.py
    ├── medal_statistics.py
    ├── world_map.py
    ├── continental_analysis.py
    ├── venues_map.py
    └── test_dashboard.py

tabs/
├── medal_analytics.py
└── geographic_analytics.py

notebooks/
└── 03_Data_Analytics/
    └── 01-anfel-medal-geographic-analytics.ipynb
```

## 3. Features

### Medal Analytics

- Interactive medal KPIs.
- Unique medallist counts.
- Country rankings by gold-first ranking or total medals.
- Stacked medal distribution by country.
- Country medal share.
- Medal distribution by type.
- Medal statistics by sport.
- Athlete participation versus medal performance.
- Country × Sport medal heatmap.

### Geographic Analytics

- Interactive world medal choropleth.
- Continental medal statistics.
- Grouped medal comparison charts.
- Interactive medal hierarchy using a Sunburst chart.
- World athlete participation map.
- Male and female athlete distributions.
- Unique medallist map.
- Interactive Olympic competition venue map.

## 4. Module Responsibilities

| Module | Responsibility |
|---|---|
| `data_loader.py` | Load and validate required data files |
| `filters.py` | Shared filtering and dynamic medal standings |
| `medal_kpis.py` | Medal performance indicators |
| `country_analysis.py` | Rankings, participation and medal share |
| `medal_statistics.py` | Sport statistics and medal distributions |
| `world_map.py` | IOC-to-ISO mapping and world choropleths |
| `continental_analysis.py` | Continental statistics and medal hierarchy |
| `venues_map.py` | Venue coordinates and interactive maps |
| `test_dashboard.py` | Independent integration test dashboard |

## 5. Data Sources

The analytics modules use the cleaned Paris 2024 datasets prepared during the preprocessing phase.

Required directory structure:

```text
data/
├── global_data/
│   └── datasets/
│       ├── athletes.csv
│       ├── medals.csv
│       ├── medallists.csv
│       ├── medals_total.csv
│       ├── nocs.csv
│       ├── events.csv
│       ├── venues.csv
│       └── schedules.csv
└── external/
    └── paris-2024-sites-de-competition.csv
```

The external venue coordinate dataset is available from:

https://www.data.gouv.fr/datasets/paris-2024-sites-de-competition

The coordinate file must be placed in `data/external/` using the filename specified above.

Data files are excluded from Git by the project's existing `.gitignore` configuration and must be provided separately.

## 6. Environment and Dependencies

Development and testing environment:

- Python 3.12
- Conda
- Windows
- Visual Studio Code

Tested package versions:

```text
pandas==2.3.3
numpy==2.6.0
plotly==7.3.0
gradio==6.34.0
pycountry==26.2.16
country_converter==1.4
nbformat==5.11.1
```

Create a dedicated environment if required:

```bash
conda create -n seds-olympics python=3.12 -y
conda activate seds-olympics
```

Install the dependencies:

```bash
pip install pandas==2.3.3 numpy==2.6.0 plotly==7.3.0 gradio==6.34.0 pycountry==26.2.16 country_converter==1.4 nbformat==5.11.1
```

These versions describe the tested local environment. The final shared requirements file should be coordinated with the other team members.

## 7. Global Filters

The dashboards share three global filters:

| Filter | Component | Behaviour |
|---|---|---|
| Country (NOC) | Multi-select dropdown | Empty selection means all countries |
| Sport | Multi-select dropdown | Empty selection means all sports |
| Medal Type | Checkbox group | Empty selection means no medals |

Selections within the same filter are combined using OR logic. Different filter dimensions are combined using AND logic.

Local filters further restrict the corresponding visualisations.

Registered athlete counts remain independent of medal type selection to preserve the participation denominator. Unique medallist counts respond to medal type selection.

The Olympic venue map currently responds to the global Sport filter and its local region and sport filters. Country and Medal Type are not currently applied to venue locations.

## 8. Running the Application

Run all commands from the repository root.

### Medal Analytics

```bash
python -m tabs.medal_analytics
```

### Geographic Analytics

```bash
python -m tabs.geographic_analytics
```

### Combined Analytics Dashboard

```bash
python -m analytics.anfel.test_dashboard
```

Open the local URL displayed in the terminal, normally:

http://127.0.0.1:7860

The combined dashboard is intended for independent integration testing before integration into the main team application.

## 9. Integration into the Main Application

Both tab builders accept the same interface:

```python
build_medal_analytics_tab(
    data=data,
    global_filters=global_filters
)

build_geographic_analytics_tab(
    data=data,
    global_filters=global_filters
)
```

The shared filters must be provided as a tuple of Gradio components:

```python
global_filters = (
    countries,
    sports,
    medal_types
)
```

The datasets should be loaded once and passed to both tab builders.

This avoids duplicate data loading and duplicate global filter controls.

## 10. Validation

A total of 79 functional checks were successfully executed during development using the local datasets.

Validation covered:

- Data loading and filtering.
- Dynamic medal standings.
- Medal KPIs and country rankings.
- Medal distributions and sport statistics.
- Empty selections.
- IOC-to-ISO geographic mapping.
- World medal and athlete maps.
- Continental statistics and medal hierarchy.
- Venue coordinates and sport filters.
- Combined global and local filters.
- Dashboard output generation.

These checks were executed interactively during development and are not yet packaged as a complete automated test suite.

### Reference Results

| Indicator | Value |
|---|---:|
| Registered athletes | 11,113 |
| Male athletes | 5,658 |
| Female athletes | 5,455 |
| Participating NOCs | 206 |
| Sports | 45 |
| Olympic events | 329 |
| Detailed medal records | 1,044 |
| Gold medals | 329 |
| Silver medals | 330 |
| Bronze medals | 385 |
| Unique confirmed medallists | 2,013 |
| Medal-winning NOCs | 92 |
| Geographically mapped NOCs | 203 |
| Competition venues | 35 |

### Combined Filter Validation

For the selection Algeria + Boxing + Gold Medal:

| Indicator | Expected and observed value |
|---|---:|
| Total medals | 1 |
| Unique medallists | 1 |
| Gold medals | 1 |
| Silver medals | 0 |
| Bronze medals | 0 |
| Registered athletes | 5 |
| African medals | 1 |
| Boxing venues | 2 |

This combined scenario was also verified visually in the integrated Gradio dashboard.

## 11. Data Quality and Limitations

- The detailed medal dataset contains 1,044 records, while the original country medal standings contain 1,043 medals. The difference concerns one Indonesian bronze medal.
- Dynamic medal standings are recalculated from `medals.csv` to maintain consistency across the dashboards.
- Original source data has not been modified to resolve the discrepancy.
- Unique medallists are counted using distinct confirmed athlete identifiers.
- Registered athlete counts include alternate athletes.
- Athlete participation and medal performance associations do not imply causation.
- AIN, EOR and Kosovo are excluded from the ISO-3 choropleths but retained in applicable statistical summaries.
- Kosovo is included in Europe for continental analysis.
- Special delegations are reported separately in continental statistics.
- The continental classification groups North and South America under America.
- A complete semantic review of all IOC-to-ISO mappings remains pending.
- Venue coordinates are sourced from the external Paris 2024 competition sites dataset.
- Two grouped competition venues use mean sub-site coordinates.
- Venue city names are not independently verified.
- Country and Medal Type filtering of venues remains outside the current implementation.
- Full visual regression testing and deployment testing remain pending.

## 12. Integration Status

The medal and geographic analytics modules are implemented and functionally tested.

The independent combined Gradio dashboard has been launched successfully, and the combined filter scenario has been visually verified.

Integration into the final team application, shared dependency management, deployment, machine learning and W&B tracking are separate project stages.

The main team application and shared requirements file have not been modified by this module.