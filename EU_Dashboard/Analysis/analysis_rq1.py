import plotly.express as px

from .data_modelling import RQ1_SOURCES


_LAYOUT = {"template": "plotly_white", "height": 600}


def _share_colours(data, column):
    # Scale the colours to the current selection so its extremes stand out.
    shares = data[column]
    low, high = shares.min(), shares.max()
    if low < high:
        return dict(range_color=(low, high), color_continuous_scale="RdYlGn")
    return dict(range_color=(0, 100), color_continuous_scale=["#fee08b", "#fee08b"])


def plot_RQ1_renewable_map(data, source="Renewables"):
    column = RQ1_SOURCES[source]
    country_map = px.choropleth(
        data,
        locations="iso_code",
        color=column,
        hover_name="country",
        scope="europe",
        **_share_colours(data, column),
        labels={column: f"{source} (%)"},
        title=f"{source} · Mean annual share"
    )

    country_map.update_traces(
        hovertemplate="<b>%{hovertext}</b><br>" + source + ": %{z:.1f}%<extra></extra>"
    )
    country_map.update_coloraxes(showscale=data[column].nunique() > 1)
    country_map.update_geos(
        lataxis_range=[33, 72],
        lonaxis_range=[-14, 36],
        projection_type="mercator"
    )

    return country_map.update_layout(**_LAYOUT)


def plot_RQ1_country_ranking(data, source="Renewables"):
    column = RQ1_SOURCES[source]
    # Plotly puts the first bar at the bottom, so the largest share ends up on top.
    ranking = px.bar(
        data,
        x=column,
        y="country",
        orientation="h",
        range_x=[0, 100],
        color=column,
        **_share_colours(data, column),
        labels={
            column: f"{source} (%)",
            "country": ""
        },
        title=f"{source} · Country ranking",
        text_auto=".1f"
    )

    ranking.update_traces(
        textfont_weight=600,
        hovertemplate="<b>%{y}</b><br>" + source + ": %{x:.1f}%<extra></extra>"
    )
    ranking.update_coloraxes(showscale=False)
    return ranking.update_layout(**_LAYOUT)


def figures(data, source="Renewables"):
    """Build the map and ranking from the same country averages."""
    return plot_RQ1_renewable_map(data, source), plot_RQ1_country_ranking(data, source)
