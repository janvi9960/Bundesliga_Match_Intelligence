# Bundesliga Match Intelligence
## End-to-End Football Analytics Project Report

### 1. Project Overview

Bundesliga Match Intelligence is an end-to-end football analytics project focused on Germany's Bundesliga 1 and Bundesliga 2.

The project combines historical football data, PostgreSQL database management, Python ETL pipelines, data quality validation, Elo-based match prediction, Monte Carlo season simulation and an interactive Streamlit dashboard.

The objective is to transform raw football data into meaningful analytical insights and predictive results.

### 2. Project Objectives

- Collect historical Bundesliga 1 and Bundesliga 2 match data.
- Build a structured PostgreSQL database.
- Develop full and incremental ETL pipelines.
- Implement automated data quality checks.
- Analyze team, match, goal and league performance using SQL.
- Develop an Elo-based team rating and match prediction model.
- Simulate league seasons using Monte Carlo simulation.
- Build an interactive Streamlit dashboard.

### 3. Technology Stack

| Component | Technology |
|---|---|
| Programming | Python |
| Database | PostgreSQL 17 |
| Data processing | Pandas, NumPy |
| Data visualization | Streamlit, Plotly |
| Predictive modelling | Elo rating and probability calibration |
| Testing | Pytest |
| Data source | OpenLigaDB |
| Development environment | Visual Studio Code |

### 4. Dataset Overview

The project processes historical Bundesliga 1 and Bundesliga 2 data from 2010 onwards.

Latest database snapshot:

| Metric | Records |
|---|---:|
| Total matches | 10,404 |
| Finished matches | 10,062 |
| Unfinished matches | 342 |
| Goal records | 28,862 |
| Teams | 55 |
| Venues | 279 |
| League table records | 612 |
| Elo rating records | 20,124 |

The database includes historical matches and newer season fixtures.

### 5. Database Design

PostgreSQL is used as the central analytical database.

The database contains ten tables:

1. dim_league
2. dim_team
3. dim_venue
4. fact_match
5. fact_goal
6. elo_rating
7. sim_results
8. table_validation
9. dq_results
10. etl_run_log

The database follows a dimensional design with fact and dimension tables.

Primary keys, foreign keys and indexes support data integrity and analytical queries.

The schema is documented in `sql/01_schema.sql`.

### 6. ETL Pipeline

The Python ETL pipeline extracts, transforms and loads football data into PostgreSQL.

**Full mode**

- Processes locally available raw JSON data.
- Transforms match, goal and league table records.
- Loads processed data into PostgreSQL.

**Incremental mode**

- Refreshes raw match data from OpenLigaDB.
- Retrieves newly available fixtures and updated match information.
- Reprocesses the available raw data and reloads the database tables.
- Recalculates dependent analytical outputs.

The pipeline supports command-line execution:

```powershell
python -m src.pipeline --mode full
```

```powershell
python -m src.pipeline --mode incremental
```

ETL execution details are recorded in `etl_run_log`.

### 7. Data Quality and Testing

Automated validation checks cover:

- Missing and duplicate records.
- Match outcome consistency.
- Team and venue references.
- Invalid goal information.
- League table consistency.
- Elo rating integrity.
- Simulation probability validity.

The latest data quality validation covered 32 rules:

| Validation Result | Count |
|---|---:|
| Passed | 25 |
| Warnings / Failed checks | 7 |
| Error-level failures | 0 |

The warnings relate to known source-data limitations, including unusual goal minutes, missing scorer names, missing scoring team identifiers, incomplete goal score snapshots, venue information and historical league-table discrepancies.

Automated testing:

**12 tests passed using Pytest.**

Command used:

```powershell
python -m pytest -v --ignore=Bundesliga_Match_Intelligence_clean_test
```

### 8. SQL Analysis

SQL queries are maintained in `sql/03_analysis_queries.sql`.

The analysis includes:

- Overall project statistics.
- Team season performance.
- Home advantage analysis.
- Top-scoring teams by season.
- Goals by matchday.
- Latest Elo ratings.
- Historical league and simulation analysis.

Index performance was also evaluated using PostgreSQL `EXPLAIN ANALYZE`.

The indexed query used a bitmap heap scan and accessed fewer heap blocks. However, the measured execution time was slower than the sequential scan for the tested small dataset. This demonstrates that indexes do not automatically improve every query.

Detailed findings are documented in `docs/Index_Performance_Analysis.md`.

### 9. Elo Rating Model

The Elo model estimates team strength using historical match results.

Model parameters:

| Parameter | Value |
|---|---:|
| K-factor | 36 |
| Home advantage | 80 |

The model updates team ratings after matches and uses rating differences to estimate match outcomes.

#### Model Evaluation

The evaluation used 5,508 training matches and 4,554 testing matches.

| Metric | Elo Model | Baseline |
|---|---:|---:|
| Brier score | 0.6182 | 0.6495 |
| Accuracy | 48.00% | 43.70% |

The Elo model performs better than the baseline on both evaluated metrics.

#### Probability Calibration

For draw predictions:

- Average predicted probability: 26.38%
- Observed draw frequency: 25.38%

The results indicate reasonable overall calibration, although some probability ranges show