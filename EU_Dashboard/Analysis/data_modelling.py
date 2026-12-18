import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import euclidean_distances

# Resolve the CSV from this module so the launch directory can vary.
from pathlib import Path
df = pd.read_csv(Path(__file__).resolve().parents[1] / "data" / "owid_energy.csv")

def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Keep EU country records for 1990–2025 and leave missing measurements in place."""
    # Use one membership list for the whole period, including years before accession.
    eu_countries = {
        "AUT": "Austria",
        "BEL": "Belgium",
        "BGR": "Bulgaria",
        "HRV": "Croatia",
        "CYP": "Cyprus",
        "CZE": "Czechia",
        "DNK": "Denmark",
        "EST": "Estonia",
        "FIN": "Finland",
        "FRA": "France",
        "DEU": "Germany",
        "GRC": "Greece",
        "HUN": "Hungary",
        "IRL": "Ireland",
        "ITA": "Italy",
        "LVA": "Latvia",
        "LTU": "Lithuania",
        "LUX": "Luxembourg",
        "MLT": "Malta",
        "NLD": "Netherlands",
        "POL": "Poland",
        "PRT": "Portugal",
        "ROU": "Romania",
        "SVK": "Slovakia",
        "SVN": "Slovenia",
        "ESP": "Spain",
        "SWE": "Sweden"
    }

    eu_codes = list(eu_countries.keys())

    df_eu = df[df["iso_code"].isin(eu_codes)].copy()

    # The first three columns identify each record. The other nine feed the coverage summary.
    selected_columns = [
        "country", "iso_code", "year", "population",
        "electricity_generation_twh", "renewables_electricity_share_pct",
        "fossil_fuels_electricity_share_pct", "nuclear_electricity_share_pct",
        "solar_electricity_share_pct", "wind_electricity_share_pct",
        "hydro_electricity_share_pct", "electricity_carbon_intensity_gco2eq_per_kwh"
    ]
    energy_eu = df_eu[selected_columns].copy()

    energy_eu_final = energy_eu[(energy_eu["year"] >= 1990) & (energy_eu["year"] <= 2025)].copy()

    # RQ2 relies on chronological order when it takes the first and last observations.
    energy_eu_final = energy_eu_final.sort_values(["country", "year"]).reset_index(drop=True)

    return energy_eu_final


# Column names from the OWID export.
RENEWABLE_SHARE = "renewables_electricity_share_pct"
FOSSIL_SHARE = "fossil_fuels_electricity_share_pct"
NUCLEAR_SHARE = "nuclear_electricity_share_pct"
CARBON_INTENSITY = "electricity_carbon_intensity_gco2eq_per_kwh"

# Short names used in the dashboard callbacks.
R, F, N, C = RENEWABLE_SHARE, FOSSIL_SHARE, NUCLEAR_SHARE, CARBON_INTENSITY


def select(data, years, countries):
    """Select countries and include both ends of the year range."""
    start_year, end_year = years

    filtered = data[
        data["year"].between(start_year, end_year)
        & data["country"].isin(countries)
    ]

    return filtered


def summary(data):
    """Return row count, missing measurement count and percentage complete."""
    # Counting the year would inflate coverage because every row has one.
    measurements = (
        data.select_dtypes(include="number")
        .drop(columns="year")
    )

    record_count = len(data)
    missing_count = int(measurements.isna().sum().sum())
    completeness = 100 * measurements.notna().to_numpy().mean()

    return record_count, missing_count, completeness


def extremes(frame, column):
    """Return the highest and lowest countries with their values, highest first."""
    lowest = frame.loc[frame[column].idxmin()]
    highest = frame.loc[frame[column].idxmax()]

    return (
        highest["country"],
        highest[column],
        lowest["country"],
        lowest[column]
    )


RQ1_SOURCES = {
    "Renewables": RENEWABLE_SHARE,
    "Fossil fuels": FOSSIL_SHARE,
    "Nuclear": NUCLEAR_SHARE,
    "Solar": "solar_electricity_share_pct",
    "Wind": "wind_electricity_share_pct",
    "Hydro": "hydro_electricity_share_pct",
}


def RQ1_EU_energy_share(data: pd.DataFrame, source: str = "Renewables") -> pd.DataFrame:
    """Rank countries by their mean electricity share for the selected source."""
    share_column = RQ1_SOURCES[source]

    # The map uses ISO codes and the ranking chart uses country names.
    countries = data.groupby(["country", "iso_code"], as_index=False)
    country_averages = countries[share_column].mean()

    # Exclude a country only if it has no reported values in the selected years.
    reported_averages = country_averages.dropna(subset=[share_column])
    reported_averages = reported_averages.reset_index(drop=True)

    return reported_averages.sort_values(by=share_column)


def RQ2_EU_energy_share(data, source):
    """Compare annual shares and measure each country’s change in the chosen source."""
    # Each country counts equally here, regardless of how much electricity it generates.
    annual_shares = (
        data.groupby("year", as_index=False)[[RENEWABLE_SHARE, FOSSIL_SHARE]]
        .mean()
    )

    # Pandas skips missing shares at either end of the period.
    # That means the first and last available years can differ by country.
    country_changes = (
        data.groupby("country")[source]
        .agg(["first", "last"])
    )

    # For example, a rise from 20% to 25% is a gain of 5 percentage points.
    country_changes["Change"] = (
        country_changes["last"] - country_changes["first"]
    )

    change_ranking = (
        country_changes.sort_values("Change")
        .reset_index()
    )

    return annual_shares, change_ranking


def RQ3_EU_energy_share(data):
    """Calculate the cross-country Pearson correlation separately for each year."""
    annual_results = []

    for year, country_data in data.groupby("year"):
        # A country needs both values to contribute a pair for this year.
        paired_data = (
            country_data[[RENEWABLE_SHARE, CARBON_INTENSITY]]
            .dropna()
        )

        # We require at least three pairs. A constant variable also makes r undefined.
        enough_countries = len(paired_data) >= 3
        both_measures_vary = paired_data.nunique().min() > 1

        if enough_countries and both_measures_vary:
            correlation = paired_data[RENEWABLE_SHARE].corr(
                paired_data[CARBON_INTENSITY]
            )
        else:
            # Keep the year so Plotly leaves a gap in the line.
            correlation = np.nan

        annual_results.append((year, correlation))

    annual_correlations = pd.DataFrame(
        annual_results,
        columns=["year", "Pearson r"]
    )

    return annual_correlations


# The callbacks use these shorter names.
rq1 = RQ1_EU_energy_share
rq2 = RQ2_EU_energy_share
rq3 = RQ3_EU_energy_share


# RQ4 compares electricity mixes using three shares measured on the same scale.
RQ4_FEATURES = [
    RENEWABLE_SHARE,
    FOSSIL_SHARE,
    NUCLEAR_SHARE
]


def RQ4_EU_energy_share(
    energy_eu_final,
    start_year,
    end_year,
    selected_countries,
    n_clusters
):

    filtered = energy_eu_final[
        energy_eu_final["year"].between(
            start_year, end_year
        )
        &
        energy_eu_final["country"].isin(
            selected_countries
        )
    ].copy()

    # One profile per country, averaged over the selected years.
    profiles = (
        filtered
        .groupby(["country", "iso_code"])[RQ4_FEATURES]
        .mean()
        .reset_index()
    )

    X = profiles[RQ4_FEATURES]

    # Silhouette scoring needs at least two clusters and fewer clusters than countries.
    if len(profiles) < 3:
        raise ValueError(
            "Please select at least three countries."
        )

    if not 2 <= n_clusters < len(profiles):
        raise ValueError(
            "Select fewer clusters than countries."
        )

    if X.isna().any().any():
        raise ValueError(
            "Selected profiles contain missing values."
        )

    if len(X.drop_duplicates()) < n_clusters:
        raise ValueError(
            "Too few distinct electricity profiles."
        )

    # Fix the seed so the same selection gives repeatable clusters.
    model = KMeans(
        n_clusters=n_clusters,
        random_state=42,
        n_init=50
    )

    labels = model.fit_predict(X)

    profiles["Cluster"] = labels + 1

    score = silhouette_score(X, labels)

    # Summarise the typical mix and membership of each cluster.
    cluster_summary = (
        profiles.groupby("Cluster")[RQ4_FEATURES]
        .mean()
        .round(2)
    )

    cluster_summary["Country_Count"] = (
        profiles.groupby("Cluster").size()
    )

    # Use the original shares for distances so countries in different clusters can still be neighbours.
    distances = euclidean_distances(X)

    distance_df = pd.DataFrame(
        distances,
        index=profiles["country"],
        columns=profiles["country"]
    )

    cluster_summary["Members"] = profiles.groupby("Cluster")["country"].agg(", ".join)

    # These statistics describe the country averages across the selection.
    statistics = X.describe().round(2)

    return {
        "profiles": profiles,
        "cluster_summary": cluster_summary,
        "distance_matrix": distance_df,
        "silhouette_score": score,
        "statistics": statistics
    }

def RQ4_similar_countries(
    distance_matrix,
    reference_country,
    top_n=5
):

    similar = (
        distance_matrix[reference_country]
        .drop(reference_country)
        .sort_values()
        .head(top_n)
        .reset_index()
    )

    similar.columns = [
        "Country",
        "Distance"
    ]

    return similar
