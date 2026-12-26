import numpy as np
import pandas as pd

from src.database.db_connection import get_connection


# ============================================================
# 1. DATABASE CONNECTION
# ============================================================




# ============================================================
# 2. TEST DATABASE CONNECTION
# ============================================================

def test_connection():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                current_database(),
                COUNT(*)
            FROM fact_match;
        """)

        result = cursor.fetchone()

        print("\nDATABASE CONNECTION TEST")
        print("-------------------------")
        print("Database:", result[0])
        print("Total matches:", result[1])
        print("Database connection successful!")

        cursor.close()

    finally:
        connection.close()


# ============================================================
# 3. LOAD LATEST ELO RATINGS
# ============================================================

def load_latest_elo():

    connection = get_connection()

    query = """
        SELECT DISTINCT ON (e.team_id)
            e.team_id,
            t.team_name,
            e.rating_after,
            m.league_shortcut,
            m.season_start_year,
            m.kickoff_utc
        FROM elo_rating e

        JOIN dim_team t
            ON e.team_id = t.team_id

        JOIN fact_match m
            ON e.match_id = m.match_id

        ORDER BY
            e.team_id,
            m.kickoff_utc DESC,
            m.match_id DESC;
    """

    try:
        df = pd.read_sql_query(query, connection)

        print("\nLATEST TEAM ELO RATINGS")
        print("-----------------------")

        print(df.head(10).to_string(index=False))

        print("\nTotal teams:", len(df))

        return df

    finally:
        connection.close()


# ============================================================
# 4. MAIN EXECUTION
# ============================================================


def load_goal_averages():

    connection = get_connection()

    query = """
        SELECT
            league_shortcut,
            AVG(home_goals_ft) AS avg_home_goals,
            AVG(away_goals_ft) AS avg_away_goals
        FROM fact_match
        WHERE is_finished = TRUE
          AND season_start_year BETWEEN 2010 AND 2024
        GROUP BY league_shortcut
        ORDER BY league_shortcut;
    """

    try:
        df = pd.read_sql_query(query, connection)

        print("\nHISTORICAL GOAL AVERAGES")
        print("------------------------")
        print(df.to_string(index=False))

        return df

    finally:
        connection.close()


def load_season_teams(league, season):

    connection = get_connection()

    query = """
        WITH season_teams AS (
            SELECT home_team_id AS team_id
            FROM fact_match
            WHERE league_shortcut = %s
              AND season_start_year = %s

            UNION

            SELECT away_team_id AS team_id
            FROM fact_match
            WHERE league_shortcut = %s
              AND season_start_year = %s
        ),
        first_matches AS (
            SELECT DISTINCT ON (e.team_id)
                e.team_id,
                e.rating_before
            FROM fact_match m
            JOIN elo_rating e
                ON m.match_id = e.match_id
            WHERE m.league_shortcut = %s
              AND m.season_start_year = %s
              AND m.is_finished = TRUE
              AND e.team_id IN (
                  SELECT team_id FROM season_teams
              )
            ORDER BY
                e.team_id,
                m.kickoff_utc,
                m.match_id
        )
        SELECT
            t.team_id,
            t.team_name,
            COALESCE(f.rating_before, 1500) AS starting_elo
        FROM season_teams s
        JOIN dim_team t
            ON s.team_id = t.team_id
        LEFT JOIN first_matches f
            ON s.team_id = f.team_id
        ORDER BY t.team_name;
    """

    try:
        df = pd.read_sql_query(
            query,
            connection,
            params=(league, season, league, season, league, season)
        )

        print(f"\n{league.upper()} SEASON {season} TEAMS")
        print(df.to_string(index=False))
        print("\nTotal teams:", len(df))

        return df

    finally:
        connection.close()

def load_matchday_teams(league, season, as_of_matchday):

    connection = get_connection()

    query = """
        WITH teams AS (
            SELECT home_team_id AS team_id
            FROM fact_match
            WHERE league_shortcut = %s
              AND season_start_year = %s

            UNION

            SELECT away_team_id
            FROM fact_match
            WHERE league_shortcut = %s
              AND season_start_year = %s
        ),
        match_results AS (
            SELECT
                home_team_id AS team_id,
                CASE
                    WHEN home_goals_ft > away_goals_ft THEN 3
                    WHEN home_goals_ft = away_goals_ft THEN 1
                    ELSE 0
                END AS points,
                home_goals_ft AS gf,
                away_goals_ft AS ga
            FROM fact_match
            WHERE league_shortcut = %s
              AND season_start_year = %s
              AND matchday <= %s
              AND is_finished = TRUE

            UNION ALL

            SELECT
                away_team_id,
                CASE
                    WHEN away_goals_ft > home_goals_ft THEN 3
                    WHEN away_goals_ft = home_goals_ft THEN 1
                    ELSE 0
                END,
                away_goals_ft,
                home_goals_ft
            FROM fact_match
            WHERE league_shortcut = %s
              AND season_start_year = %s
              AND matchday <= %s
              AND is_finished = TRUE
        ),
        standings AS (
            SELECT
                team_id,
                SUM(points) AS actual_points,
                SUM(gf) AS actual_goals_for,
                SUM(ga) AS actual_goals_against
            FROM match_results
            GROUP BY team_id
        ),
        elo AS (
            SELECT DISTINCT ON (e.team_id)
                e.team_id,
                e.rating_after AS starting_elo
            FROM elo_rating e
            JOIN fact_match m
                ON e.match_id = m.match_id
            WHERE m.league_shortcut = %s
              AND m.season_start_year = %s
              AND m.matchday <= %s
              AND m.is_finished = TRUE
            ORDER BY
                e.team_id,
                m.kickoff_utc DESC,
                m.match_id DESC
        )
        SELECT
            t.team_id,
            t.team_name,
            COALESCE(e.starting_elo, 1500) AS starting_elo,
            COALESCE(s.actual_points, 0) AS actual_points,
            COALESCE(s.actual_goals_for, 0) AS actual_goals_for,
            COALESCE(s.actual_goals_against, 0) AS actual_goals_against
        FROM teams x
        JOIN dim_team t
            ON x.team_id = t.team_id
        LEFT JOIN standings s
            ON x.team_id = s.team_id
        LEFT JOIN elo e
            ON x.team_id = e.team_id
        ORDER BY t.team_name;
    """

    params = (
        league, season,
        league, season,
        league, season, as_of_matchday,
        league, season, as_of_matchday,
        league, season, as_of_matchday
    )

    try:
        df = pd.read_sql_query(
            query,
            connection,
            params=params
        )

        print(f"\n{league.upper()} {season} STANDINGS")
        print(f"After matchday {as_of_matchday}")
        print(df.to_string(index=False))

        return df

    finally:
        connection.close()

def load_remaining_fixtures(league, season, as_of_matchday):

    connection = get_connection()

    query = """
        SELECT
            match_id,
            kickoff_utc,
            matchday,
            home_team_id,
            away_team_id
        FROM fact_match
        WHERE league_shortcut = %s
          AND season_start_year = %s
          AND matchday > %s
        ORDER BY kickoff_utc, match_id;
    """

    try:
        df = pd.read_sql_query(
            query,
            connection,
            params=(league, season, as_of_matchday)
        )

        print("\nREMAINING FIXTURES")
        print("------------------")
        print("League:", league.upper())
        print("Season:", season)
        print("After matchday:", as_of_matchday)
        print("Remaining fixtures:", len(df))

        return df

    finally:
        connection.close()

def load_season_fixtures(league, season):

    connection = get_connection()

    query = """
        SELECT
            match_id,
            kickoff_utc,
            matchday,
            home_team_id,
            away_team_id
        FROM fact_match
        WHERE league_shortcut = %s
          AND season_start_year = %s
        ORDER BY kickoff_utc, match_id;
    """

    try:
        df = pd.read_sql_query(
            query,
            connection,
            params=(league, season)
        )

        print("\nSEASON FIXTURES")
        print("----------------")
        print(df.head(10).to_string(index=False))
        print("\nTotal fixtures:", len(df))

        return df

    finally:
        connection.close()


def get_goal_rates(league, season):

    connection = get_connection()

    query = """
        SELECT
            AVG(home_goals_ft) AS avg_home_goals,
            AVG(away_goals_ft) AS avg_away_goals
        FROM fact_match
        WHERE league_shortcut = %s
          AND season_start_year < %s
          AND is_finished = TRUE;
    """

    try:
        cursor = connection.cursor()
        cursor.execute(query, (league, season))
        result = cursor.fetchone()

        home_rate = float(result[0])
        away_rate = float(result[1])

        print("\nHISTORICAL GOAL RATES")
        print("---------------------")
        print(f"Average home goals: {home_rate:.3f}")
        print(f"Average away goals: {away_rate:.3f}")

        return home_rate, away_rate

    finally:
        connection.close()



def calculate_goal_expectations(
    teams,
    fixtures,
    home_rate,
    away_rate,
    home_advantage=80
):
    ratings = dict(
        zip(teams["team_id"], teams["starting_elo"])
    )

    home_elo = fixtures["home_team_id"].map(ratings).to_numpy()
    away_elo = fixtures["away_team_id"].map(ratings).to_numpy()

    elo_difference = home_elo + home_advantage - away_elo
    strength_factor = np.power(10, elo_difference / 800)
    adjustment = np.sqrt(strength_factor)

    home_lambdas = home_rate * adjustment
    away_lambdas = away_rate / adjustment

    # Preserve historical total goals per fixture
    historical_total = home_rate + away_rate
    simulated_total = home_lambdas + away_lambdas

    scale = historical_total / simulated_total

    home_lambdas *= scale
    away_lambdas *= scale

    print("\nPOISSON GOAL EXPECTATIONS")
    print("-------------------------")
    print("Average expected home goals:", round(home_lambdas.mean(), 3))
    print("Average expected away goals:", round(away_lambdas.mean(), 3))
    print("Average total goals:", round((home_lambdas + away_lambdas).mean(), 3))
    print("Total fixtures:", len(home_lambdas))

    return home_lambdas, away_lambdas


def run_monte_carlo(
    teams,
    fixtures,
    home_lambdas,
    away_lambdas,
    n_sims=10000,
    seed=42
):
    rng = np.random.default_rng(seed)

    team_ids = teams["team_id"].to_numpy()
    team_names = teams["team_name"].to_numpy()

    team_index = {
        team_id: index
        for index, team_id in enumerate(team_ids)
    }

    home_indices = np.array([
        team_index[team_id]
        for team_id in fixtures["home_team_id"]
    ])

    away_indices = np.array([
        team_index[team_id]
        for team_id in fixtures["away_team_id"]
    ])

    number_of_teams = len(teams)
    number_of_matches = len(fixtures)

    # Simulate goals for every match in every simulation
    home_goals = rng.poisson(
        home_lambdas,
        size=(n_sims, number_of_matches)
    )

    away_goals = rng.poisson(
        away_lambdas,
        size=(n_sims, number_of_matches)
    )

        # Start with actual standings when available.
    # Pre-season simulations continue to start at zero.

    if "actual_points" in teams.columns:
        starting_points = teams["actual_points"].to_numpy(dtype=np.int32)
        starting_goals_for = teams["actual_goals_for"].to_numpy(dtype=np.int32)
        starting_goals_against = teams["actual_goals_against"].to_numpy(dtype=np.int32)
    else:
        starting_points = np.zeros(number_of_teams, dtype=np.int32)
        starting_goals_for = np.zeros(number_of_teams, dtype=np.int32)
        starting_goals_against = np.zeros(number_of_teams, dtype=np.int32)

    points = np.broadcast_to(
        starting_points,
        (n_sims, number_of_teams)
    ).copy()

    goal_difference = np.broadcast_to(
        starting_goals_for - starting_goals_against,
        (n_sims, number_of_teams)
    ).copy()

    goals_for = np.broadcast_to(
        starting_goals_for,
        (n_sims, number_of_teams)
    ).copy()

    home_wins = home_goals > away_goals
    away_wins = away_goals > home_goals
    draws = home_goals == away_goals

    for index in range(number_of_teams):

        home_mask = home_indices == index
        away_mask = away_indices == index

        home_points = (
            3 * home_wins[:, home_mask]
            + draws[:, home_mask]
        ).sum(axis=1)

        away_points = (
            3 * away_wins[:, away_mask]
            + draws[:, away_mask]
        ).sum(axis=1)

        points[:, index] += home_points + away_points
        home_gd = (
            home_goals[:, home_mask]
            - away_goals[:, home_mask]
        ).sum(axis=1)

        away_gd = (
            away_goals[:, away_mask]
            - home_goals[:, away_mask]
        ).sum(axis=1)

        goal_difference[:, index] += home_gd + away_gd

        goals_for[:, index] += (
            home_goals[:, home_mask].sum(axis=1)
            + away_goals[:, away_mask].sum(axis=1)
        )

    # Rank teams by points, goal difference and goals scored
    team_id_matrix = np.broadcast_to(
        team_ids,
        (n_sims, number_of_teams)
    )

    rankings = np.lexsort(
        (
            team_id_matrix,
            goals_for,
            goal_difference,
            points
        ),
        axis=1
    )[:, ::-1]

    positions = np.empty_like(rankings)

    positions[
        np.arange(n_sims)[:, None],
        rankings
    ] = np.arange(1, number_of_teams + 1)

    results = pd.DataFrame({
        "team_id": team_ids,
        "team_name": team_names,
        "expected_points": points.mean(axis=0),
        "p_title": (positions == 1).mean(axis=0),
        "p_top4": (positions <= 4).mean(axis=0),
        "p_relegation": (positions >= number_of_teams - 2).mean(axis=0),
        "n_sims": n_sims
    })

    results = results.sort_values(
        ["expected_points", "p_title"],
        ascending=False
    ).reset_index(drop=True)

    print("\nMONTE CARLO SIMULATION RESULTS")
    print("--------------------------------")
    print("Simulations:", n_sims)
    print("Fixtures per simulation:", number_of_matches)
    print("Teams:", number_of_teams)

    print("\nPROJECTED FINAL TABLE")
    print(results.to_string(index=False))

    print("\nPROBABILITY CHECKS")
    print("------------------")
    print("Title probability total:",
          round(results["p_title"].sum(), 4))
    print("Top-four probability total:",
          round(results["p_top4"].sum(), 4))
    print("Relegation probability total:",
          round(results["p_relegation"].sum(), 4))

    return results

def save_simulation_results(
    results,
    league,
    season,
    as_of_matchday=0
):

    connection = get_connection()

    query = """
        INSERT INTO sim_results (
            league_shortcut,
            season_start_year,
            as_of_matchday,
            team_id,
            expected_points,
            p_title,
            p_top4,
            p_relegation,
            n_sims,
            run_at
        )
        VALUES (
            %s, %s, %s, %s, %s,
            %s, %s, %s, %s, CURRENT_TIMESTAMP
        )
        ON CONFLICT (
            league_shortcut,
            season_start_year,
            as_of_matchday,
            team_id
        )
        DO UPDATE SET
            expected_points = EXCLUDED.expected_points,
            p_title = EXCLUDED.p_title,
            p_top4 = EXCLUDED.p_top4,
            p_relegation = EXCLUDED.p_relegation,
            n_sims = EXCLUDED.n_sims,
            run_at = CURRENT_TIMESTAMP;
    """

    records = [
        (
            league,
            season,
            as_of_matchday,
            int(row.team_id),
            float(row.expected_points),
            float(row.p_title),
            float(row.p_top4),
            float(row.p_relegation),
            int(row.n_sims)
        )
        for row in results.itertuples(index=False)
    ]

    try:
        cursor = connection.cursor()
        cursor.executemany(query, records)
        connection.commit()

        print("\nDATABASE SAVE")
        print("-------------------------")
        print("League:", league)
        print("Season:", season)
        print("Records saved:", cursor.rowcount)
        print("Simulation results saved successfully!")

        cursor.close()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def run_matchday_simulation(
    league,
    season,
    as_of_matchday,
    n_sims=10000
):
    print("\n====================================")
    print("MATCHDAY-BASED SEASON SIMULATION")
    print("====================================")

    # 1. Load actual standings and current Elo ratings
    teams = load_matchday_teams(
        league,
        season,
        as_of_matchday
    )

    # 2. Load only remaining fixtures
    fixtures = load_remaining_fixtures(
        league,
        season,
        as_of_matchday
    )

    if teams.empty:
        raise ValueError("No teams found for this season.")

    if fixtures.empty:
        raise ValueError("No remaining fixtures found.")

    # 3. Historical goal rates
    home_rate, away_rate = get_goal_rates(
        league,
        season
    )

    # 4. Elo-based Poisson goal expectations
    home_lambdas, away_lambdas = calculate_goal_expectations(
        teams,
        fixtures,
        home_rate,
        away_rate
    )

    # 5. Run vectorised Monte Carlo simulation
    results = run_monte_carlo(
        teams,
        fixtures,
        home_lambdas,
        away_lambdas,
        n_sims=n_sims
    )

    # 6. Save this matchday snapshot
    save_simulation_results(
        results,
        league,
        season,
        as_of_matchday=as_of_matchday
    )

    return results
if __name__ == "__main__":

    teams = load_season_teams("bl2", 2025)
    fixtures = load_season_fixtures("bl2", 2025)
    home_rate, away_rate = get_goal_rates("bl2", 2025)

    home_lambdas, away_lambdas = calculate_goal_expectations(
        teams,
        fixtures,
        home_rate,
        away_rate
    )

    results = run_monte_carlo(
        teams,
        fixtures,
        home_lambdas,
        away_lambdas,
        n_sims=10000
    )
    save_simulation_results(
    results,
    league="bl2",
    season=2025,
    as_of_matchday=0
)