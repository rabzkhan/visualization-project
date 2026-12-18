# Importing necessary libraries
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import euclidean_distances

# Load the dataset
from pathlib import Path
df = pd.read_csv(Path(__file__).resolve().parents[1] / "data" / "owid_energy.csv")

def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    cleans dataset:
    - handles missing values
    - standardizes column names
    """
    # We are using ISO country codes because country names may differ between datasets.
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

    # Filtering the dataset for EU countries.
    df_eu = df[df["iso_code"].isin(eu_codes)].copy()

    # Since we are working with renewable energy, we will only focus on the following columns:
    selected_columns = [
        "country", "iso_code", "year", "population",
        "electricity_generation_twh", "renewables_electricity_share_pct",
        "fossil_fuels_electricity_share_pct", "nuclear_electricity_share_pct",
        "solar_electricity_share_pct", "wind_electricity_share_pct",
        "hydro_electricity_share_pct", "electricity_carbon_intensity_gco2eq_per_kwh"
    ]
    # Creating a new DataFrame with only the selected columns for EU countries.
    energy_eu = df_eu[selected_columns].copy()

    # Restricting the dataset to the years 1990 to 2025.
    energy_eu_final = energy_eu[(energy_eu["year"] >= 1990) & (energy_eu["year"] <= 2025)].copy()

    energy_eu_final = energy_eu_final.sort_values(["country", "year"]).reset_index(drop=True)

    return energy_eu_final


# Shared electricity indicators used by the dashboard and visualization modules
RENEWABLE_SHARE = "renewables_electricity_share_pct"
FOSSIL_SHARE = "fossil_fuels_electricity_share_pct"
NUCLEAR_SHARE = "nuclear_electricity_share_pct"
CARBON_INTENSITY = "electricity_carbon_intensity_gco2eq_per_kwh"

# Keep the original names used by main.py and the chart modules.
R, F, N, C = RENEWABLE_SHARE, FOSSIL_SHARE, NUCLEAR_SHARE, CARBON_INTENSITY


def select(data, years, countries):
    """Apply the shared year and country filters before running RQ1–RQ3."""
    start_year, end_year = years

    filtered = data[
        data["year"].between(start_year, end_year)
        & data["country"].isin(countries)
    ]

    return filtered


def summary(data):
    """Calculate data coverage for the selected country-year records."""
    # The year identifies a record and does not count as a measurement.
    measurements = (
        data.select_dtypes(include="number")
        .drop(columns="year")
    )

    record_count = len(data)
    missing_count = int(measurements.isna().sum().sum())
    completeness = 100 * measurements.notna().to_numpy().mean()

    return record_count, missing_count, completeness


def extremes(frame, column):
    """Identify the countries with the highest and lowest reported values."""
    lowest = frame.loc[frame[column].idxmin()]
    highest = frame.loc[frame[column].idxmax()]

    return (
        highest["country"],
        highest[column],
        lowest["country"],
        lowest[column]
    )


def RQ1_EU_energy_share(data: pd.DataFrame) -> pd.DataFrame:
    """Rank countries by mean annual renewable share, retaining ISO codes for the map."""
    return (
        data.groupby(["country", "iso_code"])[RENEWABLE_SHARE]
        .mean()
        .reset_index()
        .sort_values(RENEWABLE_SHARE)
    )


def RQ2_EU_energy_share(data, source):
    """
    RQ2 — How have renewable and fossil fuel shares evolved over time,
    and which countries experienced the greatest changes?
    """
    # Give each selected country equal weight in the annual trend.
    annual_shares = (
        data.groupby("year", as_index=False)[[RENEWABLE_SHARE, FOSSIL_SHARE]]
        .mean()
    )

    # clean_data orders each country's records by year.
    # Compare the first and last available shares for the chosen source.
    country_changes = (
        data.groupby("country")[source]
        .agg(["first", "last"])
    )

    # Subtracting two percentage shares gives a change in percentage points.
    country_changes["Change"] = (
        country_changes["last"] - country_changes["first"]
    )

    change_ranking = (
        country_changes.sort_values("Change")
        .reset_index()
    )

    return annual_shares, change_ranking


def RQ3_EU_energy_share(data):
    """
    RQ3 — How does the relationship between renewable electricity share
    and electricity carbon intensity change across years?
    """
    annual_results = []

    for year, country_data in data.groupby("year"):
        # Compare countries with both measurements available in this year.
        paired_data = (
            country_data[[RENEWABLE_SHARE, CARBON_INTENSITY]]
            .dropna()
        )

        # The dashboard requires three countries and variation in both measures.
        enough_countries = len(paired_data) >= 3
        both_measures_vary = paired_data.nunique().min() > 1

        if enough_countries and both_measures_vary:
            correlation = paired_data[RENEWABLE_SHARE].corr(
                paired_data[CARBON_INTENSITY]
            )
        else:
            # Leave a gap in the chart when the correlation is unavailable.
            correlation = np.nan

        annual_results.append((year, correlation))

    annual_correlations = pd.DataFrame(
        annual_results,
        columns=["year", "Pearson r"]
    )

    return annual_correlations


# Preserve the function names used by the existing Dash callbacks.
rq1 = RQ1_EU_energy_share
rq2 = RQ2_EU_energy_share
rq3 = RQ3_EU_energy_share


# RQ4 — Which countries have similar electricity generation profiles?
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

    # Filter according to user input
    filtered = energy_eu_final[
        energy_eu_final["year"].between(
            start_year, end_year
        )
        &
        energy_eu_final["country"].isin(
            selected_countries
        )
    ].copy()

    # Calculate average electricity profiles
    profiles = (
        filtered
        .groupby(["country", "iso_code"])[RQ4_FEATURES]
        .mean()
        .reset_index()
    )

    X = profiles[RQ4_FEATURES]

    # Validate user selections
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

    # K-Means clustering
    model = KMeans(
        n_clusters=n_clusters,
        random_state=42,
        n_init=50
    )

    labels = model.fit_predict(X)

    profiles["Cluster"] = labels + 1

    # Calculate silhouette score
    score = silhouette_score(X, labels)

    # Calculate cluster averages
    cluster_summary = (
        profiles.groupby("Cluster")[RQ4_FEATURES]
        .mean()
        .round(2)
    )

    cluster_summary["Country_Count"] = (
        profiles.groupby("Cluster").size()
    )

    # Calculate pairwise country distances
    distances = euclidean_distances(X)

    distance_df = pd.DataFrame(
        distances,
        index=profiles["country"],
        columns=profiles["country"]
    )

    cluster_summary["Members"] = profiles.groupby("Cluster")["country"].agg(", ".join)

    # Descriptive statistics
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
