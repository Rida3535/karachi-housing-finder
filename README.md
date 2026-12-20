# Karachi Housing Finder

A data engineering and analytics project that cleans messy Karachi property listings, stores them in SQLite, finds similar homes based on buyer preferences, and visualizes housing data through an interactive Streamlit dashboard.

## Project Overview

The project processes 23 raw property listings containing duplicate records, inconsistent neighborhood names, invalid prices, and missing construction years.

The ETL pipeline cleans the data and produces **20 clean housing listings** for analysis.

### Data Cleaning Summary

| Metric | Result |
|---|---:|
| Raw Listings | 23 |
| Duplicate Listings Removed | 1 |
| Bad / Outlier Prices Dropped | 2 |
| Clean Listings | 20 |
| Missing `year_built` Values | Preserved |

## Features

### 1. ETL Pipeline
- Removes duplicate listings using `listing_id`.
- Standardizes inconsistent neighborhood names.
- Maps neighborhoods to their corresponding `area_id`.
- Removes non-positive prices and statistical price outliers using the IQR method.
- Preserves listings with missing `year_built` values.
- Saves cleaned data into a SQLite database.
- Generates a JSON data quality report.
- Supports repeatable ETL execution.

### 2. SQLite Queries
- Uses an INNER JOIN to retrieve listings with neighborhood information.
- Uses `GROUP BY` and parameterized `HAVING` to summarize active neighborhoods.
- Uses a LEFT JOIN to identify neighborhoods with zero listings.

### 3. Similar Homes Matcher
Finds properties matching buyer preferences using:
- Number of bedrooms
- Property size in square feet
- Budget in PKR Crore

Uses Min-Max scaling and Euclidean distance to calculate match percentages and return the closest homes.

### 4. Honest EDA Charts

The dashboard includes three visualizations:

- **Median Price by Neighborhood:** Compares median property prices across neighborhoods.
- **Median Price by Bedrooms:** Compares median prices for different bedroom categories.
- **Property Size vs. Price:** Shows the relationship between property size and price, with neighborhoods distinguished by color.

Each chart includes a short "How to read" explanation.

### 5. Streamlit Dashboard

The application provides four sections:

1. Find Similar Homes
2. Neighborhood SQL Explorer
3. Honest EDA Charts
4. Raw vs Clean ETL Audit

## Tech Stack

- Python
- Pandas
- NumPy
- SQLite
- Matplotlib
- Seaborn
- Streamlit
- Pytest

## Project Structure

```text
karachi-housing-finder/
│
├── data/
│   ├── raw/
│   │   ├── areas.csv
│   │   └── listings_raw.csv
│   │
│   └── cleaned/
│       ├── karachi_housing.db
│       └── quality_report.json
│
├── tests/
│   └── test_housing.py
│
├── app.py
├── housing_service.py
└── README.md
```

*The cleaned database and quality report are generated when the ETL pipeline runs.*

## Installation and Setup

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd karachi-housing-finder
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install pandas numpy streamlit matplotlib seaborn pytest
```

### 4. Run the ETL Pipeline

```bash
python -c "from housing_service import run_housing_etl; run_housing_etl()"
```

### 5. Run the Streamlit Application

```bash
streamlit run app.py
```

### 6. Run Automated Tests

```bash
pytest -v
```

## Test Results

All three automated tests passed successfully:

| Test | Result |
|---|---|
| ETL cleaning and repeatability | PASSED |
| SQL joins and HAVING queries | PASSED |
| Similar homes matcher | PASSED |

**Final result: 3 passed.**

## Learning Outcomes

Through this project, I practiced:

- Building repeatable ETL pipelines.
- Cleaning and validating real-world datasets.
- Working with SQLite and SQL joins.
- Writing aggregate queries using `GROUP BY` and `HAVING`.
- Implementing a similarity-matching algorithm using NumPy.
- Creating data visualizations with Matplotlib and Seaborn.
- Building interactive data applications using Streamlit.
- Writing automated tests with Pytest.

---

**Project:** Karachi Housing Finder  
**Program:** PSEB AI Engineering Bootcamp — Week 2 Take-Home Exercise