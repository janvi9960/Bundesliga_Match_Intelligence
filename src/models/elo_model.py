import math
from collections import defaultdict
from itertools import groupby

from src.database.db_connection import get_connection

K_FACTOR = 36
HOME_ADVANTAGE = 80


def load_matches():
    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    match_id,
                    league_shortcut,
                    season_start_year,
                    kickoff_utc,
                    home_team_id,
                    away_team_id,
                    home_goals_ft,
                    away_goals_ft
                FROM fact_match
                WHERE is_finished = TRUE
                ORDER BY kickoff_utc, season_start_year, match_id;
            """)

            return cursor.fetchall()
    finally:
        conn.close()


def load_team_seasons():
    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT DISTINCT
                    league_shortcut,
                    season_start_year,
                    home_team_id AS team_id
                FROM fact_match

                UNION

                SELECT DISTINCT
                    league_shortcut,
                    season_start_year,
                    away_team_id AS team_id
                FROM fact_match

                ORDER BY season_start_year, league_shortcut, team_id;
            """)

            return cursor.fetchall()
    finally:
        conn.close()


def load_team_names():
    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT team_id, team_name
                FROM dim_team;
            """)

            return dict(cursor.fetchall())
    finally:
        conn.close()


def build_team_league_history(team_seasons):
    history = {}

    for league, season, team_id in team_seasons:
        history[(team_id, season)] = league

    return history


def identify_league_changes(history):
    changes = []

    for (team_id, season), current_league in history.items():
        previous_league = history.get((team_id, season - 1))

        if previous_league is not None and previous_league != current_league:
            changes.append({
                "team_id": team_id,
                "previous_season": season - 1,
                "current_season": season,
                "previous_league": previous_league,
                "current_league": current_league
            })

    return sorted(
        changes,
        key=lambda item: (
            item["current_season"],
            item["team_id"]
        )
    )


def expected_score(home_rating, away_rating, home_advantage):
    exponent = (
        away_rating - home_rating - home_advantage
    ) / 400

    return 1 / (1 + 10 ** exponent)


def actual_score(home_goals, away_goals):
    if home_goals > away_goals:
        return 1.0

    if home_goals == away_goals:
        return 0.5

    return 0.0


def goal_difference_multiplier(home_goals, away_goals):
    difference = abs(home_goals - away_goals)

    if difference == 0:
        return 1.0

    return (
        math.log(difference + 1)
        * 2.2
        / (2.2 + 0.001 * difference)
    )


def update_ratings(
    home_rating,
    away_rating,
    actual,
    expected,
    k_factor,
    multiplier
):
    change = k_factor * multiplier * (actual - expected)

    return (
        home_rating + change,
        away_rating - change
    )


def calculate_elo_ratings(
    matches,
    team_seasons,
    k_factor=K_FACTOR,
    home_advantage=HOME_ADVANTAGE
):
    ratings = defaultdict(lambda: 1500.0)
    history = build_team_league_history(team_seasons)

    matches = sorted(
        matches,
        key=lambda row: (row[2], row[3], row[0])
    )

    current_season = None
    processed_matches = 0
    elo_records = []

    grouped_matches = groupby(
        matches,
        key=lambda row: (row[2], row[3])
    )

    for (season, kickoff), match_group in grouped_matches:

        if season != current_season:
            previous_season = season - 1

            previous_bl1_teams = [
                team_id
                for (team_id, team_season), league
                in history.items()
                if team_season == previous_season
                and league == "bl1"
            ]

            if previous_bl1_teams:
                bl1_average = sum(
                    ratings[team_id]
                    for team_id in previous_bl1_teams
                ) / len(previous_bl1_teams)
            else:
                bl1_average = 1500.0

            # Promoted teams start at the previous BL1 average.
            for (team_id, team_season), league in history.items():

                if (
                    team_season == season
                    and league == "bl1"
                    and history.get(
                        (team_id, previous_season)
                    ) == "bl2"
                ):
                    ratings[team_id] = bl1_average

            current_season = season

        simultaneous_matches = list(match_group)
        rating_changes = defaultdict(float)
        match_records = []

        # All matches at the same kickoff use pre-match ratings.
        for match in simultaneous_matches:

            (
                match_id,
                league,
                season_year,
                kickoff_time,
                home_team,
                away_team,
                home_goals,
                away_goals
            ) = match

            home_before = ratings[home_team]
            away_before = ratings[away_team]

            expected = expected_score(
                home_before,
                away_before,
                home_advantage
            )

            actual = actual_score(
                home_goals,
                away_goals
            )

            multiplier = goal_difference_multiplier(
                home_goals,
                away_goals
            )

            change = (
                k_factor
                * multiplier
                * (actual - expected)
            )

            rating_changes[home_team] += change
            rating_changes[away_team] -= change

            match_records.append((
                home_team,
                away_team,
                match_id,
                home_before,
                away_before,
                change
            ))

            processed_matches += 1

        # Store both teams' rating changes for every match.
        for (
            home_team,
            away_team,
            match_id,
            home_before,
            away_before,
            change
        ) in match_records:

            elo_records.append((
                home_team,
                match_id,
                home_before,
                home_before + change,
                k_factor
            ))

            elo_records.append((
                away_team,
                match_id,
                away_before,
                away_before - change,
                k_factor
            ))

        # Apply changes after the simultaneous matches.
        for team_id, change in rating_changes.items():
            ratings[team_id] += change

    return dict(ratings), processed_matches, elo_records


def save_elo_ratings(elo_records):
    conn = get_connection()

    try:
        with conn.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO elo_rating (
                    team_id,
                    match_id,
                    rating_before,
                    rating_after,
                    k_factor
                )
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (team_id, match_id)
                DO UPDATE SET
                    rating_before = EXCLUDED.rating_before,
                    rating_after = EXCLUDED.rating_after,
                    k_factor = EXCLUDED.k_factor;
                """,
                elo_records
            )

        conn.commit()

        print(
            f"Saved {len(elo_records)} Elo records to PostgreSQL."
        )

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def test_elo_functions():
    print("\n========== ELO FUNCTION TEST ==========")

    home_rating = 1600
    away_rating = 1500

    expected = expected_score(
        home_rating,
        away_rating,
        HOME_ADVANTAGE
    )

    actual = actual_score(2, 1)

    multiplier = goal_difference_multiplier(2, 1)

    new_home, new_away = update_ratings(
        home_rating,
        away_rating,
        actual,
        expected,
        K_FACTOR,
        multiplier
    )

    print("Expected home score:", round(expected, 4))
    print("Actual home score:", actual)
    print("Goal difference multiplier:", round(multiplier, 4))
    print("New home rating:", round(new_home, 2))
    print("New away rating:", round(new_away, 2))

    print(
        "Total rating change:",
        round(
            (new_home - home_rating)
            + (new_away - away_rating),
            6
        )
    )


def main():

    test_elo_functions()

    print("\n========== LOADING MATCH DATA ==========")

    matches = load_matches()
    print("Total matches:", len(matches))

    print("\n========== LOADING LEAGUE HISTORY ==========")

    team_seasons = load_team_seasons()
    history = build_team_league_history(team_seasons)
    changes = identify_league_changes(history)

    print("Team-season records:", len(team_seasons))
    print("League changes:", len(changes))

    promotions = [
        change for change in changes
        if change["previous_league"] == "bl2"
        and change["current_league"] == "bl1"
    ]

    relegations = [
        change for change in changes
        if change["previous_league"] == "bl1"
        and change["current_league"] == "bl2"
    ]

    print("Promotions:", len(promotions))
    print("Relegations:", len(relegations))

    print("\n========== ELO PROCESSING ==========")

    ratings, processed, elo_records = calculate_elo_ratings(
        matches,
        team_seasons,
        k_factor=K_FACTOR,
        home_advantage=HOME_ADVANTAGE
    )

    print("Matches processed:", processed)
    print("Teams processed:", len(ratings))
    print("Elo records generated:", len(elo_records))

    print("\n========== SAVING ELO RATINGS ==========")

    save_elo_ratings(elo_records)

    team_names = load_team_names()

    print("\n========== TOP 10 ELO TEAMS ==========")

    top_teams = sorted(
        ratings.items(),
        key=lambda item: item[1],
        reverse=True
    )[:10]

    for rank, (team_id, rating) in enumerate(
        top_teams,
        start=1
    ):
        team_name = team_names.get(
            team_id,
            f"Unknown Team {team_id}"
        )

        print(f"{rank}. {team_name}: {rating:.2f}")


if __name__ == "__main__":
    main()

