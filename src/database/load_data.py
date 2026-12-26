
import json
from pathlib import Path
from datetime import datetime

import pandas as pd
from psycopg2.extras import execute_values

from src.database.db_connection import get_connection


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"

MATCHES_CSV = PROJECT_ROOT / "outputs" / "processed" / "matches.csv"
GOALS_CSV = PROJECT_ROOT / "outputs" / "processed" / "goals.csv"
TABLES_CSV = PROJECT_ROOT / "outputs" / "processed" / "league_tables.csv"


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def parse_timestamp(value):
    """Parse a timestamp while preserving timezone information."""

    if not value:
        return None

    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def clean_value(value):
    """Convert pandas missing values to Python None."""

    if value is None or pd.isna(value):
        return None

    return value


def clean_integer(value):
    """Convert a value to integer or None."""

    value = clean_value(value)

    if value is None:
        return None

    return int(value)


def clean_boolean(value):
    """Convert a value to boolean safely."""

    value = clean_value(value)

    if value is None:
        return False

    return bool(value)


# ============================================================
# 1. LOAD DIMENSIONS
# ============================================================

def load_dimensions(cursor):
    """Load unique teams and venues from raw JSON files."""

    teams = {}
    venues = {}

    for file_path in sorted(RAW_DIR.glob("*.json")):

        with open(file_path, "r", encoding="utf-8") as file:
            matches = json.load(file)

        if not isinstance(matches, list):
            continue

        for match in matches:

            if not isinstance(match, dict) or "matchID" not in match:
                continue

            for key in ("team1", "team2"):

                team = match.get(key) or {}
                team_id = team.get("teamId")

                if team_id is not None:

                    teams[team_id] = (
                        team_id,
                        team.get("teamName"),
                        team.get("shortName"),
                        team.get("teamIconUrl")
                    )

            location = match.get("location") or {}
            venue_id = location.get("locationID")

            if venue_id is not None:

                stadium = location.get("locationStadium")
                city = location.get("locationCity")

                venues[venue_id] = (
                    venue_id,
                    stadium.strip() or None if stadium else None,
                    city.strip() or None if city else None
                )

    # Load teams.
    if teams:

        execute_values(
            cursor,
            """
            INSERT INTO dim_team
                (team_id, team_name, short_name, icon_url)
            VALUES %s
            ON CONFLICT (team_id) DO UPDATE SET
                team_name = EXCLUDED.team_name,
                short_name = COALESCE(
                    EXCLUDED.short_name, dim_team.short_name
                ),
                icon_url = COALESCE(
                    EXCLUDED.icon_url, dim_team.icon_url
                )
            """,
            list(teams.values())
        )

    # Load venues.
    if venues:

        execute_values(
            cursor,
            """
            INSERT INTO dim_venue
                (venue_id, stadium, city)
            VALUES %s
            ON CONFLICT (venue_id) DO UPDATE SET
                stadium = COALESCE(
                    EXCLUDED.stadium, dim_venue.stadium
                ),
                city = COALESCE(
                    EXCLUDED.city, dim_venue.city
                )
            """,
            list(venues.values())
        )

    print("Unique teams:", len(teams))
    print("Unique venues:", len(venues))


# ============================================================
# 2. LOAD FACT MATCHES
# ============================================================

def load_fact_matches(cursor):
    """Load match records into fact_match."""

    if not MATCHES_CSV.exists():

        raise FileNotFoundError(
            f"Processed matches file not found: {MATCHES_CSV}"
        )

    df = pd.read_csv(MATCHES_CSV)

    # Validate required CSV columns.
    required_columns = [
        "match_id",
        "home_goals",
        "away_goals"
    ]

    for column in required_columns:

        if column not in df.columns:

            raise ValueError(
                f"Required column missing from matches.csv: {column}"
            )

    df["match_id"] = df["match_id"].astype(int)

    if df["match_id"].duplicated().any():

        raise ValueError(
            "Duplicate match IDs found in matches.csv"
        )

    match_lookup = df.set_index("match_id").to_dict("index")

    rows = []
    seen_match_ids = set()

    # Read raw JSON files.
    for file_path in sorted(RAW_DIR.glob("*.json")):

        with open(file_path, "r", encoding="utf-8") as file:
            matches = json.load(file)

        if not isinstance(matches, list):
            continue

        for match in matches:

            if not isinstance(match, dict) or "matchID" not in match:
                continue

            match_id = int(match["matchID"])

            # Detect duplicate raw match IDs.
            if match_id in seen_match_ids:

                raise ValueError(
                    f"Duplicate match ID in raw files: {match_id}"
                )

            seen_match_ids.add(match_id)

            if match_id not in match_lookup:

                raise ValueError(
                    f"Match {match_id} missing from matches.csv"
                )

            csv_match = match_lookup[match_id]

            team1 = match.get("team1") or {}
            team2 = match.get("team2") or {}
            group = match.get("group") or {}
            location = match.get("location") or {}

            # Extract halftime scores.
            halftime = next(
                (
                    result
                    for result in (match.get("matchResults") or [])
                    if result.get("resultTypeKind") == "HalfTime"
                ),
                None
            )

            halftime_home = (
                clean_integer(halftime.get("pointsTeam1"))
                if halftime else None
            )

            halftime_away = (
                clean_integer(halftime.get("pointsTeam2"))
                if halftime else None
            )

            # Validate UTC kickoff timestamp.
            kickoff = parse_timestamp(
                match.get("matchDateTimeUTC")
            )

            if (
                kickoff is None
                or kickoff.utcoffset() is None
                or kickoff.utcoffset().total_seconds() != 0
            ):

                raise ValueError(
                    f"Invalid UTC kickoff timestamp for match {match_id}"
                )

            last_update = parse_timestamp(
                match.get("lastUpdateDateTime")
            )

            # Read final scores.
            home_goals = clean_integer(
                csv_match["home_goals"]
            )

            away_goals = clean_integer(
                csv_match["away_goals"]
            )

            is_finished = bool(
                match.get("matchIsFinished")
            )

            # Finished matches must have official final scores.
            if is_finished and (
                home_goals is None or away_goals is None
            ):

                raise ValueError(
                    f"Finished match {match_id} is missing "
                    f"its official final score."
                )

            # Unfinished matches may have NULL final scores.
            attendance = clean_integer(
                match.get("numberOfViewers")
            )

            rows.append((
                match_id,
                match.get("leagueShortcut"),
                match.get("leagueSeason"),
                group.get("groupOrderID"),
                kickoff,
                team1.get("teamId"),
                team2.get("teamId"),
                halftime_home,
                halftime_away,
                home_goals,
                away_goals,
                is_finished,
                attendance,
                location.get("locationID"),
                last_update
            ))

    # Validate match counts.
    if len(rows) != len(df):

        raise ValueError(
            f"Mismatch between raw matches and matches.csv. "
            f"Raw matches: {len(rows)}, CSV matches: {len(df)}"
        )

    # Validate match IDs between raw JSON and processed CSV.
    csv_match_ids = set(df["match_id"])

    if seen_match_ids != csv_match_ids:

        raise ValueError(
            "Raw match IDs and processed CSV match IDs do not match."
        )

    # Insert or update fact matches.
    if rows:

        execute_values(
            cursor,
            """
            INSERT INTO fact_match (
                match_id,
                league_shortcut,
                season_start_year,
                matchday,
                kickoff_utc,
                home_team_id,
                away_team_id,
                home_goals_ht,
                away_goals_ht,
                home_goals_ft,
                away_goals_ft,
                is_finished,
                attendance,
                venue_id,
                last_update_source
            )
            VALUES %s
            ON CONFLICT (match_id) DO UPDATE SET
                league_shortcut = EXCLUDED.league_shortcut,
                season_start_year = EXCLUDED.season_start_year,
                matchday = EXCLUDED.matchday,
                kickoff_utc = EXCLUDED.kickoff_utc,
                home_team_id = EXCLUDED.home_team_id,
                away_team_id = EXCLUDED.away_team_id,
                home_goals_ht = EXCLUDED.home_goals_ht,
                away_goals_ht = EXCLUDED.away_goals_ht,
                home_goals_ft = EXCLUDED.home_goals_ft,
                away_goals_ft = EXCLUDED.away_goals_ft,
                is_finished = EXCLUDED.is_finished,
                attendance = EXCLUDED.attendance,
                venue_id = EXCLUDED.venue_id,
                last_update_source = EXCLUDED.last_update_source
            """,
            rows,
            page_size=1000
        )

    print("Fact matches loaded:", len(rows))

    print(
        "Finished matches:",
        sum(row[11] for row in rows)
    )

    print(
        "Unfinished matches:",
        sum(not row[11] for row in rows)
    )

    print(
        "Matches without verified halftime:",
        sum(
            row[7] is None or row[8] is None
            for row in rows
        )
    )


# ============================================================
# 3. LOAD FACT GOALS
# ============================================================

def load_fact_goals(cursor):
    """Replace all goal records during a full database reload."""

    print("\n========== LOADING FACT GOALS ==========")

    if not GOALS_CSV.exists():

        raise FileNotFoundError(
            f"Processed goals file not found: {GOALS_CSV}"
        )

    goals_df = pd.read_csv(GOALS_CSV)

    columns = [
        "goal_id",
        "match_id",
        "match_minute",
        "scorer_id",
        "scorer_name",
        "score_team1",
        "score_team2",
        "is_penalty",
        "is_own_goal",
        "is_overtime"
    ]

    # Validate required columns.
    for column in columns:

        if column not in goals_df.columns:

            raise ValueError(
                f"Required column missing from goals.csv: {column}"
            )

    goals_df = goals_df[columns]

    rows = []
    seen_goal_ids = set()

    for row in goals_df.itertuples(index=False, name=None):

        goal_id = clean_integer(row[0])
        match_id = clean_integer(row[1])

        if goal_id is None or match_id is None:

            raise ValueError(
                "Goal ID or match ID is missing in goals.csv."
            )

        if goal_id in seen_goal_ids:

            raise ValueError(
                f"Duplicate goal ID found: {goal_id}"
            )

        seen_goal_ids.add(goal_id)

        rows.append((
            goal_id,
            match_id,
            clean_integer(row[2]),
            clean_integer(row[3]),
            clean_value(row[4]),
            clean_integer(row[5]),
            clean_integer(row[6]),
            clean_boolean(row[7]),
            clean_boolean(row[8]),
            clean_boolean(row[9])
        ))

    # Full reload replaces the complete goal dataset.
    # This removes deleted or corrected source goal records.
    cursor.execute("DELETE FROM fact_goal")

    if rows:

        execute_values(
            cursor,
            """
            INSERT INTO fact_goal (
                goal_id,
                match_id,
                minute,
                scorer_id,
                scorer_name,
                score_home_after,
                score_away_after,
                is_penalty,
                is_own_goal,
                is_overtime
            )
            VALUES %s
            """,
            rows,
            page_size=1000
        )

    print("Fact goals loaded:", len(rows))

    print(
        "Missing minutes:",
        goals_df["match_minute"].isna().sum()
    )

    print(
        "Missing scorer names:",
        goals_df["scorer_name"].isna().sum()
    )

    print(
        "Missing home scores:",
        goals_df["score_team1"].isna().sum()
    )

    print(
        "Missing away scores:",
        goals_df["score_team2"].isna().sum()
    )


# ============================================================
# 4. LOAD TABLE VALIDATION
# ============================================================

def load_table_validation(cursor):
    """Compare valid official standings with calculated points.

    BL2 2010 is excluded because its source JSON contains
    placeholder standings with zero matches and zero points.
    """

    print("\n========== LOADING TABLE VALIDATION ==========")

    if not TABLES_CSV.exists():

        raise FileNotFoundError(
            f"League tables file not found: {TABLES_CSV}"
        )

    tables_df = pd.read_csv(TABLES_CSV)

    required_columns = [
        "league",
        "season",
        "team_id",
        "points"
    ]

    for column in required_columns:

        if column not in tables_df.columns:

            raise ValueError(
                f"Required column missing from league_tables.csv: {column}"
            )

    query = """
        WITH team_results AS (

            SELECT
                league_shortcut,
                season_start_year,
                home_team_id AS team_id,

                CASE
                    WHEN home_goals_ft > away_goals_ft THEN 3
                    WHEN home_goals_ft = away_goals_ft THEN 1
                    ELSE 0
                END AS points

            FROM fact_match
            WHERE is_finished = TRUE

            UNION ALL

            SELECT
                league_shortcut,
                season_start_year,
                away_team_id AS team_id,

                CASE
                    WHEN away_goals_ft > home_goals_ft THEN 3
                    WHEN away_goals_ft = home_goals_ft THEN 1
                    ELSE 0
                END AS points

            FROM fact_match
            WHERE is_finished = TRUE
        )

        SELECT
            league_shortcut,
            season_start_year,
            team_id,
            SUM(points) AS computed_points

        FROM team_results

        GROUP BY
            league_shortcut,
            season_start_year,
            team_id;
    """

    cursor.execute(query)
    computed_rows = cursor.fetchall()

    computed_lookup = {
        (row[0], row[1], row[2]): row[3]
        for row in computed_rows
    }

    rows = []
    skipped_placeholder_rows = 0

    for row in tables_df.itertuples(index=False):

        league = row.league
        season = int(row.season)
        team_id = int(row.team_id)

        # Exclude invalid BL2 2010 placeholder standings.
        if league == "bl2" and season == 2010:

            skipped_placeholder_rows += 1
            continue

        official_points = int(row.points)

        computed_points = computed_lookup.get(
            (league, season, team_id),
            0
        )

        points_diff = official_points - computed_points

        rows.append((
            league,
            season,
            team_id,
            official_points,
            computed_points,
            points_diff
        ))

    # Remove previously loaded invalid placeholder records.
    cursor.execute(
        """
        DELETE FROM table_validation
        WHERE league_shortcut = 'bl2'
          AND season_start_year = 2010
        """
    )

    insert_query = """
        INSERT INTO table_validation (
            league_shortcut,
            season_start_year,
            team_id,
            official_points,
            computed_points,
            points_diff
        )
        VALUES %s

        ON CONFLICT (
            league_shortcut,
            season_start_year,
            team_id
        )

        DO UPDATE SET
            official_points = EXCLUDED.official_points,
            computed_points = EXCLUDED.computed_points,
            points_diff = EXCLUDED.points_diff;
    """

    if rows:

        execute_values(
            cursor,
            insert_query,
            rows,
            page_size=500
        )

    print("Valid table validation records loaded:", len(rows))
    print("Placeholder rows skipped:", skipped_placeholder_rows)

    print(
        "Exact point matches:",
        sum(1 for row in rows if row[5] == 0)
    )

    print(
        "Point differences:",
        sum(1 for row in rows if row[5] != 0)
    )


# ============================================================
# 5. FULL DATABASE LOAD
# ============================================================

def main():
    """Execute the complete database loading process."""

    conn = get_connection()

    try:

        with conn.cursor() as cursor:

            print("\n========== LOADING DIMENSIONS ==========")
            load_dimensions(cursor)

            print("\n========== LOADING FACT MATCHES ==========")
            load_fact_matches(cursor)

            print("\n========== LOADING FACT GOALS ==========")
            load_fact_goals(cursor)

            print("\n========== LOADING TABLE VALIDATION ==========")
            load_table_validation(cursor)

        conn.commit()

        print("\nDATABASE LOAD COMPLETED SUCCESSFULLY!")

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


# ============================================================
# 6. INCREMENTAL MATCH AND GOAL LOADING
# ============================================================

def load_incremental_matches(changed_matches):
    """
    Update only changed matches and replace their complete
    goal records.

    Match and goal changes are committed in one transaction.
    """

    from src.etl.transform_data import transform_match
    from src.etl.transform_goals import transform_goals

    if not changed_matches:

        print("No changed matches to load.")
        return 0, 0

    match_rows = []
    goal_rows = []

    teams = {}
    venues = {}

    seen_match_ids = set()
    seen_goal_ids = set()

    for match in changed_matches:

        if not isinstance(match, dict):

            raise ValueError(
                "Invalid changed match record."
            )

        clean = transform_match(match)
        match_id = clean["match_id"]

        if match_id is None or match_id in seen_match_ids:

            raise ValueError(
                f"Missing or duplicate changed match ID: {match_id}"
            )

        seen_match_ids.add(match_id)

        team1 = match.get("team1") or {}
        team2 = match.get("team2") or {}
        group = match.get("group") or {}
        location = match.get("location") or {}

        # Collect dimension records.
        for team in (team1, team2):

            team_id = team.get("teamId")

            if team_id is not None:

                teams[team_id] = (
                    team_id,
                    team.get("teamName"),
                    team.get("shortName"),
                    team.get("teamIconUrl")
                )

        venue_id = location.get("locationID")

        if venue_id is not None:

            stadium = location.get("locationStadium")
            city = location.get("locationCity")

            venues[venue_id] = (
                venue_id,
                stadium.strip() or None if stadium else None,
                city.strip() or None if city else None
            )

        # Extract halftime scores.
        halftime = next(
            (
                result
                for result in (match.get("matchResults") or [])
                if result.get("resultTypeKind") == "HalfTime"
            ),
            None
        )

        halftime_home = (
            clean_integer(halftime.get("pointsTeam1"))
            if halftime else None
        )

        halftime_away = (
            clean_integer(halftime.get("pointsTeam2"))
            if halftime else None
        )

        # Validate kickoff timestamp.
        kickoff = parse_timestamp(
            match.get("matchDateTimeUTC")
        )

        if kickoff is None or kickoff.utcoffset() is None:

            raise ValueError(
                f"Missing or invalid UTC kickoff for match {match_id}"
            )

        if kickoff.utcoffset().total_seconds() != 0:

            raise ValueError(
                f"Kickoff is not UTC for match {match_id}"
            )

        last_update = parse_timestamp(
            match.get("lastUpdateDateTime")
        )

        home_goals = clean_integer(clean["home_goals"])
        away_goals = clean_integer(clean["away_goals"])

        if clean["is_finished"] and (
            home_goals is None or away_goals is None
        ):

            raise ValueError(
                f"Finished match {match_id} has no verified final score."
            )

        attendance = clean_integer(
            match.get("numberOfViewers")
        )

        match_rows.append((
            match_id,
            match.get("leagueShortcut"),
            match.get("leagueSeason"),
            group.get("groupOrderID"),
            kickoff,
            team1.get("teamId"),
            team2.get("teamId"),
            halftime_home,
            halftime_away,
            home_goals,
            away_goals,
            bool(clean["is_finished"]),
            attendance,
            venue_id,
            last_update
        ))

        # Transform and collect goal records.
        for goal in transform_goals(match):

            goal_id = goal["goal_id"]

            if goal_id is None or goal_id in seen_goal_ids:

                raise ValueError(
                    f"Missing or duplicate goal ID: {goal_id}"
                )

            seen_goal_ids.add(goal_id)

            goal_rows.append((
                int(goal_id),
                int(match_id),
                clean_integer(goal["match_minute"]),
                clean_integer(goal["scorer_id"]),
                clean_value(goal["scorer_name"]),
                clean_integer(goal["score_team1"]),
                clean_integer(goal["score_team2"]),
                clean_boolean(goal["is_penalty"]),
                clean_boolean(goal["is_own_goal"]),
                clean_boolean(goal["is_overtime"])
            ))

    # Start database transaction.
    conn = get_connection()

    try:

        with conn.cursor() as cursor:

            # Update teams.
            if teams:

                execute_values(
                    cursor,
                    """
                    INSERT INTO dim_team (
                        team_id,
                        team_name,
                        short_name,
                        icon_url
                    )
                    VALUES %s

                    ON CONFLICT (team_id) DO UPDATE SET
                        team_name = EXCLUDED.team_name,
                        short_name = COALESCE(
                            EXCLUDED.short_name,
                            dim_team.short_name
                        ),
                        icon_url = COALESCE(
                            EXCLUDED.icon_url,
                            dim_team.icon_url
                        )
                    """,
                    list(teams.values())
                )

            # Update venues.
            if venues:

                execute_values(
                    cursor,
                    """
                    INSERT INTO dim_venue (
                        venue_id,
                        stadium,
                        city
                    )
                    VALUES %s

                    ON CONFLICT (venue_id) DO UPDATE SET
                        stadium = COALESCE(
                            EXCLUDED.stadium,
                            dim_venue.stadium
                        ),
                        city = COALESCE(
                            EXCLUDED.city,
                            dim_venue.city
                        )
                    """,
                    list(venues.values())
                )

            # Update matches.
            execute_values(
                cursor,
                """
                INSERT INTO fact_match (
                    match_id,
                    league_shortcut,
                    season_start_year,
                    matchday,
                    kickoff_utc,
                    home_team_id,
                    away_team_id,
                    home_goals_ht,
                    away_goals_ht,
                    home_goals_ft,
                    away_goals_ft,
                    is_finished,
                    attendance,
                    venue_id,
                    last_update_source
                )
                VALUES %s

                ON CONFLICT (match_id) DO UPDATE SET
                    league_shortcut = EXCLUDED.league_shortcut,
                    season_start_year = EXCLUDED.season_start_year,
                    matchday = EXCLUDED.matchday,
                    kickoff_utc = EXCLUDED.kickoff_utc,
                    home_team_id = EXCLUDED.home_team_id,
                    away_team_id = EXCLUDED.away_team_id,
                    home_goals_ht = EXCLUDED.home_goals_ht,
                    away_goals_ht = EXCLUDED.away_goals_ht,
                    home_goals_ft = EXCLUDED.home_goals_ft,
                    away_goals_ft = EXCLUDED.away_goals_ft,
                    is_finished = EXCLUDED.is_finished,
                    attendance = EXCLUDED.attendance,
                    venue_id = EXCLUDED.venue_id,
                    last_update_source = EXCLUDED.last_update_source
                """,
                match_rows,
                page_size=500
            )

            # Delete previous goals for changed matches.
            match_ids = [
                row[0] for row in match_rows
            ]

            cursor.execute(
                """
                DELETE FROM fact_goal
                WHERE match_id = ANY(%s)
                """,
                (match_ids,)
            )

            # Insert complete refreshed goal records.
            if goal_rows:

                execute_values(
                    cursor,
                    """
                    INSERT INTO fact_goal (
                        goal_id,
                        match_id,
                        minute,
                        scorer_id,
                        scorer_name,
                        score_home_after,
                        score_away_after,
                        is_penalty,
                        is_own_goal,
                        is_overtime
                    )
                    VALUES %s
                    """,
                    goal_rows,
                    page_size=500
                )

        conn.commit()

        print(
            "Incremental matches loaded:",
            len(match_rows)
        )

        print(
            "Incremental goals loaded:",
            len(goal_rows)
        )

        return len(match_rows), len(goal_rows)

    except Exception:

        conn.rollback()
        raise

    finally:

        conn.close()


# ============================================================
# MAIN EXECUTION
# ============================================================

if __name__ == "__main__":
    main()
