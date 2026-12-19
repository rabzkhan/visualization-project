import plotly.express as px

from .data_modelling import RQ1_SOURCES


_LAYOUT = {"template": "plotly_white", "height": 600}
_EUROPE = {
    "lataxis_range": [33, 72],
    "lonaxis_range": [-14, 36],
    "projection_type": "mercator"
}


def _share_colours(data, column):
    """Use the same colour range for the map and the ranking."""
    shares = data[column]
    low = shares.min()
    high = shares.max()

    if low < high:
        return {"range_color": (low, high), "color_continuous_scale": "RdYlGn"}

    # Use one neutral colour when all countries have the same share.
    return {
        "range_color": (0, 100),
        "color_continuous_scale": ["#fee08b", "#fee08b"]
    }


def plot_RQ1_renewable_map(data, source="Renewables"):
    """Show each country's average share of the selected source on the map."""
    column = RQ1_SOURCES[source]
    colours = _share_colours(data, column)
    share_label = f"{source} (%)"

    country_map = px.choropleth(
        data,
        locations="iso_code",
        color=column,
        hover_name="country",
        scope="europe",
        **colours,
        labels={column: share_label},
        title=f"{source} · Mean annual share"
    )

    country_map.update_traces(
        hovertemplate="<b>%{hovertext}</b><br>" + source + ": %{z:.1f}%<extra></extra>"
    )
    show_scale = data[column].nunique() > 1
    country_map.update_coloraxes(showscale=show_scale)
    country_map.update_geos(**_EUROPE)

    country_map.update_layout(**_LAYOUT)
    return country_map


def plot_RQ1_country_ranking(data, source="Renewables"):
    """Rank countries by their average electricity share for the selected source."""
    column = RQ1_SOURCES[source]
    colours = _share_colours(data, column)
    share_label = f"{source} (%)"

    # Plotly puts the first bar at the bottom, so the largest share ends up on top.
    ranking = px.bar(
        data,
        x=column,
        y="country",
        orientation="h",
        range_x=[0, 100],
        color=column,
        **colours,
        labels={
            column: share_label,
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
    ranking.update_layout(**_LAYOUT)
    return ranking


def figures(data, source="Renewables"):
    """Build the map and ranking from the same country averages."""
    country_map = plot_RQ1_renewable_map(data, source)
    ranking = plot_RQ1_country_ranking(data, source)
    return country_map, ranking
