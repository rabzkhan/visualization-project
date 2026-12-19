import plotly.express as px

from .data_modelling import FOSSIL_SHARE, NUCLEAR_SHARE, RENEWABLE_SHARE


def plot_RQ4_clusters(profiles):
    """Plot each country's electricity mix and colour it by cluster."""
    data = profiles.copy()

    # Text labels give each cluster a separate colour in Plotly.
    data["Cluster"] = "Cluster " + data["Cluster"].astype(str)

    # Each corner represents 100% of one source.
    labels = {
        RENEWABLE_SHARE: "Renewables",
        FOSSIL_SHARE: "Fossil fuels",
        NUCLEAR_SHARE: "Nuclear"
    }
    fig = px.scatter_ternary(
        data,
        a=RENEWABLE_SHARE,
        b=FOSSIL_SHARE,
        c=NUCLEAR_SHARE,
        color="Cluster",
        symbol="Cluster",
        symbol_sequence=["circle", "diamond", "square", "x", "cross", "triangle-up"],
        hover_name="country",
        text="iso_code",
        labels=labels,
        color_discrete_sequence=px.colors.qualitative.Safe,
        title="Electricity Generation Profiles"
    )

    for trace in fig.data:
        trace.marker.size = 12
        trace.textposition = "top center"

    fig.layout.template = "plotly_white"
    fig.layout.ternary.sum = 100
    fig.layout.height = 600

    return fig


def plot_RQ4_similarity(distance_matrix):
    """Compare countries in a heatmap. Smaller distances mean more similar mixes."""
    fig = px.imshow(
        distance_matrix,
        color_continuous_scale="Viridis_r",
        labels={
            "x": "Country",
            "y": "Country",
            "color": "Distance"
        },
        title="Country Similarity Matrix"
    )

    fig.layout.template = "plotly_white"
    fig.layout.height = 650

    return fig


def plot_RQ4_similar_countries(similar, reference_country):
    """Show the closest electricity mixes to the reference country."""
    fig = px.bar(
        similar,
        x="Distance",
        y="Country",
        orientation="h",
        text_auto=".2f",
        title=f"Countries Most Similar to {reference_country}",
        color_discrete_sequence=["#2A9D8F"]
    )

    fig.layout.template = "plotly_white"
    fig.layout.xaxis.title.text = "Euclidean distance"
    fig.layout.yaxis.title.text = "Country"

    # The input is sorted by distance, so put the first row at the top.
    fig.layout.yaxis.autorange = "reversed"
    return fig
