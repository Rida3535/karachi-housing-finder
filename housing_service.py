"""
Take-Home Exercise Starter: Pure Pandas + NumPy + SQLite service
================================================================
Fill in each `# TODO` below using the hints, then verify with:
  pytest -v week2/day2/04_takehome_karachi_housing/tests/test_housing.py
"""

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

# Use this mapping to standardize messy raw neighborhood strings
AREA_MAP = {
    "dha phase 6": "DHA Phase 6",
    "dha-6": "DHA Phase 6",
    "clifton": "Clifton",
    "pechs": "PECHS",
    "gulshan-e-iqbal": "Gulshan-e-Iqbal",
    "gulshan": "Gulshan-e-Iqbal",
    "north nazimabad": "North Nazimabad",
    "bahria town": "Bahria Town",
}

MATCH_FEATURE_COLS = ["bedrooms", "sqft", "price_crore"]


def run_housing_etl(
    areas_df: pd.DataFrame,
    raw_listings_df: pd.DataFrame,
    db_path: Path,
) -> tuple[pd.DataFrame, dict]:
    """Clean housing listings, load SQLite tables, and generate a quality report."""

    # 1. Initialize the cleaning pipeline
    clean = raw_listings_df.copy()

    report = {
        "raw_listings": len(clean),
    }

    # 2. Remove duplicate listings
    initial_count = len(clean)

    clean = clean.drop_duplicates(subset=["listing_id"]).copy()

    report["duplicates_removed"] = initial_count - len(clean)

    # 3. Standardize neighborhood names and attach area IDs
    clean["area_name"] = (
        clean["area_raw"].astype(str).str.strip().str.lower().map(AREA_MAP)
    )

    area_lookup = areas_df.set_index("area_name")["area_id"]

    clean["area_id"] = clean["area_name"].map(area_lookup)

    # 4. Remove invalid prices
    initial_count = len(clean)

    clean = clean.loc[clean["price_crore"] > 0].copy()

    report["negative_prices_dropped"] = initial_count - len(clean)

    # 5. Remove extreme price outliers using the IQR method
    q1 = clean["price_crore"].quantile(0.25)
    q3 = clean["price_crore"].quantile(0.75)
    iqr = q3 - q1
    upper_limit = q3 + (1.5 * iqr)

    initial_count = len(clean)

    clean = clean.loc[clean["price_crore"] <= upper_limit].copy()

    report["outlier_prices_dropped"] = initial_count - len(clean)

    # 6. Calculate price per square foot in PKR
    clean["price_per_sqft"] = clean["price_crore"] * 10_000_000 / clean["sqft"]

    # 7. Record data quality metrics without removing missing year values
    report["missing_year_built_kept"] = int(clean["year_built"].isna().sum())
    report["clean_listings"] = len(clean)

    # 8. Select the required output columns
    output_columns = [
        "listing_id",
        "title",
        "area_id",
        "area_name",
        "bedrooms",
        "baths",
        "sqft",
        "price_crore",
        "price_per_sqft",
        "year_built",
    ]

    clean = clean[output_columns].copy()

    # 9. Persist cleaned data and quality report
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as connection:
        areas_df.to_sql(
            name="areas",
            con=connection,
            if_exists="replace",
            index=False,
        )

        clean.to_sql(
            name="listings",
            con=connection,
            if_exists="replace",
            index=False,
        )

    report_path = db_path.parent / "quality_report.json"

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return clean, report


def query_all_listings(db_path: Path) -> pd.DataFrame:
    """Return all clean listings with their neighborhood and zone information."""

    sql = """
        SELECT
            l.listing_id,
            l.title,
            a.area_name,
            a.zone,
            l.bedrooms,
            l.baths,
            l.sqft,
            l.price_crore,
            l.price_per_sqft,
            l.year_built
        FROM listings AS l
        INNER JOIN areas AS a
            ON l.area_id = a.area_id
        ORDER BY l.listing_id ASC
    """

    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(sql, connection)


def query_area_summary(
    db_path: Path,
    min_listings: int = 1,
) -> pd.DataFrame:
    """Return neighborhood-level listing and property price summaries."""

    sql = """
        SELECT
            a.area_name,
            a.zone,
            COUNT(l.listing_id) AS listing_count,
            ROUND(AVG(l.price_crore), 2) AS avg_price_crore,
            ROUND(AVG(l.sqft), 0) AS avg_sqft
        FROM listings AS l
        INNER JOIN areas AS a
            ON l.area_id = a.area_id
        GROUP BY
            a.area_name,
            a.zone
        HAVING COUNT(l.listing_id) >= ?
        ORDER BY avg_price_crore DESC
    """

    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            sql,
            connection,
            params=(min_listings,),
        )


def query_empty_areas(db_path: Path) -> pd.DataFrame:
    """Return neighborhoods that currently have no property listings."""

    sql = """
        SELECT
            a.area_id,
            a.area_name,
            a.zone
        FROM areas AS a
        LEFT JOIN listings AS l
            ON a.area_id = l.area_id
        WHERE l.listing_id IS NULL
        ORDER BY a.area_name ASC
    """

    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(sql, connection)


def find_similar_homes(
    listings_df: pd.DataFrame,
    target_bedrooms: int,
    target_sqft: int,
    target_price_crore: float,
    top_n: int = 5,
) -> pd.DataFrame:
    """Rank homes by similarity to the buyer's preferred property features."""

    if listings_df.empty:
        return listings_df.copy().assign(match_pct=pd.Series(dtype=float))

    if top_n <= 0:
        return listings_df.head(0).copy().assign(match_pct=pd.Series(dtype=float))

    # 1. Extract property features and calculate min-max scaling values
    raw_matrix = listings_df[MATCH_FEATURE_COLS].to_numpy(dtype=np.float64)

    col_min = raw_matrix.min(axis=0)
    col_max = raw_matrix.max(axis=0)

    safe_span = np.where(
        col_max - col_min == 0,
        1.0,
        col_max - col_min,
    )

    norm_matrix = (raw_matrix - col_min) / safe_span

    # 2. Normalize the buyer's target using the same scaling values
    target_raw = np.array(
        [
            float(target_bedrooms),
            float(target_sqft),
            float(target_price_crore),
        ],
        dtype=np.float64,
    )

    target_norm = (target_raw - col_min) / safe_span

    # 3. Calculate Euclidean distances and match percentages
    max_dist = float(np.sqrt(len(MATCH_FEATURE_COLS)))

    match_scores = []

    for home_vector in norm_matrix:
        distance = float(np.linalg.norm(home_vector - target_norm))

        match_pct = round(
            max(0.0, 1.0 - distance / max_dist) * 100,
            1,
        )

        match_scores.append(match_pct)

    # 4. Rank homes and return the closest matches
    ranked = listings_df.copy()
    ranked["match_pct"] = match_scores

    ranked = ranked.sort_values(
        by="match_pct",
        ascending=False,
        kind="stable",
    )

    return ranked.head(top_n).reset_index(drop=True)
