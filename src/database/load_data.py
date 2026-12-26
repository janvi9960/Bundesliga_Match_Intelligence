
import json
from pathlib import Path

import pandas as pd
from psycopg2.extras import execute_values

from src.database.db_connection import get_connection

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
MATCHES_CSV = PROJECT_ROOT / "outputs" / "processed" / "matches.csv"
GOALS_CSV = PROJECT_ROOT / "outputs" / "processed" / "goals.csv"
TABLES_CSV = PROJECT_ROOT / "outputs" / "processed" / "league_tables.csv"

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def parse_timestamp(value):
    """Parse timestamps while preserving timezone information."""

    if not value:
        return None

    from datetime import datetime

    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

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
# LOAD DIMENSIONS
# ============================================================

def load_dimensions(cursor):
    """Load unique teams and venues from raw JSON files."""

    teams = {}
    venues = {}

    for file_path in sorted(RAW_DIR.glob("*.json")):

        with open(file_path, "r", encoding="utf-8") as file:
            records = json.load(file)

        if not isinstance(records, list):
            continue

        for match in records:

            if (
                not isinstance(match, dict)
                or "matchID" not in match
            ):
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

    print("Unique teams:", len(teams))
    print("Unique venues:", len(venues))

# ============================================================
# LOAD FACT MATCHES
# ============================================================

def load_fact_matches(cursor):
    """Load historical and current-season matches into fact_match."""

    if not MATCHES_CSV.exists():
        raise FileNotFoundError(
            f"Processed matches file not found: {MATCHES_CSV}"
        )

    df = pd.read_csv(MATCHES_CSV)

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

    if df["match_id"].duplicated().any():
        raise ValueError(
            "Duplicate match IDs found in matches.csv"
        )

    match_lookup = df.set_index("match_id").to_dict("index")

    rows = []
    seen_match_ids = set()

    for file_path in sorted(RAW_DIR.glob("*.json")):

        with open(file_path, "r", encoding="utf-8") as file:
            matches = json.load(file)

        if not isinstance(matches, list):
            continue

        for match in matches:

            if (
                not isinstance(match, dict)
                or "matchID" not in match
            ):
                continue

            match_id = int(match["matchID"])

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

            halftime = next(
                (
                    result
                    for result in (match.get("matchResults") or [])
                    if result.get("resultTypeKind") == "HalfTime"
                ),
                None
            )

            halftime_home = (
                halftime.get("pointsTeam1")
                if halftime else None
            )

            halftime_away = (
                halftime.get("pointsTeam2")
                if halftime else None
            )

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

            # ------------------------------------------------
            # FINAL SCORE HANDLING
            # ------------------------------------------------

            home_goals = clean_value(
                csv_match["home_goals"]
            )

            away_goals = clean_value(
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
                    "its official final score."
                )

            # Unfinished matches are allowed to have NULL scores.
            home_goals = (
                int(home_goals)
                if home_goals is not None
                else None
            )

            away_goals = (
                int(away_goals)
                if away_goals is not None
                else None
            )

            attendance = match.get("numberOfViewers")

            if attendance is not None:
                attendance = int(attendance)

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

    # --------------------------------------------------------
    # VALIDATE MATCH COUNTS
    # --------------------------------------------------------

    if len(rows) != len(df):

        raise ValueError(
            f"Mismatch between raw matches and matches.csv. "
            f"Raw matches: {len(rows)}, CSV matches: {len(df)}"
        )

    csv_match_ids = set(df["match_id"].astype(int))
    
    if seen_match_ids != csv_match_ids:

        raise ValueError(
            "Raw match IDs and processed CSV match IDs do not match."
        )

    # --------------------------------------------------------
    # UPSERT FACT MATCHES
    # --------------------------------------------------------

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
# LOAD FACT GOALS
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

    for column in columns:

        if column not in goals_df.columns:
            raise ValueError(
                f"Required column missing from goals.csv: {column}"
            )

    goals_df = goals_df[columns]

    rows = []
    seen_goal_ids = set()

    for row in goals_df.itertuples(
        index=False,
        name=None
    ):

        goal_id = int(row[0])
        match_id = int(row[1])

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

    # Full mode replaces the complete goal dataset.
    # This also removes goals deleted or corrected in the API.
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
# LOAD TABLE VALIDATION
# ============================================================

def load_table_validation(cursor):
    """Compare official league-table points with calculated points."""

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

    for row in tables_df.itertuples(index=False):

        league = row.league
        season = int(row.season)
        team_id = int(row.team_id)
        official_points = int(row.points)

        computed_points = computed_lookup.get(
            (league, season, team_id),
            0
        )

        points_diff = (
            official_points - computed_points
        )

        rows.append((
            league,
            season,
            team_id,
            official_points,
            computed_points,
            points_diff
        ))

    if rows:

        execute_values(
            cursor,
            """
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
                points_diff = EXCLUDED.points_diff
            """,
            rows,
            page_size=500
        )

    print(
        "Table validation records loaded:",
        len(rows)
    )

    print(
        "Exact point matches:",
        sum(1 for row in rows if row[5] == 0)
    )

    print(
        "Point differences:",
        sum(1 for row in rows if row[5] != 0)
    )

# ============================================================
# FULL DATABASE LOAD
# ============================================================

def main():
    """Execute a complete database load in one transaction."""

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
# INCREMENTAL MATCH AND GOAL LOAD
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

        # ----------------------------------------------------
        # COLLECT TEAMS
        # ----------------------------------------------------

        for team in (team1, team2):

            team_id = team.get("teamId")

            if team_id is not None:

                teams[team_id] = (
                    team_id,
                    team.get("teamName"),
                    team.get("shortName"),
                    team.get("teamIconUrl")
                )

        # ----------------------------------------------------
        # COLLECT VENUES
        # ----------------------------------------------------

        venue_id = location.get("locationID")

        if venue_id is not None:

            stadium = location.get("locationStadium")
            city = location.get("locationCity")

            venues[venue_id] = (
                venue_id,
                stadium.strip() or None if stadium else None,
                city.strip() or None if city else None
            )

        # ----------------------------------------------------
        # HALFTIME SCORE
        # ----------------------------------------------------

        halftime = next(
            (
                result
                for result in (match.get("matchResults") or [])
                if result.get("resultTypeKind") == "HalfTime"
            ),
            None
        )

        halftime_home = (
            halftime.get("pointsTeam1")
            if halftime else None
        )

        halftime_away = (
            halftime.get("pointsTeam2")
            if halftime else None
        )

        # ----------------------------------------------------
        # TIMESTAMPS
        # ----------------------------------------------------

        kickoff = parse_timestamp(
            match.get("matchDateTimeUTC")
        )

        if (
            kickoff is None
            or kickoff.utcoffset() is None
            or kickoff.utcoffset().total_seconds() != 0
        ):

            raise ValueError(
                f"Missing or invalid UTC kickoff for match {match_id}"
            )

        last_update = parse_timestamp(
            match.get("lastUpdateDateTime")
        )

        # ----------------------------------------------------
        # FINAL SCORE
        # ----------------------------------------------------

        home_goals = clean_value(
            clean["home_goals"]
        )

        away_goals = clean_value(
            clean["away_goals"]
        )

        is_finished = bool(
            clean["is_finished"]
        )

        if is_finished and (
            home_goals is None or away_goals is None
        ):

            raise ValueError(
                f"Finished match {match_id} has no verified final score."
            )

        home_goals = (
            int(home_goals)
            if home_goals is not None
            else None
        )

        away_goals = (
            int(away_goals)
            if away_goals is not None
            else None
        )

        attendance = match.get("numberOfViewers")

        if attendance is not None:
            attendance = int(attendance)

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
            is_finished,
            attendance,
            venue_id,
            last_update
        ))

        # ----------------------------------------------------
        # TRANSFORM COMPLETE GOAL SET
        # ----------------------------------------------------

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

    # ========================================================
    # DATABASE TRANSACTION
    # ========================================================

    conn = get_connection()

    try:

        with conn.cursor() as cursor:

            # ------------------------------------------------
            # UPDATE TEAM DIMENSIONS
            # ------------------------------------------------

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

            # ------------------------------------------------
            # UPDATE VENUE DIMENSIONS
            # ------------------------------------------------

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

            # ------------------------------------------------
            # UPSERT CHANGED MATCH RECORDS
            # ------------------------------------------------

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

            # ------------------------------------------------
            # DELETE OLD GOALS FOR CHANGED MATCHES
            # ------------------------------------------------

            match_ids = [
                row[0]
                for row in match_rows
            ]

            cursor.execute(
                """
                DELETE FROM fact_goal
                WHERE match_id = ANY(%s)
                """,
                (match_ids,)
            )

            # ------------------------------------------------
            # INSERT REFRESHED COMPLETE GOAL SETS
            # ------------------------------------------------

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
# RUN DIRECTLY
# ============================================================

if __name__ == "__main__":
    main()