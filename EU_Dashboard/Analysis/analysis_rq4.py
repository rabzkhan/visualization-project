import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Each corner represents a mix made up entirely of one source.
def plot_RQ4_clusters(profiles):

    data = profiles.copy()

    # Text labels give each cluster a separate colour in Plotly.
    data["Cluster"] = (
        "Cluster " + data["Cluster"].astype(str)
    )

    fig = px.scatter_ternary(
        data,
        a="renewables_electricity_share_pct",
        b="fossil_fuels_electricity_share_pct",
        c="nuclear_electricity_share_pct",
        color="Cluster",
        hover_name="country",
        text="iso_code",
        labels={
            "renewables_electricity_share_pct":
                "Renewables",
            "fossil_fuels_electricity_share_pct":
                "Fossil fuels",
            "nuclear_electricity_share_pct":
                "Nuclear"
        },
        color_discrete_sequence=px.colors.qualitative.Safe,
        title="Electricity Generation Profiles"
    )

    fig.update_traces(
        marker=dict(size=12),
        textposition="top center"
    )

    fig.update_layout(
        template="plotly_white",
        ternary=dict(sum=100),
        height=600
    )

    return fig

# Read across a row to compare one country with the rest. Smaller distances mean closer mixes.
def plot_RQ4_similarity(distance_matrix):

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

    fig.update_layout(
        template="plotly_white",
        height=650
    )

    return fig

# Reverse the vertical axis so the closest match appears first.
def plot_RQ4_similar_countries(
    similar,
    reference_country
):

    fig = px.bar(
        similar,
        x="Distance",
        y="Country",
        orientation="h",
        text_auto=".2f",
        title=f"Countries Most Similar to {reference_country}",
        color_discrete_sequence=["#2A9D8F"]
    )

    fig.update_layout(
        template="plotly_white",
        yaxis={"autorange": "reversed"},
        xaxis_title="Euclidean distance",
        yaxis_title="Country"
    )

    return fig