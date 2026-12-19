import plotly.express as px

from .data_modelling import FOSSIL_SHARE, RENEWABLE_SHARE


def plot_RQ2_annual_shares(annual):
    """Compare the average renewable and fossil fuel shares for each year."""
    legend_names = {
        RENEWABLE_SHARE: "Renewables",
        FOSSIL_SHARE: "Fossil fuels"
    }
    annual_shares = annual.rename(columns=legend_names)

    fig = px.line(
        annual_shares, x="year", y=["Renewables", "Fossil fuels"],
        markers=True,
        line_dash="variable", symbol="variable",
        color_discrete_sequence=["#087f78", "#a34924"],
        labels={"value": "Share (%)", "year": "Year", "variable": "Source"},
        template="plotly_white", height=570,
        title="Annual mean across selected countries"
    )

    return fig


def plot_RQ2_country_changes(changes, source):
    """Show how much each country's share changed in percentage points."""
    # Centre the colours at zero to separate gains from losses.
    fig = px.bar(
        changes, x="Change", y="country",
        orientation="h",
        color="Change",
        custom_data=["country"],
        color_continuous_scale="BrBG",
        color_continuous_midpoint=0,
        hover_data=["first", "last"],
        labels={"Change": "Percentage points", "country": ""},
        template="plotly_white", height=570,
        title=f"{source} share · last year minus first year"
    )

    fig.update_coloraxes(showscale=False)

    return fig


def figures(annual, changes, source):
    """The trend always shows both sources. Only the ranking follows the source dropdown."""
    annual_trend = plot_RQ2_annual_shares(annual)
    country_changes = plot_RQ2_country_changes(changes, source)

    return annual_trend, country_changes
