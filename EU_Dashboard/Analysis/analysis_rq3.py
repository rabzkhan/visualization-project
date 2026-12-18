import plotly.express as px

from .data_modelling import CARBON_INTENSITY, RENEWABLE_SHARE


def plot_RQ3_carbon_intensity(data, year):
    """Plot one point per country for the focus year."""
    observations = data.loc[data["year"].eq(year)]
    return (
        px.scatter(
            observations,
            x=RENEWABLE_SHARE,
            y=CARBON_INTENSITY,
            text="iso_code",
            hover_name="country",
            range_x=[-3, 103],
            labels={
                RENEWABLE_SHARE: "Renewable share (%)",
                CARBON_INTENSITY: "Carbon intensity (gCO₂e/kWh)",
            },
            title=f"Generation and emissions intensity · {year}",
        )
        .update_traces(textposition="top center", marker_size=10, cliponaxis=False)
        .update_layout(template="plotly_white")
    )


def plot_RQ3_correlation_trend(correlations, year):
    """Track Pearson’s r across the full date range."""
    # The dotted line links this trend to the year shown in the scatter plot.
    return (
        px.line(
            correlations,
            x="year",
            y="Pearson r",
            markers=True,
            range_y=[-1.08, 1.08],
            title="Cross-country correlation by year",
        )
        .add_vline(x=year, line_dash="dot")
        .add_hline(y=0, line_color="gray")
        .update_layout(template="plotly_white")
    )


def figures(data, correlations, year):
    return (
        plot_RQ3_carbon_intensity(data, year),
        plot_RQ3_correlation_trend(correlations, year),
    )
