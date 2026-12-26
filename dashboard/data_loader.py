
import pandas as pd
import streamlit as st

from dashboard.db_connection import get_connection


@st.cache_data(ttl=300)
def load_simulation_results(league, season):
    """Load Monte Carlo simulation results from PostgreSQL."""

    query = """
        SELECT
            t.team_name,
            s.expected_points,
            s.p_title,
            s.p_top4,
            s.p_relegation,
            s.n_sims
        FROM sim_results s
        JOIN dim_team t
            ON s.team_id = t.team_id
        WHERE s.league_shortcut = %s
          AND s.season_start_year = %s
        ORDER BY s.expected_points DESC;
    """

    conn = get_connection()

    try:
        return pd.read_sql_query(
            query,
            conn,
            params=(league, season)
        )
    finally:
        conn.close()


@st.cache_data(ttl=300)
def load_elo_data(league, season):
    """Load historical Elo ratings from PostgreSQL."""

    query = """
        SELECT
            t.team_name,
            m.kickoff_utc,
            m.season_start_year,
            e.rating_before,
            e.rating_after,
            e.k_factor
        FROM elo_rating e
        JOIN dim_team t
            ON e.team_id = t.team_id
        JOIN fact_match m
            ON e.match_id = m.match_id
        WHERE m.league_shortcut = %s
          AND m.season_start_year = %s
        ORDER BY m.kickoff_utc;
    """

    conn = get_connection()

    try:
        return pd.read_sql_query(
            query,
            conn,
            params=(league, season)
        )
    finally:
        conn.close()


@st.cache_data(ttl=300)
def load_match_analysis(league, season):
    """Load completed match results for match analysis."""

    query = """
        SELECT
            m.match_id,
            m.matchday,
            m.kickoff_utc,
            ht.team_name AS home_team,
            at.team_name AS away_team,
            m.home_goals_ft,
            m.away_goals_ft,
            m.attendance,
            CASE
                WHEN m.home_goals_ft > m.away_goals_ft
                    THEN 'Home Win'
                WHEN m.home_goals_ft < m.away_goals_ft
                    THEN 'Away Win'
                ELSE 'Draw'
            END AS result,
            (m.home_goals_ft + m.away_goals_ft) AS total_goals
        FROM fact_match m
        JOIN dim_team ht
            ON m.home_team_id = ht.team_id
        JOIN dim_team at
            ON m.away_team_id = at.team_id
        WHERE m.league_shortcut = %s
          AND m.season_start_year = %s
          AND m.is_finished = TRUE
          AND m.home_goals_ft IS NOT NULL
          AND m.away_goals_ft IS NOT NULL
        ORDER BY m.kickoff_utc;
    """

    conn = get_connection()

    try:
        return pd.read_sql_query(
            query,
            conn,
            params=(league, season)
        )
    finally:
        conn.close()


@st.cache_data(ttl=300)
def load_overview_stats():
    """Load overall Bundesliga project statistics."""

    query = """
        SELECT
            (SELECT COUNT(*) FROM fact_match) AS total_matches,

            (SELECT COUNT(*) FROM dim_team) AS total_teams,

            (
                SELECT COALESCE(
                    SUM(home_goals_ft + away_goals_ft), 0
                )
                FROM fact_match
                WHERE is_finished = TRUE
                  AND home_goals_ft IS NOT NULL
                  AND away_goals_ft IS NOT NULL
            ) AS total_goals,

            (
                SELECT COUNT(DISTINCT season_start_year)
                FROM fact_match
            ) AS total_seasons,

            (
                SELECT
                    ROUND(
                        100.0 * COUNT(*) FILTER (
                            WHERE home_goals_ft > away_goals_ft
                        ) / NULLIF(COUNT(*), 0),
                        2
                    )
                FROM fact_match
                WHERE is_finished = TRUE
                  AND home_goals_ft IS NOT NULL
                  AND away_goals_ft IS NOT NULL
            ) AS home_win_percentage,

            (
                SELECT ROUND(
                    AVG(home_goals_ft + away_goals_ft)::numeric,
                    2
                )
                FROM fact_match
                WHERE is_finished = TRUE
                  AND home_goals_ft IS NOT NULL
                  AND away_goals_ft IS NOT NULL
            ) AS goals_per_match;
    """

    conn = get_connection()

    try:
        df = pd.read_sql_query(query, conn)
        return df.iloc[0].to_dict()
    finally:
        conn.close()
