from dash import Dash, dcc, html, Input, Output, State, ctx, no_update
from Analysis import data_modelling as dm
from Analysis import analysis_rq1 as rq1, analysis_rq2 as rq2
from Analysis import analysis_rq3 as rq3, analysis_rq4 as rq4

PROJECT_TITLE = (
    "Exploring Europe's Electricity Transition Through Interactive Geospatial, "
    "Temporal and Multivariate Visualizations."
)

app = Dash(__name__, title=PROJECT_TITLE)
data = dm.clean_data(dm.df)
countries = sorted(data.country.unique())


def charts(*ids):
    return html.Div([dcc.Graph(id=name, config={"displaylogo": False}) for name in ids],
                    className="charts")


app.layout = html.Main([
    html.Header([
        html.H1(PROJECT_TITLE),
        html.P("Compare how EU countries generate electricity, how their energy mix has changed "
               "and how it relates to carbon emissions per kilowatt-hour.")
    ]),
    html.Section([
        html.H2("Explore the data"),
        html.P("Click a country on the map or either country ranking, or drag a box around "
               "countries in the emissions scatter plot. Each selection replaces the country filter "
               "across all four sections. You can also use the country picker."),
        html.Label("Year range"),
        dcc.RangeSlider(1990, 2025, 1, value=[2015, 2025], id="years",
                        marks={y:str(y) for y in range(1990,2026,5)}, tooltip={"always_visible":True}),
        html.Label("Countries · clear the selection to show all 27", htmlFor="countries"),
        dcc.Dropdown(countries, [], multi=True, id="countries", placeholder="All EU countries"),
        html.Button("Reset countries and years", id="reset", type="button"),
        html.Div(id="scope", role="status"), html.Div(id="quality")
    ]),
    html.Section([html.H2("RQ1 — Spatial analysis"),
                  html.P("How does the share of electricity generated from renewable sources vary geographically across European countries?"),
                  dcc.RadioItems(list(dm.RQ1_SOURCES), "Renewables", inline=True, id="rq1-source"),
                  html.P("Dark blue indicates lower shares and yellow indicates higher shares on a fixed 0\u2013100% scale."),
                  html.P(id="renew-summary"), charts("map", "rank")]),
    html.Section([html.H2("RQ2 — Temporal analysis"),
                  html.P("How have renewable and fossil fuel electricity shares evolved over time, and which European countries have experienced the greatest changes?"),
                  dcc.RadioItems(["Renewables", "Fossil fuels"], "Renewables", inline=True, id="source"),
                  html.P(id="change-summary"), charts("lines", "change")]),
    html.Section([html.H2("RQ3 — Multivariate analysis"),
                  html.P("What relationship exists between renewable electricity share and electricity carbon intensity across European countries, and how has this relationship changed over time?"),
                  html.P("Drag a box around points to filter all views. For an irregular selection, "
                         "choose Lasso Select in the chart toolbar."),
                  html.Label("Year for the scatter plot"),
                  dcc.Dropdown(list(range(2021,2026)), 2025, id="focus", clearable=False),
                  html.P(id="correlation"), charts("scatter", "trend")]),
    html.Section([html.H2("RQ4 — Comparative and clustering analysis"),
                  html.P("Which European countries exhibit similar electricity generation profiles, and how can they be grouped according to their dependence on different electricity sources?"),
                  html.P("Each corner represents 100% of one source. Colour and marker shape identify "
                         "clusters. Select at least three countries to compare profiles. With three countries, only two clusters are possible."),
                  html.Label("Reference country"),
                  dcc.Dropdown(countries, "Denmark", id="reference", clearable=False),
                  html.Label("Number of clusters"),
                  dcc.Slider(2, 6, 1, value=4, id="k"),
                  html.Div(id="score"),
                  html.Div([charts("clusters", "heat"), charts("nearest")], id="cluster-body")])
])


@app.callback(
    Output("countries", "value"), Output("years", "value"),
    Input("map", "clickData"), Input("rank", "clickData"),
    Input("change", "clickData"), Input("scatter", "selectedData"),
    Input("reset", "n_clicks"), prevent_initial_call=True
)
def linked_selection(map_click, rank_click, change_click, brush, reset):
    if ctx.triggered_id == "reset":
        return [], [2015, 2025]

    # Other graphs can retain old event data after a redraw.
    event = {"map": map_click, "rank": rank_click, "change": change_click,
             "scatter": brush}.get(ctx.triggered_id)
    selected = {point["customdata"][0] for point in (event or {}).get("points", [])
                if point.get("customdata")}
    # Clearing a Plotly selection during redraw must not undo the filter.
    return sorted(selected.intersection(countries)) or no_update, no_update


@app.callback(Output("k", "max"), Output("k", "value"), Output("k", "disabled"),
              Input("countries", "value"), State("k", "value"))
def cluster_limit(selected, current):
    maximum = max(2, min(6, len(selected or countries) - 1))
    return max(3, maximum), min(current, maximum), maximum == 2


@app.callback(Output("reference","options"), Output("reference","value"),
              Input("countries","value"), State("reference","value"))
def references(selected, current):
    options = selected or countries
    return options, current if current in options else options[0]


@app.callback(Output("focus","options"), Output("focus","value"),
              Input("years","value"), State("focus","value"))
def focus_options(years, current):
    options = list(range(years[0], years[1]+1))
    return options, current if current in options else years[1]


@app.callback(Output("map", "figure"), Output("rank", "figure"), Output("renew-summary", "children"),
              Input("years", "value"), Input("countries", "value"), Input("rq1-source", "value"))
def country_shares(years, selected, source):
    frame = dm.select(data, years, selected or countries)
    ranking = dm.RQ1_EU_energy_share(frame, source)
    column = dm.RQ1_SOURCES[source]
    shares = ranking[column]

    def describe_share(value):
        names = ranking.loc[shares == value, "country"]
        label = names.iloc[0] if len(names) == 1 else f"{len(names)} countries"
        return f"{label} ({value:.1f}%)"

    if ranking.empty:
        summary = f"No {source.lower()} data available for this selection."
    elif shares.nunique() == 1:
        summary = f"{source} · {describe_share(shares.iloc[0])}"
    else:
        summary = (f"Highest share · {describe_share(shares.max())}   /   "
                   f"Lowest share · {describe_share(shares.min())}")
    missing = frame[column].isna().sum()
    if missing and not ranking.empty:
        summary += f" · Missing country-year observations: {missing}"
    return *rq1.figures(ranking, source), summary


@app.callback(Output("scope","children"), Output("lines","figure"), Output("change","figure"),
              Output("quality","children"), Output("change-summary","children"),
              Input("years","value"), Input("countries","value"), Input("source","value"))
def overview(years, selected, source):
    frame = dm.select(data, years, selected or countries)
    label = f"{frame.country.nunique()} countries · {years[0]}–{years[1]}"
    if years[0] == years[1]:
        label += " · Select multiple years to measure change."
    annual, changes = dm.RQ2_EU_energy_share(frame, dm.R if source == "Renewables" else dm.F)
    count, missing, coverage = dm.summary(frame)
    quality = f"{count} country-year records · {missing} missing measurements · {coverage:.2f}% complete across nine measures"
    a, high, b, low = dm.extremes(changes, "Change")
    change = (f"Highest change · {a} {high:+.1f} pp   /   Lowest change · {b} {low:+.1f} pp"
              if years[0] != years[1] else "Select a longer period to compare endpoints.")
    return label, *rq2.figures(annual, changes, source), quality, change


@app.callback(Output("correlation","children"), Output("scatter","figure"), Output("trend","figure"),
              Input("years","value"), Input("countries","value"), Input("focus","value"))
def relationship(years, selected, focus):
    frame = dm.select(data, years, selected or countries)
    year = focus if focus in range(years[0],years[1]+1) else years[1]
    correlations = dm.RQ3_EU_energy_share(frame)
    r = correlations.loc[correlations.year == year,"Pearson r"].iloc[0]
    note = (f"{year} · Pearson r = {r:.3f}. Correlation alone cannot establish causation."
            if dm.np.isfinite(r) else "Correlation requires at least three countries and variation in both measures.")
    return note, *rq3.figures(frame, correlations, year)


def table(frame):
    names = {dm.R:"Renewable %", dm.F:"Fossil %", dm.N:"Nuclear %", "Country_Count":"Countries"}
    frame = frame.rename(columns=names).reset_index()
    return html.Div(html.Table([
        html.Thead(html.Tr([html.Th(col) for col in frame.columns])),
        html.Tbody([html.Tr([html.Td(value) for value in row])
                    for row in frame.itertuples(index=False, name=None)])
    ]), className="table-wrap")


@app.callback(Output("score","children"), Output("cluster-body","style"),
              Output("clusters","figure"), Output("heat","figure"), Output("nearest","figure"),
              Input("years","value"), Input("countries","value"), Input("k","value"), Input("reference","value"))
def clustering(years, selected, k, reference):
    options = selected or countries
    reference = reference if reference in options else options[0]
    frame = dm.select(data, years, options)
    try:
        results = dm.RQ4_EU_energy_share(frame, *years, options, k)
    except ValueError as exc:
        return str(exc), {"display":"none"}, {}, {}, {}
    distances = results["distance_matrix"]
    nearest = dm.RQ4_similar_countries(distances, reference)
    stats = results["statistics"].rename(index={"count":"Countries", "std":"Std. deviation",
        "mean":"Mean", "min":"Minimum", "max":"Maximum", "50%":"Median"}).rename_axis("Statistic")
    summary = html.Div([
        html.H3("Statistical summary"),
        html.P(f"{len(options)} countries · {k} clusters · Silhouette score {results['silhouette_score']:.3f}"),
        html.P("Each observation is one country’s mean annual generation mix. Quartiles and standard deviations describe differences across countries."),
        table(stats),
        html.H3("Cluster averages and members"),
        table(results["cluster_summary"]),
        html.P("Cluster numbers apply to this selection. Smaller distances indicate more similar electricity mixes.")
    ])
    return (summary, {}, rq4.plot_RQ4_clusters(results["profiles"]),
            rq4.plot_RQ4_similarity(distances), rq4.plot_RQ4_similar_countries(nearest, reference))


if __name__ == "__main__":
    app.run(debug=True)
