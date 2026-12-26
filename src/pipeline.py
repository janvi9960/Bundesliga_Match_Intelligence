
import argparse
import time
from pathlib import Path

import pandas as pd

from src.etl.extract_data import (
    load_all_match_data,
    get_available_seasons
)
from src.etl.api_refresh import refresh_raw_data
from src.etl.transform_data import transform_match
from src.etl.transform_goals import transform_goals
from src.etl.transform_tables import (
    load_table_data,
    transform_table,
    get_available_table_seasons
)
from src.database.db_connection import get_connection
from src.database.load_data import (
    main as load_database,
    load_incremental_matches,
    load_table_validation
)
from src.models.elo_model import main as run_elo
from src.validation.validate_data import validate_data


BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs" / "processed"

LEAGUES = ["bl1", "bl2"]

MAX_ATTEMPTS = 3


def create_pipeline_log():
    """Create a parent-level ETL execution log."""

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO etl_run_log (
                pipeline_name,
                start_time,
                status,
                rows_processed
            )
            VALUES (
                %s,
                CURRENT_TIMESTAMP,
                %s,
                %s
            )
            RETURNING run_id;
            """,
            ("Bundesliga Match Intelligence", "RUNNING", 0)
        )

        run_id = cursor.fetchone()[0]
        conn.commit()
        cursor.close()

        return run_id

    finally:
        conn.close()


def update_pipeline_log(run_id, status, rows_processed, error=None):
    """Update the parent-level pipeline execution log."""

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE etl_run_log
            SET
                end_time = CURRENT_TIMESTAMP,
                status = %s,
                rows_processed = %s,
                error_message = %s
            WHERE run_id = %s;
            """,
            (status, rows_processed, error, run_id)
        )

        conn.commit()
        cursor.close()

    finally:
        conn.close()



def transform_all_data():
    """Rebuild processed CSV files from all available saved raw JSON."""

    print("\n========== STEP 1: DATA EXTRACTION ==========")

    raw_matches = load_all_match_data()

    if not raw_matches:
        raise ValueError("No raw match data found.")

    matches_df = pd.DataFrame(
        [transform_match(match) for match in raw_matches]
    )

    if matches_df["match_id"].duplicated().any():
        raise ValueError("Duplicate match IDs found.")

    if len(matches_df) != len(raw_matches):
        raise ValueError("Match transformation count does not match raw data.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\n========== STEP 2: MATCH TRANSFORMATION ==========")

    matches_df.to_csv(
        OUTPUT_DIR / "matches.csv",
        index=False,
        encoding="utf-8"
    )

    print("Matches transformed:", len(matches_df))

    print("\n========== STEP 3: GOAL TRANSFORMATION ==========")

    goals = []

    for match in raw_matches:
        goals.extend(transform_goals(match))

    goals_df = pd.DataFrame(goals)

    goals_df.to_csv(
        OUTPUT_DIR / "goals.csv",
        index=False,
        encoding="utf-8"
    )

    print("Goals transformed:", len(goals_df))

    print("\n========== STEP 4: LEAGUE TABLE TRANSFORMATION ==========")

    tables = []

    for league in LEAGUES:
        seasons = get_available_table_seasons(league)

        if not seasons:
            raise FileNotFoundError(
                f"No league table files found for {league}."
            )

        for season in seasons:
            raw_table = load_table_data(league, season)

            if len(raw_table) != 18:
                raise ValueError(
                    f"Expected 18 teams in {league} {season}, "
                    f"found {len(raw_table)}."
                )

            transformed = transform_table(
                league,
                season,
                raw_table
            )

            tables.extend(transformed)

    tables_df = pd.DataFrame(tables)

    tables_df.to_csv(
        OUTPUT_DIR / "league_tables.csv",
        index=False,
        encoding="utf-8"
    )

    print("League table records transformed:", len(tables_df))

    print("\n========== TRANSFORMATION SUMMARY ==========")
    print("Matches:", len(matches_df))
    print("Goals:", len(goals_df))
    print("League tables:", len(tables_df))

    return (
        len(matches_df)
        + len(goals_df)
        + len(tables_df)
    )


def execute_pipeline_steps(mode):
    """Execute the workflow according to the selected mode."""

    print("\n========== BUNDESLIGA MATCH INTELLIGENCE ==========")
    print("Execution mode:", mode.upper())

    # STEP 0: Refresh API data only in incremental mode.
    if mode == "incremental":

        print("\n========== STEP 0: INCREMENTAL API REFRESH ==========")

        changed_matches, total_matchdays, total_records = refresh_raw_data()

        print("\n========== REFRESH SUMMARY ==========")
        print("Changed matches:", len(changed_matches))
        print("Matchdays checked:", total_matchdays)
        print("API records retrieved:", total_records)

    else:
        print("\nFULL MODE: Using saved raw JSON files.")
        print("No API requests will be made.")

    # STEP 1–4: Rebuild all processed CSV files.
    # Required because data-quality validation reads these CSVs.
    rows_processed = transform_all_data()

    # STEP 5: Database loading.
    print("\n========== STEP 5: DATABASE LOADING ==========")

    if mode == "full":

        load_database()

    else:

        loaded_matches, loaded_goals = load_incremental_matches(
            changed_matches
        )

        print("\n========== INCREMENTAL LOAD SUMMARY ==========")
        print("Matches loaded:", loaded_matches)
        print("Goals loaded:", loaded_goals)

        # Update table validation after the changed matches are committed.
        conn = get_connection()

        try:
            with conn.cursor() as cursor:
                load_table_validation(cursor)

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    # STEP 6: Recalculate Elo ratings using database match history.
    print("\n========== STEP 6: ELO RATING CALCULATION ==========")
    run_elo()

    # STEP 7: Run data-quality validation.
    print("\n========== STEP 7: DATA QUALITY VALIDATION ==========")
    validate_data()

    print("\n========== PIPELINE STEPS COMPLETED ==========")

    return rows_processed

def run_pipeline(mode="full"):
    """Run the selected pipeline mode with three attempts."""

    run_id = create_pipeline_log()
    rows_processed = 0

    for attempt in range(1, MAX_ATTEMPTS + 1):

        try:
            print(
                f"\n========== PIPELINE ATTEMPT "
                f"{attempt}/{MAX_ATTEMPTS} =========="
            )

            rows_processed = execute_pipeline_steps(mode)

            update_pipeline_log(
                run_id,
                "SUCCESS",
                rows_processed
            )

            print("\n========================================")
            print("PIPELINE COMPLETED SUCCESSFULLY!")
            print("Execution mode:", mode.upper())
            print("Run ID:", run_id)
            print("Rows processed:", rows_processed)
            print("========================================")

            return

        except Exception as error:

            print("\nPIPELINE ATTEMPT FAILED!")
            print("Error:", str(error))

            if attempt < MAX_ATTEMPTS:

                delay = 2 ** attempt

                print(f"Retrying in {delay} seconds...")
                time.sleep(delay)

            else:

                update_pipeline_log(
                    run_id,
                    "FAILED",
                    rows_processed,
                    str(error)[:4000]
                )

                print("\nPIPELINE FAILED AFTER THREE ATTEMPTS.")
                raise


def main():
    """Parse command-line arguments and start the pipeline."""

    parser = argparse.ArgumentParser(
        description="Bundesliga Match Intelligence ETL Pipeline"
    )

    parser.add_argument(
        "--mode",
        choices=["full", "incremental"],
        default="full",
        help="full: rebuild from local raw data; incremental: refresh API data first"
    )

    args = parser.parse_args()

    run_pipeline(args.mode)


if __name__ == "__main__":
    main()
