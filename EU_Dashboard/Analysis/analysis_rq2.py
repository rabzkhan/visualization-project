import plotly.express as px

from .data_modelling import F as FOSSIL_SHARE, R as RENEWABLE_SHARE


def plot_RQ2_annual_shares(annual):

    # These two names also become the legend entries.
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


def plot_RQ2_country_changes(
    changes,
    source
):

    # A gain of 5 points and a loss of 5 points should stand out equally.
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
    """Show both sources over time, then break down the selected source by country."""
    annual_trend = plot_RQ2_annual_shares(annual)
    country_changes = plot_RQ2_country_changes(changes, source)

    return annual_trend, country_changes
