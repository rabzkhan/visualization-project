from dash import Dash, dcc, html, Input, Output, State
from Analysis import data_modelling as dm
from Analysis import analysis_rq1 as rq1, analysis_rq2 as rq2
from Analysis import analysis_rq3 as rq3, analysis_rq4 as rq4

app = Dash(__name__, title="European Electricity Transition Dashboard")
data = dm.clean_data(dm.df)
countries = sorted(data.country.unique())


def charts(*ids):
    return html.Div([dcc.Graph(id=name, config={"displaylogo": False}) for name in ids],
                    className="charts")


app.layout = html.Main([
    html.Header([html.Small("EU-27   /   1990–2025"), html.H1("European Electricity Transition Dashboard"),
                 html.P("Compare generation, changing energy sources and carbon intensity. "
                        "Each country and each year has equal weight in the averages.")]),
    html.Section([
        html.H2("Explore the data"),
        html.Label("Year range"),
        dcc.RangeSlider(1990, 2025, 1, value=[2021, 2025], id="years",
                        marks={y:str(y) for y in range(1990,2026,5)}, tooltip={"always_visible":True}),
        html.Label("Countries · clear the selection to show all 27"),
        dcc.Dropdown(countries, [], multi=True, id="countries", placeholder="All EU countries"),
        html.Div(id="scope"), html.Div(id="quality")
    ]),
    html.Section([html.H2("RQ1:   Where is renewable electricity most prevalent?"),
                  html.P("Mean annual share of domestic generation over the selected period."),
                  html.P(id="renew-summary"), charts("map", "rank")]),
    html.Section([html.H2("RQ2:   Which countries changed the most?"),
                  dcc.RadioItems(["Renewables", "Fossil fuels"], "Renewables", inline=True, id="source"),
                  html.P(id="change-summary"), charts("lines", "change")]),
    html.Section([html.H2("RQ3:   How does renewable share relate to carbon intensity?"),
                  html.Label("Year for the scatter plot"),
                  dcc.Dropdown(list(range(2021,2026)), 2025, id="focus", clearable=False),
                  html.P(id="correlation"), charts("scatter", "trend")]),
    html.Section([html.H2("RQ4:   Which countries have similar generation profiles?"),
                  html.Label("Reference country"),
                  dcc.Dropdown(countries, "Denmark", id="reference", clearable=False),
                  html.Label("Number of clusters"),
                  dcc.Slider(2, 6, 1, value=4, id="k"),
                  html.Div(id="score"),
                  html.Div([charts("clusters", "heat"), charts("nearest")], id="cluster-body")]),
    html.Footer([
        html.Span("Source · "),

        html.A(
            "Our World in Data Energy dataset",
            href="https://ourworldindata.org/datasets/energy/owid-energy",
            target="_blank",
            style={
                "color": "blue",
                "textDecoration": "underline",
                "fontWeight": "bold",
                "cursor": "pointer"
            }
        ),

        html.Span(" · Fixed EU-27 geography")
    ])
])


@app.callback(Output("reference","options"), Output("reference","value"),
              Input("countries","value"), State("reference","value"))
def references(selected, current):
    # Clearing the country selection brings all countries back into scope.
    options = selected or countries
    return options, current if current in options else options[0]


@app.callback(Output("focus","options"), Output("focus","value"),
              Input("years","value"), State("focus","value"))
def focus_options(years, current):
    # Keep the focus year when possible. Otherwise use the end of the new range.
    options = list(range(years[0], years[1]+1))
    return options, current if current in options else years[1]


@app.callback(Output("scope","children"), Output("map","figure"), Output("rank","figure"),
              Output("lines","figure"), Output("change","figure"),
              Output("quality","children"), Output("renew-summary","children"), Output("change-summary","children"),
              Input("years","value"), Input("countries","value"), Input("source","value"))
def overview(years, selected, source):
    # RQ1 and RQ2 share this selection so their summaries cover the same records.
    frame = dm.select(data, years, selected or countries)
    label = f"{frame.country.nunique()} countries · {years[0]}–{years[1]}"
    if years[0] == years[1]:
        label += " · Select multiple years to measure change."
    annual, changes = dm.rq2(frame, dm.R if source == "Renewables" else dm.F)
    ranking = dm.rq1(frame)
    count, missing, coverage = dm.summary(frame)
    quality = f"{count} country-year records · {missing} missing measurements · {coverage:.2f}% complete across nine measures"
    a, high, b, low = dm.extremes(ranking, dm.R)
    renew = f"Highest share · {a} {high:.1f}%   /   Lowest share · {b} {low:.1f}%"
    a, high, b, low = dm.extremes(changes, "Change")
    change = (f"Highest change · {a} {high:+.1f} pp   /   Lowest change · {b} {low:+.1f} pp"
              if years[0] != years[1] else "Select a longer period to compare endpoints.")
    return label, *rq1.figures(ranking), *rq2.figures(annual, changes, source), quality, renew, change


@app.callback(Output("correlation","children"), Output("scatter","figure"), Output("trend","figure"),
              Input("years","value"), Input("countries","value"), Input("focus","value"))
def relationship(years, selected, focus):
    frame = dm.select(data, years, selected or countries)
    year = focus if focus in range(years[0],years[1]+1) else years[1]
    correlations = dm.rq3(frame)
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
