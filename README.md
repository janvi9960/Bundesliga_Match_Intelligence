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
| Pytest | Automated testing |
| OpenLigaDB API | Bundesliga match data source |

## Project Structure

```text
Bundesliga_Match_Intelligence/
|
+-- dashboard/          # Streamlit dashboard
+-- data/
|   +-- raw/            # Raw source JSON files (not included in GitHub)
+-- docs/               # Project documentation
+-- outputs/
|   +-- processed/      # Processed datasets
+-- sql/                # SQL analysis queries
+-- src/
|   +-- database/       # Database connection and loading
|   +-- etl/            # Data extraction and refresh
|   +-- models/         # Elo and season simulation models
|   +-- validation/     # Data quality checks
|   +-- pipeline.py     # Pipeline execution
+-- tests/              # Automated tests
+-- .env.example        # Environment variable template
+-- .gitignore
+-- requirements.txt
+-- README.md
```

## Dataset Overview

The project uses historical match data from OpenLigaDB for:

- Bundesliga 1 (BL1)
- Bundesliga 2 (BL2)

The dataset covers the 2010-2026 seasons.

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

- `dim_team` - Team information.
- `dim_venue` - Stadium and venue information.
- `fact_match` - Match results and details.
- `fact_goal` - Individual goal records.
- `elo_rating` - Historical team Elo ratings.
- `sim_results` - Season simulation results.
- `dq_results` - Data quality validation results.
- `etl_run_log` - Pipeline execution history.

## ETL Pipeline

The project uses a Python-based ETL pipeline with two execution modes.

### Full Mode

Processes all locally available raw JSON data, rebuilds the processed datasets, and loads the data into PostgreSQL.

```powershell
python -m src.pipeline --mode full
```

### Incremental Mode

Refreshes match data from OpenLigaDB, processes the updated local raw data, and loads changed matches into PostgreSQL.

Historical local JSON files are still required because the pipeline rebuilds the processed datasets from local raw data.

```powershell
python -m src.pipeline --mode incremental
```

### Pipeline Workflow

1. Refresh match data from the API when incremental mode is selected.
2. Extract match and league table data from local JSON files.
3. Transform raw JSON into structured datasets.
4. Load data into PostgreSQL.
5. Calculate historical Elo ratings.
6. Validate database records and data quality.
7. Store execution logs and data quality results.

## Data Quality and Testing

The project includes checks for duplicate records, missing identifiers, invalid scores, match outcomes, league table consistency, Elo ratings, and simulation probabilities.

Validation results are stored in `dq_results`, while pipeline execution history is maintained in `etl_run_log`.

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

### Model Evaluation

The Elo model is evaluated against a baseline prediction model using historical training and testing data.

Latest evaluation:

| Metric | Elo Model | Baseline |
|---|---:|---:|
| Brier Score | 0.6182 | 0.6495 |
| Accuracy | 0.4800 | 0.4370 |

Lower Brier scores indicate better probabilistic predictions.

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

```powershell
python -m streamlit run dashboard/app.py --server.port 8502
```

Open in your browser:

http://localhost:8502

## Installation and Setup

### 1. Clone the Repository

```powershell
git clone https://github.com/janvi9960/Bundesliga_Match_Intelligence.git
cd Bundesliga_Match_Intelligence
```

### 2. Create a Virtual Environment

```powershell
python -m venv venv
```

Activate it:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure PostgreSQL

Install PostgreSQL and create a database named:

`bundesliga_intelligence`

### 5. Configure Environment Variables

Copy `.env.example` to `.env` and configure your PostgreSQL connection details.

Required variables:

- `DB_HOST`
- `DB_NAME`
- `DB_USER`
- `DB_PORT`
- `DB_PASSWORD`

Never upload your `.env` file or database password to GitHub.

### 6. Prepare Historical Raw Data

The historical JSON files are not included in this GitHub repository.

Before running either pipeline mode, obtain the historical match and league-table JSON files from OpenLigaDB and place them in:

```text
data/raw/
```

Match files must follow this naming convention:

- `bl1_2010.json`, `bl1_2011.json`, ...
- `bl2_2010.json`, `bl2_2011.json`, ...

League-table files must follow this naming convention:

- `bl1_table_2010.json`, `bl1_table_2011.json`, ...
- `bl2_table_2010.json`, `bl2_table_2011.json`, ...

Each match JSON file must contain a list of match records. The league-table files contain the corresponding league table data.

The raw data folder is excluded from GitHub through `.gitignore`.

### 7. Run the Pipeline

Full mode:

```powershell
python -m src.pipeline --mode full
```

Incremental mode:

```powershell
python -m src.pipeline --mode incremental
```

### 8. Run Automated Tests

```powershell
python -m pytest -v
```

### 9. Launch the Dashboard

```powershell
python -m streamlit run dashboard/app.py --server.port 8502
```

## Project Status

The project includes:

- Historical Bundesliga 1 and Bundesliga 2 data processing.
- PostgreSQL database integration.
- Automated ETL and incremental data refresh.
- Data quality validation and execution logging.
- Historical Elo rating calculations.
- Monte Carlo season simulations.
- SQL-based football analytics.
- Automated tests.
- Interactive Streamlit dashboard.