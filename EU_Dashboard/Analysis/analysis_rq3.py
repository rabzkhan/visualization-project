import plotly.express as px

from .data_modelling import CARBON_INTENSITY, RENEWABLE_SHARE


def plot_RQ3_carbon_intensity(data, year):
    """Plot one point per country for the focus year."""
    observations = data.loc[data["year"] == year]

    scatter = px.scatter(
        observations,
        x=RENEWABLE_SHARE,
        y=CARBON_INTENSITY,
        text="iso_code",
        hover_name="country",
        custom_data=["country"],
        template="plotly_white",
        labels={
            RENEWABLE_SHARE: "Renewable share (%)",
            CARBON_INTENSITY: "Carbon intensity (gCO₂e/kWh)",
        },
        title=f"Generation and emissions intensity · {year}",
    )

    # Leave room for country codes near 0% and 100%.
    scatter.update_layout(dragmode="select")
    scatter.update_xaxes(range=[-3, 103])
    scatter.update_traces(textposition="top center", marker_size=10, cliponaxis=False)

    return scatter


def plot_RQ3_correlation_trend(correlations, year):
    """Track Pearson’s r across the full date range."""
    trend = px.line(
        correlations,
        x="year",
        y="Pearson r",
        markers=True,
        template="plotly_white",
        title="Cross-country correlation by year",
    )

    # Keep the same scale when the user changes the year range.
    trend.update_yaxes(range=[-1.08, 1.08])
    # The dotted line marks the year in the scatter plot.
    trend.add_vline(x=year, line_dash="dot")
    trend.add_hline(y=0, line_color="gray")

    return trend


def figures(data, correlations, year):
    """Pair the selected year's scatter plot with the full correlation trend."""
    return (
        plot_RQ3_carbon_intensity(data, year),
        plot_RQ3_correlation_trend(correlations, year),
    )
