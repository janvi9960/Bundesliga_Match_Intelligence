# Bundesliga Match Intelligence

An end-to-end football analytics project focused on Germany's Bundesliga 1 (BL1) and Bundesliga 2 (BL2).

The project collects historical football match data, stores and validates it in PostgreSQL, analyzes team and match performance, calculates Elo ratings, and uses Monte Carlo simulation to estimate season outcomes.

## Project Objectives

- Analyze Bundesliga 1 and Bundesliga 2 match history.
- Build a structured PostgreSQL database.
- Automate data extraction, transformation, and loading (ETL).
- Validate data quality and maintain pipeline execution logs.
- Calculate team strength using an Elo rating model.
- Simulate league seasons and estimate title, top-four, and relegation probabilities.
- Present insights through an interactive Streamlit dashboard.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data processing, ETL, analytics and modelling |
| PostgreSQL | Relational database |
| Pandas and NumPy | Data manipulation and numerical computation |
| SQL | Data analysis and database queries |
| Streamlit | Interactive dashboard |
| Plotly | Data visualization |
| Scikit-learn | Model evaluation and supporting analytics |
| Pytest | Automated testing |
| OpenLigaDB API | Bundesliga match data source |

## Project Structure

```text
Bundesliga_Match_Intelligence/
�
+-- dashboard/          # Streamlit dashboard
+-- data/
�   +-- raw/            # Raw source data
+-- docs/               # Project documentation
+-- outputs/
�   +-- processed/      # Processed datasets
+-- sql/                # SQL queries
+-- src/
�   +-- database/       # Database connection and loading
�   +-- etl/            # Data extraction and refresh
�   +-- models/         # Elo and season simulation models
�   +-- validation/     # Data quality checks
�   +-- pipeline.py     # Pipeline execution
+-- tests/              # Automated tests
+-- .env.example        # Environment variable template
+-- .gitignore
+-- requirements.txt
+-- README.md

## Dataset Overview

The project uses historical match data from OpenLigaDB for:

- Bundesliga 1 (BL1)
- Bundesliga 2 (BL2)

The dataset covers the 2010�2026 seasons.

The latest database contains:

| Metric | Records |
|---|---:|
| Matches | 10,404 |
| Finished matches | 10,062 |
| Goals | 28,862 |
| Teams | 55 |
| League table records | 612 |
| Elo rating records | 20,124 |

The 2026 season includes unfinished fixtures.

## Database

PostgreSQL is used as the central relational database.

Main database tables include:

- `dim_team` � Team information.
- `dim_venue` � Stadium and venue information.
- `fact_match` � Match results and details.
- `fact_goal` � Individual goal records.
- `elo_rating` � Historical team Elo ratings.
- `sim_results` � Season simulation results.
- `dq_results` � Data quality validation results.
- `etl_run_log` � Pipeline execution history.



## ETL Pipeline

The project uses a Python-based ETL pipeline with two execution modes.

### Full Mode

Processes locally available raw JSON data and loads it into PostgreSQL.

Run:
python -m src.pipeline --mode full

### Incremental Mode

Refreshes raw match data from OpenLigaDB before processing updates.

Run:
python -m src.pipeline --mode incremental

### Pipeline Workflow

1. Extract match and league table data.
2. Transform raw JSON into structured datasets.
3. Load data into PostgreSQL.
4. Calculate historical Elo ratings.
5. Validate database records.
6. Store execution logs and data quality results.

## Data Quality and Testing

The project includes checks for duplicate records, missing identifiers, invalid scores, match outcomes, league table consistency, Elo ratings, and simulation probabilities.

Validation results are stored in dq_results.

Automated tests use Pytest.

**Latest test result: 12 tests passed.**

## Elo Rating Model

The project uses an Elo rating system to estimate the relative strength of Bundesliga teams.

Key features:
- Historical team performance.
- Match outcomes.
- Home advantage.
- Goal difference-based rating adjustments.
- Team ratings updated after completed matches.

Model parameters:
- K-factor: 36
- Home advantage: 80 Elo points.

## Season Simulation

A Monte Carlo simulation model estimates possible league outcomes.

The model:
- Simulates remaining fixtures using goal-scoring probabilities.
- Runs 10,000 simulations per season snapshot.
- Calculates expected final points.
- Estimates title-winning probability.
- Estimates top-four probability.
- Estimates relegation probability.
- Stores simulation results in PostgreSQL.

## Dashboard

The interactive dashboard is developed using Streamlit and Plotly.

It provides visual analysis of:
- Match results and statistics.
- Team Elo ratings.
- Historical performance.
- Season simulation results.

Run the dashboard using:

python -m streamlit run dashboard/app.py --server.port 8502

Open: http://localhost:8502


## Installation and Setup

### 1. Clone the Repository

git clone https://github.com/janvi9960/Bundesliga_Match_Intelligence.git

cd Bundesliga_Match_Intelligence

### 2. Create a Virtual Environment

python -m venv venv

Activate it:

.\venv\Scripts\Activate.ps1

### 3. Install Dependencies

pip install -r requirements.txt

### 4. Configure Environment Variables

Copy .env.example to .env and configure your PostgreSQL connection details.

Required variables:

- DB_HOST
- DB_NAME
- DB_USER
- DB_PORT
- DB_PASSWORD

Never upload your .env file or database password to GitHub.

### 5. Prepare Historical Raw Data

The historical JSON files are not included in this GitHub repository.

Before running the full pipeline, obtain the raw match and league-table JSON files and place them in:

data/raw/

Match files must follow this naming format:

- bl1_2010.json, bl1_2011.json, ...
- bl2_2010.json, bl2_2011.json, ...

Each match JSON file must contain a list of match records.

The raw data folder is excluded from GitHub through .gitignore.

### 6. Run the Pipeline

Full mode (uses locally available historical JSON files):

python -m src.pipeline --mode full

Incremental mode (refreshes API data before processing):

python -m src.pipeline --mode incremental

### 7. Run Automated Tests

python -m pytest -v

### 8. Launch the Dashboard

python -m streamlit run dashboard/app.py --server.port 8502

## Project Status

The project includes historical data processing, PostgreSQL integration, Elo ratings, season simulations, data quality validation, automated tests, and an interactive dashboard.



