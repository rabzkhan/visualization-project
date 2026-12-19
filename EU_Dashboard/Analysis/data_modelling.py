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
    """Keep the selected countries from the first year through the last year."""
    start_year, end_year = years
    in_period = data["year"].between(start_year, end_year)
    selected = data["country"].isin(countries)

    filtered = data.loc[in_period & selected]
    return filtered


def summary(data):
    """Count rows and missing measurements, then calculate the percentage filled in."""

    # The year identifies the record, so leave it out of the measurements.
    measurements = data.select_dtypes(include="number")
    measurements = measurements.drop(columns="year")

    record_count = len(data)
    missing_per_column = measurements.isna().sum()
    missing_count = int(missing_per_column.sum())

    total = measurements.size
    if total == 0:
        completeness = np.nan
    else:
        completeness = 100 * ((total - missing_count) / total)

    return record_count, missing_count, completeness


def extremes(frame, column):
    """Return the highest country and value, followed by the lowest country and value."""

    values = frame[column]
    highest = frame.loc[values.idxmax()]
    lowest = frame.loc[values.idxmin()]

    return highest["country"], highest[column], lowest["country"], lowest[column]


RQ1_SOURCES = {
    "Renewables": RENEWABLE_SHARE,
    "Fossil fuels": FOSSIL_SHARE,
    "Nuclear": NUCLEAR_SHARE,
    "Solar": "solar_electricity_share_pct",
    "Wind": "wind_electricity_share_pct",
    "Hydro": "hydro_electricity_share_pct",
}


def RQ1_EU_energy_share(data: pd.DataFrame, source: str = "Renewables") -> pd.DataFrame:
    """Rank countries from lowest to highest average share of the chosen source."""

    share_column = RQ1_SOURCES[source]

    # Keeping the ISO code for the map and the country name for the bar chart.
    countries = data.groupby(["country", "iso_code"], as_index=False)
    country_averages = countries[share_column].mean()

    # A country can still appear if it reported a share for just one year.
    reported_averages = country_averages.dropna(subset=[share_column])
    reported_averages = reported_averages.reset_index(drop=True)
    return reported_averages.sort_values(by=share_column)


def RQ2_EU_energy_share(data, source):
    """Return yearly renewable and fossil averages and rank countries by change in source share."""
    
    # Each country has the same weight in the yearly average.
    columns = [RENEWABLE_SHARE, FOSSIL_SHARE]
    annual_shares = data.groupby("year", as_index=False)[columns].mean()

    # Rows are expected in year order. First and last skip missing shares.
    country_changes = data.groupby("country")[source].agg(["first", "last"])
    first_share = country_changes["first"]
    last_share = country_changes["last"]
    country_changes["Change"] = last_share - first_share  # percentage points

    change_ranking = country_changes.sort_values("Change").reset_index()
    return annual_shares, change_ranking


def RQ3_EU_energy_share(data):
    """Calculate Pearson's r between renewable share and carbon intensity across countries each year."""
    annual_results = []

    for year, country_data in data.groupby("year"):
        paired_data = country_data[[RENEWABLE_SHARE, CARBON_INTENSITY]].dropna()
        renewables = paired_data[RENEWABLE_SHARE]
        carbon = paired_data[CARBON_INTENSITY]

        enough_countries = len(paired_data) >= 3
        both_measures_vary = renewables.nunique() > 1 and carbon.nunique() > 1

        # Leave a gap in the chart when we cannot report a correlation.
        correlation = np.nan
        if enough_countries and both_measures_vary:
            correlation = renewables.corr(carbon)

        annual_results.append((year, correlation))

    annual_correlations = pd.DataFrame(annual_results, columns=["year", "Pearson r"])
    return annual_correlations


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
    """Group countries by their average electricity mix over the selected years."""
    in_year_range = energy_eu_final["year"].between(start_year, end_year)
    in_selection = energy_eu_final["country"].isin(selected_countries)
    filtered = energy_eu_final.loc[in_year_range & in_selection]

    by_country = filtered.groupby(["country", "iso_code"])
    profiles = by_country[RQ4_FEATURES].mean().reset_index()
    shares = profiles[RQ4_FEATURES]
    country_count = len(profiles)

    # The silhouette score needs at least two clusters and fewer clusters than countries.
    if country_count < 3:
        raise ValueError("Please select at least three countries.")

    if not 2 <= n_clusters < country_count:
        raise ValueError("Select fewer clusters than countries.")

    if shares.isna().any().any():
        raise ValueError("Selected profiles contain missing values.")

    if len(shares.drop_duplicates()) < n_clusters:
        raise ValueError("Too few distinct electricity profiles.")

    model = KMeans(n_clusters=n_clusters, random_state=42, n_init=50)
    labels = model.fit_predict(shares)
    score = silhouette_score(shares, labels)

    # KMeans starts at 0, but the dashboard displays clusters starting at 1.
    profiles["Cluster"] = labels + 1
    by_cluster = profiles.groupby("Cluster")
    cluster_summary = by_cluster[RQ4_FEATURES].mean().round(2)
    cluster_summary["Country_Count"] = by_cluster.size()
    cluster_summary["Members"] = by_cluster["country"].agg(", ".join)

    # A country's closest neighbour can belong to a different cluster.
    countries = profiles["country"]
    distances = euclidean_distances(shares)
    distance_matrix = pd.DataFrame(distances, index=countries, columns=countries)

    return {
        "profiles": profiles,
        "cluster_summary": cluster_summary,
        "distance_matrix": distance_matrix,
        "silhouette_score": score,
        "statistics": shares.describe().round(2)
    }


def RQ4_similar_countries(distance_matrix, reference_country, top_n=5):
    """Find the countries with electricity mixes closest to the reference country."""
    distances = distance_matrix[reference_country].drop(reference_country)
    closest = distances.sort_values().head(top_n)

    similar = closest.reset_index()
    similar.columns = ["Country", "Distance"]
    return similar
