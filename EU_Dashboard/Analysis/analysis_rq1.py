import plotly.express as px

from .data_modelling import RENEWABLE_SHARE


_LAYOUT = {"template": "plotly_white", "height": 600}


def plot_RQ1_renewable_map(data):
    # Same shade, same share, even when only a few countries are selected.
    country_map = px.choropleth(
        data,
        locations="iso_code",
        color=RENEWABLE_SHARE,
        hover_name="country",
        scope="europe",
        range_color=(0, 100),
        color_continuous_scale="Teal",
        labels={RENEWABLE_SHARE: "Renewable %"},
        title="Mean annual renewable share"
    )

    country_map.update_geos(
        lataxis_range=[33, 72],
        lonaxis_range=[-14, 36],
        projection_type="mercator"
    )

    return country_map.update_layout(**_LAYOUT)


def plot_RQ1_country_ranking(data):
    # Plotly puts the first bar at the bottom, so the largest share ends up on top.
    ranking = px.bar(
        data,
        x=RENEWABLE_SHARE,
        y="country",
        orientation="h",
        range_x=[0, 100],
        color_discrete_sequence=["#087f78"],
        labels={
            RENEWABLE_SHARE: "Renewable share (%)",
            "country": ""
        },
        title="Country ranking",
        text_auto=".1f"
    )

    return ranking.update_layout(**_LAYOUT)


def figures(data):
    """Build the map and ranking from the same country averages."""
    return plot_RQ1_renewable_map(data), plot_RQ1_country_ranking(data)
