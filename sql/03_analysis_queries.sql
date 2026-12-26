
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


-- ============================================================
-- 10. RECONSTRUCT FINAL LEAGUE TABLES AND IDENTIFY CHAMPIONS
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
        END AS points,
        CASE WHEN home_goals_ft > away_goals_ft THEN 1 ELSE 0 END AS wins,
        CASE WHEN home_goals_ft = away_goals_ft THEN 1 ELSE 0 END AS draws,
        CASE WHEN home_goals_ft < away_goals_ft THEN 1 ELSE 0 END AS losses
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
        END AS points,
        CASE WHEN away_goals_ft > home_goals_ft THEN 1 ELSE 0 END AS wins,
        CASE WHEN away_goals_ft = home_goals_ft THEN 1 ELSE 0 END AS draws,
        CASE WHEN away_goals_ft < home_goals_ft THEN 1 ELSE 0 END AS losses
    FROM fact_match
    WHERE is_finished = TRUE
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL
),
final_table AS (
    SELECT
        league_shortcut,
        season_start_year,
        team_id,
        COUNT(*) AS matches_played,
        SUM(wins) AS wins,
        SUM(draws) AS draws,
        SUM(losses) AS losses,
        SUM(goals_for) AS goals_for,
        SUM(goals_against) AS goals_against,
        SUM(goals_for - goals_against) AS goal_difference,
        SUM(points) AS points
    FROM team_matches
    GROUP BY league_shortcut, season_start_year, team_id
),
ranked_table AS (
    SELECT
        ft.*,
        DENSE_RANK() OVER (
            PARTITION BY league_shortcut, season_start_year
            ORDER BY points DESC, goal_difference DESC, goals_for DESC
        ) AS final_position
    FROM final_table ft
)
SELECT
    r.league_shortcut,
    r.season_start_year,
    r.final_position,
    t.team_name,
    r.matches_played,
    r.wins,
    r.draws,
    r.losses,
    r.goals_for,
    r.goals_against,
    r.goal_difference,
    r.points,
    CASE
        WHEN r.final_position = 1 THEN 'Champion'
        ELSE ''
    END AS season_status
FROM ranked_table r
JOIN dim_team t
    ON r.team_id = t.team_id
ORDER BY
    r.league_shortcut,
    r.season_start_year,
    r.final_position,
    t.team_name;


-- ============================================================
-- 11. HOME, DRAW AND AWAY WIN PERCENTAGES BY SEASON
-- ============================================================

WITH season_results AS (
    SELECT
        league_shortcut,
        season_start_year,
        COUNT(*) AS total_matches,
        COUNT(*) FILTER (
            WHERE home_goals_ft > away_goals_ft
        ) AS home_wins,
        COUNT(*) FILTER (
            WHERE home_goals_ft = away_goals_ft
        ) AS draws,
        COUNT(*) FILTER (
            WHERE home_goals_ft < away_goals_ft
        ) AS away_wins
    FROM fact_match
    WHERE is_finished = TRUE
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL
    GROUP BY league_shortcut, season_start_year
),
percentages AS (
    SELECT
        *,
        ROUND(100.0 * home_wins / total_matches, 2)
            AS home_win_percentage,
        ROUND(100.0 * draws / total_matches, 2)
            AS draw_percentage,
        ROUND(100.0 * away_wins / total_matches, 2)
            AS away_win_percentage
    FROM season_results
)
SELECT
    league_shortcut,
    season_start_year,
    total_matches,
    home_wins,
    home_win_percentage,
    draws,
    draw_percentage,
    away_wins,
    away_win_percentage,
    CASE
        WHEN home_win_percentage = MIN(home_win_percentage)
             OVER (PARTITION BY league_shortcut)
        THEN 'Lowest Home Win Season'
        ELSE ''
    END AS home_advantage_status
FROM percentages
ORDER BY league_shortcut, season_start_year;


-- ============================================================
-- 12. HOME ADVANTAGE BEFORE, DURING AND AFTER COVID-19
-- ============================================================

WITH season_results AS (
    SELECT
        league_shortcut,
        season_start_year,
        COUNT(*) AS total_matches,
        COUNT(*) FILTER (
            WHERE home_goals_ft > away_goals_ft
        ) AS home_wins,
        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE home_goals_ft > away_goals_ft
            ) / NULLIF(COUNT(*), 0),
            2
        ) AS home_win_percentage,
        COUNT(*) FILTER (
            WHERE attendance = 0 OR attendance IS NULL
        ) AS matches_without_recorded_attendance
    FROM fact_match
    WHERE is_finished = TRUE
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL
    GROUP BY league_shortcut, season_start_year
),
comparison AS (
    SELECT
        league_shortcut,
        AVG(home_win_percentage) FILTER (
            WHERE season_start_year < 2020
        ) AS before_covid_home_win_pct,
        MAX(home_win_percentage) FILTER (
            WHERE season_start_year = 2020
        ) AS covid_season_home_win_pct,
        AVG(home_win_percentage) FILTER (
            WHERE season_start_year > 2020
              AND season_start_year <= 2025
        ) AS after_covid_home_win_pct
    FROM season_results
    GROUP BY league_shortcut
)
SELECT
    s.league_shortcut,
    s.season_start_year,
    s.total_matches,
    s.home_wins,
    s.home_win_percentage,
    s.matches_without_recorded_attendance,
    ROUND(c.before_covid_home_win_pct, 2)
        AS before_covid_home_win_pct,
    ROUND(c.covid_season_home_win_pct, 2)
        AS covid_season_home_win_pct,
    ROUND(c.after_covid_home_win_pct, 2)
        AS after_covid_home_win_pct
FROM season_results s
JOIN comparison c
    ON s.league_shortcut = c.league_shortcut
WHERE s.season_start_year BETWEEN 2018 AND 2022
ORDER BY s.league_shortcut, s.season_start_year;



-- ============================================================
-- 13. GOALS PER MATCH AND 15-MINUTE GOAL INTERVALS
-- ============================================================

WITH season_matches AS (
    SELECT
        league_shortcut,
        season_start_year,
        COUNT(*) AS matches_played,
        SUM(home_goals_ft + away_goals_ft) AS total_match_goals,
        ROUND(
            SUM(home_goals_ft + away_goals_ft)::numeric
            / NULLIF(COUNT(*), 0),
            2
        ) AS average_goals_per_match
    FROM fact_match
    WHERE is_finished = TRUE
      AND home_goals_ft IS NOT NULL
      AND away_goals_ft IS NOT NULL
    GROUP BY league_shortcut, season_start_year
),
goal_intervals AS (
    SELECT
        m.league_shortcut,
        m.season_start_year,
        CASE
            WHEN g.minute IS NULL THEN 'Unknown minute'
            WHEN g.minute <= 15 THEN '00-15'
            WHEN g.minute <= 30 THEN '16-30'
            WHEN g.minute <= 45 THEN '31-45'
            WHEN g.minute <= 60 THEN '46-60'
            WHEN g.minute <= 75 THEN '61-75'
            WHEN g.minute <= 90 THEN '76-90'
            ELSE '90+'
        END AS minute_interval,
        COUNT(*) AS goals_scored
    FROM fact_goal g
    JOIN fact_match m
        ON g.match_id = m.match_id
    WHERE m.is_finished = TRUE
    GROUP BY
        m.league_shortcut,
        m.season_start_year,
        CASE
            WHEN g.minute IS NULL THEN 'Unknown minute'
            WHEN g.minute <= 15 THEN '00-15'
            WHEN g.minute <= 30 THEN '16-30'
            WHEN g.minute <= 45 THEN '31-45'
            WHEN g.minute <= 60 THEN '46-60'
            WHEN g.minute <= 75 THEN '61-75'
            WHEN g.minute <= 90 THEN '76-90'
            ELSE '90+'
        END
)
SELECT
    g.league_shortcut,
    g.season_start_year,
    s.matches_played,
    s.total_match_goals,
    s.average_goals_per_match,
    g.minute_interval,
    g.goals_scored
FROM goal_intervals g
JOIN season_matches s
    ON g.league_shortcut = s.league_shortcut
   AND g.season_start_year = s.season_start_year
ORDER BY
    g.league_shortcut,
    g.season_start_year,
    CASE g.minute_interval
        WHEN '00-15' THEN 1
        WHEN '16-30' THEN 2
        WHEN '31-45' THEN 3
        WHEN '46-60' THEN 4
        WHEN '61-75' THEN 5
        WHEN '76-90' THEN 6
        WHEN '90+' THEN 7
        ELSE 8
    END;


-- ============================================================
-- 14. HALF-TIME LEADS AND COMEBACK WINS
-- ============================================================

WITH team_results AS (
    SELECT
        home_team_id AS team_id,
        CASE
            WHEN home_goals_ht > away_goals_ht THEN 1
            ELSE 0
        END AS leading_at_ht,
        CASE
            WHEN home_goals_ht > away_goals_ht
             AND home_goals_ft > away_goals_ft THEN 1
            ELSE 0
        END AS won_after_leading,
        CASE
            WHEN home_goals_ht < away_goals_ht
             AND home_goals_ft > away_goals_ft THEN 1
            ELSE 0
        END AS comeback_win
    FROM fact_match
    WHERE is_finished = TRUE
      AND home_goals_ht IS NOT NULL
      AND away_goals_ht IS NOT NULL

    UNION ALL

    SELECT
        away_team_id,
        CASE
            WHEN away_goals_ht > home_goals_ht THEN 1
            ELSE 0
        END,
        CASE
            WHEN away_goals_ht > home_goals_ht
             AND away_goals_ft > home_goals_ft THEN 1
            ELSE 0
        END,
        CASE
            WHEN away_goals_ht < home_goals_ht
             AND away_goals_ft > home_goals_ft THEN 1
            ELSE 0
        END
    FROM fact_match
    WHERE is_finished = TRUE
      AND home_goals_ht IS NOT NULL
      AND away_goals_ht IS NOT NULL
),
summary AS (
    SELECT
        COUNT(*) FILTER (WHERE leading_at_ht = 1) AS leading_matches,
        COUNT(*) FILTER (WHERE won_after_leading = 1) AS wins_after_leading,
        COUNT(*) FILTER (WHERE comeback_win = 1) AS comeback_wins
    FROM team_results
)
SELECT
    leading_matches,
    wins_after_leading,
    ROUND(
        100.0 * wins_after_leading
        / NULLIF(leading_matches, 0), 2
    ) AS win_percentage_when_leading_at_ht,
    comeback_wins
FROM summary;



-- ============================================================
-- 15. BIGGEST COMEBACKS: WINNING AFTER TRAILING BY 2+ GOALS
-- ============================================================

WITH score_states AS (
    -- Include half-time score
    SELECT
        m.match_id,
        m.home_goals_ht AS home_score,
        m.away_goals_ht AS away_score
    FROM fact_match m
    WHERE m.is_finished = TRUE
      AND m.home_goals_ht IS NOT NULL
      AND m.away_goals_ht IS NOT NULL

    UNION ALL

    -- Include recorded score after each goal
    SELECT
        g.match_id,
        g.score_home_after AS home_score,
        g.score_away_after AS away_score
    FROM fact_goal g
    WHERE g.score_home_after IS NOT NULL
      AND g.score_away_after IS NOT NULL
),

match_deficits AS (
    SELECT
        match_id,

        MAX(away_score - home_score) AS max_home_deficit,

        MAX(home_score - away_score) AS max_away_deficit

    FROM score_states
    GROUP BY match_id
),

comeback_matches AS (
    SELECT
        m.match_id,
        m.league_shortcut,
        m.season_start_year,
        m.matchday,
        m.kickoff_utc,
        m.home_team_id,
        m.away_team_id,
        m.home_goals_ht,
        m.away_goals_ht,
        m.home_goals_ft,
        m.away_goals_ft,

        CASE
            WHEN m.home_goals_ft > m.away_goals_ft
                THEN 'Home'
            ELSE 'Away'
        END AS comeback_team,

        CASE
            WHEN m.home_goals_ft > m.away_goals_ft
                THEN d.max_home_deficit
            ELSE d.max_away_deficit
        END AS comeback_deficit

    FROM fact_match m
    JOIN match_deficits d
        ON m.match_id = d.match_id

    WHERE m.is_finished = TRUE
      AND (
            (
                m.home_goals_ft > m.away_goals_ft
                AND d.max_home_deficit >= 2
            )
            OR
            (
                m.away_goals_ft > m.home_goals_ft
                AND d.max_away_deficit >= 2
            )
      )
)

SELECT
    cm.league_shortcut,
    cm.season_start_year,
    cm.matchday,
    cm.kickoff_utc,
    ht.team_name AS home_team,
    at.team_name AS away_team,
    cm.home_goals_ht,
    cm.away_goals_ht,
    cm.home_goals_ft,
    cm.away_goals_ft,
    cm.comeback_team,
    cm.comeback_deficit

FROM comeback_matches cm

JOIN dim_team ht
    ON cm.home_team_id = ht.team_id

JOIN dim_team at
    ON cm.away_team_id = at.team_id

ORDER BY
    cm.comeback_deficit DESC,
    cm.kickoff_utc

LIMIT 20;


-- ============================================================
-- 16. LATE DRAMA: GOALS AFTER MINUTE 85 CHANGING THE RESULT
-- ============================================================

WITH goal_progress AS (
    SELECT
        g.match_id,
        g.goal_id,
        g.minute,
        g.score_home_after,
        g.score_away_after,

        LAG(g.score_home_after, 1, 0) OVER (
            PARTITION BY g.match_id
            ORDER BY g.minute NULLS LAST, g.goal_id
        ) AS previous_home_score,

        LAG(g.score_away_after, 1, 0) OVER (
            PARTITION BY g.match_id
            ORDER BY g.minute NULLS LAST, g.goal_id
        ) AS previous_away_score

    FROM fact_goal g
),

late_goals AS (
    SELECT
        *,
        CASE
            WHEN previous_home_score > previous_away_score THEN 'HOME'
            WHEN previous_home_score < previous_away_score THEN 'AWAY'
            ELSE 'DRAW'
        END AS result_before_goal,

        CASE
            WHEN score_home_after > score_away_after THEN 'HOME'
            WHEN score_home_after < score_away_after THEN 'AWAY'
            ELSE 'DRAW'
        END AS result_after_goal

    FROM goal_progress
    WHERE minute > 85
),

result_changes AS (
    SELECT
        lg.match_id,
        lg.goal_id,
        lg.minute,
        lg.result_before_goal,
        lg.result_after_goal,
        m.league_shortcut,
        m.season_start_year,
        m.matchday,
        m.home_goals_ft,
        m.away_goals_ft,
        m.home_team_id,
        m.away_team_id

    FROM late_goals lg
    JOIN fact_match m
        ON lg.match_id = m.match_id

    WHERE m.is_finished = TRUE
      AND (
            (lg.result_before_goal = 'DRAW'
             AND lg.result_after_goal IN ('HOME', 'AWAY'))
         OR (lg.result_before_goal = 'HOME'
             AND lg.result_after_goal = 'AWAY')
         OR (lg.result_before_goal = 'AWAY'
             AND lg.result_after_goal = 'HOME')
      )
)

SELECT
    rc.league_shortcut,
    rc.season_start_year,
    rc.matchday,
    rc.match_id,
    rc.minute AS goal_minute,
    ht.team_name AS home_team,
    at.team_name AS away_team,
    rc.home_goals_ft,
    rc.away_goals_ft,
    rc.result_before_goal,
    rc.result_after_goal

FROM result_changes rc

JOIN dim_team ht
    ON rc.home_team_id = ht.team_id

JOIN dim_team at
    ON rc.away_team_id = at.team_id

ORDER BY
    rc.minute DESC,
    rc.season_start_year DESC;



-- ============================================================
-- 17. TOP 10 SCORERS PER SEASON AND PENALTY SHARE
-- ============================================================

WITH scorer_stats AS (
    SELECT
        m.league_shortcut,
        m.season_start_year,
        g.scorer_id,
        g.scorer_name,
        COUNT(*) AS total_goals,
        COUNT(*) FILTER (
            WHERE g.is_penalty = TRUE
        ) AS penalty_goals
    FROM fact_goal g
    JOIN fact_match m ON g.match_id = m.match_id
    WHERE m.is_finished = TRUE
      AND g.scorer_name IS NOT NULL
    GROUP BY
        m.league_shortcut,
        m.season_start_year,
        g.scorer_id,
        g.scorer_name
),
ranked_scorers AS (
    SELECT *,
        ROUND(
            100.0 * penalty_goals / NULLIF(total_goals, 0), 2
        ) AS penalty_percentage,
        ROW_NUMBER() OVER (
            PARTITION BY league_shortcut, season_start_year
            ORDER BY total_goals DESC, scorer_name
        ) AS scorer_rank
    FROM scorer_stats
)
SELECT
    league_shortcut,
    season_start_year,
    scorer_rank,
    scorer_name,
    total_goals,
    penalty_goals,
    penalty_percentage
FROM ranked_scorers
WHERE scorer_rank <= 10
ORDER BY league_shortcut, season_start_year, scorer_rank;



-- ============================================================
-- 18. STADIUM ATTENDANCE AND HOME PERFORMANCE CORRELATION
-- ============================================================

SELECT
    v.venue_id,
    v.stadium,
    v.city,

    COUNT(m.match_id) AS completed_matches,

    COUNT(m.attendance) AS matches_with_attendance,

    ROUND(
        AVG(m.attendance)::numeric,
        0
    ) AS average_attendance,

    ROUND(
        CASE
            WHEN COUNT(m.attendance) >= 10 THEN
                CORR(
                    m.attendance::numeric,
                    CASE
                        WHEN m.home_goals_ft > m.away_goals_ft THEN 3
                        WHEN m.home_goals_ft = m.away_goals_ft THEN 1
                        ELSE 0
                    END::numeric
                )::numeric
            ELSE NULL
        END,
        3
    ) AS attendance_home_points_correlation

FROM fact_match m

JOIN dim_venue v
    ON m.venue_id = v.venue_id

WHERE m.is_finished = TRUE
  AND m.attendance > 0
  AND m.home_goals_ft IS NOT NULL
  AND m.away_goals_ft IS NOT NULL
  AND v.stadium IS NOT NULL
AND BTRIM(v.stadium) <> ''

GROUP BY
    v.venue_id,
    v.stadium,
    v.city

ORDER BY
    matches_with_attendance DESC,
    average_attendance DESC NULLS LAST;


-- ============================================================
-- 19. MATCHDAY WITH THE MOST GOALS
-- ============================================================

SELECT
    league_shortcut,
    season_start_year,
    matchday,
    COUNT(*) AS matches_played,
    SUM(home_goals_ft + away_goals_ft) AS total_goals,
    ROUND(
        AVG(home_goals_ft + away_goals_ft)::numeric, 2
    ) AS average_goals_per_match
FROM fact_match
WHERE is_finished = TRUE
  AND home_goals_ft IS NOT NULL
  AND away_goals_ft IS NOT NULL
GROUP BY league_shortcut, season_start_year, matchday
ORDER BY total_goals DESC, average_goals_per_match DESC
LIMIT 20;


-- ============================================================
-- 20. TEAM-SEASON POINTS DIFFERENCES
-- ============================================================

SELECT
    tv.league_shortcut,
    tv.season_start_year,
    t.team_name,
    tv.official_points,
    tv.computed_points,
    tv.points_diff
FROM table_validation tv
JOIN dim_team t ON tv.team_id = t.team_id
WHERE tv.points_diff <> 0
ORDER BY
    ABS(tv.points_diff) DESC,
    tv.league_shortcut,
    tv.season_start_year;


-- ============================================================
-- 21. GOAL EVENT COMPLETENESS VS FINAL MATCH SCORES
-- ============================================================

WITH match_goal_counts AS (
    SELECT
        m.match_id,
        m.league_shortcut,
        m.season_start_year,
        m.home_goals_ft + m.away_goals_ft AS final_goals,
        COUNT(g.goal_id) AS recorded_goal_events
    FROM fact_match m
    LEFT JOIN fact_goal g
        ON m.match_id = g.match_id
    WHERE m.is_finished = TRUE
      AND m.home_goals_ft IS NOT NULL
      AND m.away_goals_ft IS NOT NULL
    GROUP BY
        m.match_id,
        m.league_shortcut,
        m.season_start_year,
        m.home_goals_ft,
        m.away_goals_ft
)

SELECT
    COUNT(*) AS total_finished_matches,

    COUNT(*) FILTER (
        WHERE final_goals > recorded_goal_events
    ) AS matches_with_missing_events,

    COUNT(*) FILTER (
        WHERE final_goals < recorded_goal_events
    ) AS matches_with_excess_events,

    COUNT(*) FILTER (
        WHERE final_goals <> recorded_goal_events
    ) AS total_mismatched_matches,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE final_goals <> recorded_goal_events
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS mismatch_percentage,

    SUM(final_goals) AS total_final_score_goals,

    SUM(recorded_goal_events) AS total_recorded_goal_events,

    SUM(
        GREATEST(final_goals - recorded_goal_events, 0)
    ) AS total_missing_goal_events,

    SUM(
        GREATEST(recorded_goal_events - final_goals, 0)
    ) AS total_excess_goal_events,

    SUM(final_goals - recorded_goal_events)
        AS net_goal_difference

FROM match_goal_counts;


-- ============================================================
-- 22. LONGEST UNBEATEN STREAK PER TEAM
-- ============================================================

WITH team_matches AS (
    SELECT
        home_team_id AS team_id,
        kickoff_utc,
        CASE
            WHEN home_goals_ft > away_goals_ft THEN 3
            WHEN home_goals_ft = away_goals_ft THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE is_finished = TRUE

    UNION ALL

    SELECT
        away_team_id,
        kickoff_utc,
        CASE
            WHEN away_goals_ft > home_goals_ft THEN 3
            WHEN away_goals_ft = home_goals_ft THEN 1
            ELSE 0
        END
    FROM fact_match
    WHERE is_finished = TRUE
),
streak_groups AS (
    SELECT *,
        SUM(CASE WHEN points = 0 THEN 1 ELSE 0 END) OVER (
            PARTITION BY team_id
            ORDER BY kickoff_utc
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS streak_group
    FROM team_matches
),
streak_summary AS (
    SELECT
        team_id,
        streak_group,
        COUNT(*) FILTER (WHERE points > 0) AS unbeaten_matches,
        MIN(kickoff_utc) FILTER (WHERE points > 0) AS streak_start,
        MAX(kickoff_utc) FILTER (WHERE points > 0) AS streak_end
    FROM streak_groups
    GROUP BY team_id, streak_group
)
SELECT
    t.team_name,
    s.unbeaten_matches,
    s.streak_start,
    s.streak_end
FROM streak_summary s
JOIN dim_team t ON s.team_id = t.team_id
WHERE s.unbeaten_matches > 0
ORDER BY s.unbeaten_matches DESC, t.team_name
LIMIT 20;


-- ============================================================
-- 23. TEAM ROLLING FORM: POINTS IN LAST FIVE MATCHES
-- ============================================================

WITH team_matches AS (
    SELECT
        home_team_id AS team_id,
        match_id,
        kickoff_utc,
        CASE
            WHEN home_goals_ft > away_goals_ft THEN 3
            WHEN home_goals_ft = away_goals_ft THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE is_finished = TRUE

    UNION ALL

    SELECT
        away_team_id,
        match_id,
        kickoff_utc,
        CASE
            WHEN away_goals_ft > home_goals_ft THEN 3
            WHEN away_goals_ft = home_goals_ft THEN 1
            ELSE 0
        END
    FROM fact_match
    WHERE is_finished = TRUE
),
rolling_form AS (
    SELECT *,
        COUNT(*) OVER (
            PARTITION BY team_id
            ORDER BY kickoff_utc, match_id
            ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
        ) AS matches_in_window,
        SUM(points) OVER (
            PARTITION BY team_id
            ORDER BY kickoff_utc, match_id
            ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
        ) AS last_five_points
    FROM team_matches
)
SELECT
    t.team_name,
    r.match_id,
    r.kickoff_utc,
    r.last_five_points
FROM rolling_form r
JOIN dim_team t ON r.team_id = t.team_id
WHERE r.matches_in_window = 5
ORDER BY r.kickoff_utc DESC, t.team_name;


-- ============================================================
-- 24. PROMOTED TEAMS: BL2 POINTS VS FIRST BL1 SEASON
-- ============================================================

WITH team_match_points AS (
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
        away_team_id,
        CASE
            WHEN away_goals_ft > home_goals_ft THEN 3
            WHEN away_goals_ft = home_goals_ft THEN 1
            ELSE 0
        END
    FROM fact_match
    WHERE is_finished = TRUE
),
team_season_points AS (
    SELECT
        league_shortcut,
        season_start_year,
        team_id,
        SUM(points) AS total_points
    FROM team_match_points
    GROUP BY league_shortcut, season_start_year, team_id
),
promoted_teams AS (
    SELECT
        current.team_id,
        current.season_start_year AS bl1_season,
        previous.total_points AS bl2_points,
        current.total_points AS first_bl1_points
    FROM team_season_points current
    JOIN team_season_points previous
      ON current.team_id = previous.team_id
     AND previous.league_shortcut = 'bl2'
     AND previous.season_start_year = current.season_start_year - 1
    WHERE current.league_shortcut = 'bl1'
)
SELECT
    t.team_name,
    p.bl1_season,
    p.bl2_points,
    p.first_bl1_points,
    e.rating_after AS elo_rating_before_promotion
FROM promoted_teams p
JOIN dim_team t ON p.team_id = t.team_id
LEFT JOIN LATERAL (
    SELECT er.rating_after
    FROM elo_rating er
    JOIN fact_match fm ON er.match_id = fm.match_id
    WHERE er.team_id = p.team_id
      AND fm.league_shortcut = 'bl2'
      AND fm.season_start_year = p.bl1_season - 1
    ORDER BY fm.kickoff_utc DESC, fm.match_id DESC
    LIMIT 1
) e ON TRUE
ORDER BY p.bl1_season, t.team_name;


-- ============================================================
-- 25. TOP 10 HIGHEST ELO RATINGS EVER REACHED
-- ============================================================

WITH ranked_elo AS (
    SELECT
        t.team_name,
        e.rating_after,
        m.league_shortcut,
        m.season_start_year,
        m.kickoff_utc,
        ROW_NUMBER() OVER (
            ORDER BY e.rating_after DESC
        ) AS rating_rank
    FROM elo_rating e
    JOIN dim_team t ON e.team_id = t.team_id
    JOIN fact_match m ON e.match_id = m.match_id
)
SELECT
    rating_rank,
    team_name,
    rating_after,
    league_shortcut,
    season_start_year,
    kickoff_utc
FROM ranked_elo
WHERE rating_rank <= 10
ORDER BY rating_rank;


-- ============================================================
-- 26. ELO FAVOURITE PREDICTION ACCURACY
-- ============================================================

WITH match_ratings AS (
    SELECT
        m.match_id,
        m.league_shortcut,
        m.season_start_year,
        m.home_goals_ft,
        m.away_goals_ft,
        MAX(e.rating_before) FILTER (
            WHERE e.team_id = m.home_team_id
        ) AS home_rating,
        MAX(e.rating_before) FILTER (
            WHERE e.team_id = m.away_team_id
        ) AS away_rating
    FROM fact_match m
    JOIN elo_rating e ON m.match_id = e.match_id
    WHERE m.is_finished = TRUE
    GROUP BY
        m.match_id,
        m.league_shortcut,
        m.season_start_year,
        m.home_goals_ft,
        m.away_goals_ft
),
predictions AS (
    SELECT *,
        CASE
            WHEN home_rating + 80 > away_rating THEN 'HOME'
            WHEN home_rating + 80 < away_rating THEN 'AWAY'
            ELSE 'TIE'
        END AS elo_favourite,
        CASE
            WHEN home_goals_ft > away_goals_ft THEN 'HOME'
            WHEN home_goals_ft < away_goals_ft THEN 'AWAY'
            ELSE 'DRAW'
        END AS actual_result
    FROM match_ratings
    WHERE home_rating IS NOT NULL
      AND away_rating IS NOT NULL
)
SELECT
    league_shortcut,
    season_start_year,
    COUNT(*) FILTER (
        WHERE elo_favourite <> 'TIE'
    ) AS matches_with_clear_favourite,
    COUNT(*) FILTER (
        WHERE elo_favourite <> 'TIE'
          AND elo_favourite = actual_result
    ) AS favourite_wins,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE elo_favourite <> 'TIE'
              AND elo_favourite = actual_result
        )
        / NULLIF(
            COUNT(*) FILTER (WHERE elo_favourite <> 'TIE'), 0
        ), 2
    ) AS favourite_win_percentage
FROM predictions
GROUP BY league_shortcut, season_start_year
ORDER BY league_shortcut, season_start_year;


-- ============================================================
-- 27. INDEX PERFORMANCE: QUERY EXECUTION PLAN
-- ============================================================

EXPLAIN ANALYZE
SELECT
    match_id,
    league_shortcut,
    season_start_year,
    matchday,
    home_goals_ft,
    away_goals_ft
FROM fact_match
WHERE league_shortcut = 'bl1'
  AND season_start_year = 2025
  AND matchday = 17;
