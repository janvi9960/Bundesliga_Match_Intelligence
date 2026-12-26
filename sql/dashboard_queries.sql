
-- ============================================================
-- Bundesliga Match Intelligence
-- Dashboard SQL Queries
-- Database: bundesliga_intelligence
-- ============================================================


-- 1. OVERVIEW STATISTICS
-- Overall project KPIs

SELECT
    (SELECT COUNT(*)
     FROM fact_match) AS total_matches,

    (SELECT COUNT(*)
     FROM dim_team) AS total_teams,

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
        SELECT ROUND(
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


-- 2. SEASON SIMULATION RESULTS
-- Expected points and probability estimates by team.
-- Replace BL1 and 2025 with the required league and season.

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
WHERE s.league_shortcut = 'BL1'
  AND s.season_start_year = 2025
ORDER BY s.expected_points DESC;


-- 3. HISTORICAL ELO RATINGS
-- Team ratings before and after each match.
-- Replace BL1 and 2025 with the required league and season.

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
WHERE m.league_shortcut = 'BL1'
  AND m.season_start_year = 2025
ORDER BY m.kickoff_utc;


-- 4. MATCH ANALYSIS
-- Completed matches, scores, results and attendance.
-- Replace BL1 and 2025 with the required league and season.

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
WHERE m.league_shortcut = 'BL1'
  AND m.season_start_year = 2025
  AND m.is_finished = TRUE
  AND m.home_goals_ft IS NOT NULL
  AND m.away_goals_ft IS NOT NULL
ORDER BY m.kickoff_utc;
