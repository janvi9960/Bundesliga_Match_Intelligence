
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
-- Latest available simulation snapshot by team.
-- Replace bl1 and 2025 with the required league and season.

SELECT
    t.team_name,
    s.expected_points,
    s.p_title,
    s.p_top4,
    s.p_relegation,
    s.n_sims,
    s.as_of_matchday
FROM sim_results s
JOIN dim_team t
    ON s.team_id = t.team_id
WHERE s.league_shortcut = 'bl1'
  AND s.season_start_year = 2025
  AND s.as_of_matchday = (
      SELECT MAX(s2.as_of_matchday)
      FROM sim_results s2
      WHERE s2.league_shortcut = s.league_shortcut
        AND s2.season_start_year = s.season_start_year
  )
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
WHERE m.league_shortcut = 'bl1'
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
WHERE m.league_shortcut = 'bl1'
  AND m.season_start_year = 2025
  AND m.is_finished = TRUE
  AND m.home_goals_ft IS NOT NULL
  AND m.away_goals_ft IS NOT NULL
ORDER BY m.kickoff_utc;
-- ============================================================
-- 5. TEAM SEASON PERFORMANCE
-- Wins, draws, losses, goals and points
-- ============================================================

WITH team_matches AS (

    SELECT
        league_shortcut,
        season_start_year,
        home_team_id AS team_id,
        home_goals_ft AS goals_for,
        away_goals_ft AS goals_against,
        CASE
            WHEN home_goals_ft > away_goals_ft THEN 3
            WHEN home_goals_ft = away_goals_ft THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE is_finished = TRUE
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL

    UNION ALL

    SELECT
        league_shortcut,
        season_start_year,
        away_team_id AS team_id,
        away_goals_ft AS goals_for,
        home_goals_ft AS goals_against,
        CASE
            WHEN away_goals_ft > home_goals_ft THEN 3
            WHEN away_goals_ft = home_goals_ft THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE is_finished = TRUE
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL
)

SELECT
    tm.league_shortcut,
    tm.season_start_year,
    t.team_name,
    COUNT(*) AS matches_played,
    SUM(CASE WHEN tm.points = 3 THEN 1 ELSE 0 END) AS wins,
    SUM(CASE WHEN tm.points = 1 THEN 1 ELSE 0 END) AS draws,
    SUM(CASE WHEN tm.points = 0 THEN 1 ELSE 0 END) AS losses,
    SUM(tm.goals_for) AS goals_scored,
    SUM(tm.goals_against) AS goals_conceded,
    SUM(tm.goals_for - tm.goals_against) AS goal_difference,
    SUM(tm.points) AS total_points

FROM team_matches tm
JOIN dim_team t
    ON tm.team_id = t.team_id

GROUP BY
    tm.league_shortcut,
    tm.season_start_year,
    t.team_name

ORDER BY
    tm.league_shortcut,
    tm.season_start_year,
    total_points DESC;

-- ============================================================
-- 6. HOME ADVANTAGE ANALYSIS
-- Home wins, draws and away wins by league and season
-- ============================================================

SELECT
    league_shortcut,
    season_start_year,

    COUNT(*) AS total_matches,

    SUM(
        CASE WHEN home_goals_ft > away_goals_ft
        THEN 1 ELSE 0 END
    ) AS home_wins,

    SUM(
        CASE WHEN home_goals_ft = away_goals_ft
        THEN 1 ELSE 0 END
    ) AS draws,

    SUM(
        CASE WHEN home_goals_ft < away_goals_ft
        THEN 1 ELSE 0 END
    ) AS away_wins,

    ROUND(
        100.0 * SUM(
            CASE WHEN home_goals_ft > away_goals_ft
            THEN 1 ELSE 0 END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS home_win_percentage

FROM fact_match

WHERE is_finished = TRUE
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL

GROUP BY
    league_shortcut,
    season_start_year

ORDER BY
    league_shortcut,
    season_start_year;

-- ============================================================
-- 7. TOP SCORING TEAMS BY SEASON
-- ============================================================

WITH team_goals AS (

    SELECT
        league_shortcut,
        season_start_year,
        home_team_id AS team_id,
        home_goals_ft AS goals
    FROM fact_match
    WHERE is_finished = TRUE
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL

    UNION ALL

    SELECT
        league_shortcut,
        season_start_year,
        away_team_id AS team_id,
        away_goals_ft AS goals
    FROM fact_match
    WHERE is_finished = TRUE
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL

)

SELECT
    tg.league_shortcut,
    tg.season_start_year,
    t.team_name,
    SUM(tg.goals) AS total_goals

FROM team_goals tg

JOIN dim_team t
    ON tg.team_id = t.team_id

GROUP BY
    tg.league_shortcut,
    tg.season_start_year,
    t.team_name

ORDER BY
    tg.league_shortcut,
    tg.season_start_year,
    total_goals DESC;
    
-- ============================================================
-- 8. GOALS BY MATCHDAY
-- ============================================================

SELECT
    league_shortcut,
    season_start_year,
    matchday,
    COUNT(*) AS matches_played,
    SUM(home_goals_ft + away_goals_ft) AS total_goals,

    ROUND(
        SUM(home_goals_ft + away_goals_ft)::NUMERIC
        / NULLIF(COUNT(*), 0),
        2
    ) AS average_goals_per_match

FROM fact_match

WHERE is_finished = TRUE
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL

GROUP BY
    league_shortcut,
    season_start_year,
    matchday

ORDER BY
    league_shortcut,
    season_start_year,
    matchday;

-- ============================================================
-- 9. LATEST ELO RATINGS BY TEAM
-- ============================================================

WITH latest_ratings AS (

    SELECT
        er.team_id,
        er.rating_after,
        fm.league_shortcut,
        fm.season_start_year,

        ROW_NUMBER() OVER (
            PARTITION BY
                er.team_id,
                fm.league_shortcut,
                fm.season_start_year
            ORDER BY fm.kickoff_utc DESC, er.match_id DESC
        ) AS rn

    FROM elo_rating er

    JOIN fact_match fm
        ON er.match_id = fm.match_id

    WHERE fm.is_finished = TRUE
)

SELECT
    lr.league_shortcut,
    lr.season_start_year,
    t.team_name,
    lr.rating_after AS latest_elo_rating

FROM latest_ratings lr

JOIN dim_team t
    ON lr.team_id = t.team_id

WHERE lr.rn = 1

ORDER BY
    lr.league_shortcut,
    lr.season_start_year,
    latest_elo_rating DESC;
