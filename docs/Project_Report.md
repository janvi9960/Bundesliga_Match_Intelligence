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
| Machine learning | Elo rating and probability calibration |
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
- Loads data into PostgreSQL.

**Incremental mode**
- Refreshes raw data from OpenLigaDB.
- Updates existing data and retrieves new fixtures.
- Loads refreshed data into the database.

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

The latest core validation covered 20 rules, with 16 passing and 4 warnings, and no error-level failures.

The database validation also identified known data limitations, including missing venue information and historical league-table discrepancies.

Automated tests:

**12 tests passed using Pytest.**

Command:

```powershell
python -m pytest -v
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

The indexed query used a bitmap heap scan and accessed fewer heap blocks. However, the measured execution time was slower than the forced sequential scan for the tested small dataset. This demonstrates that indexes do not automatically improve every query.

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

The results indicate reasonable overall calibration, although some probability ranges show differences between predicted and observed outcomes.

The model is useful as an analytical prediction tool, not a guarantee of match results.

### 10. Season Simulation

The project includes a Monte Carlo season simulation model.

Key features:

- Simulates remaining league fixtures.
- Uses Elo-based team strength to estimate scoring rates.
- Uses Poisson goal generation.
- Runs 10,000 simulations per league.
- Uses NumPy vectorization.
- Estimates expected final points and league positions.

The model calculates:

- Expected points.
- Title probability.
- Top-four probability.
- Relegation probability.

Simulation outputs are stored in the `sim_results` table.

The simulation provides an estimate of possible season outcomes rather than a certain prediction.

### 11. Streamlit Dashboard

The project includes an interactive Streamlit dashboard connected to PostgreSQL.

The dashboard includes:

- Overview
- Match Analysis
- Elo Ratings
- Season Simulation

The dashboard provides analytical summaries, match information, team ratings and simulation results.

Run the application using:

```powershell
python -m streamlit run dashboard/app.py --server.port 8502
```

Local application URL:

`http://localhost:8502`

### 12. Key Findings

- The database contains more than 10,000 match records.
- Historical football results can be transformed into structured analytical data.
- The Elo model outperforms the selected baseline in both Brier score and accuracy.
- Home, draw and away probabilities show different calibration patterns.
- Monte Carlo simulation provides probabilistic estimates of league outcomes.
- SQL indexes can reduce data access but should be evaluated using actual query performance.
- Automated data validation helps identify missing and inconsistent source information.

### 13. Limitations

- Some historical records have missing scorer names, venue information and scoring team identifiers.
- Certain historical league-table values differ from computed values.
- Match prediction accuracy is limited and should not be interpreted as certainty.
- Probability calibration varies across individual probability ranges.
- Season simulations depend on model assumptions and the quality of available data.
- Unfinished fixtures are included in the database but are not treated as completed match results.

### 14. Future Improvements

- Add more historical football competitions.
- Compare Elo predictions with Poisson-based and other statistical models.
- Improve missing-data handling.
- Add additional dashboard filters and team comparison features.
- Improve probability calibration.
- Automate scheduled incremental data refreshes.
- Add more model evaluation and monitoring reports.

### 15. Conclusion

Bundesliga Match Intelligence demonstrates an end-to-end football analytics workflow, from raw data extraction and PostgreSQL database design to data validation, SQL analysis, predictive modelling, season simulation and interactive visualization.

The project combines data engineering and analytical modelling to transform historical football information into useful insights.

The Elo model shows measurable improvement over the baseline, while the season simulation provides probabilistic estimates of league outcomes.

Overall, the project establishes a foundation for further development of a reliable and extensible football analytics platform.

---

**Project:** Bundesliga Match Intelligence  
**Data source:** OpenLigaDB  
**Database:** PostgreSQL  
**Dashboard:** Streamlit  
**Programming language:** Python