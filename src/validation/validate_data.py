
from pathlib import Path

import pandas as pd

from src.database.db_connection import get_connection


BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "outputs" / "processed"


def load_processed_data():
    matches = pd.read_csv(DATA_DIR / "matches.csv")
    goals = pd.read_csv(DATA_DIR / "goals.csv")
    tables = pd.read_csv(DATA_DIR / "league_tables.csv")
    return matches, goals, tables


def add_result(results, name, severity, failed, details):
    results.append({
        "rule_name": name,
        "severity": severity,
        "status": "PASS" if failed == 0 else "FAIL",
        "failed_records": int(failed),
        "details": details
    })


def run_validations():
    matches, goals, tables = load_processed_data()
    results = []

    print("\n========== DATA QUALITY VALIDATION ==========")
    print("Matches:", len(matches))
    print("Goals:", len(goals))
    print("League table records:", len(tables))

    # 1. Duplicate match IDs
    add_result(
        results, "Unique match IDs", "ERROR",
        matches["match_id"].duplicated().sum(),
        "Match IDs must be unique."
    )

    # 2. Duplicate goal IDs
    add_result(
        results, "Unique goal IDs", "ERROR",
        goals["goal_id"].duplicated().sum(),
        "Goal IDs must be unique."
    )

    # 3. Duplicate team-season records
    add_result(
        results, "Unique team-season records", "ERROR",
        tables.duplicated(
            subset=["league", "season", "team_id"]
        ).sum(),
        "A team must have one record per league season."
    )

    # 4. Missing match IDs
    add_result(
        results, "Missing match IDs", "ERROR",
        matches["match_id"].isna().sum(),
        "Every match requires an ID."
    )

    # 5. Missing team IDs
    add_result(
        results, "Missing match team IDs", "ERROR",
        (
            matches["home_team_id"].isna()
            | matches["away_team_id"].isna()
        ).sum(),
        "Every match requires home and away team IDs."
    )

    # 6. Same home and away team
    add_result(
        results, "Different home and away teams", "ERROR",
        (
            matches["home_team_id"]
            == matches["away_team_id"]
        ).sum(),
        "A team cannot play against itself."
    )

    # 7. Negative home scores
    add_result(
        results, "Non-negative home scores", "ERROR",
        (matches["home_goals"] < 0).sum(),
        "Home scores cannot be negative."
    )

    # 8. Negative away scores
    add_result(
        results, "Non-negative away scores", "ERROR",
        (matches["away_goals"] < 0).sum(),
        "Away scores cannot be negative."
    )

        # 9. Valid match outcomes (finished matches only)
    finished = matches[
        matches["is_finished"].fillna(False)
    ]

    expected = pd.Series(
        "Draw",
        index=finished.index
    )

    expected.loc[
        finished["home_goals"] > finished["away_goals"]
    ] = "Home Win"

    expected.loc[
        finished["home_goals"] < finished["away_goals"]
    ] = "Away Win"

    add_result(
        results, "Match outcome consistency", "ERROR",
        (finished["outcome"] != expected).sum(),
        "Match outcome must agree with final scores."
    )

    # 10. Valid goal-to-match relationship
    add_result(
        results, "Goals linked to existing matches", "ERROR",
        (~goals["match_id"].isin(matches["match_id"])).sum(),
        "Every goal must reference an existing match."
    )

    # 11. Non-negative goal minutes
    add_result(
        results, "Non-negative goal minutes", "ERROR",
        (goals["match_minute"] < 0).sum(),
        "Goal minutes cannot be negative."
    )

    # 12. Goal minute source anomalies
    add_result(
        results, "Unusual goal minutes above 130", "WARNING",
        (goals["match_minute"] > 130).sum(),
        "Review unusual source minute values; do not modify automatically."
    )

    # 13. Missing scorer names
    add_result(
        results, "Missing scorer names", "WARNING",
        goals["scorer_name"].isna().sum(),
        "Some source records do not provide scorer names."
    )

    # 14. Missing scoring team IDs
    add_result(
        results, "Missing scoring team IDs", "WARNING",
        goals["scoring_team_id"].isna().sum(),
        "Some source records do not provide scoring team IDs."
    )

    # 15. Missing goal score snapshots
    missing_scores = (
        goals["score_team1"].isna()
        | goals["score_team2"].isna()
    ).sum()

    add_result(
        results, "Missing goal score snapshots", "WARNING",
        missing_scores,
        "Review source records with incomplete score snapshots."
    )

    # 16. Non-negative league points
    add_result(
        results, "Non-negative league points", "ERROR",
        (tables["points"] < 0).sum(),
        "League points cannot be negative."
    )

    # 17. Non-negative matches played
    add_result(
        results, "Non-negative matches played", "ERROR",
        (tables["matches_played"] < 0).sum(),
        "Matches played cannot be negative."
    )

    # 18. League points formula
    incorrect_points = (
        tables["points"] != (
            tables["wins"] * 3 + tables["draws"]
        )
    ).sum()

    add_result(
        results, "League points calculation", "ERROR",
        incorrect_points,
        "Points should equal 3 times wins plus draws."
    )

    # 19. Goal difference formula
    incorrect_difference = (
        tables["goal_difference"]
        != tables["goals_for"] - tables["goals_against"]
    ).sum()

    add_result(
        results, "League goal difference calculation", "ERROR",
        incorrect_difference,
        "Goal difference must equal goals for minus goals against."
    )

    # 20. Matches played formula
    incorrect_played = (
        tables["matches_played"]
        != tables["wins"] + tables["draws"] + tables["losses"]
    ).sum()

    add_result(
        results, "League matches played calculation", "ERROR",
        incorrect_played,
        "Matches played must equal wins plus draws plus losses."
    )

    return results


def run_database_validations(conn):
    results = []
    cursor = conn.cursor()

    checks = [
        (
            "Elo ratings are positive",
            "ERROR",
            """
            SELECT COUNT(*) FROM elo_rating
            WHERE rating_before <= 0
               OR rating_after <= 0
               OR k_factor <= 0
               OR rating_before IS NULL
               OR rating_after IS NULL
               OR k_factor IS NULL;
            """,
            "Elo ratings and K-factors must be positive."
        ),
        (
            "Unique Elo team-match records",
            "ERROR",
            """
            SELECT COUNT(*) FROM (
                SELECT team_id, match_id
                FROM elo_rating
                GROUP BY team_id, match_id
                HAVING COUNT(*) > 1
            ) duplicates;
            """,
            "Each team must have one Elo record per match."
        ),
        (
            "Simulation probabilities within range",
            "ERROR",
            """
            SELECT COUNT(*) FROM sim_results
            WHERE p_title NOT BETWEEN 0 AND 1
               OR p_top4 NOT BETWEEN 0 AND 1
               OR p_relegation NOT BETWEEN 0 AND 1
               OR p_title IS NULL
               OR p_top4 IS NULL
               OR p_relegation IS NULL;
            """,
            "Simulation probabilities must be between zero and one."
        ),
        (
            "Positive simulation counts",
            "ERROR",
            """
            SELECT COUNT(*) FROM sim_results
            WHERE n_sims IS NULL OR n_sims <= 0;
            """,
            "Simulation count must be positive."
        ),
        (
            "Valid team dimension records",
            "ERROR",
            """
            SELECT COUNT(*) FROM dim_team
            WHERE team_id IS NULL
               OR team_name IS NULL
               OR TRIM(team_name) = '';
            """,
            "Team IDs and names must be present."
        ),
        (
            "Valid venue dimension records",
            "WARNING",
            """
            SELECT COUNT(*) FROM dim_venue
            WHERE stadium IS NULL OR TRIM(stadium) = '';
            """,
            "Some source venue records have missing stadium names."
        ),
        (
            "Valid venue city information",
            "WARNING",
            """
            SELECT COUNT(*) FROM dim_venue
            WHERE city IS NULL OR TRIM(city) = '';
            """,
            "Some source venue records have missing city names."
        ),
        (
            "Valid match team references",
            "ERROR",
            """
            SELECT COUNT(*)
            FROM fact_match m
            LEFT JOIN dim_team h ON m.home_team_id = h.team_id
            LEFT JOIN dim_team a ON m.away_team_id = a.team_id
            WHERE h.team_id IS NULL OR a.team_id IS NULL;
            """,
            "Every match must reference valid home and away teams."
        ),
        (
            "Valid match league references",
            "ERROR",
            """
            SELECT COUNT(*)
            FROM fact_match m
            LEFT JOIN dim_league l
            ON m.league_shortcut = l.league_shortcut
            WHERE l.league_shortcut IS NULL;
            """,
            "Every match must reference a valid league."
        ),
        (
            "Valid match venue references",
            "ERROR",
            """
            SELECT COUNT(*)
            FROM fact_match m
            LEFT JOIN dim_venue v ON m.venue_id = v.venue_id
            WHERE m.venue_id IS NOT NULL
              AND v.venue_id IS NULL;
            """,
            "Non-null venue IDs must reference existing venues."
        ),
        (
            "Official versus computed league points",
            "WARNING",
            """
            SELECT COUNT(*) FROM table_validation
            WHERE points_diff <> 0;
            """,
            "Known BL2 2010 source-data discrepancies require review."
        ),
        (
            "Simulation probability totals",
            "ERROR",
            """
            SELECT COUNT(*)
            FROM (
                SELECT
                    league_shortcut,
                    season_start_year,
                    as_of_matchday
                FROM sim_results
                GROUP BY
                    league_shortcut,
                    season_start_year,
                    as_of_matchday
                HAVING
                    ABS(SUM(p_title) - 1.0) > 0.01
                    OR ABS(SUM(p_top4) - 4.0) > 0.01
                    OR ABS(SUM(p_relegation) - 3.0) > 0.01
            ) invalid_groups;
            """,
            "Title, top-four and bottom-three probabilities should total 1, 4 and 3."
        )
    ]

    try:
        for name, severity, query, details in checks:
            cursor.execute(query)
            failed = cursor.fetchone()[0]

            add_result(
                results,
                name,
                severity,
                failed,
                details
            )
    finally:
        cursor.close()

    return results


def save_results(results):
    conn = get_connection()

    try:
        database_results = run_database_validations(conn)
        results.extend(database_results)

        print("\n========== DATABASE VALIDATION RESULTS ==========")

        for result in database_results:
            print(
                f'{result["status"]:4} | '
                f'{result["severity"]:7} | '
                f'{result["rule_name"]}: '
                f'{result["failed_records"]} failed'
            )

        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO etl_run_log (
                    pipeline_name,
                    start_time,
                    status,
                    rows_processed
                )
                VALUES (
                    'data_quality_validation',
                    CURRENT_TIMESTAMP,
                    'RUNNING',
                    0
                )
                RETURNING run_id;
            """)

            run_id = cursor.fetchone()[0]

            for result in results:
                cursor.execute("""
                    INSERT INTO dq_results (
                        run_id,
                        rule_name,
                        severity,
                        status,
                        failed_records,
                        details
                    )
                    VALUES (%s, %s, %s, %s, %s, %s);
                """, (
                    run_id,
                    result["rule_name"],
                    result["severity"],
                    result["status"],
                    result["failed_records"],
                    result["details"]
                ))

            error_failures = sum(
                1 for r in results
                if r["severity"] == "ERROR"
                and r["status"] == "FAIL"
            )

            overall_status = (
                "FAILED" if error_failures > 0 else "SUCCESS"
            )

            cursor.execute("""
                UPDATE etl_run_log
                SET end_time = CURRENT_TIMESTAMP,
                    status = %s,
                    rows_processed = %s
                WHERE run_id = %s;
            """, (
                overall_status,
                len(results),
                run_id
            ))

            conn.commit()

            print("\nValidation run ID:", run_id)
            print("Pipeline status:", overall_status)
            print("Results saved to dq_results.")

        finally:
            cursor.close()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def validate_data():
    results = run_validations()

    print("\n========== VALIDATION RESULTS ==========")

    for result in results:
        print(
            f'{result["status"]:4} | '
            f'{result["severity"]:7} | '
            f'{result["rule_name"]}: '
            f'{result["failed_records"]} failed'
        )

    print("\nTotal rules:", len(results))
    print(
        "Passed:",
        sum(r["status"] == "PASS" for r in results)
    )
    print(
        "Failed:",
        sum(r["status"] == "FAIL" for r in results)
    )

    save_results(results)

    error_failures = [
        result for result in results
        if result["severity"] == "ERROR"
        and result["status"] == "FAIL"
    ]

    if error_failures:
        raise RuntimeError(
            f"Data validation failed: "
            f"{len(error_failures)} ERROR-level rule(s) failed."
        )

    print("\n========== VALIDATION COMPLETED ==========")

    return results


if __name__ == "__main__":
    validate_data()
