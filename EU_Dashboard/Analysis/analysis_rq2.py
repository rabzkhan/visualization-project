import plotly.express as px

from .data_modelling import F as FOSSIL_SHARE, R as RENEWABLE_SHARE


# Interactive line chart for RQ2 — Annual renewable and fossil fuel shares
def plot_RQ2_annual_shares(annual):

    # Use readable legend labels without changing the model output.
    annual_shares = annual.rename(
        columns={
            RENEWABLE_SHARE: "Renewables",
            FOSSIL_SHARE: "Fossil fuels"
        }
    )

    fig = px.line(
        annual_shares,
        x="year",
        y=["Renewables", "Fossil fuels"],
        markers=True,
        color_discrete_sequence=["#087f78", "#ce603e"],
        labels={
            "value": "Share (%)",
            "year": "Year",
            "variable": "Source"
        },
        title="Annual mean across selected countries"
    )

    fig.update_layout(
        template="plotly_white",
        height=570
    )

    return fig


# Interactive bar chart for RQ2 — Change in the selected electricity source
def plot_RQ2_country_changes(
    changes,
    source
):

    # Centre the colour scale at zero to distinguish increases from decreases.
    fig = px.bar(
        changes,
        x="Change",
        y="country",
        orientation="h",
        color="Change",
        color_continuous_scale="BrBG",
        color_continuous_midpoint=0,
        hover_data=["first", "last"],
        labels={
            "Change": "Percentage points",
            "country": ""
        },
        title=f"{source} share · last year minus first year"
    )

    fig.update_layout(
        template="plotly_white",
        height=570,
        coloraxis_showscale=False
    )

    return fig


def figures(annual, changes, source):
    """Return both figures in the order expected by main.py."""
    annual_trend = plot_RQ2_annual_shares(annual)
    country_changes = plot_RQ2_country_changes(changes, source)

    return annual_trend, country_changes
